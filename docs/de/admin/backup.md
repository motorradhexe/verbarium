# Sicherung und Wiederherstellung

Sichere die Datenbank. Alles, was Verbarium weiß – Concepts, Einträge,
Verlauf, Anmerkungen, Konten –, steht darin. Die Container selbst enthalten
keine Daten und lassen sich jederzeit neu bauen.

Die Befehle unten nutzen diese Abkürzung:

```bash
alias vb='docker compose -f docker-compose.prod.yml --env-file .env.prod'
```

## PostgreSQL

Sichern, während der Stack läuft:

```bash
vb exec -T db pg_dump -U verbarium -Fc verbarium > verbarium-$(date +%F).dump
```

Wiederherstellen:

```bash
vb stop backend
vb exec -T db pg_restore -U verbarium -d verbarium --clean --if-exists < verbarium-2026-12-11.dump
vb start backend
```

## SQLite

Die Datei zu kopieren, während das Backend hineinschreibt, kann eine
unbrauchbare Kopie ergeben. Nutze stattdessen die Sicherung von SQLite
selbst:

```bash
vb exec backend python -c "import sqlite3; sqlite3.connect('/app/data/verbarium.db').backup(sqlite3.connect('/app/data/backup.db'))"
vb cp backend:/app/data/backup.db verbarium-$(date +%F).db
```

Wiederherstellen:

```bash
vb stop backend
vb cp verbarium-2026-12-11.db backend:/app/data/verbarium.db
vb run --rm --no-deps --user root backend sh -c "rm -f /app/data/verbarium.db-wal /app/data/verbarium.db-shm && chown verbarium:verbarium /app/data/verbarium.db"
vb start backend
```

`docker cp` legt die Datei als `root` an. Das Backend läuft aber als
Benutzer `verbarium` und könnte sie ohne den `chown`-Schritt nur lesen:
Anmeldungen und Änderungen schlügen fehl. Derselbe Schritt entfernt
`verbarium.db-wal` und `verbarium.db-shm`, die Arbeitsdateien von SQLite. Sie
gehören zur ersetzten Datenbank und könnten die wiederhergestellte
beschädigen, wenn sie liegen bleiben.

## Empfehlungen

- Täglich sichern, etwa per Cronjob, und mehrere Generationen aufheben.
- Sicherungen auf einem anderen Rechner ablegen.
- Vor jedem Update sichern.
- Ab und zu eine Wiederherstellung ausprobieren – auf einer zweiten
  Instanz, nicht auf der laufenden.
- Auch `.env.prod` aufheben. Die Datei ist klein, enthält aber das
  Datenbankpasswort.

Das Volume `caddy_data` enthält die HTTPS-Zertifikate. Geht es verloren,
ist das harmlos: Caddy fordert neue an.
