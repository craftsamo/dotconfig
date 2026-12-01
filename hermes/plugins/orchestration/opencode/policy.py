"""Session policy and repository guards. Pure functions plus read-only git.

OpenCode appends a session's rules after global and agent rules (last match wins)
and every subagent session copies its parent's ruleset. So the ruleset built here
holds only denies, asks and narrow allows, with one deliberate exception: a write
run allows edits in its worktree (see `rules`). Any other broad allow would reopen
what a subagent's own posture denies.

V2 wildcards match whole values and `*` crosses `/`, so `**/.env` misses a
root-level `.env`; secrets are spelled `*.env`.
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path
import re
import subprocess

SECRET_READS = ("*.env", "*.env.*", "*.envrc", "*.pem", "*.key", "*.npmrc", "*.netrc", "*.ssh/*")
SAMPLE_READS = ("*.env.example", "*.env.sample")
# A repository's own config and hooks: a remote, an alias or a hook written there
# redirects pushes or runs code at the next git command (`git_home_edits` adds the
# person's global ones).
GIT_DIR_EDITS = (".git/*", "*/.git/*")
# A read-only run never hands work to an agent that can edit.
READ_ONLY_DENY_SUBAGENTS = ("worker", "worker-deep", "refactorer", "general")

# OpenCode checks each simple command as written: an environment prefix, a
# wrapper (`env`, `sh -c '…'`, `xargs`), options before the subcommand, tabs,
# line continuations and quotes all stay in the text a rule matches. Rules that
# must hold however a command is spelled are built here, with anything allowed
# before the program:
# - `contains` for git, whose options may sit anywhere: each word may follow any
#   whitespace after any text, so a command merely quoting those words (a grep,
#   a message) is caught too;
# - `command` for gh, whose words must be adjacent (`-R`/`--repo` aside), so a
#   PR title saying "merge" is not.
_SEPARATORS = (" ", "\t", "\n")
_QUOTES = ("'", '"')


def _ends(patterns, open_end, separators):
    if open_end:
        return tuple(f"{p}*" for p in patterns)
    # A shell pattern's trailing ` *` is optional, so it also covers the bare end;
    # a quote ends the word inside a wrapper (`sh -c 'git push'`).
    return tuple(f"{p}{sep}*" for p in patterns for sep in separators + _QUOTES)


def contains(program, *words, open_end=False, quotes=False):
    """`program` followed, in order and anywhere after it, by each of `words` as a
    whole word (`open_end`: the last one as a prefix, `--force` in `--force-x`;
    `quotes`: the last one also right after a quote, as in `'--force'`)."""
    patterns = [f"*{program}"]
    for index, word in enumerate(words):
        last = index == len(words) - 1
        leads = _SEPARATORS + (_QUOTES if quotes and last else ())
        patterns = [f"{p}*{lead}{word}" for p in patterns for lead in leads]
    return _ends(patterns, open_end, (" ", "\t"))


# `program` as a whole word: the command's start, or after a space, a path or a
# quote (`env X=1 gh`, `/opt/homebrew/bin/gh`, `sh -c 'gh …'`), so "through api"
# is not `gh api`. Between its words any one character (`?`: a space, a tab or a
# quote); its subcommands are fixed words, so a letter there makes no real command.
_COMMAND_LEADS = ("", "* ", "*/", "*'", '*"')


def command(program, *words):
    """`program` and its subcommand `words`, adjacent, or with a `-R`/`--repo`
    flag between the first two (its value attached or not: `-Ro/r`)."""
    gaps = ("?", " -R*?", " --repo*?")
    patterns = [f"{lead}{program}?{words[0]}" for lead in _COMMAND_LEADS]
    for index, word in enumerate(words[1:]):
        patterns = [f"{p}{gap}{word}" for p in patterns for gap in (gaps if index == 0 else ("?",))]
    return _ends(patterns, False, (" ", "\t"))


def _all(*groups):
    return tuple(pattern for group in groups for pattern in group)


def git_home_edits():
    """The person's global git and gh config: aliases, remotes' rewrites and
    hooks written there reach every repository."""
    home = Path.home()
    config = Path(os.environ.get("XDG_CONFIG_HOME") or home / ".config")
    return (f"{home}/.gitconfig", f"{config}/git/*", f"{config}/gh/*")


# Writes that rewrite history, move branches or fetch and run packages come back to a
# write run's caller as permission requests. `pnpm exec` runs only what the project
# installed (it never downloads), so it is the person's agent rules' call like `pnpm run`.
WRITE_ASK_SHELL = (
    "git rebase *", "git reset *", "git checkout *", "git switch *", "git restore *",
    "git clean *", "git merge *", "git revert *", "git cherry-pick *",
    "git commit *--amend*", "git commit *--no-verify*",
    "npm exec *", "npm create *", "pnpm dlx *", "pnpm create *", "yarn dlx *",
    "yarn create *", "bun x *", "cargo install *", "go install *",
)
# A deployment, a publication, a secret or a remote resource reached through a project's
# own task runner (`nps deploy.web`, `wrangler secret put`, `wrangler d1 execute --remote`):
# routine commands are allowed by the person's agent rules, and these would ride along
# unless a write run asks for them by name. Best effort, like every shell rule here.
DEPLOY_ASK_SHELL = ("*deploy*", "*publish*", "*secret*", "*--remote*", "*--prod*")
# The same writes however spelled (`FOO=1 git commit`, `git --no-pager reset`):
# options before the subcommand slip past the prefix asks into the person's
# `git *` allow. A write run asks for them; a read-only run is denied them,
# since a read-only agent may deny them itself and an ask would reopen that.
# A push is not among them: it is denied outright (`PUSH_DENY_SHELL`).
GIT_WRITES = _all(*(contains("git", verb) for verb in (
    "rebase", "reset", "checkout", "switch", "restore", "clean", "merge", "revert", "cherry-pick",
    "commit")))
# Per-command configuration runs code or rewrites what a command does
# (`git -c core.fsmonitor=<cmd> status`, `-c alias.p=push`), and so does an
# exec path; a write run asks, a read-only run is denied.
GIT_CONFIG_ON_THE_FLY = _all(contains("git", "-c"), contains("git", "--exec-path", open_end=True))
# gh stack rebases, moves branches and force-pushes layers past the git rules,
# and takes flags before its subcommand, so a write run asks for all of it but
# viewing and a read-only run is denied it (an allow there would reopen what a
# subagent denies itself); merging or unstacking on GitHub is never allowed, and
# neither is any verb that pushes (`PUSH_DENY_SHELL`).
STACK_ALL = "gh stack *"
STACK_READS = ("gh stack view *",)
# A push leaves the machine only through `git_push_send`, which the caller approves
# `once` against the `git_push_read` preview the build reported: branches, commits
# and leases are checked there. A shell push would carry nothing the caller can
# check, so every run is denied it however spelled (an option, an environment
# prefix or a wrapper before the subcommand, a lease, a refspec), and `gh stack`'s
# verbs that push (`push`, `submit`, `sync`) the same. Placed in `HARD_DENY_SHELL`,
# after every ask and allow, so nothing later reopens it.
PUSH_DENY_SHELL = _all(
    contains("git", "push", quotes=True),
    *(command("gh", "stack", verb) for verb in ("push", "submit", "sync")),
)
ISSUE_WRITES = _all(*(command("gh", "issue", verb) for verb in ("create", "edit", "comment", "reopen")))
# A branch switch like `git checkout`: `gh pr checkout`, and the person's own gh
# aliases, which may expand to anything (`rules(gh_aliases=…)`).
GH_BRANCH_MOVES = command("gh", "pr", "checkout")
# `git diff/log/show --output=<file>` writes a file.
READ_ONLY_DENY_SHELL = contains("git", "--output", open_end=True)
# `gh` has no dedicated Dependabot subcommand, so `resolve-dependabot-alerts`
# reads alerts through `gh api`. These narrow GET spellings are placed before
# `HARD_DENY_SHELL` (which drops its `gh api` entry into `GH_API_DENY` right
# before them), so every other hard deny (`gh pr merge`, `git push --force`, …)
# still comes after them and wins on a compound command, while `GH_API_WRITE_SPELLED`
# denies any method/body flag, header/host override or traversal on `gh api`.
GH_API_DENY = command("gh", "api")
DEPENDABOT_ALERT_READS = (
    "gh api /repos/*/*/dependabot/alerts*",
    "gh api repos/*/*/dependabot/alerts*",
    'gh api "/repos/*/*/dependabot/alerts*"*',
    'gh api "repos/*/*/dependabot/alerts*"*',
    "gh api '/repos/*/*/dependabot/alerts*'*",
    "gh api 'repos/*/*/dependabot/alerts*'*",
    "gh api --paginate /repos/*/*/dependabot/alerts*",
    "gh api --paginate repos/*/*/dependabot/alerts*",
    'gh api --paginate "/repos/*/*/dependabot/alerts*"*',
    'gh api --paginate "repos/*/*/dependabot/alerts*"*',
    "gh api --paginate '/repos/*/*/dependabot/alerts*'*",
    "gh api --paginate 'repos/*/*/dependabot/alerts*'*",
)
GH_API_WRITE_SPELLED = tuple(
    f"{lead}gh?api*{flag}*" for lead in _COMMAND_LEADS
    for flag in (" -X", "\t-X", " --method", "\t--method", " -f", "\t-f", " -F", "\t-F",
                 " --field", "\t--field", " --raw-field", "\t--raw-field", " --input", "\t--input",
                 " -H", "\t-H", " --header", "\t--header", " --hostname", "\t--hostname", "..", "%2e", "%2E",
                 ";", "&&", "||", "\n", "`", "$(")
)
# Never, for any policy or subagent: the caller cannot approve these either.
HARD_DENY_SHELL = _all(
    # GitHub writes no run makes.
    command("gh", "pr", "merge"), command("gh", "stack", "merge"), command("gh", "stack", "unstack"),
    *(command("gh", "repo", verb) for verb in ("create", "delete", "edit", "rename", "archive", "sync")),
    command("gh", "project"), command("gh", "auth"), command("gh", "secret"),
    command("gh", "issue", "delete"), command("gh", "issue", "close"),
    # An alias or an extension runs any command past these rules.
    *(command("gh", "alias", verb) for verb in ("set", "import", "delete")),
    command("gh", "extension"), command("gh", "extensions"), command("gh", "ext"),
    # Workspace flags come before the verb (`pnpm -r publish`, `yarn npm publish`).
    *(contains(tool, "publish") for tool in ("npm", "pnpm", "yarn", "bun")),
    # Configuration and remotes redirect what an approved push does, so does
    # configuring a push on the fly, and send-pack pushes without the word.
    contains("git", "config"), contains("git", "send-pack"),
    *(contains("git", "remote", verb) for verb in ("add", "set-url", "rename", "remove", "rm", "set-branches")),
    contains("git", "-c", "push"), contains("git", "-c", "alias.", open_end=True),
    contains("git", "--config-env", open_end=True), ("*GIT_CONFIG_*git*",),
    # Every push, forced or leased, and the gh stack verbs that push.
    PUSH_DENY_SHELL,
    contains("git", "reset", "--hard", open_end=True),
    *(contains("git", "clean", flag, open_end=True)
      for flag in ("-f", "-df", "-xf", "-Xf", "-qf", "-dxf", "-xdf", "-Xdf", "-qdf", "-dqf", "--force")),
)


# Writes that OpenCode tools perform past the shell rules. A run never makes or
# removes worktrees itself (`workspace` does), so every run is denied the worktree
# tools. A read-only run never stages, commits, rebases, pushes or runs a command at
# each commit: it is denied the whole `git_*` action and reopens only the named
# reads (`GIT_TOOLS_READS`; git_push_read only previews a push). A write run's
# git_commit_amend and git_rebase_* stay open: they refuse by themselves to rewrite
# the default branch, shared or protected commits, and what they rewrote leaves the
# machine only through a push. git_push_send is that push: it sends exactly what
# git_push_read previewed, and asks the caller, who approves it `once` against the
# preview the build reported (a shell push is denied, `PUSH_DENY_SHELL`).
# git_commit_verify runs a command at each commit and asks the same way. Both ask
# through the person's global rules: a write run states no session rule for the
# git tools, since an ask would come after, and reopen, the deny a read-only
# subagent sets itself.
TOOL_DENY = ("git_worktree_add", "git_worktree_remove")
# git-tools (`@craftsamo/git-tools`): the same pattern as github-tools below. Each read is
# named, never a `git_*_read` glob, so a write a later release adds stays denied even if
# it is named `…_read`.
GIT_TOOLS_DENY = "git_*"
GIT_TOOLS_READS = ("git_repo_read", "git_commit_read", "git_rebase_read", "git_worktree_read", "git_push_read")
# The person's own messaging accounts, reads included: a run is commissioned by the
# Assistant, whose access to them goes through its own plugin and cards, and a run's
# asks reach only the caller, who could approve a send there with no card at all.
# Denying the whole action also hides the tools from the run.
MESSAGING_DENY_TOOLS = ("signal_*", "telegram_*", "discord_*", "whatsapp_*")
# cloudflare-tools (`@craftsamo/cloudflare-tools`) works on the person's own Cloudflare
# accounts, reads included, for the same reason: the Assistant changes them on its own
# cards, and a run's ask would reach only the caller.
CLOUDFLARE_DENY_TOOLS = ("cloudflare_*",)
# x-tools (`@craftsamo/x-tools`) reads X through the person's reading account, whose
# hourly and daily caps the Assistant, Marketer and Searcher share, and saves media on an
# ask that would reach only the caller. Its tools are named so that `x_*` would also
# deny OpenCode's own `x_search`, which a run keeps.
X_DENY_TOOLS = ("x_*_read", "x_media_download", "x_grant_*")
# google-tools (`@craftsamo/google-tools`) works on the person's own Google account (mail,
# spreadsheets, Drive, Cloud Run, YouTube), reads included, for the same reason as the messaging
# accounts: the Assistant reaches it on its own cards, and a run's ask would reach only the caller.
GOOGLE_DENY_TOOLS = ("google_*",)
# github-tools (`@craftsamo/github-tools`): every run reads GitHub with its github_*_read tools;
# its writes are the Assistant's, on its own cards, so they are denied by the whole action. A
# write run keeps three, asking the caller: a PR's labels, assignees, reviewers and milestone
# (github_pr_edit), approved only while the call carries nothing but those
# (pr_edit_beyond_metadata); opening its PR (github_pr_create) and linking its native stack
# (github_stack_link), which the caller approves `once` only after checking the push against
# git_push_read's preview and the PR's title and body, and never with a board
# (pr_create_beyond_pr). The reads' allows are the ruleset's
# only allows beyond paths: they follow the deny of the whole action and name each read, so they
# reopen only those reads and a write a later release adds stays denied, even one named `…_read`.
# Being session rules, which come after an agent's own, they also reopen these reads for a subagent
# that denies `*` itself; accepted, since they only read through the person's own `gh` login. The
# asks reach a subagent the same way, so they are approvable only when the run's own session raised
# them (pr_ask_from_child): a subagent's is rejected.
GITHUB_TOOLS_DENY = "github_*"
GITHUB_TOOLS_READS = (
    "github_issue_read", "github_pr_read", "github_stack_read", "github_project_read", "github_repo_read",
    "github_label_read", "github_milestone_read", "github_ruleset_read", "github_release_read",
    "github_workflow_read", "github_run_read",
)
RUN_GITHUB_TOOLS_ASKS = ("github_pr_edit", "github_pr_create", "github_stack_link")
PR_METADATA_ARGS = frozenset({
    "pr", "repo", "add_labels", "remove_labels", "add_assignees", "remove_assignees",
    "add_reviewers", "remove_reviewers", "milestone", "remove_milestone",
})
PR_CREATE_BOARD_ARGS = frozenset({"project", "fields"})


def github_write(action):
    """Whether a permission action writes GitHub Issues, the board or anything else past
    opening a PR, linking its stack and its metadata: a `github_*` tool that is neither a read
    nor one of the asks a write run keeps. The caller may reject one, never approve it."""
    return isinstance(action, str) and (
        matches(GITHUB_TOOLS_DENY, action) and action not in GITHUB_TOOLS_READS
        and action not in RUN_GITHUB_TOOLS_ASKS)


def pr_ask_from_child(item, sid):
    """Whether a pending permission request is one of a write run's PR asks (`RUN_GITHUB_TOOLS_ASKS`)
    that the run's own session `sid` did not raise: a subagent copies the ruleset, so a read-only
    one that denies `github_*` itself would get the ask. Fails closed on a missing session id.
    The caller may reject it, never approve it."""
    return item.get("action") in RUN_GITHUB_TOOLS_ASKS and item.get("session_id") != sid


def pr_edit_beyond_metadata(item):
    """Whether a pending permission request is a `github_pr_edit` that carries more than a
    PR's labels, assignees, reviewers and milestone (a title, body, base, closing issues or
    attachments), or whose arguments cannot be read. The caller may reject it, never approve it."""
    if item.get("action") != "github_pr_edit":
        return False
    metadata = item.get("metadata")
    arguments = metadata.get("arguments") if isinstance(metadata, dict) else None
    return not isinstance(arguments, dict) or any(
        name not in PR_METADATA_ARGS and value is not None for name, value in arguments.items())


def pr_create_beyond_pr(item):
    """Whether a pending permission request is a `github_pr_create` that also puts the PR on
    a board (a project or its fields), or whose arguments cannot be read: a board write is
    the Assistant's. The caller may reject it, never approve it."""
    if item.get("action") != "github_pr_create":
        return False
    metadata = item.get("metadata")
    arguments = metadata.get("arguments") if isinstance(metadata, dict) else None
    return not isinstance(arguments, dict) or any(
        arguments.get(name) is not None for name in PR_CREATE_BOARD_ARGS)


