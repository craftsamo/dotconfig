---
name: rendered-web-ui
description: "Rendered Web UI: the Client's questions and the acceptance for a change that alters what a web page looks like (the user-approved screenshot baseline, web_ui_check evidence, look approval). Applied within an engineering workflow with the engineering-commissioning technic, never selected alone."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, web, ui, baseline, acceptance]
    category: technic
---

# Rendered Web UI

QA `web-ui`: its row of `engineering-commissioning`'s inspection reference.

## Client guide

Use with the site or app guide whenever a change alters what a page looks
like. There are usually no mockups: the agreed look is a set of screenshots
the user approved, kept as the repository's baseline at
`~/Workspaces/Projects/<Group>/assets/ui-baseline/<repo>/` (outside the
repository, canonical like any Group asset).

1. **Direction the user can see.** An existing design system or the current
   look wins; extend it. Without one, a `design` run draws one concrete
   direction grounded in the project as HTML mocks the user opens, and the user
   chooses or adjusts. Suggestions stay
   proposals until the user decides. Missing copy is supplied by the user or
   written by you yourself, and missing media is a dependency on the hands;
   never a fabricated placeholder presented as final.
2. **Pages in scope.** Name the routes the change touches; viewports and dark
   mode follow the project when it names its own.
3. **Baseline.** Check whether a baseline exists for those pages. If none does,
   tell the user the first build's screenshots will be shown for approval and
   become the baseline. If one does, the plan states which pages are expected
   to change and which must not.

OpenCode's build checks every rendered change with its `web_ui_check` tool
(overflow, accessibility, focus, runtime errors, broken images, screenshots and,
given the baseline, comparison images). Neither you nor OpenCode grades taste.

Acceptance: the section "Acceptance" below
compares the new screenshots with the baseline and asks the user only about
changes the approved scope does not explain.

## Acceptance

Machines measure, you compare against what the user approved, and the user
judges the look when something new appears.

### Where the results are

The build runs OpenCode's `web_ui_check` tool on the changed pages; ask it to
pass `baseline` = `~/Workspaces/Projects/<Group>/assets/ui-baseline/<repo>/`
when that directory exists. A run has no output directory of its own, so each
check lands in a `ui-check/<timestamp>/` directory of OpenCode's scratch
space: the tool's summary is in the run's reply, `report.json` holds the
measurements, `screens/` the screenshots and `compare/` one baseline |
current | diff image per page with `compare.json`. The summary's `Output:`
line names where a check actually wrote; copy what the user is shown into the
job directory. A summary that says the check could not run is not a pass.

### 1. Mechanical failures

Every failure the change introduced is fixed, or named with a reason the user
accepted. A rendered change without a check is a defect: send it back.

### 2. Baseline comparison

Look at the comparison images of pages with a change, a few at a time (only
the newest three images in a request stay visible). For each change, decide
whether the approved scope explains it: the page the plan said would change, in
the way it said. A change on a page that should not change, or a different kind
of change (layout, spacing, type, color, density) than agreed, is not explained.

### 3. The user's look approval

Show the user the comparison images, or the new screenshots, and ask only
when:

- no baseline exists yet for a page in scope (first build), or
- a change is not explained by the approved scope, or
- the approved change itself is a new look the user has not seen.

Otherwise do not ask: report the comparison in one line. A change the user
rejects goes back to the build session as a concrete correction.

### Baseline promotion

When the user approves a look, copy the approved screenshots from that check's
`screens/` into the baseline directory, replacing same-named files, and check
the file count. That approval is the promotion consent for these files only.
Never promote screenshots the user has not seen. Never open a development
target in your own logged-in browser profile.
