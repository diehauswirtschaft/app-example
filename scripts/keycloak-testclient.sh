#!/usr/bin/env bash
# dHW-SSO-Abnahme: nur vertrauliche Testclients in dhw-dev, nur Loopback.
set +x
set -euo pipefail
umask 077

readonly server=https://auth.diehauswirtschaft.at realm=dhw-dev
# Offizielles Multi-Plattform-Image, Keycloak 26.6.0.
readonly image=quay.io/keycloak/keycloak@sha256:b0e5dbced1775de4d629f103c0a9cfc057decc62ce8d3cb1c54f8849a6c6eb62
usage() {
    printf 'Aufruf: %s [--dry-run | --offline | --apply] <dhw-app-dev> <HTTPS-Loopback-Origin> <Realm-Rolle> [weitere Realm-Rollen ...]\n' "$0"
}
fehler() { printf '%s\n' "$*" >&2; exit 1; }
modus=dry-run
case ${1:-} in
    --help|-h) usage; exit 0 ;;
    --dry-run|--offline|--apply) modus=${1#--}; shift ;;
esac
[[ $# -ge 3 ]] || { usage >&2; exit 2; }
readonly modus client="$1" origin="$2"
shift 2
readonly -a rollen=("$@")
[[ "$client" =~ ^dhw-[a-z0-9][a-z0-9-]*-dev$ ]] || fehler 'Client-ID muss dem Muster dhw-<app>-dev entsprechen.'
[[ "$origin" =~ ^https://(localhost|127\.0\.0\.1)(:([1-9][0-9]{0,4}))?$ ]] || fehler 'Nur eine HTTPS-Loopback-Origin ohne Pfad angeben.'
port=${BASH_REMATCH[3]}
[[ -z "$port" || "$port" -le 65535 ]] || fehler 'Ungültiger Port.'
for rolle in "${rollen[@]}"; do
    [[ "$rolle" =~ ^[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]] || fehler "Ungültiger Rollenname: $rolle"
done
command -v jq >/dev/null || fehler 'jq fehlt.'
rollen_json=$(jq -cn '$ARGS.positional | sort' --args "${rollen[@]}")
jq -e 'length == (unique | length)' <<<"$rollen_json" >/dev/null || fehler 'Rollen nicht doppelt angeben.'

# Entspricht deploy/keycloak-web-client.template.json aus app-kit.
payload=$(jq -cn --arg client "$client" --arg origin "$origin" '{
    clientId: $client, name: $client, protocol: "openid-connect", enabled: false,
    publicClient: false, clientAuthenticatorType: "client-secret",
    standardFlowEnabled: true, implicitFlowEnabled: false, directAccessGrantsEnabled: false,
    serviceAccountsEnabled: false, fullScopeAllowed: false,
    redirectUris: [$origin + "/auth/callback"], webOrigins: [],
    attributes: {"pkce.code.challenge.method": "S256", "post.logout.redirect.uris": ($origin + "/")},
    defaultClientScopes: ["basic", "profile", "roles"], optionalClientScopes: [],
    protocolMappers: [{name: "own-access-audience", protocol: "openid-connect", protocolMapper: "oidc-audience-mapper",
        config: {"included.client.audience": $client, "access.token.claim": "true", "id.token.claim": "false"}}]
}')
printf 'Server: %s\nRealm: %s\nClient: %s\nRealm-Rollen: %s\n' "$server" "$realm" "$client" "$rollen_json"
jq . <<<"$payload"
[[ "$modus" != offline ]] || { printf 'Offline: kein Zugriff auf Keycloak.\n'; exit 0; }

readonly kcadm="${KCADM:-kcadm.sh}" admin_realm="${KC_ADMIN_REALM:-master}"
runtime=${KC_RUNTIME:-auto}
if [[ "$runtime" == auto ]]; then
    if [[ -n "${KCADM:-}" ]] || command -v "$kcadm" >/dev/null; then runtime=local
    elif command -v podman >/dev/null; then runtime=podman
    else runtime=docker; fi
fi
case "$runtime" in
    local) command -v "$kcadm" >/dev/null || fehler 'kcadm.sh fehlt.' ;;
    podman|docker) command -v "$runtime" >/dev/null || fehler "$runtime fehlt." ;;
    *) fehler 'KC_RUNTIME muss auto, local, podman oder docker sein.' ;;
esac
[[ -t 0 && -t 1 ]] || fehler 'Ein interaktives Terminal ist nötig. Ohne Anmeldung: --offline.'

# Die Admin-Anmeldung bleibt in einer privaten, temporären CLI-Konfiguration.
work=$(mktemp -d)
trap 'rm -rf -- "$work"' EXIT
trap 'exit 130' INT
trap 'exit 143' TERM
cli_dir=$work
if [[ "$runtime" != local ]]; then
    cli_dir=/kc
    uid_gid="$(id -u):$(id -g)"
    if [[ "$runtime" == podman ]]; then
        runner=(podman)
        if [[ $(uname -s) == Linux ]]; then runner+=(--remote=false); fi
        runner+=(run --userns=keep-id)
    else
        endpoint=${DOCKER_HOST:-}
        if [[ -n "${DOCKER_CONTEXT:-}" || -z "$endpoint" ]]; then
            endpoint=$(docker context inspect --format '{{.Endpoints.docker.Host}}')
        fi
        [[ "$endpoint" == unix://* ]] || fehler 'Docker benötigt einen lokalen Unix-Socket.'
        security=$(docker info --format '{{json .SecurityOptions}}')
        if jq -e '(. // []) | any(.[]; startswith("name=rootless"))' <<<"$security" >/dev/null; then
            uid_gid=0:0
        fi
        runner=(docker run)
    fi
    runner+=(--rm --cap-drop=ALL --security-opt=no-new-privileges --user "$uid_gid"
        --volume "$work:/kc:Z" --entrypoint /opt/keycloak/bin/kcadm.sh)
fi
kcli() {
    local tty=$1; shift
    if [[ "$runtime" == local ]]; then "$kcadm" "$@" --config "$cli_dir/config"
    elif [[ "$tty" == ja ]]; then "${runner[@]}" -it "$image" "$@" --config "$cli_dir/config"
    else "${runner[@]}" "$image" "$@" --config "$cli_dir/config"; fi
}
kc() { kcli nein "$@" -r "$realm"; }

printf 'Anmeldung über %s. Danach Realm, Client, Scopes und Rollen lesen.\n' "$runtime" >&2
admin=${KC_ADMIN_USER:-}
if [[ -z "$admin" ]]; then read -r -p "Admin-Benutzer ($admin_realm): " admin; fi
[[ -n "$admin" ]] || fehler 'Kein Admin-Benutzer angegeben.'
kcli ja config credentials --server "$server" --realm "$admin_realm" --user "$admin"
realm_id=$(kcli nein get "realms/$realm" --fields id,realm |
    jq -er --arg realm "$realm" 'select(.realm == $realm) | .id | strings | select(length > 0)')
printf 'Nach vorhandenem Client %s suchen.\n' "$client" >&2
treffer=$(kc get clients -q "clientId=$client" --fields clientId |
    jq -ce --arg client "$client" 'if type == "array" and all(.[]; (.clientId | type) == "string")
        then map(select(.clientId == $client)) else error("Ungültige Client-Liste") end')
[[ "$treffer" == '[]' ]] || fehler "Client $client existiert bereits. Keine Änderung."
printf 'OIDC-Scopes basic, profile und roles prüfen.\n' >&2
kc get client-scopes --fields name,protocol | jq -e '
    [ .[] | select(.protocol == "openid-connect") | .name ] as $names | (["basic", "profile", "roles"] - $names) == []
' >/dev/null || fehler 'Ein benötigter OIDC-Scope fehlt.'
for rolle in "${rollen[@]}"; do
    printf 'Realm-Rolle prüfen: %s\n' "$rolle" >&2
    kc get "roles/$rolle" --fields id,name,containerId,clientRole,composite |
        jq -e --arg role "$rolle" --arg realm_id "$realm_id" '
            select(.name == $role and .containerId == $realm_id and .clientRole == false and .composite == false
                and (.id | strings | length > 0)) | {id, name}
        ' >> "$work/rollen.jsonl" || fehler "Keine einfache Realm-Rolle in $realm: $rolle"
done
if [[ "$modus" != apply ]]; then
    printf 'Vorprüfung bestanden. Keine Konfigurationsänderung. Schreibrechte sind nicht geprüft.\n'
    exit 0
fi
printf 'Zum Anlegen "%s/%s" eingeben: ' "$realm" "$client" >&2
read -r bestaetigung
[[ "$bestaetigung" == "$realm/$client" ]] || fehler 'Nicht bestätigt. Keine Änderung.'
printf '%s\n' "$payload" > "$work/client.json"
jq -s . "$work/rollen.jsonl" > "$work/rollen.json"
printf 'Client deaktiviert anlegen. Bei einem Abbruch den Zustand in Keycloak prüfen.\n' >&2
id=$(kc create clients -f "$cli_dir/client.json" -i)
[[ "$id" =~ ^[0-9a-fA-F]{8}-([0-9a-fA-F]{4}-){3}[0-9a-fA-F]{12}$ ]] || fehler 'Ungültige interne Client-ID.'
printf 'Rollenfreigaben setzen und zurücklesen.\n' >&2
kc create "clients/$id/scope-mappings/realm" -f "$cli_dir/rollen.json"
kc get "clients/$id/scope-mappings/realm" --fields id,name |
    jq -e --slurpfile soll "$work/rollen.json" 'sort_by(.id) == ($soll[0] | sort_by(.id))' >/dev/null ||
    fehler 'Rollenfreigaben weichen ab. Client bleibt deaktiviert.'

felder='id,clientId,enabled,publicClient,clientAuthenticatorType,protocol,standardFlowEnabled,implicitFlowEnabled,directAccessGrantsEnabled,serviceAccountsEnabled,fullScopeAllowed,redirectUris,webOrigins,attributes(*),defaultClientScopes,optionalClientScopes,protocolMappers(name,protocol,protocolMapper,config(*)),frontchannelLogout'
pruefe_client() {
    kc get "clients/$id" --fields "$felder" |
        jq -e --argjson soll "$payload" --arg id "$id" --argjson enabled "$1" '
            . as $ist | .id == $id and .enabled == $enabled
            and all($soll | del(.enabled, .attributes, .defaultClientScopes, .protocolMappers, .name) | keys[]; $ist[.] == $soll[.])
            and (.defaultClientScopes | sort) == ($soll.defaultClientScopes | sort)
            and all($soll.attributes | keys[]; $ist.attributes[.] == $soll.attributes[.])
            and (.protocolMappers | length) == 1
            and all($soll.protocolMappers[0] | del(.config) | keys[]; $ist.protocolMappers[0][.] == $soll.protocolMappers[0][.])
            and all($soll.protocolMappers[0].config | keys[]; $ist.protocolMappers[0].config[.] == $soll.protocolMappers[0].config[.])
        ' >/dev/null
}
pruefe_client false || fehler 'Client-Konfiguration weicht ab. Client bleibt deaktiviert.'
logout=$(kc get "clients/$id" --fields frontchannelLogout | jq -er '.frontchannelLogout | booleans | tostring')
aktivierung=$(jq -c --argjson logout "$logout" '{clientId, enabled: true, webOrigins, frontchannelLogout: $logout}' <<<"$payload")
printf 'Client aktivieren und Konfiguration erneut prüfen.\n' >&2
kc update "clients/$id" --no-merge -b "$aktivierung"
pruefe_client true || fehler 'Konfiguration weicht nach Aktivierung ab. In Keycloak prüfen.'
printf 'Testclient aktiv. Secret unter Credentials abrufen. Rollen und Audience unter Client scopes → Evaluate prüfen.\n'
