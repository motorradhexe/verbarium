# REST-API

Alles, was die Oberfläche tut, läuft über eine JSON-API unter `/api`. Ihre
vollständige, interaktive Referenz gehört zu jeder Instanz:

- `https://<deine Instanz>/docs` – jede Operation im Browser ausprobieren
- `https://<deine Instanz>/openapi.json` – die OpenAPI-Beschreibung, etwa um
  Clients zu generieren

Die Referenz ist englisch, wie die Fehlermeldungen der API.

## Anmelden

Die API nutzt dasselbe Sitzungscookie wie die Oberfläche. Melde dich mit
`POST /api/auth/login` an und schick das Cookie bei jeder weiteren Anfrage
mit:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "bot@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login
```

Leg für jede Integration ein eigenes Konto an, mit der niedrigsten Rolle,
die sie braucht – meist *Leser*.

## Beispiele

Suchen, nur freigegebene Einträge:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?query=Mahlgrad&status=approved'
```

Concepts ohne englischen Eintrag:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?missing_language=en'
```

Seit einem Datum geändert:

```bash
curl -b cookies.txt 'https://terms.example.org/api/concepts?date_field=changed&date_from=2026-12-01'
```

Ähnliche Benennungen – der Dublettenhinweis:

```bash
curl -b cookies.txt 'https://terms.example.org/api/terms/similar?text=Mahlgrad&language=de'
```

Die Prüfwarteschlange der angemeldeten Person:

```bash
curl -b cookies.txt 'https://terms.example.org/api/terms/review-queue?scope=open'
```

Einen Text auf verbotene und veraltete Benennungen prüfen:

```bash
curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"language": "de", "text": "Der Malgrad ist zu fein."}' \
  https://terms.example.org/api/check
```

Freigegebene Einträge als CSV, mit denselben Filtern wie `/api/concepts`:

```bash
curl -b cookies.txt -o terme.csv \
  'https://terms.example.org/api/export/csv?layout=designations'
```

CSV importieren (Rolle *Bearbeiter*). Ohne `"dry_run": false` ist es nur
eine Vorprüfung:

```bash
jq -Rs '{content: ., default_language: "de", dry_run: true}' terme.csv |
  curl -b cookies.txt -H 'Content-Type: application/json' -d @- \
  https://terms.example.org/api/import/csv
```

## Gut zu wissen

- **Blättern.** `GET /api/concepts` liefert standardmäßig bis zu 50 Concepts
  je Aufruf (`limit`, höchstens 200) und die Gesamtzahl `total`; weiter
  geht es mit `offset`.
- **Gleichzeitige Änderungen.** Änderungen und Workflow-Schritte schicken die `version` mit, die
  der Client zuletzt gelesen hat. Hat sich der Datensatz inzwischen
  geändert, antwortet die API mit `409 Conflict`, statt zu überschreiben.
- **Nicht freigegebene Inhalte.** Listen enthalten Einträge in jedem Status.
  Filtere mit `status=approved`, wenn nur verbindliche Terme gefragt sind.
- **Fundstellen.** `start` und `end` der Textprüfung zählen Unicode-Zeichen.
  JavaScript, Java und C# zählen Emojis doppelt und müssen umrechnen.
- **Fehler** kommen als JSON mit dem Feld `detail`, auf Englisch.
- **Erreichbarkeit.** `GET /health` (ohne `/api`, ohne Anmeldung) für das
  Monitoring. Ist die Datenbank nicht erreichbar, antwortet er mit `503`.
