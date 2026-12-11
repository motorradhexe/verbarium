# The review workflow

Each entry — each language of a concept — goes through review on its own.

```
Draft ──Submit──▶ Proposed ──Start review──▶ In review ──Approve──▶ Approved
  ▲                 │                          │
  └──Request changes┴──────────────────────────┤
                    └──────────Reject──────────┴──▶ Rejected
```

## Statuses

| Status | Meaning |
|---|---|
| Draft | Being written. Nobody else has to act. |
| Proposed | Submitted and waiting for a reviewer. |
| In review | A reviewer is working on it. |
| Approved | Agreed and binding. |
| Rejected | Does not belong in the termbase. Final. |

## Steps

The buttons for the next steps appear on the entry, depending on its status
and your role.

<!-- Checked against the workflow rules by backend/tests/test_docs.py. -->

| Step | From | To | Minimum role | Reason required |
|---|---|---|---|---|
| Submit for review | Draft | Proposed | Contributor | No |
| Start review | Proposed | In review | Reviewer | No |
| Request changes | Proposed, In review | Draft | Reviewer | Yes |
| Approve | In review | Approved | Approver | No |
| Reject | Proposed, In review | Rejected | Approver | Yes |

**Approving needs a definition.** An entry without one cannot be approved;
add it first.

**Request changes, don't reject.** Most objections mean "not like this", not
"never". *Request changes* sends the entry back to its author as a draft, with
your reason attached. *Reject* is for entries that do not belong in the
termbase at all. A rejected entry stays visible as a record, and its language
cannot be added to the concept again.

## Reasons and history

The reason given when requesting changes or rejecting is stored as a review
comment. Everyone can read it under **Review comments** on the entry, so the
decision can still be understood a year later.

Editors and above also see the **Change history**: every change to an entry,
with old and new value, who made it, and when. It is recorded automatically
and cannot be edited.

## A concept's status

A concept shows the lowest status of its languages. A concept with an
approved German entry and an English draft shows *Draft*, which is what the
status filter needs to find unfinished work. Rejected entries are left out of
this calculation unless every entry is rejected.
