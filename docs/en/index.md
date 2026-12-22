# Verbarium

Verbarium is an open-source, self-hosted terminology management system for
technical writers, translators, and cross-functional teams. It keeps one
agreed set of terms per language, records who decided what and why, and makes
the agreed terms easy to find.

Every feature works without an AI provider. AI support is planned as an
optional addition with your own API key — see [AI and TAG](integration/tag.md).

![The term list](assets/screenshots/term-list.png)

## Where to start

| You want to … | Read |
|---|---|
| look up terms | [Finding terms](user/find.md) |
| check a text for wrong designations | [Checking a text](user/check.md) |
| propose or maintain terms | [Creating and editing](user/create.md), then [The review workflow](user/workflow.md) |
| review and approve | [Reviewing](user/review.md) |
| bring in an existing glossary, or pass terms on | [Importing and exporting](user/exchange.md) |
| run an instance | [Installing](admin/install.md) and [First run](admin/first-run.md) |
| connect another tool | [REST API](integration/api.md) |

## Basic concepts

Verbarium is *concept-oriented*: one thing in the world, one record, with the
words for it in every language hanging off it.

Concept
:   The idea itself — "how finely coffee is ground". It holds the subject
    domains and the lifecycle (active or retired). It has no wording of its own.

Entry
:   The concept in one language: its definition, usage example, source, and
    internal notes, plus the designations. Each language runs through review
    on its own, so the German entry can be approved while the English one is
    still a draft.

Designation
:   One word or phrase for the concept in that language — *Mahlgrad*,
    *Mahlfeinheit*, *Malgrad*. Each designation is its own record with a
    **usage status**, an optional **usage note**, grammar, and a source.

Usage status
:   How a designation may be used:

    | Status | Meaning |
    |---|---|
    | Preferred | The term to use. Exactly one per entry. |
    | Admitted | An accepted synonym. |
    | Deprecated | Still understood, no longer to be used. |
    | Forbidden | Must not be used — the usage note says why. |

Status
:   Where an entry stands in review: Draft, Proposed, In review, Approved, or
    Rejected. A concept shows the *lowest* status of its languages, so
    "approved" on a concept means every language is approved.

Domain
:   A subject field such as "Preparation". A concept can belong to several.
