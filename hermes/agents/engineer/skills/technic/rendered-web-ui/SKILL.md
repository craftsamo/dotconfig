---
name: rendered-web-ui
description: "Use when a change alters what a web page looks like: what the brief says about the look and the pages, how the build's page check and screenshots are read against the baseline the person accepted, what is shown to the person and when the baseline moves. Applied with the commissioning skill."
version: 2.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, web, ui, baseline, acceptance]
    category: technic
---

# Rendered Web UI

Machines measure, you compare against the look the person accepted, and the
person judges a look they have not seen. Nobody grades taste: not you, not
OpenCode. There are usually no mockups: the agreed look is a set of
screenshots the person accepted, kept as the repository's baseline at
`~/Workspaces/Projects/<Group>/assets/ui-baseline/<repo>/`, outside the
repository.

## In the brief

- **The look.** An existing design system or the current look wins: extend
  it. Without one, a `design` run draws one concrete direction grounded in
  the project, as HTML the person can open; send it with the report and go
  on with it. Missing copy comes from the person or from you, missing media
  from the media agents; a placeholder is never presented as final.
- **The pages.** Name the routes the change touches; viewports and dark mode
  follow the project when it names its own.
- **The baseline.** Say which pages are expected to change and which must
  not, when a baseline exists for them.

## What the build does

It checks every rendered change with `webui_page_read` (overflow,
accessibility, focus, runtime errors, failed requests, broken images); the
report, with what did not run, is in the run's reply. It saves screenshots
with `webui_screenshot_create` into a new `screenshots/<time>/` folder under
the plugin's output directory, which the reply names, and with a baseline it
compares them with `webui_screenshot_compare`: each changed pair gets one
image in a new `comparisons/<time>/` folder, and a comparison in which
nothing changed saves nothing and says so. Copy what you show the person
into the job directory.

## What you check

1. **Mechanical failures.** Every failure the change introduced is fixed, or
   named in the report with its reason. A rendered change without a check is
   a defect: send it back. A report that says the check could not run is not
   a pass.
2. **The comparison.** Look at the comparison images a few at a time (only
   the newest three images of a request stay visible). For each change,
   decide whether the job explains it: the page that was meant to change, in
   the way it was meant to. A change on a page that should not change, or
   another kind of change than asked (layout, spacing, type, color, density),
   goes back to the build session as a finding.

## What the person sees

Send the comparison images, or the new screenshots, with the report when a
page has no baseline yet or the change is a look the person has not seen;
otherwise one line on the comparison is enough. The pull request is the
proposal and the merge is the person's judgement of it: do not hold the
pull request back for an answer about the look. A look the person rejects
goes back to the build session as a concrete correction.

## The baseline

The baseline moves only to screenshots the person has seen: once they accept
the look, by saying so or by merging it, the screenshots of that build
replace the same-named files of the baseline. The baseline directory is
canon, which is the Assistant's: ask it with `message_agent`, naming the
exact folder and files and the baseline directory, and asking for the file
count it ended with. Never open a development target in a logged-in browser
profile.
