# Retiring a concept

A concept that is no longer in use is **retired** rather than deleted. It
stays findable, so someone who meets the old term learns what replaced it.

Editors and above select **Retire** on the concept page. **Put back in use**
reverses it. The review status of its entries is unaffected.

A retired concept is marked *Deprecated* in the list and on its page. If a
successor is recorded, the page links to it under **Superseded by**.

![A retired concept with its successor](../assets/screenshots/retired.png)

!!! note "Recording a successor"
    The interface retires a concept without a successor. To record one, use
    the API: `POST /api/concepts/{id}/deprecate` with
    `{"superseded_by_id": "<id of the successor>"}` — see
    [REST API](../integration/api.md).

Use the **Lifecycle** filter on the term list to show only active or only
retired concepts.

Admins can delete a concept completely through the API. Prefer retiring: a
deleted concept leaves no trace of what the old term meant.
