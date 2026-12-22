# Finding terms

The **Terms** page lists one row per concept and one column per content
language. Each cell shows the preferred designation in that language and its
status, so gaps and unfinished translations are visible at a glance.

![The term list](../assets/screenshots/term-list.png)

## Search

**Search** looks through every designation — preferred, admitted, deprecated,
and forbidden — and every definition. It ignores case and accents:
*rostgrad* finds *Röstgrad*. It matches the beginning and the inside of
words, so *grad* finds *Mahlgrad*.

You do not have to type a term exactly as it is stored:

| Typed | Finds | Why |
|---|---|---|
| *electric grinder* | *grinder, electric* | Several words may come in any order; all of them have to occur. |
| *Kaffee-Mühle*, *Kaffee Mühle* | *Kaffeemühle* | Hyphens and open spelling do not matter. |
| *Kaffeemuehle* | *Kaffeemühle* | *ae*, *oe*, and *ue* count as umlauts, and the other way round. |
| *grinders* | *grinder* | Common endings are cut if at least five letters remain. |

The duplicate hint is just as tolerant. Forms that change the stem are not
recognised, such as *Häuser* for *Haus* or *mice* for *mouse*.

Searching for a forbidden designation is deliberate: someone who finds
*Malgrad* in an old manual learns that it is forbidden and what to write
instead.

## Filters

| Filter | Shows |
|---|---|
| Has language | Concepts with an entry in this language |
| Language missing | Concepts **without** an entry in this language — the gaps |
| Status | Concepts in this status |
| Domain | Concepts in this subject field |
| Lifecycle | Active or retired concepts |
| Date, From, To | Concepts changed — or, with *Created*, created — in this period. *Changed* counts a change to the concept or to any of its entries. Both dates are inclusive. |
| Only my entries | Concepts with an entry you created |

![Language missing: concepts without an English entry](../assets/screenshots/gap-filter.png)

Filters are part of the address in your browser. Copy the address to send a
colleague exactly this view, or bookmark it.

## My proposals

Contributors and above find **My proposals** in the navigation. It shows
everything you created and where it stands in review — the quickest way to see
whether something you submitted was approved or needs changes.

![My proposals](../assets/screenshots/my-proposals.png)

## Unapproved entries

You also see entries that are not approved yet, marked with their status.
That avoids proposing a term someone is already working on. Treat only
**Approved** entries as binding.
