# Terme finden

Die **Termliste** zeigt eine Zeile je Concept und eine Spalte je
Inhaltssprache. Jede Zelle enthält die bevorzugte Benennung in dieser
Sprache und ihren Status – Lücken und unfertige Übersetzungen sind so auf
einen Blick zu sehen.

![Die Termliste](../assets/screenshots/term-list.png)

## Suchen

**Suchen** durchsucht alle Benennungen – bevorzugte, zulässige, veraltete
und verbotene – und alle Definitionen. Groß- und Kleinschreibung und Akzente
spielen keine Rolle: *rostgrad* findet *Röstgrad*. Gefunden wird auch, was
am Wortanfang oder im Wort steht: *grad* findet *Mahlgrad*.

Du musst einen Term nicht genau so eintippen, wie er im Bestand steht:

| Eingabe | Findet | Warum |
|---|---|---|
| *elektrisch Kaffeemühle* | *Kaffeemühle, elektrisch* | Mehrere Wörter dürfen in beliebiger Reihenfolge stehen; vorkommen müssen alle. |
| *Kaffee-Mühle*, *Kaffee Mühle* | *Kaffeemühle* | Bindestriche und getrennte Schreibung zählen nicht. |
| *Kaffeemuehle* | *Kaffeemühle* | *ae*, *oe* und *ue* gelten als Umlaut – und umgekehrt. |
| *Kaffeemühlen* | *Kaffeemühle* | Übliche Endungen fallen weg, sofern mindestens fünf Buchstaben übrig bleiben. |

Der Dublettenhinweis beim Anlegen ist genauso tolerant. Nicht erkannt werden
Formen, die den Wortstamm ändern, etwa ein Umlaut in Kombination mit einem
kurzen Wort (*Häuser* – *Haus*).

Dass auch verbotene Benennungen gefunden werden, ist Absicht: Wer *Malgrad*
in einem alten Handbuch findet, erfährt so, dass es verboten ist und was
stattdessen gilt.

## Filter

| Filter | Zeigt |
|---|---|
| Hat Sprache | Concepts mit einem Eintrag in dieser Sprache |
| Sprache fehlt | Concepts **ohne** Eintrag in dieser Sprache – die Lücken |
| Status | Concepts in diesem Status |
| Domäne | Concepts in diesem Sachgebiet |
| Lebenszyklus | Aktive oder außer Dienst gestellte Concepts |
| Datum, Von, Bis | Concepts, die in diesem Zeitraum geändert – oder mit *Angelegt*: angelegt – wurden. *Geändert* zählt Änderungen am Concept und an jedem seiner Einträge. Beide Tage zählen mit. |
| Nur meine Einträge | Concepts mit einem Eintrag, den du angelegt hast |

![Sprache fehlt: Concepts ohne englischen Eintrag](../assets/screenshots/gap-filter.png)

Die Filter stehen in der Adresszeile des Browsers. Kopiere die Adresse, um
jemandem genau diese Ansicht zu schicken, oder lege ein Lesezeichen an.

## Meine Vorschläge

Ab der Rolle Einreicher steht **Meine Vorschläge** in der Navigation. Dort
siehst du alles, was du angelegt hast, und wie weit es in der Prüfung ist –
der schnellste Weg, um zu sehen, ob ein Vorschlag freigegeben wurde oder
überarbeitet werden soll.

![Meine Vorschläge](../assets/screenshots/my-proposals.png)

## Nicht freigegebene Einträge

Du siehst auch Einträge, die noch nicht freigegeben sind; sie tragen ihren
Status. So schlägt niemand einen Term vor, an dem schon jemand arbeitet.
Verbindlich sind nur **freigegebene** Einträge.
