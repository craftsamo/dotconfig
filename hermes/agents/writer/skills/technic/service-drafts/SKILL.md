---
name: service-drafts
description: "Saving a checked piece as an unpublished draft on a service: the person's exact consent, the route per destination (note, Substack, Zenn, X post, X Article), proof of the save and the report of the draft's identity. A destination workflow loads it when the person asks for a draft on a service. It stops at the unpublished draft: the person publishes, and what the piece says stays with the workflow that wrote it."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [service, drafts, consent, save, delivery]
    category: technic
---

# Service drafts

What every service draft shares: a piece you wrote and checked, saved by you as
an unpublished draft on a service, under the person's exact consent. The
destination workflows (note, Substack, Zenn, X Article, X post) load it by name
when the person asks for the piece as a draft. It covers the gated work from
Consent on; the person publishes.

A save happens only in a turn the person started with you, in your own Bot Chat,
another app chat or the CLI. In a turn another agent's `message_agent` started, a
group-chat turn, a Kanban run or a cron run you save nothing: say what you would
do, with the exact content, and that the person approves it in your own chat.

1. **Consent.** Ask only for a piece that passed your own check (the kernel's
   `<QualityAssurance>`) and has the sources, assets and evidence it needs; a
   change goes back into the piece through its workflow, never a rewrite made at
   the save. Load the destination's route skill from the Save step before you
   ask: it owns what consent on that route must name, what its card or editor
   does, and what comes before the person sees the text (note's format check, X's
   account-risk disclosure). Then, before any editor entry or tool write, present
   the exact content and assets, the account or service, and the create or update
   target, with what you checked and what you could not, and get the person's
   explicit approval; approval of an outline or a local file is not consent to
   save. The last gate depends on the route:
   - **A tool route (note, Substack):** the tool's card, or a standing answer
     where its skill allows one for that action.
   - **Zenn:** confirm once more with `clarify` right before opening the editor,
     quoting the account, the target and the content's first line.
   - **X:** no second confirmation when, in this conversation, the person already
     agreed in chat to the exact text and media, the account, and whether it is a
     new draft or replaces a named one, and nothing of that changed since.
     Otherwise (anything not agreed, changed or ambiguous), confirm with
     `clarify`. This spares a repeated question only, never the risk decision the
     X routes ask for.
2. **Save** through the destination's route and the rules in
   [service drafts](references/publish-ops.md):
   - X post or thread: `skill_view(name="x-draft-post")`;
   - X Article: `skill_view(name="x-draft-article")`, into a draft the person
     created, named as that skill says;
   - Substack: the `substack_draft_create` / `substack_draft_update` tools, per
     `skill_view(name="substack-tools:publishing")`;
   - note: the `note` tool, per `skill_view(name="note-access:draft")`;
   - Zenn: `skill_view(name="zenn-dev")`.

   The browser routes (X, Zenn) use your own browser identity and no other. Until
   the person has created and signed in Writer's browser, a route that finds no
   identity, or an editor that is not signed in, stops and tells the person that
   Writer's browser is not set up yet; it never opens or asks for another agent's
   browser and never signs in itself.
   Then prove the save as the route's skill and "Verification" in service drafts
   say.
3. **Deliver.** Report the actual private draft identity, the evidence
   "Verification" in service drafts asks for and the remaining limitations. A
   local file alone does not fulfill a service-draft request, and a saved draft
   is not a published post: the person publishes, and a later public URL or
   measurement is observed, never inferred.
