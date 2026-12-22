# Verbarium

Verbarium ist ein quelloffenes Terminologieverwaltungssystem, das du selbst
betreibst – für Technische Redaktion, Übersetzung und Teams, die über
Abteilungsgrenzen hinweg dieselben Wörter brauchen. Es hält je Sprache einen
abgestimmten Terminologiebestand, hält fest, wer was warum entschieden hat,
und macht die abgestimmten Terme leicht auffindbar.

Alle Funktionen arbeiten ohne KI-Anbieter. KI-Unterstützung ist als
optionale Ergänzung mit eigenem API-Schlüssel geplant – siehe
[KI und TAG](integration/tag.md).

![Die Termliste](assets/screenshots/term-list.png)

## Wo anfangen?

| Du willst … | Lies |
|---|---|
| Terme nachschlagen | [Terme finden](user/find.md) |
| einen Text auf falsche Benennungen prüfen | [Text prüfen](user/check.md) |
| Terme vorschlagen oder pflegen | [Anlegen und bearbeiten](user/create.md), dann [Der Prüfablauf](user/workflow.md) |
| prüfen und freigeben | [Prüfen](user/review.md) |
| ein vorhandenes Glossar übernehmen oder Terme weitergeben | [Importieren und exportieren](user/exchange.md) |
| eine Instanz betreiben | [Installation](admin/install.md) und [Ersteinrichtung](admin/first-run.md) |
| ein anderes Werkzeug anbinden | [REST-API](integration/api.md) |

## Grundbegriffe

Verbarium arbeitet *begriffsorientiert*: Für eine Sache in der Welt gibt es
einen Datensatz, an dem die Wörter aller Sprachen hängen.

Concept
:   Der Begriff selbst – „wie fein Kaffee gemahlen ist“. Er trägt die
    Domänen und den Lebenszyklus (aktiv oder außer Dienst). Ein eigenes Wort
    hat er nicht.

Eintrag
:   Das Concept in einer Sprache: Definition, Verwendungsbeispiel, Quelle,
    interne Anmerkungen und die Benennungen. Jede Sprache durchläuft die
    Prüfung für sich – der deutsche Eintrag kann freigegeben sein, während
    der englische noch ein Entwurf ist.

Benennung
:   Ein Wort oder eine Wortgruppe für das Concept in dieser Sprache –
    *Mahlgrad*, *Mahlfeinheit*, *Malgrad*. Jede Benennung ist ein eigener
    Datensatz mit **Gebrauchsstatus**, optionalem **Gebrauchshinweis**,
    Grammatik und Quelle.

Gebrauchsstatus
:   Wie eine Benennung verwendet werden darf:

    | Status | Bedeutung |
    |---|---|
    | Bevorzugt | Die zu verwendende Benennung. Genau eine je Eintrag. |
    | Zulässig | Ein akzeptiertes Synonym. |
    | Veraltet | Wird noch verstanden, soll aber nicht mehr verwendet werden. |
    | Verboten | Darf nicht verwendet werden – der Gebrauchshinweis sagt, warum. |

Status
:   Wo ein Eintrag in der Prüfung steht: Entwurf, Vorgeschlagen, In Prüfung,
    Freigegeben oder Abgelehnt. Ein Concept zeigt den *niedrigsten* Status
    seiner Sprachen; „freigegeben“ heißt beim Concept also: alle Sprachen
    sind freigegeben.

Domäne
:   Ein Sachgebiet wie „Zubereitung“. Ein Concept kann zu mehreren gehören.
