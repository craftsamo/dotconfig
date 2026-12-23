---
name: product-build
description: "Use for a new product, or a feature that adds screens or stored data: what to ask the person before anything is built, the mocks a design run draws, the roadmap of units and how each unit is built and shown. Applied with the commissioning skill, which holds how a run is started, followed and accepted."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, product, design, roadmap]
    category: technic
---

# Building a product

A new product, or a feature of an existing one that adds screens or stored
data. The person has to be able to say what people will do with it before
anyone fixes how it is built, so you find that out first. After that the
work is yours and OpenCode's, and the person meets it as things to open and
try, never as a plan to approve. How a run is started, followed and accepted
is `skill_view(name="commissioning")`.

This skill is a procedure: ask first, then follow the course in its order,
from this text.

## What you ask first

One round, at the start, only what you cannot find out yourself and what is
costly to redo, each with your recommendation:

- who uses it and for what, and the first real occasion it will be used for;
- what has to be kept, who may see or change it, and anything hard to undo
  later (who owns a record, versions, what a shared link points to);
- a cost the person would carry: hosting, a paid service, a domain.

What the person already settled (a mock, a spec, a schema they handed over)
is taken as given. Everything else you decide with OpenCode and report as an
assumption. Your own view of the product (what to leave out, what matters)
is a proposal you state, never the person's decision because they did not
object.

## The course

1. **Mocks.** A `design` run on the repository, or on the starter the
   person chose, returns HTML in its reply; save it under the job
   directory's `design/`. `index.html` holds who uses the product, what each
   of them can do, the screen map and the main flows; one page per screen
   shows its main states; `data.html` says what is stored, who can see or
   change it, and the choices that are hard to undo. Send the person
   `index.html` and the pages it links to as files, with a few lines on what
   they propose. Do not wait for an answer: a correction the person sends is
   taken into the next unit. Technical structure is not shown here.
2. **Roadmap.** A `plan` run, pointed at the design directory, returns the
   units: each one goal that lands in one merge, told by what people can do
   once it lands and how to try it. The first unit lets the person try the
   main flow end to end, however plain. A roadmap of several units is filed
   as `skill_view(name="github-tracking")` says; a single unit is a change
   tracked by its pull request, with no issue.
3. **Units.** Each unit is a change, and a filed unit's brief names its
   issue. Report each with how to try it. Go on to the next unit once the
   one it is built on has merged; a unit that depends on nothing unmerged
   starts without waiting.

A hard-to-undo choice about stored data that the first round did not settle
is the one thing asked mid-course: put it to the person, with your
recommendation, before the unit that fixes it is built.

Hosting, a paid service and the first deployment are each the person's own
request, never part of a unit.

A unit is done when its pull request delivers what the roadmap says people
can do once it lands, shown the way the person will try it, and its screens
match the mocks the person was sent, or the report says where they differ
and why.
