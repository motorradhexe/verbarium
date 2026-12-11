# Accounts and domains

There is no self-registration: an admin creates every account.

!!! note "Through the API for now"
    Managing accounts and domains has no page in the interface yet. Until it
    has, use the interactive API documentation, which needs nothing but a
    browser.

## Using the interactive API documentation

1. Sign in to Verbarium as an admin.
2. In the same browser, open `https://<your instance>/docs`.
3. Open an operation, select **Try it out**, fill in the request body, and
   select **Execute**. Your session cookie is sent along automatically.

## Creating an account

Operation **POST /api/users** — *Create an account*:

```json
{
  "email": "rita@example.org",
  "display_name": "Rita Reviewer",
  "password": "a temporary password of 12+ characters",
  "role": "reviewer"
}
```

Roles: `viewer`, `contributor`, `editor`, `reviewer`, `approver`, `admin` —
see [Roles](../user/roles.md). Without `role`, the account is a viewer.

Give the person their password through a separate channel. They can change it
with **POST /api/auth/password** (`current_password`, `new_password`).

## Changing role or deactivating

Operation **PATCH /api/users/{user_id}** — *Update an account*. Get the id from
**GET /api/users**. Send only what changes:

```json
{ "role": "approver" }
```

```json
{ "is_active": false }
```

A deactivated account cannot sign in, and its open sessions end at once. Its
name stays on everything it created or approved. Verbarium refuses to
deactivate or demote the last active admin.

!!! warning "Forgotten passwords"
    An admin cannot set a new password for someone else yet. Until that
    exists, deactivate the account and create a new one.

## Domains

Editors and above create domains with **POST /api/domains**:

```json
{ "name": "Preparation" }
```

New domains appear in the domain list of the *New term* form and in the term
list filter. A concept's domains are chosen when it is created; changing them
later is possible through **PATCH /api/concepts/{id}** (`domain_ids` and the
concept's current `version`).

## With curl

The same calls work from a script. Sign in once and keep the cookie:

```bash
curl -c cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "admin@example.org", "password": "…"}' \
  https://terms.example.org/api/auth/login

curl -b cookies.txt -H 'Content-Type: application/json' \
  -d '{"email": "rita@example.org", "display_name": "Rita Reviewer", "password": "…", "role": "reviewer"}' \
  https://terms.example.org/api/users
```
