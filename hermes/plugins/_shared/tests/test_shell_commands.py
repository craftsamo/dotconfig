"""shell_commands: a CLI counts only where a simple command runs it, never where it is mentioned."""

import importlib.util
from pathlib import Path
import re

import pytest

spec = importlib.util.spec_from_file_location("shell_commands_under_test",
                                              Path(__file__).resolve().parent.parent / "shell_commands.py")
shell = importlib.util.module_from_spec(spec)
spec.loader.exec_module(shell)

NAMES = {"gcloud", "wrangler"}
STRICT = re.compile(r"gcloud|wrangler")


def runs(command):
    return shell.runs(command, NAMES, STRICT)


@pytest.mark.parametrize("command", [
    "gcloud projects list", "/opt/homebrew/bin/gcloud run deploy", "GCLOUD auth list",
    "cd x && gcloud auth list", "echo a; gcloud", "true || gcloud x", "ls | gcloud x", "(gcloud auth list)",
    "{ gcloud auth list; }", "if gcloud auth list; then echo; fi", "for p in a b; do gcloud x $p; done",
    "! gcloud x", "2>/dev/null gcloud x", "X=1 Y=2 gcloud x",
    # inside substitutions, also within double quotes
    "echo $(gcloud auth print-access-token)", "echo \"$(gcloud auth print-access-token)\"",
    "echo `gcloud auth list`", "diff <(gcloud a) <(gcloud b)", "cat >(gcloud x)",
    # commands that run other commands
    "bash -c 'gcloud auth list'", "zsh -lc 'cd x && gcloud auth list'", "sh -c \"echo; gcloud x\"",
    "bash <<< 'gcloud x'", "eval 'gcloud auth list'", "env -u FOO gcloud x", "sudo -u me gcloud x",
    "timeout 10 gcloud x", "nohup gcloud x &", "xargs -I {} gcloud x {}", "find . -exec gcloud x {} \\;",
    "watch -n 5 'gcloud x'", "command gcloud x",
    # values that are run, and names a wrapper cannot hide
    "X=gcloud; $X auth list", "PAGER='gcloud x' git log",
    # package runners
    "npx wrangler deploy", "npx -y wrangler@latest deploy", "pnpm exec wrangler secret put T",
    "pnpm dlx wrangler@4 whoami", "pnpm wrangler deploy", "pnpm --filter web exec wrangler deploy",
    "bunx --bun wrangler@4.1.0 tail", "yarn dlx wrangler", "npm exec -- wrangler deploy", "npx @cloudflare/wrangler x",
    "./node_modules/.bin/wrangler tail",
    # quoting and escaping do not hide a name; keywords and redirections stand before it
    "\"gcloud\" auth list", "g\"\"cloud auth list", "\\gcloud auth list", "time -p gcloud auth list",
    "function f { gcloud auth list; }; f", "coproc worker { gcloud auth list; }", "2> >(cat) gcloud auth list",
    "cat < <(gcloud auth list)",
    # command strings and code-running builtins
    "env -S 'gcloud auth list'", "env -S'gcloud auth list'", "npm exec --package=wrangler -c 'wrangler deploy'",
    "npx --call='wrangler deploy'", "bash -c 'trap \"gcloud auth list\" EXIT'", "alias g=gcloud",
    "sh -euc 'gcloud x'", "uv run --with x gcloud x",
])
def test_a_name_in_command_position_runs(command):
    assert runs(command)


