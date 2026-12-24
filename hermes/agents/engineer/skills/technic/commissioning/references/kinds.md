# By kind of software

What a brief has to carry, what is never slipped into a job, and what shows
the work done. Evidence always refers to the build that changed, never to an
earlier screenshot or another worktree's server.

## A content site: a landing page, a site, a blog, a portfolio

- **The brief carries** the purpose, the audience, what a visitor should do,
  the pages and copy already known, brand constraints, references and the
  target devices. A missing sitemap or look is OpenCode's to propose, not a
  reason to hold the job.
- **Never slipped in:** a CMS, a backend, a hosting purchase or a
  deployment. Missing copy comes from the person, or from Writer when you ask
  it; media from the media agents. What a teammate sends goes to the run on the
  person's word: their reply starts a turn that changes no run, so report what
  came and wait. A placeholder is never presented as final,
  and a claim is never invented to fill a gap.
- **Done shows as** the pages, copy, links and interactions working at the
  named screen sizes, with the build's `webui_page_read` report for the
  changed build; pending content is named.

## A stateful web application

- **The brief carries** the journeys people take, who may see or change
  which information, the data that already exists, the outside services it
  talks to and the limits it runs under. Ask the person about real use, never
  about a schema they would have to read code to answer.
- **Never slipped in:** a paid service, a destructive change to data, access
  to production or a deployment: each is the person's own request. Journeys
  that need a login run on test accounts and test data; a cookie or a
  credential never goes into a brief, an issue or a pull request.
- **Done shows as** the named journeys run for real, the rules on who sees
  what tested, a migration or recovery claim with its own evidence, and what
  an outside service would do left explicit where it could not be exercised.

## A script, a CLI, an automation

- **The brief carries** the input, the expected output, the failures that
  matter, where it runs and what data or services it touches. A small tool
  needs no framework.
- **Never slipped in:** installing a scheduled job, starting a service or
  switching on anything that recurs. Those are separate from writing the
  tool, and you register a Hermes job yourself afterwards. Credentials stay
  in the Keychain-backed environment, never in code or a log.
- **Done shows as** a representative permitted run with its output and exit
  status, and the failure cases. A schedule or an installed service is proven
  on its own: a manual run does not prove it.

## Whatever the kind

| The work                               | Done shows as                                                                                                                                                                                     |
| -------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| A new product or feature               | each unit's pull request delivers what the roadmap says people can do, observed the way the person will try it; screens match the mocks the person was sent, or the report says where they differ |
| A change to an existing repository     | the requested outcome, the regression or performance evidence, and nothing changed beside it                                                                                                      |
| A script or command run for its result | the command as the run ran it, its exit status and what it changed, with nothing reached beyond the job's ground that the person did not ask for                                                  |
| A new repository                       | owner, visibility, remotes and the registry link as the person chose them                                                                                                                         |
| A rendered page                        | `skill_view(name="rendered-web-ui")`                                                                                                                                                              |

Observe only safe development or test behavior, never a second send or
payment in production. Text and media another agent made keep their owner's
acceptance: you check that they fit the work, not how they were made.
