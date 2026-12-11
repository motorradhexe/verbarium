# Sicherheit

## Was Verbarium tut

- **Passwörter** werden als Argon2id-Hashes gespeichert. Neue Passwörter
  brauchen mindestens 12 Zeichen; Regeln für Zeichenklassen gibt es nicht,
  denn Länge hilft, und erzwungene Sonderzeichen erzeugen vor allem
  vorhersehbare Muster.
- **Sitzungen** liegen auf dem Server. Der Browser hält ein zufälliges Token
  in einem Cookie, das Skripte nicht lesen können (`HttpOnly`), das bei
  Anfragen von fremden Seiten nicht mitgeht (`SameSite=Lax`) und das im
  Betrieb nur über HTTPS gesendet wird (`Secure`).
- **Anmeldedrosselung.** Nach 5 Fehlversuchen für eine E-Mail-Adresse
  innerhalb von 15 Minuten werden weitere Versuche für diese Adresse
  abgewiesen, bis der Zeitraum vorbei ist. Der Zähler lebt im
  Backend-Prozess; ein Neustart setzt ihn zurück.
- **Deaktivierte Konten** verlieren ihre Sitzungen sofort.
- **Der Betrieb weist unsichere Einstellungen ab.** Mit
  `VERBARIUM_ENVIRONMENT=production` startet das Backend nicht, wenn das
  Sitzungscookie nicht sicher ist oder das Datenbankpasswort leer ist oder
  dem Entwicklungsstandard entspricht.
- **Caddy** setzt `X-Content-Type-Options`, `X-Frame-Options` und
  `Referrer-Policy`, und nur der Webserver ist von außen erreichbar.

## Was du tun solltest

- Betrieb nur mit HTTPS – der Produktions-Stack erledigt das mit einer
  Domain für dich.
- `.env.prod` nur für Administratoren lesbar halten.
- Updates einspielen; die Abhängigkeiten von Verbarium werden wöchentlich
  aktualisiert.
- Jeder Person die niedrigste Rolle geben, mit der sie arbeiten kann.
  Wenige Administratoren.
- Konten von Personen deaktivieren, die gehen.
- Regelmäßig [sichern](backup.md).

## Eine Schwachstelle melden

Bitte kein öffentliches Issue anlegen. Wie du eine Schwachstelle vertraulich
meldest, steht in `SECURITY.md` im Repository.
