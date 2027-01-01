# Shared agent skills

One flat skill tree — `~/.agents/skills`, the cross-agent convention defined
by the [Agent Skills](https://agentskills.io/client-implementation/adding-skills-support)
client guide — read by every AI CLI on this machine. It is backed by two
layers with distinct owners:

| Layer        | Path                           | Owner                    |
| ------------ | ------------------------------ | ------------------------ |
| Mutable root | `~/.agents/skills/` (real dir) | third-party installers   |
| Curated tree | [`agents/skills/`](./skills)   | this repo, fully tracked |

`install.sh` links each curated skill into the mutable root
(`~/.agents/skills/<name> -> agents/skills/<name>`) and prunes links whose
repo target disappeared. Third-party installers (`npx skills`,
`hyperframes skills`) write real directories into the same root; they sit
alongside the curated links and never touch the repo. The `skills` CLI keeps
its update state in `~/.agents/.skill-lock.json`, which is per-machine and
stays outside the repo.

`agents/` is the one tracked directory `install.sh` does not link into
`~/.config`: nothing reads `~/.config/agents`, and `hyperframes skills`
treats `~/.config/agents/skills` as an install target (the amp/"universal"
convention), writing relative links that would dangle inside a linked
directory. It stays a plain machine-local directory, like `~/.config/gh`.

Claude Code does not read the shared root natively, so `install.sh` links
each shared skill into `~/.claude/skills`, which stays a real directory. The
links point at the mutable root, never into the repo (a repo-pointing bridge
once turned every hyperframes link circular). Linking the whole directory is
not an option: Claude Code syncs claude.ai skills into `~/.claude/skills/synced/`,
and those need the Claude app's own tools, so they would leak into every CLI
that reads the shared root. `hyperframes skills` installs with `--copy`, so it
writes a real copy into both directories; `install.sh` leaves real entries in
`~/.claude/skills` alone. A skill installed only into the shared root reaches
Claude Code at the next `install.sh` run.

OpenCode V2 still reads `~/.claude/skills` as a compatibility source, so
`opencode/opencode.jsonc` denies the synced skills that cannot work there.
`OPENCODE_DISABLE_CLAUDE_CODE` would drop the whole `~/.claude` source, but
only the shared background service reads it, and the service keeps the
environment of whichever client started it. Hermes, reading OpenCode's past
sessions, starts it with a minimal environment, so the variable would silently
stop applying; the deny holds however the service was started.

## Who reads what

| CLI            | Reads `~/.agents/skills` | Own skill dir                         |
| -------------- | ------------------------ | ------------------------------------- |
| Codex          | yes (canonical path)     | `~/.codex/skills` (machine-local)     |
| opencode       | yes                      | `~/.config/opencode/skills`           |
| GitHub Copilot | yes                      | `~/.copilot/skills` (machine-local)   |
| Grok Build     | yes (AGENTS.md compat)   | `~/.grok/skills`                      |
| Gemini CLI     | yes (alias)              | `~/.gemini/skills`                    |
| Claude Code    | **no**                   | `~/.claude/skills` — linked per skill |

Hermes' agents mount none of these skills: what one of them needs stands in its
contract or comes with a plugin ([`hermes/docs/ops/skills.md`](../hermes/docs/ops/skills.md)).

Skill directories must be **flat** — `agents/skills/<name>/SKILL.md`. Codex
and Claude Code do not descend into nested groups, so a shared skill cannot
be filed under a category subdirectory the way opencode allows.

`hyperframes skills` mirrors its store into every agent dir it recognizes.
Each of those is a real machine-local directory — `~/.config/opencode/skills`
included, which `install.sh` fills with links to this repo's
`opencode/skills/<category>` — so its droppings never reach the repo. The
invariant behind every root here: links point from HOME into the repo, never
the other way, and a tool writes beside a link, never through one.

## What lives here

Only skills that any agent can actually follow. A skill that names opencode
subagents (`explore-medium`, `reviewer`, ...) or opencode-only tools
(`git_commit_read`, `git_push_send`) stays in
[`opencode/skills/`](../opencode/skills) — sharing it would tell other agents
to call tools they do not have.

## Japanese writing

Japanese writing is not a curated skill here. The `japanese-writing` skill and
its read-only inspector, `writing_text_read`, come from the package
[craft-agent/writing-tools](https://github.com/craft-agent/writing-tools),
which ships both for every harness. The package holds no house style; the
only conventions set here are spaced Latin words and spaced units
(`latin_spacing`, `unit_spacing`).

| Harness                        | How it gets the package                                                                                                 |
| ------------------------------ | ----------------------------------------------------------------------------------------------------------------------- |
| OpenCode                       | the npm plugin in `opencode/opencode.jsonc`, which registers the skill                                                  |
| Hermes                         | the plugin pinned in `hermes/scripts/external-plugins.json`, for the agents that write (`hermes/docs/writing-tools.md`) |
| Claude Code, Codex, Grok Build | installed by hand from a release tag, below                                                                             |

OpenCode and Hermes pin the same release; a test keeps the two versions
equal. Other CLIs are not configured by `install.sh`. To use the skill there,
install the plugin from the same release tag (`v<version>` is the version
`opencode.jsonc` pins), with the two spacing settings as
`WRITING_TOOLS_LATIN_SPACING=spaced` and `WRITING_TOOLS_UNIT_SPACING=spaced` in
the environment the CLI runs in:

```sh
claude plugin marketplace add craft-agent/writing-tools#v<version>
claude plugin install writing-tools@writing-tools
codex plugin marketplace add craft-agent/writing-tools --ref v<version>
codex plugin add writing-tools@writing-tools
grok plugin install craft-agent/writing-tools@v<version> --trust
```

The checks that need Japanese morphology run once the person has installed
the engine, a one-time step shared by every harness (default state directory
`~/.local/state/writing-tools`; Node 24 or later and `uv`):

```sh
npx -y -p @craftsamo/writing-tools@<version> writing-tools-cli engine install
```

Without it those checks come back as `not_run` and the others still report.

## Media craft knowledge

`media-craft-direction` supplies portable reference interpretation, direction,
production translation and critique knowledge. It owns no host tools, budgets,
approval workflow or style menu. Its fictional worked examples are original;
the client's actual constraints and producer capabilities remain authoritative.
Detailed material is read at the relevant decision, not loaded wholesale for
mechanical edits. Installation uses the same curated links as other shared
skills; it does not add an always-on rule to every CLI.

`media-craft-visual` owns execution of the chosen visual effect: composition,
typography, material/light, symbols/characters, asset systems and image-prompt
craft. Direction selects the intended effect; this skill diagnoses how pixels
realize it. The shared boundary is complementary, not two approval workflows.
Its original examples independently express ideas from Apple HIG typography and
symbol guidance, IBM Carbon's grid guidance, and Adobe's animation principles
(source links and consultation dates are in the relevant references). No vendor
artwork, symbols, screenshots or substantial source prose are redistributed.

`media-craft-motion` owns temporal execution of a chosen effect: timing/spacing,
continuity, UI choreography, explanation/performance, generated shots and actual
motion review. It permits deliberate cuts, stillness and divergent visual styles;
it imports no seam scripts or universal camera law. Technique sources include
Adobe animation principles, Blender F-curve documentation, Material transitions
and OpenAI's Sora prompting guide, independently expressed with original cases.
Provider controls and detector-derived timing are never universal guarantees.

`media-craft-audio` owns sonic execution: delivery, sound shape, composition,
arrangement, generation briefs and listening-based revision. It distinguishes
score or meter evidence from hearing, and grants no audio-understanding service.
Its independently written examples draw on the following sources (consulted
2026-09-12); no audio, score, source tables or substantial licensed text is copied:

- [ElevenLabs TTS practices](https://elevenlabs.io/docs/overview/capabilities/text-to-speech/best-practices)
  and [Google SSML](https://docs.cloud.google.com/text-to-speech/docs/ssml):
  delivery concepts only, never portable control syntax.
- [Ableton melody lessons](https://learningmusic.ableton.com/make-melodies/make-melodies.html)
  and [Open Music Theory](https://viva.pressbooks.pub/openmusictheory/):
  independently expressed musical principles and original note examples.
- [Audiokinetic dynamics](https://www.audiokinetic.com/en/blog/loudness-processing-best-practices-chapter-2-loudness-dynamics-and-how-to-process-them/),
  [iZotope masking](https://www.izotope.com/community/blog/unmasking-your-mix-with-neutron)
  and [EBU R 128](https://tech.ebu.ch/publications/r128): sound-envelope,
  priority and measurement concepts, not claims of available DSP or universal
  loudness targets. Source licensing still governs any future direct adaptation.

Behavioral cases and the independent evaluation contract live under
`agents/tests/`. Run `uv run --with pytest python -m pytest agents/tests -q` for structural
checks; fresh-context use and actual-media quality need separate evidence.

## Motion vocabulary

`motion-vocabulary` gives every motion one shared name with Japanese aliases.
`SKILL.md` routes each authoring decision to a names file
(`references/<area>.md`: Feel, For, Looks like, The tell) and to how the entry
is built in a rendered video (`references/video/<area>.md`) and on a real web
page (`references/web/<area>.md`: trigger, build, reduced-motion form). Any CLI
building a video or a front end uses the same names.

Names and video builds stay descriptive: no numeric defaults, avoid-lists or
scores (`hermes/docs/decisions/storyboard-vocabulary-rule-free.md`). Web builds
carry typical values and reduced-motion forms, because a shipped page needs
them; a project's own motion tokens still win. Names were
adopted from the motion-reference.takayustudio.jp catalogue and a scroll-motion
cheat sheet posted on X; every description is independently written.
`hermes/scripts/audit-motion-vocabulary.py` checks shape, routing, sizes,
references and tells, and with `--source` flags wording shared with a
third-party source.

## Code hygiene

`code-hygiene` is the house standard for tidying code without changing its
behavior, and for writing code that will not need it: reuse existing types
before declaring new ones, give magic values one home, move declaration
comments into the language's doc-comment form (converting only, never adding),
and split a file only where its parts answer to different owners. `SKILL.md`
holds the shared principles, the behavior invariants (including edits that
look like comments or typing but are read at runtime, and files that tools
find by name or glob), a baseline check before the first edit, and three
tiers for file changes (A: inside a file or a new sibling file, done; B:
crossing directories, renames, merges, barrels, proposed only; C: paths that
are behavior, such as routing trees and entry points, never touched). The
language detail lives in `references/` (`js-ts.md`, `python.md`, `css.md`,
`shell.md`), read only for the languages in scope; `structure.md` holds where
code belongs and what a tier B proposal contains, read for any split, merge
or move. A repository's own instructions and linter configuration always
win.

In OpenCode the `refactorer` subagent applies it to the files a caller
scopes, and `worker` / `worker-deep` write new code to it.

## Third-party skills

Third-party skills are never committed; they are restored from their source.
Desktop apps distribute their own (tldraw Desktop writes `tldraw-offline`
into `~/.agents/skills`, `~/.codex/skills` and `~/.claude/skills` on launch,
replacing any link at that name with a real directory); `install.sh` leaves
those real entries alone. The HyperFrames set is reinstalled with the
HyperFrames CLI (`npm i -g hyperframes`):

```sh
hyperframes skills          # install the full set into every supported CLI
hyperframes skills update   # update installed skills, drop unpublished ones
```

Note that the global `~/.agents/.skill-lock.json` written by the `skills` CLI
records installs but has no restore command — it cannot be used to rebuild
the mutable root on a fresh machine.
