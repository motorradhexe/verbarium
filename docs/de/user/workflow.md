# Der Prüfablauf

Jeder Eintrag – jede Sprache eines Concepts – durchläuft die Prüfung für
sich.

```
Entwurf ──Einreichen──▶ Vorgeschlagen ──Prüfung beginnen──▶ In Prüfung ──Freigeben──▶ Freigegeben
  ▲                        │                                  │
  └──Überarbeitung erbitten┴──────────────────────────────────┤
                           └─────────────Ablehnen─────────────┴──▶ Abgelehnt
```

## Status

| Status | Bedeutung |
|---|---|
| Entwurf | In Arbeit. Sonst muss niemand etwas tun. |
| Vorgeschlagen | Eingereicht, wartet auf eine Prüferin oder einen Prüfer. |
| In Prüfung | Jemand prüft den Eintrag. |
| Freigegeben | Abgestimmt und verbindlich. |
| Abgelehnt | Gehört nicht in den Terminologiebestand. Endgültig. |

## Schritte

Die Schaltflächen für die nächsten Schritte erscheinen am Eintrag, abhängig
von seinem Status und deiner Rolle.

<!-- Wird von backend/tests/test_docs.py mit den Workflow-Regeln abgeglichen. -->

| Schritt | Von | Nach | Mindestrolle | Begründung nötig |
|---|---|---|---|---|
| Zur Prüfung einreichen | Entwurf | Vorgeschlagen | Einreicher | Nein |
| Prüfung beginnen | Vorgeschlagen | In Prüfung | Prüfer | Nein |
| Überarbeitung erbitten | Vorgeschlagen, In Prüfung | Entwurf | Prüfer | Ja |
| Freigeben | In Prüfung | Freigegeben | Freigeber | Nein |
| Ablehnen | Vorgeschlagen, In Prüfung | Abgelehnt | Freigeber | Ja |

**Ohne Definition keine Freigabe.** Ein Eintrag ohne Definition lässt sich
nicht freigeben; ergänze sie zuerst.

**Überarbeitung erbitten statt ablehnen.** Die meisten Einwände heißen „so
nicht“, nicht „nie“. *Überarbeitung erbitten* schickt den Eintrag als
Entwurf mit deiner Begründung zurück. *Ablehnen* ist für Einträge, die gar
nicht in den Bestand gehören. Ein abgelehnter Eintrag bleibt als Beleg
sichtbar, und seine Sprache lässt sich dem Concept nicht erneut hinzufügen.

## Begründungen und Verlauf

Die Begründung beim Erbitten einer Überarbeitung oder beim Ablehnen wird als
Anmerkung gespeichert. Alle können sie unter **Anmerkungen aus der Prüfung**
am Eintrag lesen – so ist eine Entscheidung auch ein Jahr später noch
nachvollziehbar.

Bearbeiter und höher sehen zusätzlich den **Änderungsverlauf**: jede
Änderung an einem Eintrag mit altem und neuem Wert, wer sie gemacht hat und
wann. Er wird automatisch geführt und lässt sich nicht bearbeiten.

## Der Status eines Concepts

Ein Concept zeigt den niedrigsten Status seiner Sprachen. Ein Concept mit
freigegebenem deutschem Eintrag und englischem Entwurf zeigt *Entwurf* – so
findet der Statusfilter alles, was noch nicht fertig ist. Abgelehnte
Einträge zählen dabei nicht mit, es sei denn, alle Einträge sind abgelehnt.
