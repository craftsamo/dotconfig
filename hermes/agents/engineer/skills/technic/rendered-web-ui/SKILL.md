---
name: rendered-web-ui
description: "Rendered Web UI: the Client's questions and the acceptance for a change that alters what a web page looks like (the user-approved screenshot baseline, webui_page_read evidence, look approval). Applied within an engineering workflow with the engineering-commissioning technic, never selected alone."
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
   written by you yourself, and missing media is asked of the media agents;
   never a fabricated placeholder presented as final.
2. **Pages in scope.** Name the routes the change touches; viewports and dark
   mode follow the project when it names its own.
3. **Baseline.** Check whether a baseline exists for those pages. If none does,
   tell the user the first build's screenshots will be shown for approval and
   become the baseline. If one does, the plan states which pages are expected
   to change and which must not.

OpenCode's build checks every rendered change with `webui_page_read` (overflow,
accessibility, focus, runtime errors, failed requests, broken images), saves
screenshots with `webui_screenshot_create` and, given the baseline, compares
them with `webui_screenshot_compare`. Neither you nor OpenCode grades taste.

Acceptance: the section "Acceptance" below
compares the new screenshots with the baseline and asks the user only about
changes the approved scope does not explain.

## Acceptance

Machines measure, you compare against what the user approved, and the user
judges the look when something new appears.

### Where the results are

The build runs `webui_page_read` on the changed pages: its report (the findings
and what did not run) is in the run's reply, and nothing is written. The build
saves the screenshots with `webui_screenshot_create`; its files land in a new
`screenshots/<time>/` folder under the plugin's output directory, with a
`screenshots.json` manifest, and the run's reply names that folder. Given the
baseline directory
`~/Workspaces/Projects/<Group>/assets/ui-baseline/<repo>/` (readable through the
plugin's `image_dirs` setting), the build compares with
`webui_screenshot_compare`, passing the baseline as `baseline_dir` and the
screenshots folder as `current_dir`. Each changed pair gets one image in a new
`comparisons/<time>/` folder with `comparison.json`; a comparison in which
nothing changed saves nothing and says so. Copy what the user is shown into the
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

When the user approves a look, the approved screenshots from that call's
`screenshots/<time>/` folder are promoted into the baseline directory,
replacing same-named files. The baseline directory is canon, and promotion
into canon is the Assistant's: ask the Assistant with `message_agent`, naming
the exact screenshots (the folder and the files the user approved) and the
baseline directory, and asking it to report the file count it ended with.
That approval is the promotion consent for these files only.
Never promote screenshots the user has not seen. Never open a development
target in your own logged-in browser profile.