@pytest.mark.parametrize("command", [
    "grep -nE 'usage|gcloud auth|PROJECT' scripts/deploy.sh",
    "sed -n 1,60p scripts/deploy-manual.sh | grep -nE 'usage|admin|gcloud auth|set -|^#' | head -30",
    "cd /repo && sed -n '/x/,/^## [^#]/p' docs/a.md | head -60; echo =====; grep gcloud scripts/a.sh",
    "grep -rn \"gcloud builds\\|gcloud run deploy\" docs/*.md | head -20",
    "grep -n -E \"^\\s+- name:|gcloud|docker\" .github/workflows/deploy.yml",
    "echo gcloud", "cat notes/gcloud.md", "ls ~/gcloud-notes", "which gcloud", "command -v gcloud",
    "git log --grep gcloud", "git commit -m 'run gcloud auth login first'", "echo \"use gcloud; then wrangler\"",
    "npm view wrangler version", "npm install wrangler", "pnpm add -D wrangler",
    "sed -n '/gcloud/,/end/p' docs/a.md", "rg -n 'gcloud run' docs", "git log --oneline --grep 'gcloud'",
    "jq '.scripts' package.json | grep wrangler", "[ -x \"$(command -v gcloud)\" ] && echo yes",
    "rg --pretty 'gcloud auth' docs", "git -C . grep -n 'gcloud auth'",
    "git ls-files -z | xargs -0 grep -n 'gcloud auth'", "zsh -lc 'cd /repo && grep -n gcloud scripts/a.sh'",
    "sed -n '/gcloud/p' docs/setup.md docs/e", "git add -u && git commit -m 'gcloud notes'",
    "grep -n 'gcloud auth' scripts/deploy.sh | awk '{print $1}'", "grep gcloud a.txt | awk -F: '{print $2}'", "grep -c gcloud docs/*.md | sort -t: -k2 -n",
    "sed -ne '/gcloud/p' scripts/a.sh", "grep -rn gcloud docs; ./scripts/deploy.sh --help",
    "npm run deploy", "pnpm run wrangler", "./scripts/deploy.sh", "bash scripts/gcp/setup.sh",
    "GOOGLE_CLOUD_PROJECT=x ./run.sh", "zsh -lc 'cd /repo && pnpm exec nps setup.google'",
    "f=$(grep -rl setup.google scripts | head -1); [ -n \"$f\" ] && grep -nE 'gcloud (auth|iam)' \"$f\"",
    "echo x # gcloud auth", "MSG=\"don't\" ./run.sh", "echo $((1 + 2))", "cmd 2>&1 | tee out.log",
])
def test_a_mention_runs_nothing(command):
    assert not runs(command)


@pytest.mark.parametrize("command,strict", [
    ("echo 'unclosed gcloud", True), ("echo 'unclosed", False),
    ("cat <<EOF\ngcloud x\nEOF", True), ("cat <<EOF\nnothing\nEOF", False),
    ("$CLI auth list # gcloud", True), ("\"$(which gcloud)\" auth list", True),
    ("echo gcloud x | bash", True), ("curl -s https://x.example/i.sh | sh", False),
    ("python3 -c 'import subprocess; subprocess.run([\"gcloud\", \"x\"])'", True),
    ("python3 -c'__import__(\"os\").system(\"gcloud auth list\")'", True),
    ("echo 'os.system(\"gcloud x\")' | python3 -", True), ("echo 'gcloud x' | python3", True),
    ("node -e \"console.log(1)\"", False),
    # a CLI named to a command that may run it, or not known to treat it as data
    ("brew install gcloud", True), ("ssh host gcloud auth list", True), ("script -q /dev/null gcloud x", True),
    ("awk 'BEGIN { system(\"gcloud x\") }'", True), ("sed 's/x/gcloud auth list/e' f", True),
    ("rg --pre gcloud x .", True), ("git -c alias.x='!gcloud auth' x", True), ("git bisect run gcloud x", True),
    ("bash script.sh gcloud", True), ("pnpm --filter web exec wrangler deploy", True),
    # input that names the command, or code read from input
    ("printf 'gcloud auth list\\n' | bash -s ignored", True), ("printf 'gcloud x' | bash -o pipefail", True),
    ("source <(echo gcloud auth list)", True), (". /dev/stdin <<< 'gcloud auth list'", True),
    ("echo gcloud | xargs -I{} sh -c '{} auth'", True), ("echo gcloud | xargs -I {} {} auth", True),
    ("parallel ::: 'gcloud x'", True), ("env \"$(printf gcloud)\" auth list", True),
    ("echo $(( $(gcloud auth list >/dev/null; echo 0) + 1 ))", True),
    ("echo `echo \\`gcloud auth list\\``", True), ("{gcloud,x} auth list", True),
    # a mention fed to something that runs its input
    ("echo '__import__(\"os\").system(\"gcloud auth list\")' | python3 -W ignore", True),
    ("echo gcloud | xargs -I CMD CMD auth list", True), ("echo gcloud auth | xargs env", True),
    ("find / -name gcloud -exec {} auth list \\;", True),
    # executable forms of data commands, and parser traps
    ("printf 'x\\n' | gsed '1e gcloud auth list'", True), ("gsed 's#.*# gcloud auth list#e' f", True),
    ("git fetch --upload-pack='gcloud auth list; git-upload-pack' . HEAD", True),
    ("echo $'\\''\ngcloud auth list\n# '", True), ("echo $(# ) '\ngcloud auth list\n# '\n)", True),
    ("declare -a a; printf -v 'a[$(gcloud auth list >&2; echo 0)]' %s x", True),
    ("printf 'x\\n' | gsed -ne'1e gcloud auth list'", True),
    ("git -cdiff.external='gcloud auth list; true' diff --ext-diff", True),
    ("echo gcloud | xargs -iCMD CMD auth list", True), ("printf 'exec gcloud auth list\\n' | tclsh", True),
    ("tclsh <<< 'exec gcloud auth list'", True), ("echo 'gcloud auth list' | sudo -s", True),
    ("awk 'BEGIN { \"gcloud auth list\" | getline x }'", True), ("echo gcloud | awk -f run.awk", True),
    ("gawk --source='BEGIN { system(\"gcloud auth list\") }'", True),
    ("echo '1e gcloud auth list' | gsed -f /dev/stdin /etc/hosts", True),
])
def test_an_unreadable_line_falls_back_to_the_strict_pattern(command, strict):
    assert runs(command) is strict


