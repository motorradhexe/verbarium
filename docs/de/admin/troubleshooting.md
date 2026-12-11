# Fehlerbehebung

Fang mit den Protokollen an:

```bash
docker compose -f docker-compose.prod.yml --env-file .env.prod logs --tail 100
```

**„Refusing to start in production …“** – Backend oder `migrate` nennen die
Einstellung: Das Sitzungscookie muss sicher sein, das Datenbankpasswort
gesetzt und nicht `verbarium`. Korrigiere `.env.prod` und starte neu.

**Das Backend startet nicht, `migrate` ist fehlgeschlagen.** Sieh in
`logs migrate` nach. Nach einem Migrationsfehler bleibt das Backend mit
Absicht gestoppt. Ist die Ursache unklar, spiel die letzte Sicherung ein.

**Kein HTTPS-Zertifikat.** Caddy braucht die Ports 80 und 443 aus dem
Internet und einen DNS-Eintrag für `VERBARIUM_SITE_ADDRESS`, der auf den
Server zeigt. `logs web` zeigt, was die Zertifizierungsstelle geantwortet
hat.

**Anmelden klappt, aber die nächste Seite fragt wieder nach der
Anmeldung.** Der Browser hat das sichere Cookie verworfen, weil die Seite
über reines HTTP kam. Nutze HTTPS oder für einen Probelauf
`http://localhost`.

**„Zu viele fehlgeschlagene Anmeldungen“.** Die Drosselung (siehe
[Sicherheit](security.md)) endet nach 15 Minuten. Ein Neustart des Backends
hebt sie sofort auf.

**Jemand hat sein Passwort vergessen.** Siehe
[Konten](accounts.md#rolle-andern-oder-konto-deaktivieren).

**„Jemand anderes hat diesen Eintrag inzwischen geändert“.** Zwei Personen
haben denselben Eintrag bearbeitet; das spätere Speichern wurde abgewiesen,
damit nichts überschrieben wird. Neu laden und noch einmal bearbeiten.

**Das Datenbank-Volume stammt von einem älteren PostgreSQL.** PostgreSQL
öffnet kein Datenverzeichnis einer anderen Hauptversion. Spiel eine
Sicherung in ein neues Volume ein.
