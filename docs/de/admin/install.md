# Installation

Verbarium läuft als Docker-Compose-Stack. Du brauchst einen Linux-Server mit
Docker Engine und dem Compose-Plugin und – für HTTPS – einen Domainnamen,
dessen DNS-Eintrag auf den Server zeigt.

Das Repository enthält zwei Stacks:

| Datei | Zweck |
|---|---|
| `docker-compose.prod.yml` | **Produktion.** Gebautes Frontend, Caddy mit automatischem HTTPS, PostgreSQL, Migrationen als eigener Schritt. |
| `docker-compose.yml` | Entwicklung. Hot Reload, Quellcode in die Container gemountet. Nicht für Server. |

## Installation für den Betrieb

```bash
git clone https://github.com/motorradhexe/verbarium.git
cd verbarium
cp .env.prod.example .env.prod
```

Passe `.env.prod` an:

- `VERBARIUM_SITE_ADDRESS` – deine Domain, etwa `terms.example.org`.
- `VERBARIUM_POSTGRES_PASSWORD` – ein langes Zufallspasswort, etwa aus
  `openssl rand -base64 32`.

Dann den Stack starten:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod up -d --build
```

Öffne `https://terms.example.org` und mach weiter mit der
[Ersteinrichtung](first-run.md).

## Was läuft

| Dienst | Aufgabe |
|---|---|
| `web` | Caddy. Liefert die Oberfläche aus, leitet `/api`, `/health` und `/docs` an das Backend weiter und holt und erneuert das HTTPS-Zertifikat. Der einzige Dienst, der von außen erreichbar ist. |
| `backend` | Die API. |
| `migrate` | Bringt das Datenbankschema auf den aktuellen Stand und beendet sich. Das Backend startet erst, wenn das geklappt hat. |
| `db` | PostgreSQL 18. |

Die Daten liegen in Docker-Volumes: `postgres_data` (die Datenbank),
`backend_data` (die SQLite-Datei, falls du SQLite nutzt) und `caddy_data`
(Zertifikate).

## Ohne Domain

Für einen Probelauf setzt du `VERBARIUM_SITE_ADDRESS=:80` und öffnest
`http://localhost`. Auf `localhost` akzeptieren Browser das sichere
Sitzungscookie, die Anmeldung funktioniert also. Unter jeder anderen Adresse
mit reinem HTTP nicht: Nimm dafür eine Domain mit HTTPS.

## Hinter einem vorhandenen Reverse Proxy

Beendet schon ein anderer Proxy TLS, setze `VERBARIUM_SITE_ADDRESS=:80`,
stelle `VERBARIUM_HTTP_PORT` auf einen freien Port und leite deinen Proxy
dorthin. Lass `VERBARIUM_SESSION_COOKIE_SECURE=true` stehen: Der Browser
spricht weiterhin HTTPS.

## SQLite statt PostgreSQL

Für eine Person oder ein kleines Team reicht SQLite. Entferne in `.env.prod`
die Zeile `COMPOSE_PROFILES=postgres` und setze
`VERBARIUM_DB_BACKEND=sqlite`. Das Datenbankpasswort brauchst du dann nicht.

Für eine Datenbank außerhalb des Stacks setzt du `VERBARIUM_DATABASE_URL`
und entfernst `COMPOSE_PROFILES=postgres`.

## Die Installation prüfen

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod ps
curl https://terms.example.org/health
```

`/health` meldet Version, `"environment": "production"`, die Datenbankart
und ob die Verbindung steht. Ohne Datenbankverbindung antwortet er mit `503`.
