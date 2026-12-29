"""keystow-env.sh is the one place that says which keystow items the gateway and each profile get.

Every case runs it against a stand-in keystow (`keystow_stub.py`), never the real one."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import pytest
import yaml

from .keystow_stub import WORKING_VARIABLES, KeystowStub, listings

SCRIPT = Path(__file__).resolve().parents[1] / "keystow-env.sh"
OWNERSHIP = SCRIPT.parents[1] / "agents" / "ownership.yaml"
SHELLS = [shell for shell in ("/bin/sh", "/bin/dash") if Path(shell).exists()]
LISTING_FAILED = 75
GATEWAY_FOLDERS = ("global/", "hermes/")
CREATOR_FOLDERS = ("global/", "hermes/", "hermes-creator/")
ENGINEER_FOLDERS = ("global/", "hermes/", "hermes-engineer/", "hermes/cloudflare-tools/")


@pytest.fixture(params=SHELLS)
def shell(request) -> str:
    return request.param


@pytest.fixture
def stub(tmp_path: Path) -> KeystowStub:
    return KeystowStub(tmp_path / "stub")


def keystow_env(shell: str, stub: KeystowStub, *args: str,
                env: dict[str, str] | None = None) -> subprocess.CompletedProcess:
    # Bytes decoded here, not `text=True`: universal newlines would turn a carriage return into a newline.
    done = subprocess.run([shell, str(SCRIPT), *args], env=env if env is not None else stub.env(),
                          capture_output=True, timeout=30)
    done.stdout, done.stderr = done.stdout.decode("utf-8"), done.stderr.decode("utf-8")
    return done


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
    for name in ("hermes-assistant/TELEGRAM_BOT_TOKEN", "hermes-assistant/DISCORD_BOT_TOKEN",
                 "hermes-assistant/SHARED", "hermes-creator/DISCORD_BOT_TOKEN",
                 "hermes-creator/TELEGRAM_HOME", "hermes-creator/SHARED", "hermes-creator/CREATOR_KEY"):
        stub.add(name)
    stub.add("hermes-creator/EXPLICIT_ONLY", inject=False)


def test_the_gateway_gets_the_shared_folders_without_the_messaging_keys_and_the_unlabeled_cloudflare_pair(shell, stub):
    fill_store(stub)
    assert names(shell, stub, "gateway") == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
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


def test_the_gateway_gets_no_unlabeled_cloudflare_pair_and_nothing_of_the_dedicated_folder(shell, stub):
    for name in ("global/CLOUDFLARE_API_TOKEN", "hermes/CLOUDFLARE_ACCOUNT_ID",
                 "hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN", "hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK"):
        stub.add(name)
    assert names(shell, stub, "gateway") == []
    assert stub.calls() == listings(*GATEWAY_FOLDERS)


@pytest.mark.parametrize("profile", ["engineer", "marketer"])
def test_a_cloudflare_profile_gets_the_pairs_of_the_dedicated_folder_and_only_the_names_the_filter_allows(
        shell, stub, profile):
    fill_store(stub)
    stub.add(f"hermes-{profile}/CLOUDFLARE_API_TOKEN")
    stub.add(f"hermes-{profile}/CLOUDFLARE_ACCOUNT_ID")
    assert names(shell, stub, "profile", profile) == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
        "CLOUDFLARE_ACCOUNT_ID=hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_ACCOUNT_ID_WORK=hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID_WORK",
        "CLOUDFLARE_API_TOKEN=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN",
        "CLOUDFLARE_API_TOKEN_WORK=hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK",
        "OPENAI_API_KEY=global/OPENAI_API_KEY",
        "SHARED=hermes/SHARED",
        "TELEGRAM_NOTE=global/TELEGRAM_NOTE",
    ]
    assert stub.calls() == listings("global/", "hermes/", f"hermes-{profile}/", "hermes/cloudflare-tools/")


@pytest.mark.parametrize("profile", ["engineer", "marketer"])
def test_a_cloudflare_profile_never_gets_the_unlabeled_pair_of_another_folder(shell, stub, profile):
    for folder in ("global", "hermes", f"hermes-{profile}"):
        stub.add(f"{folder}/CLOUDFLARE_API_TOKEN")
        stub.add(f"{folder}/CLOUDFLARE_ACCOUNT_ID")
    assert names(shell, stub, "profile", profile) == []


@pytest.mark.parametrize("profile", ["creator", "assistant"])
def test_any_other_profile_never_lists_the_dedicated_cloudflare_folder_and_gets_nothing_from_it(shell, stub, profile):
    fill_store(stub)
    got = names(shell, stub, "profile", profile)
    assert not [line for line in got if "=hermes/cloudflare-tools/" in line]
    assert stub.calls() == listings("global/", "hermes/", f"hermes-{profile}/")


def test_the_cloudflare_profiles_are_the_owner_and_the_users_of_cloudflare_tools():
    constant = re.search(r"^CLOUDFLARE_PROFILES='([^']*)'$", SCRIPT.read_text(encoding="utf-8"), re.M).group(1)
    row = yaml.safe_load(OWNERSHIP.read_text(encoding="utf-8"))["capabilities"]["cloudflare-tools"]
    assert sorted(constant.split()) == sorted([row["owner"], *row["users"]])


def test_a_later_folder_replaces_an_earlier_one_of_the_same_variable(shell, stub):
    fill_store(stub)
    assert "SHARED=hermes-creator/SHARED" in names(shell, stub, "profile", "creator")
    assert "SHARED=hermes/SHARED" in names(shell, stub, "gateway")


def test_the_assistant_gets_neither_telegram_nor_discord_bot_names_of_hermes_and_its_own_folder(shell, stub):
    fill_store(stub)
    got = names(shell, stub, "profile", "assistant")
    assert got == [
        "ANTHROPIC_API_KEY=hermes/ANTHROPIC_API_KEY",
        "CLOUDFLARE_ACCOUNT_ID=global/CLOUDFLARE_ACCOUNT_ID",
        "CLOUDFLARE_API_TOKEN=hermes/CLOUDFLARE_API_TOKEN",
        "OPENAI_API_KEY=global/OPENAI_API_KEY",
        "SHARED=hermes-assistant/SHARED",
        "TELEGRAM_NOTE=global/TELEGRAM_NOTE",
    ]
    assert not [line for line in got if line.startswith(("TELEGRAM_BOT_TOKEN=", "DISCORD_"))]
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
        (("run", "gateway", "--", "/usr/bin/touch", "started"), GATEWAY_FOLDERS),
        (("dotenv", "profile", "engineer"), ENGINEER_FOLDERS)]


def use_id(args: tuple[str, ...]) -> str:
    return f"{args[0]}-{args[2] if args[1] == 'profile' else args[1]}"


def use_cases() -> list:
    return [pytest.param(args, folder, id=f"{use_id(args)}-{folder.strip('/').replace('/', '_')}")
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
@pytest.mark.parametrize("args", [use[0] for use in USES], ids=use_id)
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
    stub.add("hermes/CLOUDFLARE_API_TOKEN_WORK", "k2")
    stub.add("hermes/TELEGRAM_BOT_TOKEN", "bot-secret")
    command = ["/bin/sh", "-c", 'printf "%s|%s|" "$OPENAI_API_KEY" "$CLOUDFLARE_API_TOKEN_WORK"; printf "<%s>" "$@"; '
               'printf "|%s" "${TELEGRAM_BOT_TOKEN:-unset}"', "sh", "arg one", "-x", ""]
    done = keystow_env(shell, stub, "run", "gateway", "--", *command)
    assert done.returncode == 0, done.stderr
    assert done.stdout == "sk-1 with space|k2|<arg one><-x><>|unset"
    assert stub.calls()[-1] == ("run CLOUDFLARE_API_TOKEN_WORK=hermes/CLOUDFLARE_API_TOKEN_WORK "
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
    """The command sees neither, whether keystow starts it or the script does; a labeled variable
    that came with the environment is left as it came."""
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


def test_run_gives_the_command_no_pair_the_dedicated_folder_holds(shell, stub):
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN", "folder-token")
    stub.add("hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID", "folder-account")
    inherited = {"CLOUDFLARE_API_TOKEN": "inherited-token", "CLOUDFLARE_ACCOUNT_ID": "inherited-account"}
    command = ["/bin/sh", "-c", 'printf "%s|%s" "${CLOUDFLARE_API_TOKEN-unset}" "${CLOUDFLARE_ACCOUNT_ID-unset}"']
    done = keystow_env(shell, stub, "run", "gateway", "--", *command, env=stub.env(**inherited))
    assert done.returncode == 0, done.stderr
    assert done.stdout == "unset|unset"


def test_run_passes_the_commands_own_status_and_keystows(shell, stub):
    stub.add("global/A")
    assert keystow_env(shell, stub, "run", "gateway", "--", "/bin/sh", "-c", "exit 9").returncode == 9
    stub.fail("run", 125)
    assert keystow_env(shell, stub, "run", "gateway", "--", "/usr/bin/true").returncode == 125


#: Synthetic values with the line `dotenv` prints for each, or None where no form carries the value so
#: that both runtimes' readers return it unchanged. Every id is a trap of one of the two readers: the
#: older strips one pair of quotes and decodes nothing, the newer (python-dotenv) decodes backslash
#: escapes in quotes, ends an unquoted value at a space and "#", and drops a line it cannot parse.
DOTENV_CASES = [
    pytest.param("abc-123_x", "SECRET='abc-123_x'", id="plain"),
    pytest.param("", "SECRET=''", id="empty"),
    pytest.param("007", "SECRET='007'", id="number"),
    pytest.param("x=y=z", "SECRET='x=y=z'", id="equals"),
    pytest.param("p#q", "SECRET='p#q'", id="hash"),
    pytest.param("a #b", "SECRET='a #b'", id="space-hash"),
    pytest.param("$x${y} `id`", "SECRET='$x${y} `id`'", id="shell-and-dotenv-expansion"),
    pytest.param('a"b', "SECRET='a\"b'", id="double-quote"),
    pytest.param("  a b  ", "SECRET='  a b  '", id="edge-spaces"),
    pytest.param("a\rb", "SECRET='a\rb'", id="carriage-return"),
    pytest.param("日本語", "SECRET='日本語'", id="unicode"),
    pytest.param("it's", 'SECRET="it\'s"', id="single-quote"),
    pytest.param("日本語's", 'SECRET="日本語\'s"', id="unicode-single-quote"),
    pytest.param("a\\b", "SECRET=a\\b", id="backslash"),
    pytest.param("a\\\\b", "SECRET=a\\\\b", id="double-backslash"),
    pytest.param("ab\\", "SECRET=ab\\", id="trailing-backslash"),
    pytest.param("a\\'b", "SECRET=a\\'b", id="backslash-quote"),
    pytest.param("#a\\b", "SECRET=#a\\b", id="leading-hash-backslash"),
    pytest.param("a\\#b", "SECRET=a\\#b", id="backslash-hash"),
    pytest.param("it's \"x\"", "SECRET=it's \"x\"", id="both-quotes"),
    pytest.param("say \\\"hi\\\"", "SECRET=say \\\"hi\\\"", id="escaped-double-quotes"),
    pytest.param("'a' \"b\"", None, id="starts-with-a-quote-and-holds-both"),
    pytest.param(" a\\b", None, id="backslash-leading-space"),
    pytest.param("a\\b ", None, id="backslash-trailing-space"),
    pytest.param("a \\b #c", None, id="backslash-space-hash"),
    pytest.param("a #b\\c", None, id="backslash-unicode-space-hash"),
    pytest.param("a\rb\\c", None, id="backslash-carriage-return"),
    pytest.param("日本\\語", None, id="backslash-non-ascii-edge"),
    pytest.param("a\nb", None, id="newline"),
]


def runtime_parse(text: str) -> dict[str, str]:
    """What the Hermes runtime under test makes of a `secrets.command` helper's stdout."""
    from agent.secret_sources.command import _parse_dotenv_map

    return _parse_dotenv_map(text)


