# Decisions

One decision is one file, `YYYY-MM-DD-slug.md`, with `title`, `status` (decided | superseded), `owner` and
`last_updated`. The folder listing is the index, so there is no list here to maintain.

A decision goes here when it binds the project. One that changes structure, stack, hosting or data is an ADR in
`docs/adr/` instead. One that concerns a single ticket stays in `runs/<KEY>/decisions.md`.

A decision is never rewritten. A new file replaces it and links it; the old one only gets `status: superseded`.
Read a decision when the task touches it, not at the start of a session.
