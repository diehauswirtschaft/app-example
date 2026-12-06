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
APP_MODE=preview uv run --locked uvicorn main:app --host 127.0.0.1 --reload --no-access-log
```

Öffne <http://127.0.0.1:8000/>. Bei Änderungen an Python-Dateien lädt der Server automatisch neu. Bei Änderungen an `templates/index.html` lade die Browserseite neu.

### SvelteKit

Voraussetzung: Node.js 24.

```sh
cd sveltekit
npm ci --ignore-scripts
APP_MODE=preview npm run dev -- --host 127.0.0.1 --strictPort
```

Öffne <http://127.0.0.1:5173/>. Änderungen an `src/routes/[[section]]/+page.svelte` erscheinen beim Speichern im Browser. Einen separaten Build brauchst du erst zum Prüfen des Node-Builds: `npm run build`.

## Gemeinsame Basisstile

FastAPI lädt die Styles über `design_css()`. SvelteKit lädt `tokens.css`,
`header.css` und `base.css` im Hauptlayout. Beide verwenden `<main class="dhw-main">`
für den Seitenabstand. Die Basisstile liegen in app-kit, nicht in den Vorlagen.

## 3. Vorschau prüfen

1. Prüfe, ob die Seite „Lokale Vorschau ohne Anmeldung.“ anzeigt.
2. Prüfe die Kopfzeile: Das Logo führt zu [dHW Start](https://start.dhw.wien/). Der App-Name führt zurück zur Startseite deiner lokalen App. Die drei Tabs „Übersicht“, „Projekte“ und „Berichte“ führen zu Beispielseiten. Öffne das Avatar-Menü „Demo Person“. Es enthält „Mein Profil“ und „Hilfe“. Öffne einen dieser Links. Das Avatar-Menü muss sich schließen. Der Demo-Avatar ist keine Anmeldung.
3. Ändere die `<h1>` in der genannten Datei und speichere. Prüfe, ob die Änderung im Browser erscheint. Beende den Entwicklungsserver mit `Ctrl+C`.

## SSO einrichten und abnehmen

1. Bitte die zuständige Administration um einen vertraulichen Client in `dhw-dev`. Nutze die [Keycloak-Vorlage](https://github.com/diehauswirtschaft/app-kit/blob/34d4baa4d61a95131796e51312d15f5903c19b65/deploy/keycloak-web-client.template.json). Die Client-ID ist auch die Audience. Registriere exakt `<APP_ORIGIN>/auth/callback`. Prüfe, dass Keycloak die benötigten Realm-Rollen im Access-Token ausgibt.
2. Setze die Werte aus [`.env.example`](.env.example) in der Prozessumgebung. Die App lädt keine `.env` automatisch. Setze `APP_MODE=sso` und `APP_ORIGIN` auf die exakte HTTPS-Origin. Für `npm start` muss `ORIGIN` denselben Wert haben. `OIDC_ADMISSION_ROLE` erlaubt die Anmeldung. `APP_PROTECTED_ROLE` erlaubt zusätzlich den Zugriff auf `/geschuetzt`. Für die Abnahme wähle unterschiedliche Rollen.
3. Stelle Client-Secret und Sitzungsschlüssel in separaten privaten Dateien (0400 oder 0600) bereit. Setze nur die Dateipfade in der Umgebung. FastAPI erwartet einen Fernet-Key, SvelteKit einen 32-Byte-Base64url-Key. Halte den Schlüssel bei einem Neustart stabil. Nutze weder Zugangsdaten noch eine Sitzungsdatenbank gemeinsam mit einer anderen App oder Vorlage.
4. Wähle den Sitzungsspeicher. Führe die Migration vor dem ersten Start explizit aus. Die App legt beim Start kein Schema an.
5. Starte die App hinter einem HTTPS-Reverse-Proxy. Für FastAPI nutze `uv run --locked uvicorn main:app --no-access-log` (für PostgreSQL zusätzlich `--extra postgres` nach `--locked`). Für SvelteKit baue mit `npm run build` und starte mit `npm start`. Protokolliere weder Callback-URLs noch Tokens im Proxy oder in der App.
6. Prüfe mit dem echten Testclient: Login mit Zulassungsrolle; Ablehnung ohne Zulassungsrolle; `/geschuetzt` liefert ohne Sitzung einen Login-Redirect und ohne geschützte Rolle ein `403`. Sende die Beispielaktion mit gültiger Sitzung, Rolle und CSRF-Token. Prüfe auch falsches CSRF-Token, Rollenentzug beim Refresh, Neustart und „Hier abmelden“. Freigabe und Kacheleintrag sind getrennte Schritte.

### SQLite auf einem Host

Setze `SESSION_STORE=sqlite`. Lege ein privates Verzeichnis auf einem lokalen, persistenten Datenträger an, zum Beispiel mit `mkdir -m 700 .session-data`. Setze `SESSION_SQLITE_PATH` auf den Pfad zur Datei in diesem Verzeichnis. Verwende für einen Dienst einen absoluten Pfad. Nutze kein Netzwerk-Dateisystem.

- **FastAPI:** `uv run --locked python -m sessions`
- **SvelteKit:** `npm run migrate:sessions`

### PostgreSQL für mehrere Instanzen

Setze `SESSION_STORE=postgres`. Setze `SESSION_DATABASE_URL_FILE` auf eine private Datei mit der Verbindungs-URL. FastAPI erwartet eine `postgresql+psycopg://`-URL, SvelteKit eine `postgresql://`-URL. Verwende eine Datenbank oder ein Schema nur für diese App. Führe die Migration mit einer dafür berechtigten DB-Identität aus. Beim Start genügt eine DB-Identität mit Datenzugriff ohne DDL-Rechte.

- **FastAPI:** `uv sync --locked --extra postgres`, dann `uv run --locked --extra postgres python -m sessions`
- **SvelteKit:** `npm run migrate:sessions`

Die lokalen Berechtigungstests laufen ohne Keycloak: in `fastapi/` mit
`uv run --locked python -m unittest`, in `sveltekit/` mit `node --test permissions.test.js`.
Sie ersetzen nicht die Abnahme mit dem echten Testclient.

## App für Start vorschlagen

In [dHW Start](https://start.dhw.wien/) kannst du eine App zur Aufnahme vorschlagen. Der Vorschlag erstellt ein Issue. Er richtet keinen Keycloak-Client ein und veröffentlicht oder deployt die App nicht.

Lizenz: GPL-3.0-only, siehe [LICENSE](LICENSE).
