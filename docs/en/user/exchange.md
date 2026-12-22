# Importing and exporting

Verbarium reads and writes CSV, the format every spreadsheet application can
save.

## Exporting

There are two download links below the term list. Both export what the
filters currently show, across all pages:

| Export | For |
|---|---|
| One row per concept | Reading and passing on. Each language has its own columns for term, further designations, definition, usage example, and source. |
| One row per designation | Further processing. Adds the usage note, grammar, and source of every designation. |

**Only approved entries** are exported, for every role. Retired concepts are
included only if you filter for them under lifecycle. Internal notes are
exported for editors and above only.

With the interface in German, a semicolon separates the columns, as a German
Excel expects; otherwise it is a comma. A text starting with `=`, `+`, `-`,
or `@` gets an apostrophe in front. Without it the spreadsheet would run the
text as a formula. The import removes it again.

## Importing

From the *editor* role up, there is an *Import* button above the term list.
The import **only adds new concepts**. It never changes existing ones.

1. Choose the file. It needs a header row.
2. Check how the columns are assigned.
3. Decide which status the entries start with.
4. Read the result of the check and click *Import*.

Nothing is saved before the last step. Larger files take a moment: 5,000
concepts in two languages about half a minute.

![The check before an import](../assets/screenshots/import.png)

### Structure of the file

One row per concept is simple and usually enough:

| German | Definition DE | Forbidden DE | English | Domain |
|---|---|---|---|---|
| Mahlgrad | Wie fein Kaffee gemahlen ist. | Malgrad | grind size | Preparation |

Separate several designations or domains in one cell with `|` or `;`.

If designations come with usage notes or grammar, use one row per
designation. Rows with the same concept number belong together:

| Concept | Language | Term | Usage | Usage note | Gender |
|---|---|---|---|---|---|
| 1 | de | Mahlgrad | preferred | | m |
| 1 | de | Malgrad | forbidden | Spelling mistake | |
| 1 | en | grind size | | | |

A designation without a usage status counts as preferred. The language is the
two-letter code. Verbarium recognises common English and German headers by
itself; its own exports can be read back without assigning anything. A file
can be up to 10 million characters long.

### Status of the new entries

| Choice | When |
|---|---|
| Proposed | The entries should be reviewed. |
| Draft | The entries are still being worked on. |
| Approved | The glossary has already been agreed on. For approvers and above only. |

Approval takes a definition here too. Entries without one are proposed
instead; the check says how many.

### Duplicates and errors

Concepts whose preferred designation already exists in one of their languages
are left out and listed. They are left out as a whole, even if only one
language exists already. Turn this off if the file deliberately contains the
same term for different concepts.

The check lists errors with their row number. Correct the file and choose it
again, or leave out the concepts with errors and import the rest.

!!! tip "Before a large import"
    Make a [backup](../admin/backup.md). Otherwise the only way to undo an
    import is for an admin to delete the concepts one by one.
