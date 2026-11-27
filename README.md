# App-Example für dHW Start

Hier findest du zwei startfertige Vorlagen: [FastAPI](fastapi/) für Python und [SvelteKit](sveltekit/) für JavaScript. Wähle die Vorlage, die zu deiner App passt. Beide Vorlagen binden dieselbe festgelegte Version von app-kit ein. Du musst die Bibliothek nicht selbst einrichten. Die [app-kit-Dokumentation](https://github.com/diehauswirtschaft/app-kit#readme) erklärt die Basisstile, die Kopfzeile und die optionale Anmeldung mit einem dHW-Konto (SSO). Die [AGENTS.md](AGENTS.md) hält fest, welche Designvorgaben ein Coding-Agent beim Ableiten einer neuen App übernehmen soll.

## 1. Eigenes Repo aus der Vorlage erstellen – kein Fork

1. Öffne [diehauswirtschaft/app-example](https://github.com/diehauswirtschaft/app-example).
2. Wähle auf GitHub **Use this template → Create a new repository** („Diese Vorlage verwenden → Neues Repository erstellen“). Lass **Include all branches** („Alle Branches einschließen“) ausgeschaltet. Dein Repo startet mit einem eigenen ersten Commit. Es übernimmt die Dateien, aber nicht die Änderungshistorie der Vorlage.
3. Wähle den Eigentümer, den Namen und die Sichtbarkeit deiner App. Wähle **Create repository**.
4. Klone dein neues Repo. Ersetze `DEIN-KONTO` und `MEINE-APP` durch die Werte aus Schritt 3:

   ```sh
   git clone https://github.com/DEIN-KONTO/MEINE-APP.git
   cd MEINE-APP
   ```

Wenn du nur testen willst, brauchst du kein eigenes GitHub-Repo. Klone nach Veröffentlichung direkt `https://github.com/diehauswirtschaft/app-example.git`. Falls du den lokalen Entwurf schon hast, öffne direkt dessen Ordner `app-example`.

## 2. Lokalen Entwicklungsserver starten

Wähle **FastAPI oder SvelteKit**. Öffne ein Terminal im geklonten Repo. Führe dort die Befehle für deine Vorlage aus. Die lokale Vorschau zeigt nur Beispielinhalte. Du brauchst dafür weder Zugang zu privaten Repos noch ein dHW-Konto.

### FastAPI

Voraussetzungen: Python 3.13 und `uv`.

```sh
cd fastapi
uv sync --locked
uv run --locked uvicorn main:app --host 127.0.0.1 --reload --no-access-log
```

Öffne <http://127.0.0.1:8000/>. Bei Änderungen an Python-Dateien lädt der Server automatisch neu. Bei Änderungen an `templates/index.html` lade die Browserseite neu.

### SvelteKit

Voraussetzung: Node.js 24.

```sh
cd sveltekit
npm ci --ignore-scripts
npm run dev -- --host 127.0.0.1 --strictPort
```

Öffne <http://127.0.0.1:5173/>. Änderungen an `src/routes/[[section]]/+page.svelte` erscheinen beim Speichern im Browser. Einen separaten Build brauchst du erst zum Prüfen des Node-Builds: `npm run build`.

## Gemeinsame Basisstile

FastAPI lädt die Styles über `design_css()`. SvelteKit lädt `tokens.css`,
`header.css` und `base.css` im Hauptlayout. Beide verwenden `<main class="dhw-main">`
für den Seitenabstand. Die Basisstile liegen in app-kit, nicht in den Vorlagen.

Die aktuell festgelegte app-kit-Version enthält die CSS-Datei bereits, exportiert
sie aber noch nicht für JavaScript. Die Vite-Konfiguration überbrückt das bis
zum nächsten Versionswechsel. Aktualisiere dann beide Lockfiles gemeinsam und
entferne die Übergangslösung in `sveltekit/vite.config.js`.

## 3. Vorschau prüfen

1. Prüfe, ob die Seite „Lokale Vorschau ohne Anmeldung.“ anzeigt.
2. Prüfe die Kopfzeile: Das Logo führt zu [dHW Start](https://start.dhw.wien/). Der App-Name führt zurück zur Startseite deiner lokalen App. Die drei Tabs „Übersicht“, „Projekte“ und „Berichte“ führen zu Beispielseiten. Öffne das Avatar-Menü „Demo Person“. Es enthält „Mein Profil“ und „Hilfe“. Der Demo-Avatar ist keine Anmeldung.
3. Ändere die `<h1>` in der genannten Datei und speichere. Prüfe, ob die Änderung im Browser erscheint. Beende den Entwicklungsserver mit `Ctrl+C`.

## SSO lokal prüfen

Für SSO brauchst du einen genehmigten vertraulichen Client in einer Testumgebung. Für `auth.diehauswirtschaft.at` richtet das Maurice oder die zuständige Administration ein. Verwende die [app-kit-Client-Vorlage](https://github.com/diehauswirtschaft/app-kit/blob/30996725d8ef38d31f2bd564e1f3c406f36eb3d9/deploy/keycloak-web-client.template.json) als Referenz. Die Client-ID ist auch die Audience. Die Zulassungsrolle muss im Access-Token enthalten sein. Registriere nur die genaue Redirect-URL `<APP_ORIGIN>/auth/callback`.

1. Starte die App hinter einem lokalen HTTPS-Reverse-Proxy für `localhost` oder `127.0.0.1`. Gib keine Callback-URLs oder Tokens an Zugriffslogs weiter.
2. Setze `APP_MODE=sso`, `APP_ORIGIN` (lokale HTTPS-Origin), `OIDC_ISSUER`, `OIDC_CLIENT_ID`, `OIDC_ADMISSION_ROLE`, `OIDC_CLIENT_SECRET_FILE` und `OIDC_SESSION_KEY_FILE` in der Prozessumgebung. Die beiden letzten Werte sind Pfade zu privaten Dateien (0400 oder 0600), keine Secrets. Der unabhängige Session-Key ist für FastAPI ein Fernet-Key und für SvelteKit ein 32-Byte-Base64url-Key. Für den SvelteKit-Node-Build setze zusätzlich `ORIGIN` auf denselben Wert wie `APP_ORIGIN`.
3. Verwende nur einen Prozess. Die Demo-Stores halten Sessions im Speicher; ein Neustart meldet alle ab. **Nicht deployen:** Für den Betrieb brauchst du einen getesteten gemeinsamen Session-Speicher, eine eigene Berechtigungsprüfung je geschützter Route und eine Abnahme für Login, Refresh und Logout.

## App für Start vorschlagen

In [dHW Start](https://start.dhw.wien/) kannst du eine App zur Aufnahme vorschlagen. Der Vorschlag erstellt ein Issue. Er richtet keinen Keycloak-Client ein und veröffentlicht oder deployt die App nicht.

Lizenz: GPL-3.0-only, siehe [LICENSE](LICENSE).
