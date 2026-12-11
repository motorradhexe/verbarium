# Updates

1. [Sichere](backup.md) die Datenbank.
2. Hol die neue Version und starte den Stack neu:

    ```bash
    git pull
    docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
    ```

Der Dienst `migrate` bringt das Datenbankschema auf den neuen Stand, bevor
das Backend startet. Schlägt eine Migration fehl, startet das Backend nicht,
und die Daten bleiben bis auf das, was der fehlgeschlagene Schritt geändert
hat, unberührt. Das Protokoll sagt, warum:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod logs migrate
```

Zurück zur vorherigen Version geht es, indem du das vorherige Release
auscheckst und die Sicherung aus Schritt 1 einspielst. Migrationen lassen
sich grundsätzlich zurücknehmen, aber eine Wiederherstellung ist der
sicherere Weg.

Lies vor einem Update die Release Notes: Sie nennen Änderungen, die etwas von
dir verlangen, etwa eine neue Pflichteinstellung.

## Neue PostgreSQL-Hauptversionen

Der Stack nutzt PostgreSQL 18. Ein späterer Wechsel auf eine neue
Hauptversion braucht Sicherung und Wiederherstellung: PostgreSQL öffnet kein
Datenverzeichnis einer anderen Hauptversion. Die Release Notes sagen, wann es
so weit ist.
