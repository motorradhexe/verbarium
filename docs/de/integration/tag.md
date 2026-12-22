# KI und TAG

Verbarium funktioniert ohne KI. KI-Unterstützung ist als optionale
Ergänzung geplant, eingerichtet je Arbeitsbereich mit eigenem API-Schlüssel.
Nichts auf dieser Seite ist schon verfügbar.

## Terminology Augmented Generation

*Terminology Augmented Generation* (TAG) heißt: Ein Sprachmodell bekommt
beim Schreiben oder Übersetzen die freigegebene Terminologie mit, damit es
die abgestimmten Terme verwendet und verbotene meidet.

Der Plan für Verbarium, in Stufen:

| Version | Was |
|---|---|
| 1.0 | KI-Anreicherung eines einzelnen Terms im Editor, mit passenden freigegebenen Einträgen als Kontext. |
| 1.1 | Eine Abfrage, die zu einem Text die freigegebenen Einträge liefert, und ein Terminologie-Check, der verbotene Benennungen markiert – Letzterer ganz ohne KI. |
| 2.0 | Ein MCP-Server, damit KI-Assistenten den Terminologiebestand direkt abfragen können. |

Zwei Entscheidungen folgen aus Tests dazu, welche Daten einem Modell am
meisten helfen:

- **Exakt nachschlagen statt Vektorsuche.** Terme werden deterministisch
  zugeordnet; derselbe Text bekommt immer dieselbe Terminologie.
- **Kompakte Ausgabe.** Bevorzugte Benennung, verbotene Alternativen mit
  Gebrauchshinweis, Definition, Domäne – nicht der ganze Datensatz.

Das Datenmodell ist darauf vorbereitet: Jede Benennung trägt Gebrauchsstatus,
Gebrauchshinweis und Grammatik. Die Begründung steht in den Entscheidungen
D20 und D21 unter [Datenmodell-Entscheidungen](../background/decisions.md).
