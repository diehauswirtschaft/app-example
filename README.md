# App-Example für dHW Start

Hier findest du zwei startfertige Vorlagen: [FastAPI](fastapi/) für Python und [SvelteKit](sveltekit/) für JavaScript. Wähle die Vorlage, die zu deiner App passt. Beide Vorlagen binden dieselbe festgelegte Version von app-kit ein. Du musst die Bibliothek nicht selbst einrichten. Die [app-kit-Dokumentation](https://github.com/diehauswirtschaft/app-kit/tree/475918d930267c486525bfd362bd6bdc76b02d1a#readme) erklärt die Basisstile, die Kopfzeile und die optionale Anmeldung mit einem dHW-Konto (SSO). Die [AGENTS.md](AGENTS.md) hält fest, welche Designvorgaben ein Coding-Agent beim Ableiten einer neuen App übernehmen soll.

## Vorschau

**SvelteKit im Hellmodus**

![SvelteKit-Übersicht im Hellmodus mit Suchfeld links neben dem Avatar](docs/screenshots/sveltekit-hell.png)

**FastAPI (Jinja) im Dunkelmodus**

![FastAPI-Seite „Berichte“ im Dunkelmodus mit demselben Suchfeld in der Kopfzeile](docs/screenshots/fastapi-dunkel.png)

## 1. Eigenes Repo aus der Vorlage erstellen – kein Fork

1. Öffne [diehauswirtschaft/app-example](https://github.com/diehauswirtschaft/app-example).
2. Wähle auf GitHub **Use this template → Create a new repository** („Diese Vorlage verwenden → Neues Repository erstellen“). Lass **Include all branches** („Alle Branches einschließen“) ausgeschaltet. Dein Repo startet mit einem eigenen ersten Commit. Es übernimmt die Dateien, aber nicht die Änderungshistorie der Vorlage.
3. Wähle den Eigentümer, den Namen und die Sichtbarkeit deiner App. Wähle **Create repository**.
4. Klone dein neues Repo. Ersetze `DEIN-KONTO` und `MEINE-APP` durch die Werte aus Schritt 3:

   ```sh
   git clone https://github.com/DEIN-KONTO/MEINE-APP.git
   cd MEINE-APP
   ```

Wenn du dir die Vorlage nur ansehen willst, klone direkt `https://github.com/diehauswirtschaft/app-example.git`. Du brauchst dafür kein eigenes GitHub-Repo.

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

### Suche in der Kopfzeile ausprobieren

Beide Vorlagen setzen das app-kit-Suchfeld **Seiten suchen** direkt links neben den Avatar. Gib zum Beispiel „Projekte“ ein und drücke Enter. Die Suche durchsucht nur die öffentlichen Beispiel-Tabs. Der Self-Service-Workspace in [dHW Start](https://start.dhw.wien/) nutzt dasselbe Suchfeld, filtert seine Dienste aber schon beim Tippen.

## Gemeinsame Basisstile

FastAPI lädt die Styles über `design_css()`. SvelteKit lädt `tokens.css`,
`header.css` und `base.css` im Hauptlayout. Beide verwenden `<main class="dhw-main">`
für den Seitenabstand. Die Basisstile liegen in app-kit, nicht in den Vorlagen.

## 3. Eigene App bauen

Starte mit der gewählten Vorlage. Passe Titel, Navigation und Beispielseiten an deine App an. Verwende den vorhandenen Seitenrahmen und die Komponenten aus app-kit. Der Avatar „Demo Person“ gehört nur zur Vorschau; er ist keine Anmeldung.

Wenn du kein SSO brauchst, kannst du ohne Keycloak, Secrets und Sitzungsdatenbank weiterarbeiten. Du musst die SSO-Referenztests von `app-example` nicht wiederholen.

## Optional: dHW-Anmeldung für deine App einrichten

1. Bitte die zuständige Administration um einen vertraulichen Keycloak-Client **für deine App**. Nutze die [Keycloak-Vorlage aus app-kit](https://github.com/diehauswirtschaft/app-kit/blob/475918d930267c486525bfd362bd6bdc76b02d1a/deploy/keycloak-web-client.template.json). Die Client-ID ist auch die Audience. Registriere exakt `<APP_ORIGIN>/auth/callback`. Keycloak muss die benötigten Realm-Rollen im Access-Token ausgeben.
2. Setze die Werte aus [`.env.example`](.env.example) in der Prozessumgebung. Die App lädt keine `.env` automatisch. Setze `APP_MODE=sso` und `APP_ORIGIN` auf die exakte HTTPS-Origin. Für `npm start` muss `ORIGIN` denselben Wert haben. `OIDC_ADMISSION_ROLE` erlaubt die Anmeldung. `APP_PROTECTED_ROLE` erlaubt zusätzlich den Zugriff auf den Beispielbereich `/geschuetzt`.
3. Lege Client-Secret und Sitzungsschlüssel in separaten privaten Dateien ab (`0400` oder `0600`). Setze nur die Dateipfade in der Umgebung. FastAPI erwartet einen Fernet-Schlüssel, SvelteKit einen 32-Byte-Base64url-Schlüssel. Halte den Sitzungsschlüssel bei einem Neustart stabil. Verwende nicht den Testclient oder den Sitzungsspeicher von `app-example` für deine App.
4. Wähle einen Sitzungsspeicher und führe die Migration vor dem ersten Start aus. Die App legt beim Start kein Schema an.
5. Starte die App hinter einem HTTPS-Reverse-Proxy. Für FastAPI nutze `uv run --locked uvicorn main:app --no-access-log` (für PostgreSQL zusätzlich `--extra postgres` nach `--locked`). Für SvelteKit baue mit `npm run build` und starte mit `npm start`. Protokolliere weder Callback-URLs noch Tokens im Proxy oder in der App.

### SQLite auf einem Host

Setze `SESSION_STORE=sqlite`. Lege ein privates Verzeichnis auf einem lokalen, persistenten Datenträger an, zum Beispiel mit `mkdir -m 700 .session-data`. Setze `SESSION_SQLITE_PATH` auf den Pfad zur Datei in diesem Verzeichnis. Verwende für einen Dienst einen absoluten Pfad. Nutze kein Netzwerk-Dateisystem.

- **FastAPI:** `uv run --locked python -m sessions`
- **SvelteKit:** `npm run migrate:sessions`

### PostgreSQL für mehrere Instanzen

Setze `SESSION_STORE=postgres`. Setze `SESSION_DATABASE_URL_FILE` auf eine private Datei mit der Verbindungs-URL. FastAPI erwartet eine `postgresql+psycopg://`-URL, SvelteKit eine `postgresql://`-URL. Verwende eine Datenbank oder ein Schema nur für diese App. Führe die Migration mit einer dafür berechtigten DB-Identität aus. Beim Start genügt eine DB-Identität mit Datenzugriff ohne DDL-Rechte.

- **FastAPI:** `uv sync --locked --extra postgres`, dann `uv run --locked --extra postgres python -m sessions`
- **SvelteKit:** `npm run migrate:sessions`

Die [SSO-Referenzabnahme](docs/sso-abnahme.md) ist für die Wartung von `app-example`, nicht für den Einstieg in eine neue App. Für diese lokale Abnahme verwenden FastAPI und SvelteKit **denselben Testclient nacheinander**, aber getrennte Sitzungsschlüssel und Sitzungsspeicher.

### Zurück zur geschützten Seite (AP-01)

Wer `/geschuetzt` ohne Sitzung öffnet, kommt nach der Anmeldung wieder dorthin.
Beide Vorlagen wählen dafür am Login-Endpunkt den festen Pfad `/geschuetzt`
über `bereich=geschuetzt`. Ohne diese Auswahl geht es zur Startseite. Der Pfad
bleibt bei app-kit im serverseitigen Login-Zustand (`return_to` in Python,
`returnTo` in Node). Für weitere Seiten ergänze nur ausdrücklich zugelassene
Ziele. Übernimm keine beliebige URL aus der Anfrage. Die geschützte Seite prüft
die Rolle nach der Anmeldung erneut. POST-Aktionen werden nicht wiederholt.

### Optional: Gremienzahl auf `/geschuetzt` (AP-10)

**Standardmäßig ausgeschaltet.** Beide Vorlagen verwenden den Verzeichnisclient aus der oben verlinkten app-kit-Version. Der lokale Schalter erteilt keine Berechtigung. Aktiviere ihn erst, wenn die Administration den Token Exchange für deine App und den Zugriff auf die Member API freigegeben hat.

1. Richte die Anmeldung mit `APP_MODE=sso` ein. Die Vorschau simuliert keinen Verzeichniszugriff.
2. Setze `MEMBER_API_ORIGIN` auf die feste HTTPS-Origin des Dienstes, ohne Pfad, abschließenden Schrägstrich oder Query.
3. Setze `APP_DIRECTORY_MODE=groups`. Ohne diese Variable oder mit `off` erhält die App kein Verzeichnisziel.
4. Öffne `/geschuetzt` mit einem berechtigten Konto. Die Member API verlangt zusätzlich zur App-Berechtigung die Mitgliedsrolle `dhw-member-role`.

Bei `GET /geschuetzt` prüft die App zuerst die Sitzung und `APP_PROTECTED_ROLE`. Dann liest sie serverseitig den Gremienkatalog (`dhw-member-api`, `directory:read`). Der Browser erhält nur die Anzahl oder einen Hinweis bei fehlendem Zugriff oder Ausfall. Die App ruft keine Mitgliederliste ab.

## App für Start vorschlagen

In [dHW Start](https://start.dhw.wien/) kannst du eine App zur Aufnahme vorschlagen. Der Vorschlag erstellt ein Issue. Er richtet keinen Keycloak-Client ein und veröffentlicht oder deployt die App nicht.

Lizenz: GPL-3.0-only, siehe [LICENSE](LICENSE).
