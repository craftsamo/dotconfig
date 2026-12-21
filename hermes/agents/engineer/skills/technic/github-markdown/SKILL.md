---
name: github-markdown
description: >-
  GitHub Markdown forms: the references, permalinks, task lists, alerts,
  collapsed sections and mentions GitHub renders, links or notifies on, and
  how to use, keep and read them in text bound for GitHub. Named by a
  workflow, never selected on its own.
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    category: technic
    tags: [writing, github, markdown]
---

# GitHub Markdown

How to do one step well for every workflow of yours whose text is bound for
GitHub: use the forms GitHub renders, keep them intact, and read them as
GitHub would show them. The workflow that named this technic
(`github-issue`, `github-pull-request`) holds the Procedure, QA and Report and
its deliverable's inputs and rules; this technic repeats neither.
Apply "What GitHub does with a form", "Choices among the forms" and the
section for the current operation only.

Documentary check: 2026-12-10. No rendering test was performed.

Official references:
- https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax
- https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/autolinked-references-and-urls
- https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/about-tasklists
- https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/creating-a-permanent-link-to-a-code-snippet
- https://docs.github.com/en/get-started/writing-on-github/working-with-advanced-formatting/organizing-information-with-collapsed-sections

## What GitHub does with a form

What the references above document.

| Form | Documented behaviour |
| --- | --- |
| `#123`, `GH-123`, `owner/repo#123` | In a conversation (an issue, a pull request, their comments) it becomes a short link. In a list item it unfurls to the title and state. Not linked in wikis or repository files. |
| A commit's full SHA, `owner/repo@SHA` | Becomes a link, shown shortened. A SHA typed short by hand is not documented to link. |
| A permalink to a file's lines at a commit (`…/blob/<sha>/path#L10-L20`) | Renders as a code snippet only in the repository it came from, and in comments, not in Markdown files. In another repository it is a URL. |
| `- [ ]`, `- [x]` | A task list with clickable boxes, in any comment. In an issue body its progress also shows in places such as the list of issues. The older tasklist block is retired. |
| `> [!NOTE]`, `> [!TIP]`, `> [!IMPORTANT]`, `> [!WARNING]`, `> [!CAUTION]` | An alert. GitHub's advice: only when crucial, one or two in a text, not placed one after another. An alert cannot sit inside another element. |
| `<details>` with `<summary>` | A collapsed section. |
| `@name`, `@org/team` | Notifies the person; for a team, all its members are subscribed to the conversation. An edit that adds one to a comment notifies too. |
| `<!-- … -->` | Hidden in the rendered text. |
| A bare URL | Becomes a link as it is. |

A length limit for a title or a body is not documented: never state or assume
a remembered figure.

## Choices among the forms

LOCAL choices among forms that all render. They are not GitHub requirements.

- A source outside GitHub is `[what it is, when](https://…)`, not a bare URL: the
  reader sees what a link is before opening it.
- Several related issues or pull requests go in a list, one reference per
  line, so each shows its title and state.
- Code is pointed at with a permalink pinned to a commit and its line range,
  never a branch link, which changes under the reader. In the same repository
  the permalink stands alone on its line; from another repository it is
  `[path#L10-L20](https://github.com/<owner>/<repo>/blob/<sha>/path#L10-L20)`,
  since it renders as a plain link there.
- A long log or output goes in a collapsed section, inside a fenced block,
  with a summary that says what it is.
- At most one alert in a text, for what must not be missed.

## Write

Use a form only for a target the supplied material names: an issue or pull
request number, a SHA, a permalink, a person. Never invent one or complete
one from memory, and write a SHA as supplied: only the full SHA is documented
to link. A target you could not open is written as supplied and stays
unverified.
Do not add a mention. Write a person's name without `@` unless the brief asks
to notify that person or team.
A ticked box is a claim that the thing was done: tick only what the material
says was done.

## Edit

Unless the request names the change, every form above is protected content:
its characters, its place alone on a line or in a list, and a box's state. Do
not move a permalink into a sentence, wrap a reference in other markup, turn
`#123` into words or words into `#123`, tick or untick a box, or add or
remove an `@`: an added mention can notify.
A form that looks wrong (a number nothing supplied matches, a branch link, a
second alert) is reported, not repaired, unless the request names it.

## Analyze

Read the text as GitHub would show it: a reference in a list as a title and
a state, a collapsed section as closed until opened, an HTML comment as
absent. A form is not a style defect, and a LOCAL choice above is a
preference unless the brief or a supplied convention makes it a requirement.
Whether a reference resolves, a mention reaches anyone or a permalink still
renders is unverified unless the supplied material shows it; say so, never
assume either way.
