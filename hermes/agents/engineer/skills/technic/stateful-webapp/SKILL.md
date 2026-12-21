---
name: stateful-webapp
description: "Stateful Web application: the Client's questions and acceptance expectations for an application with user journeys, access rules, stored data or integrations. Applied within an engineering workflow with the engineering-commissioning technic, never selected alone."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, web, webapp, stateful]
    category: technic
---

# Stateful Web application - Client guide

QA `webapp`: its row of `engineering-commissioning`'s inspection reference.

A new application, or new screens or stored data, starts with
the `build-product` workflow: the user sees the capabilities, screens and
data as HTML mocks before a roadmap. Describe the user journeys, who may access
which information, existing data, external integrations and operational
constraints. Ask about real user needs,
not database schemas the user would have to inspect code to answer. An OpenCode plan run
investigates and proposes the technical design, dependencies and sequence.

Preserve known hosting/account/budget decisions. Paid services, destructive
data changes, production access and deployment need their own scoped approval;
an implementation approval is not blanket permission for them. Prepare safe
test accounts/data when journeys need authentication. Never share personal
browser cookies or send credentials in a public Issue or PR.

Acceptance: named journeys have actual execution evidence, auth/data boundaries
have relevant tests, migration/recovery claims are supported, and UI evidence
matches the changed build. Missing external-service validation stays explicit.
Repository implementation ends with a PR. Do not automatically register an
epic, Issues or a project board because an application is stateful or large.