def rule(action, resource, effect):
    return {"action": action, "resource": resource, "effect": effect}


def directories(tmp):
    """OpenCode's own scratch dirs, and the read-only config/skill dirs the person's
    global config opens. A session-level `external_directory: *` would shadow
    OpenCode's defaults for them, so they are re-allowed after it."""
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "opencode"
    config = Path(os.environ.get("XDG_CONFIG_HOME") or Path.home() / ".config") / "opencode"
    scratch = [f"{data}/tool-output/*", f"{data}/shell/*/*"]
    for path in {tmp, str(Path(tmp).resolve())} if tmp else ():
        scratch.append(f"{path}/*")
    readable = [f"{config}/*", f"{Path.home()}/.agents/skills/*", f"{Path.home()}/.claude/skills/*"]
    return scratch, readable


def references():
    """OpenCode's read-only clones of a project's references (an upstream starter):
    reading them is how a run compares the project with where it came from. Opened
    before the person's own outside-path denies, which still win, and never editable."""
    data = Path(os.environ.get("XDG_DATA_HOME") or Path.home() / ".local/share") / "opencode"
    return [f"{data}/repos/*"]


def output_dir(value):
    """The caller's output directory for a run's reports and screenshots: an existing
    directory inside a Workspaces draft (`.agent/`), never the repository, and spelled
    without wildcards so its rule cannot widen."""
    if value is None:
        return None
    if not isinstance(value, str) or not Path(value).is_absolute() or any(c in value for c in "*?"):
        raise ValueError("output_dir must be an absolute path without wildcards")
    path = Path(value).resolve()
    if not path.is_dir():
        raise ValueError("output_dir must be an existing directory; create it first")
    if ".agent" not in path.parts[:-1] and path.name != ".agent":
        raise ValueError("output_dir must lie inside a draft directory (.agent/)")
    if path.name == ".agent":
        raise ValueError("output_dir must be a job directory below .agent/, not .agent/ itself")
    return str(path)