@pytest.mark.parametrize(("value", "line"), DOTENV_CASES)
def test_dotenv_prints_a_line_the_runtime_reads_back_as_the_value_or_skips_it(shell, stub, value, line):
    stub.add("global/GOOD", "fine")
    stub.add("hermes-creator/SECRET", value)
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0, done.stderr
    if line is None:
        assert done.stdout == "GOOD='fine'\n"
        assert "skipping SECRET:" in done.stderr
        assert runtime_parse(done.stdout) == {"GOOD": "fine"}
    else:
        assert done.stdout == f"GOOD='fine'\n{line}\n"
        assert done.stderr == ""
        assert runtime_parse(done.stdout) == {"GOOD": "fine", "SECRET": value}
    assert stub.calls()[-1].startswith("run GOOD=global/GOOD SECRET=hermes-creator/SECRET -- /usr/bin/awk ")
    if value:
        assert value not in done.stderr
        assert not any(value in call for call in stub.calls())


def test_dotenv_reads_back_every_value_of_a_whole_store_alike(shell, stub):
    """One run, many shapes at once: no line disturbs its neighbours in either reader."""
    values = {f"V{n}": param.values[0] for n, param in enumerate(DOTENV_CASES) if param.values[1] is not None}
    for var, value in values.items():
        stub.add(f"hermes-creator/{var}", value)
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0, done.stderr
    assert runtime_parse(done.stdout) == values
    assert len([call for call in stub.calls() if call.startswith("run ")]) == 1


def test_dotenv_skips_a_value_with_a_newline_and_says_so_without_the_value(shell, stub):
    stub.add("global/GOOD", "fine")
    stub.add("global/MULTI", "first\nsecret-second")
    done = keystow_env(shell, stub, "dotenv", "profile", "creator")
    assert done.returncode == 0
    assert done.stdout == "GOOD='fine'\n"
    assert "skipping MULTI: its value holds a newline" in done.stderr and "secret-second" not in done.stderr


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
