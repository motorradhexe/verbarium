# Concepts außer Dienst stellen

Ein Concept, das nicht mehr gilt, wird **außer Dienst gestellt** statt
gelöscht. Es bleibt auffindbar – wer auf den alten Term stößt, erfährt, was
ihn ersetzt hat.

Bearbeiter und höher wählen auf der Seite des Concepts **Außer Dienst
stellen**. **Wieder in Dienst nehmen** macht das rückgängig. Der
Prüfstatus der Einträge bleibt davon unberührt.

Ein außer Dienst gestelltes Concept ist in der Liste und auf seiner Seite
als *Veraltet* gekennzeichnet. Ist ein Nachfolger eingetragen, verlinkt die
Seite ihn unter **Ersetzt durch**.

![Ein außer Dienst gestelltes Concept mit Nachfolger](../assets/screenshots/retired.png)

!!! note "Einen Nachfolger eintragen"
    Die Oberfläche stellt ein Concept ohne Nachfolger außer Dienst. Einen
    Nachfolger trägst du über die API ein: `POST /api/concepts/{id}/deprecate`
    mit `{"superseded_by_id": "<ID des Nachfolgers>"}` – siehe
    [REST-API](../integration/api.md).

Mit dem Filter **Lebenszyklus** in der Termliste zeigst du nur aktive oder
nur außer Dienst gestellte Concepts.

Administratoren können ein Concept über die API ganz löschen. Besser ist das
Außer-Dienst-Stellen: Ein gelöschtes Concept hinterlässt keine Spur davon,
was der alte Term bedeutet hat.
