# Konten und Domänen

Selbst registrieren kann sich niemand: Jedes Konto legt ein Administrator an.

!!! note "Vorerst über die API"
    Für Konten und Domänen gibt es noch keine Seite in der Oberfläche. Bis
    dahin nutzt du die interaktive API-Dokumentation – dafür reicht ein
    Browser.

## Die interaktive API-Dokumentation nutzen

1. Melde dich als Administrator bei Verbarium an.
2. Öffne im selben Browser `https://<deine Instanz>/docs`.
3. Klapp eine Operation auf, wähle **Try it out**, fülle den Request-Body
   aus und wähle **Execute**. Dein Sitzungscookie wird automatisch
   mitgeschickt.

## Ein Konto anlegen

Operation **POST /api/users** – *Create an account*:

```json
{
  "email": "rita@example.org",
  "display_name": "Rita Reviewer",
  "password": "ein vorläufiges Passwort mit 12+ Zeichen",
  "role": "reviewer"
}
```

Rollen: `viewer` (Leser), `contributor` (Einreicher), `editor` (Bearbeiter),
`reviewer` (Prüfer), `approver` (Freigeber), `admin` (Administrator) – siehe
[Rollen](../user/roles.md). Ohne `role` wird das Konto ein Leserkonto.

Gib das Passwort auf einem getrennten Weg weiter. Ändern lässt es sich mit
**POST /api/auth/password** (`current_password`, `new_password`).

## Rolle ändern oder Konto deaktivieren

Operation **PATCH /api/users/{user_id}** – *Update an account*. Die ID
liefert **GET /api/users**. Schick nur, was sich ändert:

```json
{ "role": "approver" }
```

```json
{ "is_active": false }
```

Ein deaktiviertes Konto kann sich nicht mehr anmelden, und seine offenen
Sitzungen enden sofort. Sein Name bleibt an allem stehen, was es angelegt
oder freigegeben hat. Das letzte aktive Administratorkonto lässt sich weder
deaktivieren noch herabstufen.

!!! warning "Vergessene Passwörter"
    Ein Administrator kann das Passwort einer anderen Person noch nicht neu
    setzen. Bis das möglich ist: Konto deaktivieren und ein neues anlegen.

## Domänen

Bearbeiter und höher legen Domänen mit **POST /api/domains** an:

```json
{ "name": "Zubereitung" }
```

Neue Domänen erscheinen in der Auswahl beim *Neuen Term* und im Filter der
Termliste. Die Domänen eines Concepts wählst du beim Anlegen; später ändern
lassen sie sich über **PATCH /api/concepts/{id}** (`domain_ids` und die
aktuelle `version` des Concepts).

## Mit curl

Dieselben Aufrufe funktionieren aus einem Skript. Einmal anmelden und das
Cookie aufheben:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "admin@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login

curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "rita@example.org", "display_name": "Rita Reviewer", "password": "…", "role": "reviewer"}' \
  https://terms.example.org/api/users
```
