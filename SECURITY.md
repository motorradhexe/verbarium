# Security policy

## Reporting a vulnerability

Please do not open a public issue. Report it privately through
[GitHub's vulnerability reporting](https://github.com/motorradhexe/verbarium/security/advisories/new)
instead, with the steps to reproduce and the version or commit affected.

You will get an answer within a week. Once a fix is released, the advisory is
published with credit to you, unless you prefer otherwise.

## Supported versions

Verbarium is in early development and has no releases yet. Fixes go into
`main`; there are no maintained older versions.

## Deployment notes

- Set `VERBARIUM_SESSION_COOKIE_SECURE=true` whenever the instance is served
  over HTTPS — which every real deployment should be.
- The Docker Compose setup in this repository is a development stack: hot
  reload, bind mounts, default database passwords. Do not expose it to a
  network as it is.
