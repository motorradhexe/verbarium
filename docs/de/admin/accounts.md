# Konten, Sprachen und Domänen

Selbst registrieren kann sich niemand: Jedes Konto legt ein Administrator
an. Das geschieht auf der Seite **Verwaltung** in der Navigation.

| Abschnitt | Wer ihn sieht |
|---|---|
| Konten | Administratoren |
| Arbeitsbereich (Name, Inhaltssprachen) | Administratoren |
| Domänen | Bearbeiter und höher |

![Die Verwaltung mit Konten und Arbeitsbereich](../assets/screenshots/admin.png)

## Konten

### Ein Konto anlegen

Fülle unter **Konto anlegen** Name, E-Mail-Adresse und ein vorläufiges
Passwort mit mindestens 12 Zeichen aus und wähle eine **Rolle** – siehe
[Rollen](../user/roles.md). Gib das Passwort auf einem getrennten Weg
weiter und bitte darum, es nach der ersten Anmeldung unter
[Dein Konto](../user/account.md) zu ändern.

### Rolle ändern oder Konto deaktivieren

Die Rolle änderst du direkt in der Tabelle; die Änderung gilt sofort.
**Deaktivieren** sperrt ein Konto: Es kann sich nicht mehr anmelden, und
seine offenen Sitzungen enden sofort. Sein Name bleibt an allem stehen, was
es angelegt oder freigegeben hat. **Aktivieren** hebt das wieder auf.

Das letzte aktive Administratorkonto lässt sich weder deaktivieren noch
herabstufen.

### Passwort neu setzen

Hat jemand sein Passwort vergessen, wähle in seiner Zeile **Passwort neu
setzen**, gib ein neues Passwort ein und speichere. Alle Sitzungen der
Person enden. Gib das Passwort auf einem getrennten Weg weiter und bitte
darum, es danach selbst zu ändern.

## Inhaltssprachen

Unter **Arbeitsbereich** stehen die Sprachen, in denen deine Terme geführt
werden. Ihre Reihenfolge ist die Spaltenreihenfolge der Termliste und die
Reihenfolge in den Auswahllisten.

- **Hinzufügen:** ISO-639-1-Code eingeben (`fr`, `it` …) und
  **+ Sprache hinzufügen** wählen.
- **Umordnen:** Mit **↑** rückt eine Sprache einen Platz nach oben.
- **Entfernen:** Nur eine Sprache ohne Einträge lässt sich entfernen. Gibt es
  noch Einträge, nennt Verbarium ihre Anzahl und lässt die Sprache stehen.
  Eine Sprache bleibt immer.

Änderungen gelten erst nach **Sprachen speichern**.

![Ein Hinweis, dass eine Sprache noch Einträge hat](../assets/screenshots/languages-in-use.png)

## Domänen

Domänen sind die Sachgebiete, denen Concepts zugeordnet werden. Bearbeiter
und höher legen sie unter **Neue Domäne** an, benennen sie um oder löschen
sie. Eine Domäne, der noch Concepts zugeordnet sind, lässt sich nicht
löschen: Nimm sie zuerst aus diesen Concepts heraus.

Neue Domänen erscheinen in der Auswahl beim *Neuen Term* und im Filter der
Termliste. Die Domänen eines einzelnen Concepts änderst du auf seiner Seite
mit **Domänen ändern**.

## Für Skripte: die API

Alles auf dieser Seite geht auch über die [REST-API](../integration/api.md),
etwa um viele Konten auf einmal anzulegen:

| Aufgabe | Aufruf |
|---|---|
| Konto anlegen | `POST /api/users` |
| Rolle ändern, deaktivieren | `PATCH /api/users/{id}` |
| Passwort neu setzen | `POST /api/users/{id}/password` |
| Name des Arbeitsbereichs | `PATCH /api/workspace` |
| Inhaltssprachen (vollständige, geordnete Liste) | `PUT /api/workspace/languages` |
| Domäne anlegen, umbenennen, löschen | `POST /api/domains`, `PATCH`/`DELETE /api/domains/{id}` |

Einmal anmelden und das Cookie aufheben:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "admin@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login

curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "rita@example.org", "display_name": "Rita Reviewer", "password": "…", "role": "reviewer"}' \
  https://terms.example.org/api/users
```

Rollen in der API: `viewer` (Leser), `contributor` (Einreicher), `editor`
(Bearbeiter), `reviewer` (Prüfer), `approver` (Freigeber), `admin`
(Administrator).