def gh_aliases():
    """The person's gh alias names (`gh alias list`), each of which a run's ruleset
    asks for; none when gh is missing or has no aliases."""
    # A minimal environment: this process holds the gateway's secrets.
    env = {name: os.environ[name] for name in ("HOME", "PATH", "XDG_CONFIG_HOME", "GH_CONFIG_DIR")
           if name in os.environ}
    try:
        res = subprocess.run(["gh", "alias", "list"], capture_output=True, text=True, timeout=15, env=env)
    except (OSError, subprocess.SubprocessError):
        return ()
    if res.returncode:
        return ()
    names = (line.split(":", 1)[0].strip() for line in res.stdout.splitlines() if ":" in line)
    return tuple(sorted({name for name in names if re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", name)}))


def spellings(paths):
    """Each path as given and as resolved: OpenCode matches the lexical path."""
    out = []
    for path in paths:
        for spelling in (str(path), str(Path(path).resolve())):
            if spelling not in out:
                out.append(spelling)
    return out


def rules(policy, issue_approval, protected, *, tmp=None, person_denies=(), output=None, branch=None,
          gh_aliases=(), read_roots=()):
    """The session ruleset for one run, ordered broad to narrow under last-match
    evaluation. Its caller-chosen allows are the output directory and, in a
    read-only run, the configured `read_roots` (source checkouts), which the
    person's own outside-path denies still override. Every shell push is denied
    (`PUSH_DENY_SHELL`), so the run's `protected` branches and `branch` need no
    rule of their own and are not read; each of `gh_aliases` asks like a branch
    switch. Every GitHub write is denied
    (`GITHUB_TOOLS_DENY`) except a write run's `RUN_GITHUB_TOOLS_ASKS`,
    which ask."""
    person = [d for d in person_denies if d.get("effect") == "deny"]
    scratch, readable = directories(tmp)
    out = [rule("external_directory", "*", "ask")]
    if output:
        out += [rule("external_directory", output, "allow"), rule("external_directory", f"{output}/*", "allow")]
    if policy == "read-only":
        # Never in a write run: the shell's working directory is checked under the same
        # action, so a read root would let an allowed command (`pnpm run …`) run inside
        # the live checkout or another worktree without asking, and an outside edit is
        # gated by this ask alone (a write run allows `edit *`).
        for root in spellings(read_roots):
            out += [rule("external_directory", root, "allow"), rule("external_directory", f"{root}/*", "allow")]
    out += [rule("external_directory", path, "allow") for path in references()]
    # The person's own outside-path denies stay denies, not asks the caller could approve.
    out += [rule("external_directory", d["resource"], "deny") for d in person
            if d.get("action") == "external_directory"]
    out += [rule("external_directory", path, "allow") for path in scratch + readable]
    if policy == "write":
        # The one broad allow: edits inside the worktree (a path outside it is a separate,
        # asking `external_directory` request). Without it every edit would be a round trip
        # to the caller, as OpenCode's own build mode asks a person each time. The cost is
        # that a subagent which denies itself edits (explore) loses that denial for this
        # run. It comes before every edit deny below, which therefore still win.
        out.append(rule("edit", "*", "allow"))
    out += [rule("edit", path, "deny") for path in readable]
    out += [rule("read", pattern, "deny") for pattern in SECRET_READS]
    out += [rule("read", pattern, "allow") for pattern in SAMPLE_READS]
    out += [rule("edit", pattern, "deny") for pattern in SECRET_READS]
    out += [rule("edit", pattern, "allow") for pattern in SAMPLE_READS]
    # After the sample-file allows, so a reference clone's `.env.example` stays read-only too.
    out += [rule("edit", pattern, "deny") for pattern in GIT_DIR_EDITS + git_home_edits() + tuple(references())]
    branch_moves = GH_BRANCH_MOVES + tuple(f"gh {name} *" for name in gh_aliases)
    risky_git = GIT_WRITES + GIT_CONFIG_ON_THE_FLY + branch_moves
    if policy == "read-only":
        out.append(rule("edit", "*", "deny"))
        if output:
            # A read-only run may still write its report into the output directory,
            # never a secret-looking file there.
            out += [rule("edit", output, "allow"), rule("edit", f"{output}/*", "allow")]
            out += [rule("edit", pattern, "deny") for pattern in SECRET_READS]
        out += [rule("shell", pattern, "deny")
                for pattern in READ_ONLY_DENY_SHELL + ISSUE_WRITES + (STACK_ALL,) + risky_git]
        out += [rule("subagent", name, "deny") for name in READ_ONLY_DENY_SUBAGENTS]
        out.append(rule(GIT_TOOLS_DENY, "*", "deny"))
        out += [rule(name, "*", "allow") for name in GIT_TOOLS_READS]
    else:
        out += [rule("shell", pattern, "ask") for pattern in WRITE_ASK_SHELL + DEPLOY_ASK_SHELL + (STACK_ALL,)]
        out += [rule("shell", pattern, "allow") for pattern in STACK_READS]
        out += [rule("shell", pattern, "ask") for pattern in risky_git]
        if not issue_approval:
            out += [rule("shell", pattern, "ask") for pattern in ISSUE_WRITES]
    out += [rule("shell", pattern, "deny") for pattern in GH_API_DENY]
    out += [rule("shell", pattern, "allow") for pattern in DEPENDABOT_ALERT_READS]
    out += [rule("shell", pattern, "deny") for pattern in GH_API_WRITE_SPELLED]
    out += [rule("shell", pattern, "deny") for pattern in HARD_DENY_SHELL]
    out += [rule(name, "*", "deny") for name in (TOOL_DENY + MESSAGING_DENY_TOOLS + CLOUDFLARE_DENY_TOOLS
                                                 + X_DENY_TOOLS + GOOGLE_DENY_TOOLS)]
    out += [rule(GITHUB_TOOLS_DENY, "*", "deny")]
    out += [rule(name, "*", "allow") for name in GITHUB_TOOLS_READS]
    if policy == "write":
        out += [rule(name, "*", "ask") for name in RUN_GITHUB_TOOLS_ASKS]
    # A person's own denies are re-stated last, so an agent's broad allow (build's
    # `shell: *`) never reopens `sudo` or `secret get`. Their `external_directory`
    # denies went in above the scratch-dir allows instead.
    out += [rule(d["action"], d["resource"], "deny") for d in person if d.get("action") != "external_directory"]
    return out


def matches(pattern, value, shell=False):
    """OpenCode's wildcard: `*` any run of characters, `?` one, and a shell
    pattern's trailing ` *` optional (`git push *` also matches `git push`)."""
    optional = shell and pattern.endswith(" *")
    body = pattern[:-2] if optional else pattern
    regex = "".join(".*" if c == "*" else "." if c == "?" else re.escape(c) for c in body)
    return re.fullmatch(regex + ("( .*)?" if optional else ""), value, re.S) is not None


def decide(ruleset, action, resource):
    """OpenCode's evaluation: the last rule whose action and resource match wins;
    with none, ask."""
    effect = "ask"
    for item in ruleset:
        if matches(item["action"], action) and matches(item["resource"], resource, action == "shell"):
            effect = item["effect"]
    return effect


# --------------------------------------------------------------------------
# Repository guards


PROTECTED_BRANCHES = ("main", "master")


def live_checkout():
    """The checkout `~/.hermes` links into: a branch there is live for anything Hermes reads.
    This plugin is loaded through one of those links, so its own real path names the
    checkout (<repo>/hermes/plugins/orchestration/opencode/policy.py), wherever it lives."""
    return str(Path(__file__).resolve().parents[4])


def git(directory, *args):
    proc = subprocess.run(["git", "-C", str(directory), *args], capture_output=True, text=True, timeout=15)
    if proc.returncode:
        raise ValueError("Cannot establish the requested Git worktree state")
    return proc.stdout.strip()


def worktree(value):
    if not isinstance(value, str) or not Path(value).is_absolute():
        raise ValueError("directory must be an absolute Git worktree path")
    directory = Path(value).resolve(strict=True)
    if directory != Path(git(directory, "rev-parse", "--show-toplevel")).resolve():
        raise ValueError("Use the worktree root, not a subdirectory")
    return str(directory)


def branch(directory, writing):
    """(branch name, protected branch names) of the worktree. A write run needs a named
    task branch that is not the default branch, local or remote."""
    if writing and same_dir(directory, live_checkout()):
        raise ValueError("A write run never edits the live Hermes configuration checkout: its links "
                         "make every change effective at once; give the session a task worktree with "
                         "opencode_session workspace first")
    protected = set(PROTECTED_BRANCHES)
    symbolic = subprocess.run(["git", "-C", directory, "symbolic-ref", "--quiet", "--short", "HEAD"],
                              capture_output=True, text=True, timeout=15)
    if symbolic.returncode:
        if writing or symbolic.returncode != 1:
            raise ValueError("A write run requires a named task branch; Git branch identity is unavailable")
        return "detached:" + git(directory, "rev-parse", "--verify", "HEAD"), protected
    name = symbolic.stdout.strip()
    remote = subprocess.run(["git", "-C", directory, "symbolic-ref", "--quiet", "--short",
                             "refs/remotes/origin/HEAD"], capture_output=True, text=True, timeout=15)
    if not remote.returncode:
        protected.add(remote.stdout.strip().removeprefix("origin/"))
    if writing and "origin" in git(directory, "remote").splitlines():
        # Local origin/HEAD can be absent or stale after the host changes its
        # default branch. Resolve the remote's symbolic HEAD before any write.
        head = subprocess.run(["git", "-C", directory, "ls-remote", "--symref", "origin", "HEAD"],
                              env={**os.environ, "GIT_TERMINAL_PROMPT": "0"}, capture_output=True,
                              text=True, timeout=20)
        match = re.search(r"^ref: refs/heads/(.+)\s+HEAD$", head.stdout, re.MULTILINE)
        if head.returncode or not match:
            raise ValueError("Remote default branch could not be verified; no write run launched")
        protected.add(match.group(1))
    if writing and name in protected:
        raise ValueError("A write run requires a separate task branch/worktree, never the default branch")
    return name, protected


def common_dir(directory):
    """The repository a worktree belongs to: its real git common directory, shared by
    the main checkout and every linked worktree."""
    raw = git(directory, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return str(Path(raw).resolve())


def default_ref(directory):
    """`origin/<default branch>` as far as the last fetch knows, else None."""
    candidates = []
    symbolic = subprocess.run(["git", "-C", directory, "symbolic-ref", "--quiet", "--short",
                               "refs/remotes/origin/HEAD"], capture_output=True, text=True, timeout=15)
    if not symbolic.returncode:
        candidates.append(symbolic.stdout.strip())
    candidates += ["origin/main", "origin/master"]
    for ref in candidates:
        found = subprocess.run(["git", "-C", directory, "rev-parse", "--verify", "--quiet", ref + "^{commit}"],
                               capture_output=True, text=True, timeout=15)
        if not found.returncode:
            return ref
    return None


def same_dir(a, b):
    with contextlib.suppress(OSError, TypeError):
        return os.path.realpath(a) == os.path.realpath(b)
    return False
