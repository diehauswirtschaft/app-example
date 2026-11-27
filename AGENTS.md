# Neue Apps für dHW Start

1. Starte mit `fastapi/` oder `sveltekit/` aus dieser Vorlage. Passe Titel, Navigation und Inhalte an. Baue den gemeinsamen Seitenrahmen nicht neu.
2. Nutze eine festgelegte app-kit-Version für Kopfzeile, Design-Tokens und verfügbare Basisstile. Verwende `<main class="dhw-main">` für den Seiteninhalt. Verwende `--dhw-surface` für den Seitenhintergrund. Setze keine eigenen Farbwerte für Hell-/Dunkelmodus.
3. FastAPI lädt die Basisstile über `design_css()`. SvelteKit importiert `tokens.css`, `header.css` und `base.css` einmal im Hauptlayout (`+layout.svelte`). Kopiere weder die Basisstile noch die Header-Komponenten.
4. Prüfe die Vorschau im Browser bei schmalem und breitem Fenster, jeweils im Hell- und Dunkelmodus. Prüfe Hintergrund, Textkontrast, Seitenabstand und sichtbaren Tastaturfokus.
