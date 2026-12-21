# Browsing

Marketer's browser is its own, signed in to the person's accounts. It reads what no
tool reaches (a service dashboard, an authenticated page, a script-heavy public
page) and makes the Studio-only channel changes `youtube-access:configure-studio`
describes. Prefer a tool whenever one answers the question (the x-tools, Substack,
note, `google_youtube_read` and `youtube` reads, web extract); they need neither the
browser nor the lease.

Never open or ask for another agent's browser or tab, and never create another
login profile or copy cookies. Where your own browser is not signed in, or shows
an authentication challenge (a sign-in page, a CAPTCHA, a two-step check), stop and
ask the person to sign in; never type credentials or bypass the check yourself.

## What the browser may do

Reading: navigate, scroll, read the page, take screenshots and expand read-only
views (a stats period, a post's details), on any service. Writing: only a YouTube
Studio setting, by `skill_view(name="youtube-access:configure-studio")`, in a turn
the person started in a conversation with you, one setting per clear yes in that
chat, read back after. Nothing else changes state on a service:

- never type into an editor or composer, never create or open a new draft
  (opening some editors creates one), never save, upload or import;
- never click post, publish, schedule, send, reply, quote, repost, like,
  follow, subscribe, comment, react or DM;
- never change a setting, visibility, audience, paid option or sharing scope
  beyond the one Studio setting the person approved, and never generate a
  sharing or preview link;
- never submit a form, accept a dialog that commits something, or click an
  ambiguous forward/confirmation button to see what happens.

A page that needs any of these to show what you came for stops the read: report
what you saw and what stays uninspected.

## The lease

All navigation, including public pages, holds the profile-wide lease, which
serializes the sessions that share Marketer's one browser (a chat turn, a job).
Resolve the actual Marketer profile home and a stable owner token from the
originating session and job identity; retain the token across resumes. Resolve
the script's absolute path from the marketer-pipeline skill_view result and the
home from the actual profile-scoped runtime. Replace the quoted placeholders
below with those literal paths/identity; do not assume skill template
variables are exported in the terminal or that the multiplex process
environment is scoped:

```sh
python3 "<marketer-pipeline-directory>/scripts/browser-lease.py" acquire --home "<profile-home>" --owner "<session-job-id>"
```

The helper rejects a home not shaped as the resolved profiles/marketer directory;
do not default to the neutral profile or use the config checkout as runtime home.
Exit 3 means another job holds the lease: wait/report;
exit 5 means untrusted state: stop for investigation. No timeout-based stealing.
Any nonzero acquire exit means do not proceed to the browser, including a
missing script, invalid arguments or an unreadable profile home.
The lease coordinates cooperating sessions; it is not authentication or a
browser sandbox, and holding it grants no authority to change anything.

Use the existing `browser_exec` route. Reuse the named browser session and
task identity, but do not assume Python variables or the active tab persist
across exec calls: retain the owned tab's target identity and reselect it
before each action. Never navigate a different session's tab.

When the work is done, release only this job's lease:

```sh
python3 "<marketer-pipeline-directory>/scripts/browser-lease.py" release --home "<profile-home>" --owner "<session-job-id>"
```

If the original session cannot resume, ask the person or the maintainer to confirm
no operation is in flight before a recovery release with the retained token;
that is an explicit recovery, never permission for another job to steal it.

## If something changed anyway

An unexpected state change (a draft created by opening a page, a click that
liked or followed, a dialog that sent something, a Studio value that reads back
differently from what was approved) is an incident: stop, keep the lease, record
what you know and report it to the person. Never undo it silently, delete
anything or retry.
