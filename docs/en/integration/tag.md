# AI and TAG

Verbarium works without any AI. AI support is planned as an optional addition,
configured per workspace with your own API key. Nothing described on this
page is available yet.

## Terminology Augmented Generation

*Terminology Augmented Generation* (TAG) means giving a language model the
approved terminology while it writes or translates, so that it uses the
agreed terms and avoids forbidden ones.

Verbarium's plan, in stages:

| Version | What |
|---|---|
| 1.0 | AI enrichment of a single term in the editor, using matching approved entries as context. |
| 1.1 | A lookup endpoint that returns the approved entries for a text, and a terminology check that flags forbidden designations — the latter without any AI. |
| 2.0 | An MCP server, so AI assistants can query the termbase directly. |

Two design choices follow from tests on which data helps a model most:

- **Exact lookup, not vector search.** Terms are matched deterministically,
  so the same text always gets the same terminology.
- **Compact output.** Preferred designation, forbidden alternatives with the
  usage note, definition, domain — not the whole record.

The data model is ready for it: every designation carries its usage status,
usage note, and grammar. The reasoning is recorded as decisions D20 and D21 in
[Data model decisions](../background/decisions.md).