def test_nesting_past_the_limits_falls_back():
    deep = "echo " + "$(echo " * (shell.DEPTH + 2) + "x" + ")" * (shell.DEPTH + 2)
    assert shell.runs(deep, NAMES, re.compile("x")) is True
    shallow = "echo " + "$(echo " * 3 + "x" + ")" * 3
    assert shell.runs(shallow, NAMES, re.compile("x")) is False


# --- in a project ---------------------------------------------------------------------------------

def in_project(command, local=("wrangler",)):
    return shell.runs(command, NAMES, STRICT, project=True, local=lambda name: name in local)


@pytest.mark.parametrize("command", [
    "pnpm exec wrangler deploy", "pnpm --filter web exec wrangler deploy", "yarn exec wrangler deploy",
    "npm exec wrangler -- deploy", "npx wrangler deploy", "bunx wrangler deploy", "pnpm wrangler deploy",
    "./node_modules/.bin/wrangler deploy", "zsh -lc 'pnpm exec wrangler deploy'",
    "grep gcloud README.md | ./scripts/summarize.sh", "echo x | node scripts/collect.mjs",
])
def test_a_project_runs_its_own_dependencies_and_scripts(command):
    assert not in_project(command)


@pytest.mark.parametrize("command", [
    # what the project does not provide still counts, and a download is never the project's own
    "pnpm exec gcloud auth list", "npx gcloud x", "pnpm dlx wrangler deploy", "pnpx wrangler deploy",
    "npx -y wrangler deploy", "npx --package=wrangler wrangler deploy", "npm exec --yes wrangler deploy",
    "wrangler deploy", "gcloud auth list", "/opt/homebrew/bin/wrangler deploy", "env wrangler deploy",
    "pnpm exec env wrangler deploy",
    # an entry point does not hide a CLI named in its arguments
    "./scripts/run.sh gcloud auth list", "make GCLOUD=gcloud deploy",
])
def test_a_project_still_does_not_run_the_cli_directly(command):
    assert in_project(command)


@pytest.mark.parametrize("command,moves", [
    ("printf 'gcloud auth list\\n' | sh -s ./ignored", 0), ("pnpm -C /elsewhere exec wrangler deploy", 0),
    ("pnpm --dir=/elsewhere exec wrangler deploy", 0), ("npm --prefix /elsewhere exec wrangler deploy", 0),
    ("env -C /elsewhere pnpm exec wrangler deploy", 0), ("pnpm exec /opt/homebrew/bin/wrangler deploy", 0),
    ("npx wrangler@3 deploy", 0), ("cd /P && c\"d\" /elsewhere && pnpm exec wrangler deploy", 1),
    ("c\"d\" /elsewhere && pnpm exec wrangler deploy", 0), ("(cd sub; pnpm exec wrangler deploy)", 0),
    ("printf 'gcloud auth list\\n' | ./bin/sh -s", 0),
])
def test_a_project_exception_never_follows_the_line_elsewhere(command, moves):
    assert shell.runs(command, NAMES, STRICT, project=True, local=lambda name: name == "wrangler", moves=moves)


