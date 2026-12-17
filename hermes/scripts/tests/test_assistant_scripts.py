from __future__ import annotations

import re
import subprocess
import tempfile
import unittest
from pathlib import Path

from .keystow_stub import WORKING_VARIABLES, KeystowStub, listings


HERMES_ROOT = Path(__file__).resolve().parents[2]


GATEWAY_LAUNCHER = HERMES_ROOT / "launchd" / "bin" / "hermes-gateway-multiplex"
GATEWAY_START = ('exec "$HOME/.config/hermes/scripts/keystow-env.sh" run gateway -- '
                 '"$HERMES_AGENT_DIR/.hermes/bin/hermes" gateway run --accept-hooks --external-supervisor')


def launcher_code() -> list[str]:
    """The launcher's lines without comments and blank lines."""
    lines = GATEWAY_LAUNCHER.read_text(encoding="utf-8").splitlines()
    return [line for line in lines if line.strip() and not line.lstrip().startswith("#")]


def launcher_log(home: Path) -> str:
    return (home / ".hermes" / "logs" / "gateway-multiplex.log").read_text(encoding="utf-8")


class AssistantScriptTest(unittest.TestCase):
    def test_gateway_launcher_starts_the_gateway_through_keystow_env(self) -> None:
        """The multiplex launcher hosts every bot in one process: which items (and no messaging
        keys) reach the process env is keystow-env.sh's `run gateway` (test_keystow_env.py)."""
        code = launcher_code()
        self.assertEqual(code[-1], GATEWAY_START)
        # launchd owns respawns: the supervised child never re-arms a takeover.
        self.assertNotIn("--replace", "\n".join(code))
        text = GATEWAY_LAUNCHER.read_text(encoding="utf-8")
        self.assertIn("export HERMES_SUPERVISED_CHILD=1", text)
        self.assertNotIn(" -p assistant", text)
        self.assertFalse((HERMES_ROOT / "launchd" / "hermes-gateway-assistant").exists())

    def test_gateway_launcher_starts_in_the_layout_root_or_falls_back(self) -> None:
        """The gateway's working directory is the workspace layout's root; when the layout cannot
        be read it is ~/Workspaces as before, and $HOME when that is missing."""
        launcher = (HERMES_ROOT / "launchd" / "bin" / "hermes-gateway-multiplex").read_text(encoding="utf-8")
        block = re.search(r"^WORKSPACES_DIR=.*?^unset WORKSPACES_DIR$", launcher, re.M | re.S).group(0)
        with tempfile.TemporaryDirectory() as tmp:
            home, stubs = Path(tmp) / "home", Path(tmp) / "bin"
            (home / "Elsewhere").mkdir(parents=True)
            stubs.mkdir()
            stub = stubs / "hermes-python"

            def cwd(stub_body: str) -> str:
                stub.write_text(f"#!/bin/sh\n{stub_body}\n")
                stub.chmod(0o755)
                script = f"set -e\n{block}\npwd -P\n"
                env = {"HOME": str(home), "PATH": f"{stubs}:/usr/bin:/bin"}
                return subprocess.run(["sh", "-c", script], env=env, capture_output=True, text=True,
                                      check=True).stdout.strip()

            real_home = str(home.resolve())
            self.assertEqual(cwd(f"echo {home}/Elsewhere"), f"{real_home}/Elsewhere")
            self.assertEqual(cwd("exit 1"), real_home)               # no ~/Workspaces either
            (home / "Workspaces").mkdir()
            self.assertEqual(cwd("exit 1"), f"{real_home}/Workspaces")

    def test_gateway_launcher_reads_no_secret_in_its_shell(self) -> None:
        """cloudflare-tools reads its tokens from the process env, and which folders and names
        reach it is keystow-env.sh's `run gateway` (test_keystow_env.py): the launcher itself
        evaluates no secret output, so no value passes through its shell."""
        text = "\n".join(launcher_code())
        self.assertNotIn("secret env", text)
        self.assertNotRegex(text, r"\beval\b")
        self.assertNotIn("CLOUDFLARE", text)

    def launch(self, tmp: str, stub: KeystowStub, override: bool = True) -> tuple[subprocess.CompletedProcess, Path]:
        """Run the launcher itself in an isolated HOME. Everything it starts by path is a link to the
        checkout's keystow-env.sh or a stub, and the stand-in keystow is both KEYSTOW_CLI (unless
        `override` is off) and linked at $HOME/.config/bin/keystow, which the launcher's PATH holds
        before Homebrew's directories: no real program (keystow, hermes, hermes-python, the Brave sync)
        is reached even where the override is ignored. The fake `hermes` writes its arguments, working
        directory and environment to the file under the returned HOME."""
        home, agent = Path(tmp) / "home", Path(tmp) / "agent"
        scripts, workspaces = home / ".config" / "hermes" / "scripts", home / "Workspaces"
        for directory in (scripts, home / ".config" / "bin", agent / ".hermes" / "bin", workspaces):
            directory.mkdir(parents=True)
        (scripts / "keystow-env.sh").symlink_to(HERMES_ROOT / "scripts" / "keystow-env.sh")
        (home / ".config" / "bin" / "keystow").symlink_to(stub.executable)
        stubs = {
            scripts / "brave-agent-sync.sh": 'echo "$*" > "$HOME/brave-call"',
            home / ".config" / "bin" / "hermes-python": f'echo "{workspaces}"',
            agent / ".hermes" / "bin" / "hermes":
                '{ echo "argv:$*"; echo "cwd:$(pwd -P)"; env; } > "$HOME/hermes-call"',
        }
        for path, body in stubs.items():
            path.write_text(f"#!/bin/sh\n{body}\n", encoding="utf-8")
            path.chmod(0o755)
        env = stub.env(HOME=str(home), HERMES_AGENT_DIR=str(agent), CLOUDFLARE_API_TOKEN="inherited-token",
                       CLOUDFLARE_ACCOUNT_ID="inherited-account")
        if not override:
            del env["KEYSTOW_CLI"]
        done = subprocess.run(["/bin/sh", str(GATEWAY_LAUNCHER)], env=env, capture_output=True, text=True, timeout=60)
        return done, home

    def test_gateway_launcher_starts_the_gateway_with_the_selected_environment(self) -> None:
        """Run whole: the gateway gets exactly its arguments, the launcher's own variables and the
        items keystow-env.sh selects for it, and neither the messaging names of hermes/ nor the
        unlabeled Cloudflare pair, which the launcher's inherited environment also held."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = KeystowStub(Path(tmp) / "stub")
            for name in ("global/OPENAI_API_KEY", "global/CLOUDFLARE_API_TOKEN", "global/CLOUDFLARE_ACCOUNT_ID",
                         "hermes/ANTHROPIC_API_KEY", "hermes/TELEGRAM_BOT_TOKEN", "hermes/DISCORD_BOT_TOKEN",
                         "hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK",
                         "hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID_WORK"):
                stub.add(name)
            done, home = self.launch(tmp, stub)
            self.assertEqual(done.returncode, 0, launcher_log(home))
            call = (home / "hermes-call").read_text(encoding="utf-8").splitlines()
            self.assertEqual(call[0], "argv:gateway run --accept-hooks --external-supervisor")
            self.assertEqual(call[1], f"cwd:{(home / 'Workspaces').resolve()}")
            env = dict(line.partition("=")[::2] for line in call[2:] if "=" in line)
            self.assertEqual(env["HERMES_SUPERVISED_CHILD"], "1")
            self.assertTrue(env["PATH"].startswith(f"{home}/.local/share/keystow/shims:{home}/.config/bin:"),
                            env["PATH"])
            self.assertEqual((home / "brave-call").read_text(encoding="utf-8").strip(), "sync")
            keys = ("OPENAI", "ANTHROPIC", "CLOUDFLARE")
            self.assertEqual({name: value for name, value in env.items() if name.startswith(keys)},
                             {"OPENAI_API_KEY": "value-of-global/OPENAI_API_KEY",
                              "ANTHROPIC_API_KEY": "value-of-hermes/ANTHROPIC_API_KEY",
                              "CLOUDFLARE_API_TOKEN_WORK": "value-of-hermes/cloudflare-tools/CLOUDFLARE_API_TOKEN_WORK",
                              "CLOUDFLARE_ACCOUNT_ID_WORK":
                                  "value-of-hermes/cloudflare-tools/CLOUDFLARE_ACCOUNT_ID_WORK"})
            self.assertFalse(any(name.startswith(("TELEGRAM_", "DISCORD_")) for name in env))
            self.assertEqual(WORKING_VARIABLES & set(env), set())
            self.assertEqual(stub.calls()[:3], listings("global/", "hermes/", "hermes/cloudflare-tools/"))

    def test_gateway_launcher_finds_the_stand_in_through_its_own_path_without_the_override(self) -> None:
        """The link under $HOME/.config/bin stands before /opt/homebrew/bin in the launcher's PATH."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = KeystowStub(Path(tmp) / "stub")
            stub.add("global/OPENAI_API_KEY", "from-the-stand-in")
            done, home = self.launch(tmp, stub, override=False)
            self.assertEqual(done.returncode, 0, launcher_log(home))
            call = (home / "hermes-call").read_text(encoding="utf-8").splitlines()
            self.assertIn("OPENAI_API_KEY=from-the-stand-in", call)
            self.assertEqual(stub.calls()[0], listings("global/")[0])

    def test_gateway_launcher_ends_with_75_and_starts_no_gateway_when_keystow_cannot_be_listed(self) -> None:
        """launchd starts a launcher that failed again; a gateway without its keys is never started."""
        with tempfile.TemporaryDirectory() as tmp:
            stub = KeystowStub(Path(tmp) / "stub")
            stub.add("global/OPENAI_API_KEY")
            stub.fail("ls", 7)
            done, home = self.launch(tmp, stub)
            self.assertEqual(done.returncode, 75)
            self.assertFalse((home / "hermes-call").exists())
            self.assertIn("cannot list", launcher_log(home))
            self.assertFalse(any(call.startswith("run ") for call in stub.calls()))


if __name__ == "__main__":
    unittest.main()
