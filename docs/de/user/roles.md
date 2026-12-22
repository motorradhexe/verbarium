# Rollen

Jedes Konto hat eine Rolle. Die Rollen bauen aufeinander auf: Jede kann
alles, was die Rollen darüber in der Tabelle können, und mehr.

| Rolle | Kann zusätzlich … |
|---|---|
| Leser | Alle Concepts und Einträge lesen, auch nicht freigegebene – sie sind mit ihrem Status gekennzeichnet. Anmerkungen aus der Prüfung lesen. [Texte prüfen](check.md) und freigegebene Einträge [exportieren](exchange.md). |
| Einreicher | Concepts anlegen und Sprachen ergänzen. Entwürfe zur Prüfung einreichen. Die **eigenen** Einträge korrigieren, solange sie Entwürfe sind. *Meine Vorschläge* nutzen. |
| Bearbeiter | Jeden Eintrag bearbeiten, auch die internen Anmerkungen, die nur Bearbeiter und höher sehen. Den Änderungsverlauf lesen. Concepts außer Dienst stellen und wieder in Dienst nehmen. Domänen anlegen, umbenennen und löschen. Concepts [importieren](exchange.md#importieren). |
| Prüfer | Die Seite *Prüfung* nutzen. Prüfungen beginnen, Überarbeitung erbitten, Einträge übernehmen und abgeben. |
| Freigeber | Einträge freigeben und ablehnen. Einen abgestimmten Bestand als freigegeben importieren. |
| Administrator | Konten anlegen und verwalten, Passwörter neu setzen. Inhaltssprachen festlegen. Concepts und Einträge löschen. |

Die Oberfläche bietet nur an, was deine Rolle erlaubt. Der Server prüft
zusätzlich jede Aktion; eine abgewiesene Anfrage bedeutet also, dass die
Rolle fehlt – nicht, dass die Oberfläche falsch ist.

Rollen gelten für den ganzen Arbeitsbereich. Rechte je Domäne sind für eine
spätere Version geplant.

Name und Rolle stehen oben rechts. Eine andere Rolle vergibt ein
Administrator.
