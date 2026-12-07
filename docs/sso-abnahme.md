# SSO-Referenzabnahme für app-example

Diese Anleitung ist für die Wartung von `app-example`. Die Abnahme prüft, ob die FastAPI- und SvelteKit-Vorlagen das eingebundene app-kit mit echtem Keycloak-SSO korrekt verwenden. Wer aus der Vorlage eine eigene App baut, muss diese Referenztests nicht wiederholen. Die Vorschau ohne Anmeldung bleibt der Standard.

## Lokalen Test vorbereiten

1. Verwende einen genehmigten, vertraulichen Testclient in `dhw-dev` für **beide Vorlagen**. Verwende dieselbe Client-ID und dieselbe private Client-Secret-Datei. Registriere exakt `https://127.0.0.1:8443/auth/callback`. Verwende den Testclient nicht für andere Apps oder für Produktion.
2. Teste zuerst FastAPI, dann SvelteKit. Betreibe hinter der lokalen HTTPS-Origin jeweils nur ein Backend. Verwende pro Backend einen eigenen Sitzungsschlüssel und eine eigene SQLite-Datei. Melde dich vor dem Wechsel lokal ab oder verwende für den nächsten Test eine neue Browsersitzung.
3. Wähle unterschiedliche Realm-Rollen für die Anmeldung und für `/geschuetzt`. Beide Rollen müssen im Access-Token erscheinen, wenn das Testkonto sie hat. Ein Client-Scope, der nur die Anmelderolle freigibt, reicht für den Positivtest von `/geschuetzt` nicht.
4. Nutze die [SSO-Konfiguration und die Migrationsbefehle im README](../README.md#optional-dhw-anmeldung-für-deine-app-einrichten). Verwende für die lokale HTTPS-Origin ein vertrauenswürdiges Zertifikat. Proxy und Backend lauschen nur auf Loopback. Prüfe HTTPS ohne TLS-Ausnahme. Protokolliere weder Tokens noch Callback-URLs.

### Testclient per CLI anlegen

Die zuständige Administration kann den Testclient mit
[`scripts/keycloak-testclient.sh`](../scripts/keycloak-testclient.sh) anlegen.
Das Skript akzeptiert nur `dhw-dev` und HTTPS auf `localhost` oder `127.0.0.1`.
Ersetze `ANMELDE_ROLLE` und `GESCHUETZTE_ROLLE` durch die vorhandenen Realm-Rollen:

```bash
./scripts/keycloak-testclient.sh dhw-app-example-dev https://127.0.0.1:8443 ANMELDE_ROLLE GESCHUETZTE_ROLLE
```

Ohne Option prüft das Skript lesend in Keycloak. `--offline` zeigt nur den Plan.
Erst `--apply` und die Bestätigung `dhw-dev/dhw-app-example-dev` erlauben das
Anlegen. Vorhandene Clients und Rollen bleiben unverändert. Bei einem Abbruch
den Client in Keycloak prüfen und nicht blind löschen.

Das Skript braucht Bash und `jq`. Es verwendet `kcadm.sh`, Podman oder Docker.
Mit `KC_RUNTIME=podman` oder `KC_RUNTIME=docker` kannst du die lokale Engine
wählen; sie nutzt ein per Digest festgelegtes Keycloak-Image. Für die lokale
CLI kann `KCADM` den Pfad zu `kcadm.sh` setzen. `KC_ADMIN_REALM` setzt bei
Bedarf den Anmelde-Realm (Standard `master`), nicht den Ziel-Realm.

Rufe das Client-Secret danach in Keycloak unter **Credentials** ab. Das
Skript gibt keine Schlüssel aus und richtet keine App ein. Die lokalen
CLI-Tests laufen ohne Keycloak: `python3 -m unittest discover -s tests`.

## Prüfungen pro Backend

1. **Ohne App-Sitzung:** `/geschuetzt` leitet zur Anmeldung weiter.
2. **Anmeldung:** Mit Anmelderolle gelingt der Login. Ohne Anmelderolle lehnt die App den Login ab.
3. **Zugriff:** Mit Anmelderolle allein liefert `/geschuetzt` ein `403`. Mit beiden Rollen ist der Bereich erreichbar.
4. **Geschützte Aktion:** Sende das Formular mit gültiger Sitzung, geschützter Rolle und gültigem CSRF-Token. Wiederhole den Versuch mit einem falschen, nicht leeren CSRF-Token. Der Server muss den zweiten Versuch ablehnen.
5. **Rollenentzug:** Entziehe einem Testkonto die geschützte Rolle, ohne es abzumelden. Nach dem Token-Refresh muss `/geschuetzt` ein `403` liefern; mit unveränderter Anmelderolle bleibt die App-Sitzung aktiv.
6. **Neustart:** Starte das Backend mit demselben Sitzungsschlüssel und derselben SQLite-Datei neu. Die bestehende App-Sitzung muss ohne neuen Login weiter funktionieren.
7. **Lokale Abmeldung:** „Hier abmelden“ beendet die App-Sitzung, nicht die Keycloak-Sitzung im Browser.

Notiere pro Backend, welche Prüfungen bestanden haben, fehlgeschlagen sind oder nicht durchgeführt wurden. Die Referenzabnahme ist keine Freigabe und kein Kacheleintrag.

Die lokalen Berechtigungstests laufen ohne Keycloak: in `fastapi/` mit `uv run --locked python -m unittest`, in `sveltekit/` mit `node --test permissions.test.js`. Sie ersetzen nicht die Referenzabnahme mit dem echten Testclient.
