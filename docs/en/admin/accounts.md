# Accounts, languages, and domains

Nobody can register themselves: an admin creates every account. You do this
on the **Administration** page in the navigation.

| Section | Who sees it |
|---|---|
| Accounts | Admins |
| Workspace (name, content languages) | Admins |
| Domains | Editors and above |

![The administration page with accounts and workspace](../assets/screenshots/admin.png)

## Accounts

### Creating an account

Under **Create an account**, enter a name, an email address, and a
temporary password of at least 12 characters, and choose a **Role** — see
[Roles](../user/roles.md). Pass the password on separately and ask the
person to change it after their first sign-in under
[Your account](../user/account.md).

### Changing role or deactivating

Change the role right in the table; it applies at once. **Deactivate** locks
an account: it can no longer sign in, and its open sessions end immediately.
Its name stays on everything it created or approved. **Reactivate** undoes
this.

The last active admin account can be neither deactivated nor demoted.

### Setting a new password

If someone has forgotten their password, select **Set a new password** in
their row, enter a new one, and save. All of the person's sessions end. Pass
the password on separately and ask them to change it afterwards.

## Content languages

Under **Workspace** you see the languages your terms are kept in. Their order
is the column order of the term list and the order in the pickers.

- **Add:** enter an ISO 639-1 code (`fr`, `it` …) and select
  **+ Add a language**.
- **Reorder:** **↑** moves a language up one place.
- **Remove:** only a language without entries can be removed. If entries
  still use it, Verbarium says how many and keeps the language. One language
  always remains.

Changes apply once you select **Save languages**.

![A message that a language still has entries](../assets/screenshots/languages-in-use.png)

## Domains

Domains are the subject fields concepts are filed under. Editors and above
create them under **New domain**, rename them, or delete them. A domain that
concepts are still filed under cannot be deleted: remove it from those
concepts first.

New domains appear in the picker for a *New term* and in the term list
filter. You change the domains of a single concept on its page with
**Change domains**.

## For scripts: the API

Everything on this page also works through the [REST API](../integration/api.md),
for example to create many accounts at once:

| Task | Call |
|---|---|
| Create an account | `POST /api/users` |
| Change role, deactivate | `PATCH /api/users/{id}` |
| Set a new password | `POST /api/users/{id}/password` |
| Workspace name | `PATCH /api/workspace` |
| Content languages (complete, ordered list) | `PUT /api/workspace/languages` |
| Create, rename, delete a domain | `POST /api/domains`, `PATCH`/`DELETE /api/domains/{id}` |

Sign in once and keep the cookie:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "admin@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login

curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "rita@example.org", "display_name": "Rita Reviewer", "password": "…", "role": "reviewer"}' \
  https://terms.example.org/api/users
```

Roles in the API: `viewer`, `contributor`, `editor`, `reviewer`, `approver`,
`admin`.