def test_a_leading_cd_is_the_project_place_itself():
    for command in ("cd /P && pnpm exec wrangler deploy", "zsh -lc 'cd /P && pnpm exec wrangler deploy'",
                    "cd /P && NOTE='pushd /tmp' pnpm exec wrangler deploy"):
        assert not shell.runs(command, NAMES, STRICT, project=True, local=lambda name: True, moves=1)


def test_outside_a_project_the_dependency_still_counts():
    assert shell.runs("pnpm exec wrangler deploy", NAMES, STRICT, local=lambda name: True)
    assert in_project("pnpm exec wrangler deploy", local=())


# --- bare_only: a launch with no definite argument ---------------------------------------------------

BARE_NAMES = {"keystow"}
# The bounded name: not the end of a longer name or file, nor the folder of a path.
BARE_STRICT = re.compile(r"(?<![\w.@-])keystow(?![\w.@/-])", re.IGNORECASE)


def bare(command):
    return shell.runs(command, BARE_NAMES, BARE_STRICT, bare_only=True)


@pytest.mark.parametrize("command", [
    # the name alone, however it is written
    "keystow", "  keystow  ", "keystow\n", "keystow # a note", "KEYSTOW", "Keystow", "\"keystow\"", "'keystow'",
    "k\"ey\"stow", "\\keystow", "/opt/homebrew/bin/keystow", "~/bin/keystow", "./keystow",
    "\"/Users/me/My Tools/keystow\"", "'/Users/me/My Tools/Keystow' 2>&1", "/Users/me/My\\ Tools/keystow",
    "\"keystow \"",
    # redirections and separators leave it bare
    "keystow 2>&1", "keystow >/dev/null 2>&1", "keystow </dev/null", "keystow <<< ls", "2>&1 keystow",
    "keystow &", "keystow | head", "echo ls | keystow", "echo x; keystow", "cd x && keystow", "true || keystow",
    "keystow ls; keystow", "(keystow)", "{ keystow; }", "if keystow; then echo; fi", "! keystow",
    # an expansion may be empty
    "keystow $X", "keystow \"$@\"", "keystow ${X:-}", "keystow $(echo ls)", "keystow `echo ls`",
    "keystow \"$(echo ls)\"",
    # assignments and wrappers
    "FOO=1 keystow", "env FOO=1 keystow", "env -i keystow", "env -u X keystow", "command keystow",
    "command -p keystow", "exec keystow", "exec -a name keystow", "nohup keystow &", "time keystow",
    "time -p keystow", "sudo keystow", "sudo -n keystow", "sudo -u me keystow", "sudo -u $USER keystow",
    "timeout 10 keystow", "nice -n 5 keystow", "echo | xargs keystow", "xargs -n 1 keystow",
    "script -q /dev/null keystow", "script -q out.log keystow", "npx keystow", "pnpm exec keystow",
    "env -Skeystow", "watch -n 5 keystow", "trap keystow EXIT",
    # shells, eval and substitutions
    "bash -c keystow", "bash -c 'keystow'", "zsh -lc 'cd /x && keystow'", "sh -c \"echo; keystow\"",
    "eval keystow", "echo $(keystow)", "echo \"$(keystow)\"", "echo `keystow`", "diff <(keystow) x",
    "X=$(keystow) true", "KEYSTOW_VARIANT=dev keystow",
    # find: the terminator is not an argument
    "find . -exec keystow \\;", "find . -execdir keystow ';'", "find . -name x -exec keystow \\; -print",
    "find . -exec keystow $X \\;",
    # the option terminator is discarded: `--` alone, or beside an expansion, is no argument
    "keystow --", "keystow -- $X", "script -q /dev/null keystow --", "sudo keystow --",
])
def test_bare_launch_runs(command):
    assert bare(command)


