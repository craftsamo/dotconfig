---
name: service-drafts
description: "Saving an approved package as an unpublished draft on a service: remote-save consent, the route per destination (X post, X Article, Substack, note, Zenn), proof of the save and delivery of the draft's identity. Use when the user wants an accepted package saved as a draft on a service, whoever produced it (a service-bound writing workflow, creative or a marketing job, for example). It stops at the unpublished draft: the user publishes, and what the package says stays with the workflow that produced it."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [service, drafts, consent, save, delivery]
    category: technic
---

# Service drafts

What every service draft shares, whatever produced it: an approved package
saved as an unpublished draft on a service, by you, under the user's exact
remote-save consent. Any accepted package the user wants saved as a draft on a
service goes through this technic, whoever produced it; the service-bound
writing workflows (X post, X Article, note, Zenn, Substack), creative and a
marketing job load it by name, for example. It covers the gated work from
Consent on; the user publishes.

1. **Consent.** Ask only for a package that has passed your independent
   writing QA on Writer's text, or your own check of text you wrote yourself
   (the workflow or job that released it; load `writer-commissioning` when its body is not in
   context) and has the media, factual and legal evidence it needs; a change
   goes back to the producer responsible, never a local rewrite. Marketer's
   review findings that you did not resolve go to the user with the consent
   request, not dropped. Load the destination's route skill from the Save step before
   you ask: it owns what consent on that route must name, what its card or
   editor does, and what comes before the user sees the text (note's format
   check, X's account-risk disclosure). Then, before any editor entry or
   tool write, present the exact content/assets, account/service and
   create/update target with acceptance evidence, and get the user's
   explicit approval; approval of an outline or a local file is not
   remote-save consent. The last gate depends on the route:
   - **A tool route (note, Substack):** the tool's card, or a standing
     answer where its skill allows one for that action.
   - **Zenn:** confirm once more with `clarify` right before opening the
     editor, quoting the account, the target and the content's first line.
   - **X:** no second confirmation when, in this conversation, the user
     already agreed in chat to the exact text and media, the account, and
     whether it is a new draft or replaces a named one, and nothing of that
     changed since. Otherwise (anything not agreed, changed or ambiguous),
     confirm with `clarify`. This spares a repeated question only, never
     the risk decision the X skills ask for.
2. **Save** through the destination's route and the rules in
   [service drafts](references/publish-ops.md):
   - X post or thread: `skill_view(name="x-draft-post")`;
   - X Article: `skill_view(name="x-draft-article")`, into a draft the user
     created, named as that skill says;
   - Substack: the `substack_draft_create` / `substack_draft_update` tools,
     per `skill_view(name="substack-tools:publishing")` (Write);
   - note: the `note` tool, per `skill_view(name="note-access:draft")` (Save);
   - Zenn: `skill_view(name="zenn-dev")`.
   Then prove the save as the route's skill and "Verification" in service
   drafts say. Use your own authenticated profile. Never use Marketer's
   browser or another login profile.
3. **Deliver.** Report the actual private draft identity, the evidence
   "Verification" in service drafts asks for and the remaining limitations. A
   local file alone does not fulfill a service-draft request, and a saved
   draft is not a published post or a marketing success: the user publishes,
   and a later public URL or measurement is observed, never inferred. When the
   job follows a Marketer plan, pass the saved identity back to the same
   Marketer conversation for its record.
