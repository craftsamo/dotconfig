"""keystow-env.sh is the one place that says which keystow items the gateway and each profile get.

Every case runs it against a stand-in keystow (`keystow_stub.py`), never the real one."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from .keystow_stub import WORKING_VARIABLES, KeystowStub, hermes_unquote, listings

SCRIPT = Path(__file__).resolve().parents[1] / "keystow-env.sh"
SHELLS = [shell for shell in ("/bin/sh", "/bin/dash") if Path(shell).exists()]
LISTING_FAILED = 75
GATEWAY_FOLDERS = ("global/", "hermes/", "hermes/cloudflare-tools/")
CREATOR_FOLDERS = ("global/", "hermes/", "hermes-creator/")


@pytest.fixture(params=SHELLS)
def shell(request) -> str:
    return request.param


@pytest.fixture
def stub(tmp_path: Path) -> KeystowStub:
    return KeystowStub(tmp_path / "stub")


def keystow_env(shell: str, stub: KeystowStub, *args: str,
                env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([shell, str(SCRIPT), *args], env=env if env is not None else stub.env(),
                          capture_output=True, text=True, timeout=30)


def names(shell: str, stub: KeystowStub, *who: str) -> list[str]:
    done = keystow_env(shell, stub, "names", *who)
    assert done.returncode == 0, done.stderr
    return done.stdout.splitlines()


def fill_store(stub: KeystowStub) -> None:
    """One item of every kind the filters tell apart, in every folder the scripts read."""
    for name in ("global/OPENAI_API_KEY", "global/TELEGRAM_NOTE", "global/CLOUDFLARE_API_TOKEN",
                 "global/CLOUDFLARE_ACCOUNT_ID", "global/SHARED", "global/sub/NESTED"):
        stub.add(name)
    for name in ("hermes/ANTHROPIC_API_KEY", "hermes/TELEGRAM_BOT_TOKEN", "hermes/DISCORD_BOT_TOKEN",
                 "hermes/CLOUDFLARE_API_TOKEN", "hermes/SHARED", "hermes/sub/NESTED"):
        stub.add(name)
    for name in ("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN", "hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID",
                 "hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK",
                 "hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID_WORK",
                 "hermes/cloudflare-tools/CLOUDFLARE_TOOLS_READ_ONLY", "hermes/cloudflare-tools/CLOUDFLARE_API_TOKENX",
                 "hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_work", "hermes/cloudflare-tools/TELEGRAM_BOT_TOKEN"):
        stub.add(name)
    for name in ("hermes-assistant/TELEGRAM_BOT_TOKEN", "hermes-assistant/SHARED", "hermes-creator/DISCORD_BOT_TOKEN",
                 "hermes-creator/TELEGRAM_HOME", "hermes-creator/SHARED", "hermes-creator/CREATOR_KEY"):
        stub.add(name)
    stub.add("hermes-creator/EXPLICIT_ONLY", inject=False)


def test_the_gateway_gets_the_shared_folders_without_the_messaging_keys_and_the_unlabeled_cloudflare_pair(shell, stub):
    fill_store(stub)
    assert names(shell, stub, "gateway") == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
        "CLOUDFLARE_ACCOUNT_ID=hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_ACCOUNT_ID_WORK=hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID_WORK",
        "CLOUDFLARE_API_TOKEN=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_API_TOKEN_WORK=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK",
        "OPENAI_API_KEY=global/OPENAI_API_KEY",
        "SHARED=hermes/SHARED",
        "TELEGRAM_NOTE=global/TELEGRAM_NOTE",
    ]


def test_each_folder_is_listed_once_as_inject_and_only_direct_children_count(shell, stub):
    fill_store(stub)
    names(shell, stub, "gateway")
    assert stub.calls() == listings(*GATEWAY_FOLDERS)
    stub.root.joinpath("log").unlink()
    names(shell, stub, "profile", "creator")
    assert stub.calls() == listings(*CREATOR_FOLDERS)
    assert "NESTED" not in "".join(names(shell, stub, "gateway"))


def test_the_cloudflare_pair_reaches_the_gateway_only_from_its_own_folder(shell, stub):
    stub.add("global/CLOUDFLARE_API_TOKEN")
    stub.add("hermes/CLOUDFLARE_ACCOUNT_ID")
    assert names(shell, stub, "gateway") == []
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN")
    assert names(shell, stub, "gateway") == ["CLOUDFLARE_API_TOKEN=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN"]


def test_a_later_folder_replaces_an_earlier_one_of_the_same_variable(shell, stub):
    fill_store(stub)
    assert "SHARED=hermes-creator/SHARED" in names(shell, stub, "profile", "creator")
    assert "SHARED=hermes/SHARED" in names(shell, stub, "gateway")


def test_the_assistant_keeps_every_folder_whole(shell, stub):
    fill_store(stub)
    assert names(shell, stub, "profile", "assistant") == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
        "CLOUDFLARE_ACCOUNT_ID=global/CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN=hermes/CLOUDFLARE_API_TOKEN",
        "DISCORD_BOT_TOKEN=hermes/DISCORD_BOT_TOKEN",
        "OPENAI_API_KEY=global/OPENAI_API_KEY",
        "SHARED=hermes-assistant/SHARED",
        "TELEGRAM_BOT_TOKEN=hermes-assistant/TELEGRAM_BOT_TOKEN",
        "TELEGRAM_NOTE=global/TELEGRAM_NOTE",
    ]
    assert stub.calls() == listings("global/", "hermes/", "hermes-assistant/")


def test_any_other_profile_drops_the_messaging_keys_of_hermes_and_its_own_folder_but_not_of_global(shell, stub):
    fill_store(stub)
    assert names(shell, stub, "profile", "creator") == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
        "CLOUDFLARE_ACCOUNT_ID=global/CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN=hermes/CLOUDFLARE_API_TOKEN",
        "CREATOR_KEY=hermes-creator/CREATOR_KEY",
        "OPENAI_API_KEY=global/OPENAI_API_KEY",
        "SHARED=hermes-creator/SHARED",
        "TELEGRAM_NOTE=global/TELEGRAM_NOTE",
    ]


def test_a_name_that_is_not_a_variable_or_starts_with_keystow_is_left_out_with_a_line_on_stderr(shell, stub):
    for name in ("OK_1", "_ok", "BAD-NAME", "1ABC", "KEYSTOW_X", "has space", "a.b"):
        stub.add(f"hermes-creator/{name}")
    done = keystow_env(shell, stub, "names", "profile", "creator")
    assert done.returncode == 0
    assert done.stdout.splitlines() == ["OK_1=hermes-creator/OK_1", "_ok=hermes-creator/_ok"]
    for name in ("BAD-NAME", "1ABC", "KEYSTOW_X", "has space", "a.b"):
        assert f"leaving out hermes-creator/{name}:" in done.stderr
    assert "OK_1" not in done.stderr


#: Every way the script is used, with the folders it lists; `started` stands for a marker file the command makes.
USES = [(("names", "gateway"), GATEWAY_FOLDERS), (("names", "profile", "creator"), CREATOR_FOLDERS),
        (("dotenv", "profile", "creator"), CREATOR_FOLDERS),
        (("run", "gateway", "--", "/usr/bin/touch", "started"), GATEWAY_FOLDERS)]


def use_cases() -> list:
    return [pytest.param(args, folder, id=f"{args[0]}-{args[1]}-{folder.strip('/').replace('/', '_')}")
            for args, folders in USES for folder in folders]


def run_use(shell: str, stub: KeystowStub, marker: Path, args: tuple[str, ...],
            **kwargs) -> subprocess.CompletedProcess:
    return keystow_env(shell, stub, *[str(marker) if a == "started" else a for a in args], **kwargs)


@pytest.mark.parametrize(("args", "folder"), use_cases())
def test_a_listing_that_fails_stops_everything_with_75(shell, stub, tmp_path, args, folder):
    fill_store(stub)
    stub.fail("ls", 7, folder=folder)
    marker = tmp_path / "started"
    done = run_use(shell, stub, marker, args)
    assert done.returncode == LISTING_FAILED
    assert done.stdout == "" and f"cannot list {folder}" in done.stderr
    assert not marker.exists()
    assert not any(call.startswith("run ") for call in stub.calls())


#: Stand-ins for awk and sort that go first on PATH (the script calls them by name): they fail, in the
#: step that reads the folders or the one that merges, or end with status 0 and print nothing.
BROKEN_TOOLS = {
    "awk-fails": ("awk", "exit 1"),
    "awk-fails-merging": ("awk", 'case "$*" in *-F=*) exit 1 ;; esac\nexec /usr/bin/awk "$@"'),
    "sort-fails": ("sort", "exit 1"),
    "sort-prints-nothing": ("sort", "exit 0"),
}


@pytest.mark.parametrize("tool", BROKEN_TOOLS)
@pytest.mark.parametrize("args", [use[0] for use in USES], ids=lambda args: f"{args[0]}-{args[1]}")
def test_an_awk_or_sort_that_fails_is_75_not_a_shorter_list(shell, stub, tmp_path, args, tool):
    fill_store(stub)
    name, body = BROKEN_TOOLS[tool]
    broken = tmp_path / "broken"
    broken.mkdir()
    (broken / name).write_text(f"#!/bin/sh\n{body}\n")
    (broken / name).chmod(0o755)
    env = stub.env()
    env["PATH"] = f"{broken}:{env['PATH']}"
    marker = tmp_path / "started"
    done = run_use(shell, stub, marker, args, env=env)
    assert done.returncode == LISTING_FAILED, done.stderr
    assert done.stdout == "" and "keystow-env.sh:" in done.stderr
    assert not marker.exists()
    assert not any(call.startswith("run ") for call in stub.calls())


def test_keystow_cli_that_points_nowhere_is_75_and_never_falls_back_to_path(shell, stub, tmp_path):
    fill_store(stub)
    env = stub.env(KEYSTOW_CLI=str(tmp_path / "nowhere"))
    done = keystow_env(shell, stub, "names", "gateway", env=env)
    assert done.returncode == LISTING_FAILED and done.stdout == ""
    assert "keystow CLI is missing" in done.stderr
    assert stub.calls() == []


def test_keystow_cli_that_is_not_executable_is_75(shell, stub):
    fill_store(stub)
    plain = stub.root / "plain"
    plain.write_text("#!/bin/sh\nexit 0\n")
    done = keystow_env(shell, stub, "names", "gateway", env=stub.env(KEYSTOW_CLI=str(plain)))
    assert done.returncode == LISTING_FAILED and stub.calls() == []


def test_an_empty_keystow_cli_means_the_one_on_path(shell, stub):
    fill_store(stub)
    done = keystow_env(shell, stub, "names", "gateway", env=stub.env(KEYSTOW_CLI=""))
    assert done.returncode == 0 and done.stdout and stub.calls() == listings(*GATEWAY_FOLDERS)


def test_run_puts_the_items_in_the_commands_environment_and_keeps_its_arguments(shell, stub):
    stub.add("global/OPENAI_API_KEY", "sk-1 with space")
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK", "k2")
    stub.add("hermes/TELEGRAM_BOT_TOKEN", "bot-secret")
    command = ["/bin/sh", "-c", 'printf "%s|%s|" "$OPENAI_API_KEY" "$CLOUDFLARE_API_TOKEN_WORK"; printf "<%s>" "$@"; '
               'printf "|%s" "${TELEGRAM_BOT_TOKEN:-unset}"', "sh", "arg one", "-x", ""]
    done = keystow_env(shell, stub, "run", "gateway", "--", *command)
    assert done.returncode == 0, done.stderr
    assert done.stdout == "sk-1 with space|k2|<arg one><-x><>|unset"
    assert stub.calls()[-1] == ("run CLOUDFLARE_API_TOKEN_WORK=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK "
                                "OPENAI_API_KEY=global/OPENAI_API_KEY -- " + " ".join(command))
    assert not any(secret in "\n".join(stub.calls()) for secret in ("sk-1", "k2", "bot-secret"))


def test_run_does_not_export_its_working_variables(shell, stub):
    fill_store(stub)
    done = keystow_env(shell, stub, "run", "gateway", "--", "/usr/bin/env")
    assert done.returncode == 0, done.stderr
    present = {line.partition("=")[0] for line in done.stdout.splitlines()}
    assert {"OPENAI_API_KEY", "ANTHROPIC_API_KEY"} <= present
    assert present.isdisjoint(WORKING_VARIABLES)


def test_run_with_no_item_starts_the_command_directly(shell, stub):
    done = keystow_env(shell, stub, "run", "gateway", "--", "/bin/sh", "-c", 'printf "%s" "$1"', "sh", "go on")
    assert done.returncode == 0, done.stderr
    assert done.stdout == "go on"
    assert stub.calls() == listings(*GATEWAY_FOLDERS)


@pytest.mark.parametrize("with_items", [True, False], ids=["items-selected", "nothing-selected"])
def test_run_removes_the_unlabeled_cloudflare_pair_from_the_inherited_environment(shell, stub, with_items):
    """With an empty hermes/cloudflare-tools/ the command sees neither, whether keystow starts it or
    the script does; a labeled variable that came with the environment is left as it came."""
    if with_items:
        stub.add("global/OPENAI_API_KEY")
    inherited = {"CLOUDFLARE_API_TOKEN": "inherited-token", "CLOUDFLARE_ACCOUNT_ID": "inherited-account",
                 "CLOUDFLARE_API_TOKEN_WORK": "inherited-work"}
    command = ["/bin/sh", "-c", 'printf "%s|%s|%s" "${CLOUDFLARE_API_TOKEN-unset}" "${CLOUDFLARE_ACCOUNT_ID-unset}" '
               '"${CLOUDFLARE_API_TOKEN_WORK-unset}"']
    done = keystow_env(shell, stub, "run", "gateway", "--", *command, env=stub.env(**inherited))
    assert done.returncode == 0, done.stderr
    assert done.stdout == "unset|unset|inherited-work"
    assert any(call.startswith("run ") for call in stub.calls()) is with_items


def test_run_gives_the_command_the_pair_the_dedicated_folder_holds(shell, stub):
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN", "folder-token")
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID", "folder-account")
    inherited = {"CLOUDFLARE_API_TOKEN": "inherited-token", "CLOUDFLARE_ACCOUNT_ID": "inherited-account"}
    command = ["/bin/sh", "-c", 'printf "%s|%s" "${CLOUDFLARE_API_TOKEN-unset}" "${CLOUDFLARE_ACCOUNT_ID-unset}"']
    done = keystow_env(shell, stub, "run", "gateway", "--", *command, env=stub.env(**inherited))
    assert done.returncode == 0, done.stderr
    assert done.stdout == "folder-token|folder-account"


def test_run_passes_the_commands_own_status_and_keystows(shell, stub):
    stub.add("global/A")
    assert keystow_env(shell, stub, "run", "gateway", "--", "/bin/sh", "-c", "exit 9").returncode == 9
    stub.fail("run", 125)
    assert keystow_env(shell, stub, "run", "gateway", "--", "/usr/bin/true").returncode == 125


def test_dotenv_prints_every_value_between_single_quotes_as_it_is(shell, stub):
    values = {"QUOTE": "it's", "DOUBLE": 'say "hi"', "SPACES": "  a b  ", "EQUALS": "x=y=z", "HASH": "p#q",
              "NUMBER": "007", "EMPTY": "", "BACKSLASH": r"a\nb\\", "DOLLAR": "$HOME `id`", "UNICODE": "日本語"}
    for var, value in values.items():
        stub.add(f"hermes-creator/{var}", value)
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0, done.stderr
    lines = done.stdout.splitlines()
    assert lines == [f"{var}='{values[var]}'" for var in sorted(values)]
    assert dict(hermes_unquote(line) for line in lines) == values
    assert stub.calls()[-1].startswith("run BACKSLASH=hermes-creator/BACKSLASH ")
    assert not any(value in "\n".join(stub.calls()) for value in ("it's", "007", "日本語"))


def test_dotenv_skips_a_value_with_a_newline_and_says_so_without_the_value(shell, stub):
    stub.add("global/GOOD", "fine")
    stub.add("global/MULTI", "first\nsecret-second")
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0
    assert done.stdout == "GOOD='fine'\n"
    assert "skipping MULTI" in done.stderr and "secret-second" not in done.stderr


def test_dotenv_with_no_item_prints_nothing_and_never_runs_keystow(shell, stub):
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0 and done.stdout == ""
    assert stub.calls() == listings(*CREATOR_FOLDERS)


def test_dotenv_passes_keystows_failure_status_on(shell, stub):
    stub.add("global/A")
    stub.fail("run", 125)
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 125 and done.stdout == ""


def test_dotenv_reads_the_environment_not_a_command_line(shell, stub):
    stub.add("global/A", "secret-a")
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.stdout == "A='secret-a'\n"
    assert stub.calls()[-1].startswith("run A=global/A -- /usr/bin/awk ")
    assert stub.calls()[-1].endswith(" A")


@pytest.mark.parametrize("args", [
    (), ("names",), ("bogus", "gateway"), ("names", "everyone"), ("names", "gateway", "extra"),
    ("names", "profile"), ("names", "profile", "Creator"), ("names", "profile", "-x"), ("names", "profile", "_x"),
    ("names", "profile", ""), ("names", "profile", "a b"), ("names", "profile", "a/b"), ("names", "profile", "a", "b"),
    ("dotenv", "gateway", "--"), ("run", "gateway"), ("run", "gateway", "--"), ("run", "gateway", "true"),
    ("run", "profile", "creator", "/usr/bin/true"), ("run", "profile", "--", "/usr/bin/true"),
    # the combinations nothing uses: `run` is the gateway's, `dotenv` is a profile's
    ("dotenv", "gateway"), ("run", "profile", "creator", "--", "/usr/bin/true"),
    ("run", "profile", "assistant", "--", "/usr/bin/true"), ("dotenv", "profile"),
    ("dotenv", "profile", "creator", "x"),
])
def test_a_malformed_command_line_is_a_usage_error_before_keystow_is_asked(shell, stub, args):
    done = keystow_env(shell, stub, *args)
    assert done.returncode == 2 and done.stdout == "" and "usage" in done.stderr
    assert stub.calls() == []


def test_the_usage_text_lists_the_three_uses(shell, stub):
    done = keystow_env(shell, stub, "dotenv", "gateway")
    assert done.stderr.splitlines() == ["usage: keystow-env.sh names gateway|profile <name>",
                                        "       keystow-env.sh run gateway -- <command> ...",
                                        "       keystow-env.sh dotenv profile <name>"]


@pytest.mark.parametrize("name", ["Creator", "CREATOR", "créateur", "a\nb", "creator\n"])
def test_a_profile_name_is_checked_the_same_in_any_locale(shell, stub, name):
    """In a UTF-8 locale a shell range such as [a-z] also takes capitals, and a line-based match
    takes the first line of several: neither may let a name through."""
    done = keystow_env(shell, stub, "names", "profile", name, env=stub.env(LANG="en_US.UTF-8", LC_ALL="en_US.UTF-8"))
    assert done.returncode == 2 and done.stdout == "" and "usage" in done.stderr
    assert stub.calls() == []
