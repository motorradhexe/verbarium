# Importieren und exportieren

Verbarium liest und schreibt CSV, das Format, in dem jede
Tabellenkalkulation speichern kann.

## Exportieren

Unter der Termliste stehen zwei Links zum Herunterladen. Beide exportieren,
was die Filter gerade zeigen, auch über mehrere Seiten:

| Export | Wofür |
|---|---|
| Eine Zeile je Concept | Lesen und Weitergeben. Je Sprache eigene Spalten für Term, weitere Benennungen, Definition, Verwendungsbeispiel und Quelle. |
| Eine Zeile je Benennung | Weiterverarbeiten. Zusätzlich mit Gebrauchshinweis, Grammatik und Quelle jeder Benennung. |

Exportiert werden **nur freigegebene Einträge**, für jede Rolle. Concepts
außer Dienst sind nur enthalten, wenn du beim Lebenszyklus danach filterst.
Interne Anmerkungen bekommen nur Bearbeiter und höher.

Bei deutscher Oberfläche trennt ein Semikolon die Spalten, wie es ein
deutsches Excel erwartet, sonst ein Komma. Beginnt ein Text mit `=`, `+`, `-`
oder `@`, steht ein Apostroph davor. Sonst würde ihn die
Tabellenkalkulation als Formel ausführen. Beim Import verschwindet es wieder.

## Importieren

Ab der Rolle *Bearbeiter* steht über der Termliste *Importieren*. Der Import
**legt nur neue Concepts an**. Vorhandene ändert er nie.

1. Wähle die Datei. Sie braucht eine Zeile mit Überschriften.
2. Prüfe die Zuordnung der Spalten.
3. Leg fest, mit welchem Status die Einträge entstehen.
4. Lies das Ergebnis der Vorprüfung und klicke auf *Importieren*.

Bis zum letzten Schritt wird nichts gespeichert. Größere Dateien brauchen
einen Moment: 5.000 Concepts in zwei Sprachen etwa eine halbe Minute.

![Die Vorprüfung eines Imports](../assets/screenshots/import.png)

### Aufbau der Datei

Einfach und meist ausreichend ist eine Zeile je Concept:

| Deutsch | Definition DE | Verboten DE | Englisch | Domäne |
|---|---|---|---|---|
| Mahlgrad | Wie fein Kaffee gemahlen ist. | Malgrad | grind size | Zubereitung |

Mehrere Benennungen oder Domänen in einer Zelle trennst du mit `|` oder `;`.

Sollen Benennungen Gebrauchshinweise oder Grammatik mitbringen, nimm eine
Zeile je Benennung. Zeilen mit derselben Concept-Nummer gehören zusammen:

| Concept | Sprache | Term | Gebrauch | Gebrauchshinweis | Genus |
|---|---|---|---|---|---|
| 1 | de | Mahlgrad | bevorzugt | | m |
| 1 | de | Malgrad | verboten | Schreibfehler | |
| 1 | en | grind size | | | |

Ohne Angabe beim Gebrauch gilt eine Benennung als bevorzugt. Die Sprache ist
das zweistellige Kürzel. Übliche deutsche und englische Überschriften erkennt
Verbarium selbst; ein eigener Export lässt sich ohne Zuordnung wieder
einlesen. Eine Datei darf bis zu 10 Millionen Zeichen lang sein.

### Status der neuen Einträge

| Auswahl | Wann |
|---|---|
| Vorgeschlagen | Die Einträge sollen geprüft werden. |
| Entwurf | Die Einträge sind noch in Arbeit. |
| Freigegeben | Der Bestand ist bereits abgestimmt. Nur für Freigeber und höher. |

Eine Freigabe verlangt auch hier eine Definition. Einträge ohne Definition
werden stattdessen vorgeschlagen; die Vorprüfung nennt ihre Zahl.

### Dubletten und Fehler

Concepts, deren bevorzugte Benennung es in einer ihrer Sprachen schon gibt,
werden ausgelassen und aufgelistet. Sie werden auch dann ganz ausgelassen,
wenn nur eine Sprache schon vorhanden ist. Schalte das ab, wenn die Datei
absichtlich gleichlautende Terme für verschiedene Concepts enthält.

Fehler nennt die Vorprüfung mit der Zeilennummer. Berichtige die Datei und
wähle sie erneut – oder lass die fehlerhaften Concepts aus und importiere den
Rest.

!!! tip "Vor einem großen Import"
    Leg eine [Sicherung](../admin/backup.md) an. Einen Import rückgängig
    machen lässt sich sonst nur, indem ein Administrator die Concepts einzeln
    löscht.
