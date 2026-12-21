---
name: content-site
description: "Content-led Web work, such as a landing page, site, blog or portfolio: the Client's questions and acceptance expectations for it. Applied within an engineering workflow with the engineering-commissioning technic, never selected alone."
version: 1.0.0
author: CraftSamo
license: MIT
metadata:
  hermes:
    tags: [engineering, web, content, landing-page]
    category: technic
---

# Content-led Web work - Client guide

QA `web-content`: its row of `engineering-commissioning`'s inspection reference.

Clarify purpose, audience, intended visitor action, pages/content already known,
brand constraints, references and target devices. A missing sitemap or visual
direction is something an OpenCode plan run may help propose, not a reason to demand a
complete design before the session. Stateful data/auth needs also use the `stateful-webapp` technic.

Identify supplied copy/assets and missing production dependencies. Missing
copy is supplied by the person, or Writer is asked for it with `message_agent`
(you MAY ask; the reply is checked only for fit, as the kernel's
<Coordination> says), and the media agents own media; do not let missing
approved content become fabricated claims or placeholder images presented as
final. The look is agreed per the `rendered-web-ui` technic; OpenCode
implements it, not the media agents' work.

Name SEO/metadata, multilingual, analytics or contact-form requirements when
relevant. Do not silently include a CMS, backend, hosting purchase or deployment.
LP/site/blog/portfolio are outcomes, not fixed numbers or sequences of PRs.

Acceptance: the agreed pages, copy, links and interactions work at the named
screen sizes; the build's `webui_page_read` check supplies actual rendered evidence tied
to the changed build, and pending content is recorded. Normal repository
delivery is a PR, not a public deployment. Issue management is only explicitly
requested.
