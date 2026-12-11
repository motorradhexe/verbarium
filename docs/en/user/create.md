# Creating and editing

Contributors and above can create concepts. Select **New term** on the term
list.

## A new concept

1. Choose the **language** of the first entry from the content languages.
2. Enter the **designations** (see below). The first one is the preferred
   designation.
3. Add a **definition**. It is not required for saving, but an entry cannot
   be approved without one.
4. Optionally choose a **domain**. Editors and above change the domains
   later on the concept page with **Change domains**.
5. Select **Save**. The entry starts as a *Draft*: nobody has to act on it
   until you submit it.

To add another language later, open the concept and select **Add a language**.
Each concept has at most one entry per language; the picker offers only the
languages still missing. If a language is not available at all, an admin adds
it under [Administration](../admin/accounts.md#content-languages).

## Designations

![Designations with their details](../assets/screenshots/designations.png)

Each row is one designation with its **usage status**:

- exactly one **Preferred** designation per entry,
- any number of **Admitted**, **Deprecated**, and **Forbidden** ones.

Use **+ Add designation** for another row, **↑** to move a row up, and
**Remove** to delete it. A designation may appear only once per entry; case is
ignored.

**More details** opens the optional fields:

| Field | Use it for |
|---|---|
| Term type | Full form, abbreviation, acronym, short form |
| Part of speech, Gender, Number | Grammar, where it is not obvious — for loan words, for example |
| Usage note | Visible to everyone. Say *why*: "forbidden because it means something else in Legal". |
| Source | Where this designation is attested |

On the concept page, admitted, deprecated, and forbidden designations are
listed in groups. Forbidden ones are struck through.

## The duplicate hint

While you type the preferred designation, Verbarium looks for existing
entries in the same language with a similar designation — including
unapproved ones and forbidden designations.

![Duplicate hint](../assets/screenshots/duplicate-hint.png)

If the concept already exists, extend that entry instead of creating a
duplicate. The hint starts at three characters. It does not find a
designation that is only part of a longer word: *Mahlgrad* is not reported
for *Mahlgradeinstellung*.

## Editing an entry

Select **Edit** on an entry. Editors and above can edit every entry;
contributors can edit their own entries while they are drafts.

Besides the designations and the definition, an entry has a **usage example**,
a **source**, and **internal notes**. Internal notes are visible to editors and
above only — use them for editorial remarks, not for guidance to writers (that
belongs in the usage note).

**Editing an approved entry.** Changing a designation's text or usage status,
or the definition, sends the entry back to *Draft*: an *Approved* badge has to
mean that someone approved this wording. Correcting a usage note, grammar, the
source, the usage example, or internal notes keeps the approval.

**Someone else saved first.** If another person saved the entry while you were
editing, Verbarium refuses your save rather than overwriting their change.
Reload the page, check their change, and make yours again.

## Origin

Entries created by an import or as an AI suggestion carry a badge saying so,
even after they are approved. Entries entered by hand have no badge.
