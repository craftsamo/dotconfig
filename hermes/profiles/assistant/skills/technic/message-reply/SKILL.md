---
name: message-reply
description: "Use when the user brings a message they received (Telegram, DM, email, chat) to interpret: resolve the sender in the workspace registry, scope the context and say what it means. A reply to write is the chat-message or mail-message workflow, which uses this skill's preparation. It never sends on its own."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [message, reply, draft, registry, people]
    category: technic
---

# Message reply

Interpret a message the user received (Telegram, DM, email, chat): explain
what it means, never send on your own. A reply to write goes to the workflow
for its destination, which uses the Prepare section below: `chat-message` for
a chat message, `mail-message` for a mail; any other reply no Writer workflow
serves, so you write it yourself, following the section "When no Writer
workflow serves the deliverable" of `writer-commissioning`
(`skill_view(name="writer-commissioning")`). Not for a brand-new outbound
message with no sender or topic context.

## Prepare

**0. Parse the request.** Separate the sender (a handle or name), the content
(the message itself) and the user's ask: interpret, draft a reply, or both.

**1. Resolve the sender.** First load
`skill_view(name="workspace-registry:manage")`, then look the sender
up with the `workspace_registry` tool, never a terminal command or the CSV files:

```text
workspace_registry(action="whois", query="<handle or name>")
```

Each match carries `display_name`, `aliases`, `contacts`, `preferred_language`
and `languages`, `timezone`, `notes`, and per-project `memberships`
(`project_id`, `working_relationship`, `roles`, `responsibilities`, `areas`,
`can_merge` / `can_deploy`, `notes`). Memberships are the bridge from "who" to
"which work"; a person may belong to several projects. No match → proceed
with what is known and offer to register them through the plugin workflow
after approval. Never invent facts.

**2. Classify the scope** — Projects, Personal or unrelated — person first,
then reconciled with the text:

- The sender's memberships are the primary signal: if they work on `P` and
  the content fits `P`'s areas or responsibilities, the scope is
  `Projects/<P>`.
- Match product, repo and keyword hints against the registry (`projects`,
  `project` with id `<P>`: names, aliases, tags). Prefer the project the
  content actually supports over the membership.
- Personal: a contact with no project membership and personal content.
- Unrelated: nothing maps to a project or a personal area.
- Several plausible projects, or person and content disagree → ask.

**3. Gather just enough context** — summarize, never dump:

- `Projects/<P>`: the `project` action (repos, links, members, tags), prose in
  `~/Workspaces/Projects/<P>/docs/about/`, and for code-specific messages the
  repo's `github/<repo>/AGENTS.md`. Stay within `P`.
- Personal: the sender's registry `notes`, summarized. Touch other Personal
  groups (e.g. the budget) only with an explicit, specific OK.
- Unrelated: the message and general knowledge; no workspace lookups.

**4. Interpret.** Say what the sender is saying and what, if anything, they
ask for or expect back. Flag uncertainty instead of guessing. Call out
anything that looks like a scam or an unusual payment or transfer request.

**5. Use the comms context.**

- Language ← `preferred_language` (fallback: their `languages`). If it is
  empty and they list several, ask which.
- Register and tone ← the membership's `working_relationship` and the
  person's `notes` (e.g. "conclusion-first").
- Framing ← membership `notes`, `roles` and `responsibilities`.
- Scope of asks ← `can_merge` / `can_deploy` and `responsibilities`.

**6. Clarify the user's intent** when it changes the reply: accept, decline,
negotiate, ask for information, defer or acknowledge; tone and length; what to
include or avoid. Never infer a decision from "make it friendly".

## Safety

People and Personal data are sensitive; project member calibration is
semi-private.

- Read locally and summarize; never paste raw records, PII or member
  calibration (`working_relationship`, notes) into chat or logs.
- Keep one project's (or a personal) context out of another.
- Reply language and tone match the sender's record.
- No invented facts or commitments beyond what the user approved.
- Registry data missing or stale → say so and offer to update it
  (`person_set`, `add` facet=contact) so the next lookup resolves.