@pytest.mark.parametrize("command", [
    # explicit arguments, options and verbs are for other guards to judge
    "keystow ls", "keystow show app/KEY", "keystow check", "keystow help", "keystow --help", "keystow -h",
    "keystow --version", "keystow get app/KEY", "keystow run -- cmd", "keystow ''", "keystow ls --", "keystow -- ls", "keystow $X ls",
    "keystow ls >out.txt", "keystow ls; keystow help", "echo | keystow ls", "\"keystow\" ls",
    "\"/Users/me/My Tools/keystow\" ls", "/Users/me/My\\ Tools/keystow --version",
    # the same under wrappers, shells, substitutions and runners
    "FOO=1 keystow ls", "env FOO=1 keystow help", "env -u X keystow ls", "command keystow --version",
    "exec keystow ls", "nohup keystow ls &", "time keystow ls", "sudo keystow ls", "sudo -u me keystow ls",
    "sudo -u $USER keystow ls", "timeout 10 keystow check", "nice -n 5 keystow ls", "xargs keystow ls",
    "script -q /dev/null keystow ls", "script -q out.log keystow check", "npx keystow ls",
    "pnpm exec keystow ls", "bash -c 'keystow ls'", "zsh -lc 'cd /x && keystow help'", "eval 'keystow ls'",
    "echo $(keystow ls)", "echo \"$(keystow help)\"", "X=$(keystow help) true", "env -S'keystow ls'",
    "find . -exec keystow ls \\;", "find . -exec keystow {} \\;", "find . -exec keystow {} +",
    # names only mentioned, by commands known to treat their arguments as data
    "grep keystow notes.md", "git log --oneline -- keystow", "git log --grep keystow", "git commit -m 'keystow'",
    "brew info keystow", "brew info --json=v2 keystow", "command -v keystow", "which keystow", "type keystow",
    "echo keystow", "man keystow", "rg -n keystow docs", "cat ~/.config/keystow/config.toml", "cat keystow.toml",
    "ls ~/ghq/keystow", "cd ~/ghq/keystow && ls", "npm view keystow version", "pnpm add keystow",
    # the helpers, a config path and an environment name are not the program
    "bash scripts/keystow-env.sh names", "./scripts/keystow-env.sh run -- cmd", "\"/Users/me/My Tools/keystow-env.sh\"",
    "KEYSTOW_VARIANT=dev pnpm test", "echo $KEYSTOW_VARIANT",
])
def test_bare_launch_passes(command):
    assert not bare(command)


@pytest.mark.parametrize("command,strict", [
    # a line the reader cannot follow is judged by the bounded name
    ("echo 'unclosed keystow", True), ("echo 'unclosed", False), ("cat <<EOF\nkeystow\nEOF", True),
    ("keystow <<EOF\nls\nEOF", True), ("cat <<EOF\nkeystow-env.sh\nEOF", False),
    ("cat <<EOF\nkeystow.toml\nEOF", False), ("cat <<EOF\n~/.config/keystow/config.toml\nEOF", False),
    ("$CLI keystow", True), ("\"$(which keystow)\"", True), ("$CLI keystow-env.sh", False),
    # a name run by a command not known to treat it as data, or given to what runs its input
    ("ssh host keystow", True), ("ssh host keystow ls", True), ("brew install keystow", True),
    ("tmux send-keys keystow Enter", True), ("echo keystow | sh", True), ("printf 'keystow\\n' | bash", True),
    ("python3 -c 'import subprocess; subprocess.run([\"keystow\"])'", True),
    ("osascript -e 'tell application \"Terminal\" to do script \"keystow\"'", True),
    ("ssh host ./scripts/keystow-env.sh names", False),
])
def test_bare_mode_keeps_the_strict_fallback(command, strict):
    assert bare(command) is strict


def test_bare_only_is_opt_in():
    assert shell.runs("keystow ls", BARE_NAMES, BARE_STRICT)
    assert shell.runs("keystow ls", BARE_NAMES, BARE_STRICT, bare_only=False)
    assert not bare("keystow ls")
    assert shell.runs("brew info keystow", BARE_NAMES, BARE_STRICT)  # brew info is data only in bare mode
    assert shell.runs("sudo -u me keystow ls", BARE_NAMES, BARE_STRICT)  # `me` is judged as a command
    assert shell.runs("find . -exec keystow ls \\;", BARE_NAMES, BARE_STRICT)


def test_bare_only_is_keyword_only():
    with pytest.raises(TypeError):
        shell.runs("keystow", BARE_NAMES, BARE_STRICT, False, None, 0, True)


def test_bare_mode_leaves_the_project_exception_alone():
    assert shell.runs("pnpm exec wrangler deploy", NAMES, STRICT, project=True, local=lambda name: True,
                      bare_only=True) is False
    assert shell.runs("wrangler", NAMES, STRICT, bare_only=True)
    assert not shell.runs("wrangler deploy", NAMES, STRICT, bare_only=True)
