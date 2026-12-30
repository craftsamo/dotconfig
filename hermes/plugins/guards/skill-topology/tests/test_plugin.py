from __future__ import annotations

import importlib.util
import shlex
import tempfile
import unittest
from pathlib import Path, PurePosixPath
from types import ModuleType
from typing import Any
from unittest.mock import Mock, patch


def load_plugin() -> ModuleType:
    plugin_path = Path(__file__).resolve().parents[1] / "__init__.py"
    spec = importlib.util.spec_from_file_location("skill_topology_plugin", plugin_path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"unable to load plugin from {plugin_path}")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class FakeContext:
    def __init__(self) -> None:
        self.middleware: dict[str, Any] = {}
        self.hooks: dict[str, Any] = {}

    def register_middleware(self, kind: str, callback: Any) -> None:
        self.middleware[kind] = callback

    def register_hook(self, kind: str, callback: Any) -> None:
        self.hooks[kind] = callback


class SkillTopologyPluginTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.plugin = load_plugin()

    def test_registers_the_guard_and_the_category_normalizer(self) -> None:
        context = FakeContext()

        self.plugin.register(context)

        self.assertIs(context.middleware["tool_request"], self.plugin._normalize_skill_manage)
        self.assertFalse(hasattr(self.plugin, "_route_skill_create"))
        self.assertIs(context.hooks["pre_tool_call"], self.plugin._guard_managed_skill_writes)

    def strip(self, tool_name: str = "skill_manage", **args: Any) -> Any:
        return self.plugin._normalize_skill_manage(tool_name=tool_name, args=args)

    def test_flat_create_drops_a_learned_category(self) -> None:
        """create_dir already is skills/learned; keeping the category nests learned/learned/."""
        for category in ("learned", "Learned", " learned/ "):
            with self.subTest(category=category):
                result = self.strip(action="create", name="x", content="c", category=category)
                self.assertEqual({"action": "create", "name": "x", "content": "c"}, result["args"])

    def test_batched_creates_drop_only_the_learned_category(self) -> None:
        ops = [
            {"action": "create", "name": "a", "content": "c", "category": "learned"},
            {"action": "create", "name": "b", "content": "c", "category": "audio"},
            {"action": "patch", "name": "c", "category": "learned", "old_string": "x", "new_string": "y"},
        ]
        result = self.strip(operations=ops)
        self.assertEqual(
            [{"action": "create", "name": "a", "content": "c"}, ops[1], ops[2]],
            result["args"]["operations"],
        )
        self.assertEqual("learned", ops[0]["category"], "the caller's args are not mutated")

    def test_a_batch_gives_its_name_to_the_operations_without_one(self) -> None:
        """A write that waits for the person keeps the operations alone."""
        ops = [{"action": "patch", "old_string": "x", "new_string": "y"}, {"action": "delete", "name": "b"}]
        self.assertEqual([{**ops[0], "name": "a"}, ops[1]], self.strip(name="a", operations=ops)["args"]["operations"])
        self.assertNotIn("name", ops[0], "the caller's args are not mutated")
        for name in ("", None):
            self.assertIsNone(self.strip(name=name, operations=ops))

    def test_other_categories_and_tools_pass_untouched(self) -> None:
        self.assertIsNone(self.strip(action="create", name="x", content="c", category="audio"))
        self.assertIsNone(self.strip(action="create", name="x", content="c"))
        self.assertIsNone(self.strip(operations=[{"action": "create", "name": "x", "category": "audio"}]))
        self.assertIsNone(self.strip("write_file", path="x", category="learned"))

    def test_learned_category_name_is_the_create_dir_leaf(self) -> None:
        self.assertEqual(self.plugin.LEARNED_CATEGORY, "learned")


class ManagedSkillWriteGuardTest(unittest.TestCase):
    """Maintainer-owned skill files are read-only at runtime."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.plugin = load_plugin()
        temporary = tempfile.TemporaryDirectory(prefix="skill-topology-test-")
        cls.addClassCleanup(temporary.cleanup)
        cls.fixture_root = Path(temporary.name).resolve()
        cls.plugin.MANAGED_ROOT = cls.fixture_root / "hermes"
        cls.plugin.PRIVATE_ROOT = cls.fixture_root / "private/hermes"
        cls.managed = str(
            cls.plugin.MANAGED_ROOT
            / "profiles/image-creator/skills/pipeline/emoji/create/scripts/text-emoji.sh"
        )
        cls.learned = str(cls.plugin.MANAGED_ROOT / "profiles/image-creator/skills/learned/x/SKILL.md")
        cls.skills = cls.plugin.MANAGED_ROOT / "profiles/image-creator/skills"
        cls.skills.mkdir(parents=True)
        cls.alias = cls.fixture_root / "home-alias"
        cls.alias.symlink_to(cls.plugin.MANAGED_ROOT, target_is_directory=True)
        cls.script = str(cls.skills / "pipeline/emoji/create/scripts/propose.py")

    def guard(self, tool_name: str, **args: Any) -> Any:
        return self.plugin._guard_managed_skill_writes(tool_name=tool_name, args=args)

    def test_write_file_into_managed_root_is_blocked(self) -> None:
        result = self.guard("write_file", path=self.managed, content="x")
        self.assertEqual(result["action"], "block")

    def test_patch_into_managed_root_is_blocked(self) -> None:
        result = self.guard("patch", path=self.managed, old_string="a", new_string="b")
        self.assertEqual(result["action"], "block")

    def test_v4a_patch_naming_a_managed_file_is_blocked(self) -> None:
        result = self.guard("patch", mode="v4a", patch=f"*** Begin Patch\n*** Update File: {self.managed}\n")
        self.assertEqual(result["action"], "block")

    def test_skills_shipped_inside_a_plugin_are_read_only(self) -> None:
        shipped = self.plugin.MANAGED_ROOT / "plugins/social/youtube-access/skills/read"
        for path in (shipped / "SKILL.md", shipped / "references/new.md", shipped.parent / "fresh/SKILL.md"):
            self.assertEqual(self.guard("write_file", path=str(path), content="x")["action"], "block")
            self.assertEqual(self.guard("terminal", command=f"echo x > {path}")["action"], "block")
        self.assertEqual(self.guard("patch", path=str(shipped / "SKILL.md"), old_string="a", new_string="b")["action"], "block")
        self.assertIsNone(self.guard("terminal", command=f"cat {shipped}/SKILL.md"))

    def test_a_command_of_a_sandbox_is_not_read(self) -> None:
        """Such a shell writes in its own ground alone, so a command the guard cannot place is no reason to refuse it."""
        scope = ModuleType("terminal_backends.terminal_scope")
        package = ModuleType("terminal_backends")
        package.terminal_scope = scope
        unplaced = "G=/tmp/in; cp $G/a.png b.png"
        with patch.dict("sys.modules", {"terminal_backends": package, "terminal_backends.terminal_scope": scope}):
            for backend, blocked in (("job_shell", False), ("repo_shell", False), ("local", True), ("", True)):
                scope.terminal_env = lambda name, default="", backend=backend: backend
                for command in (unplaced, f"echo x > {self.managed}"):
                    with self.subTest(backend=backend, command=command):
                        self.assertIs(self.guard("terminal", command=command) is not None, blocked)
            scope.terminal_env = Mock(side_effect=RuntimeError("no scope"))
            self.assertEqual(self.guard("terminal", command=unplaced)["action"], "block")
            scope.terminal_env = lambda name, default="": "job_shell"
            self.assertEqual(self.guard("write_file", path=self.managed, content="x")["action"], "block")

    def test_learned_stays_writable(self) -> None:
        self.assertIsNone(self.guard("write_file", path=self.learned, content="x"))

    def test_deliverables_stay_writable(self) -> None:
        self.assertIsNone(self.guard("write_file", path="/tmp/emoji/items.tsv", content="x"))

    def test_symlinked_hermes_home_path_resolves_to_managed(self) -> None:
        home = self.alias / "profiles/image-creator/skills/pipeline/SKILL.md"
        self.assertEqual(self.guard("write_file", path=str(home), content="x")["action"], "block")

    def test_terminal_redirect_into_managed_root_is_blocked(self) -> None:
        result = self.guard("terminal", command=f"echo x > {self.managed}")
        self.assertEqual(result["action"], "block")

    def test_terminal_read_of_managed_file_is_allowed(self) -> None:
        self.assertIsNone(self.guard("terminal", command=f"bash {self.managed} items.tsv /tmp/out --platform slack"))

    def test_terminal_write_elsewhere_is_allowed(self) -> None:
        self.assertIsNone(self.guard("terminal", command="echo x > /tmp/out/finish.sh"))

    def test_script_argument_command_fragments_are_data(self) -> None:
        self.assertFalse(Path(self.script).exists())
        for fragment in ("mv", "cp", "rm", "chmod", "truncate", "tee", "sed"):
            with self.subTest(fragment=fragment):
                command = f"python {self.script} --out /tmp/alpha-{fragment}-no-voice/proposal-v1"
                self.assertIsNone(self.guard("terminal", command=command))
                self.assertEqual(self.guard("terminal", command=f"{command} > {self.managed}")["action"], "block")

    def test_literal_read_and_external_write_commands(self) -> None:
        commands = (
            f"cp {self.managed} /tmp/out",
            f"cp -- {self.managed} /tmp/out",
            f"cp -t /tmp/out {self.managed}",
            f"cp {self.managed} --target-directory=/tmp/out",
            f"sed 's/a/b/' {self.managed}",
            f"sed -n -e '1p' {self.managed}",
            f"cat < {self.managed} > /tmp/out",
            f"python {self.script} --out /tmp/out > /tmp/log 2>&1",
            f"echo {self.managed} | tee -a /tmp/out",
            f"rm -rf {self.learned}",
            "mv /tmp/in /tmp/out",
            "rm -rf /tmp/unrelated-output",
            "chmod +x /tmp/out",
            "truncate -s 0 /tmp/out",
            f"truncate --reference={self.managed} -s 0 /tmp/out",
            f"chmod --reference={self.managed} /tmp/out",
            f"sed -i '' 's/a/b/' {self.learned}",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_direct_mutations_remain_blocked(self) -> None:
        commands = (
            f"cp /tmp/input {self.managed}",
            f"cp -f -- /tmp/input {self.managed}",
            f"mv {self.managed} /tmp/out",
            f"mv /tmp/out {self.managed}",
            f"rm -f {self.managed}",
            f"chmod +x {self.managed}",
            f"chmod -R 755 {self.managed}",
            f"chmod -w {self.managed}",
            f"chmod -- -w {self.managed}",
            f"chmod --reference=/tmp/ref {self.managed}",
            f"chmod --reference /tmp/ref {self.managed}",
            f"truncate -s 0 {self.managed}",
            f"truncate --size=0 {self.managed}",
            f"tee {self.managed}",
            f"tee -a {self.managed}",
            f"sed -i '' 's/a/b/' {self.managed}",
            f"sed -i.bak 's/a/b/' {self.managed}",
            f"sed -i 's/a/b/' {self.managed}",
            f"sed --in-place=.bak -e 's/a/b/' {self.managed}",
            f"sed -ni 's/a/b/' {self.managed}",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_target_directory_options(self) -> None:
        directory = str(Path(self.managed).parent)
        for executable in ("cp", "mv"):
            for option in (f"-t {directory}", f"-t{directory}",
                           f"--target-directory {directory}", f"--target-directory={directory}"):
                for arguments in (f"{option} /tmp/input", f"/tmp/input {option}"):
                    command = f"{executable} {arguments}"
                    with self.subTest(command=command):
                        self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_unknown_wrappers_and_subcommands_are_reference_gated(self) -> None:
        templates = (
            "git rm {target}", "git mv {target} /tmp/out", "echo {target} | xargs rm",
            "timeout 300 rm {target}", "nohup mv {target} /tmp/out", "time rm {target}",
            "nice -n10 cp /tmp/in {target}", "stdbuf -o0 tee {target}", "doas rm {target}",
            "timeout 300 /bin/rm {target}", "echo {target} | xargs /bin/rm",
        )
        for template in templates:
            with self.subTest(template=template):
                result = self.guard("terminal", command=template.format(target=self.managed))
                self.assertEqual(result["action"], "block")
                self.assertIn("Conservatively blocked", result["message"])
                self.assertIsNone(self.guard("terminal", command=template.format(target="/tmp/unrelated-file")))

    def test_wrapper_fallback_does_not_treat_data_as_mutators(self) -> None:
        for command in (f"echo 'rm' '{self.managed}'", f"printf '%s\\n' 'mv' '{self.managed}'",
                        f"ls rm '{self.managed}'", f"cat cp '{self.managed}'",
                        f"python {self.script} 'rm' --out /tmp/alpha-mv-no-voice",
                        f"custom-reader {self.managed} /tmp/alpha-mv-no-voice",
                        f"custom-reader {self.managed} 'rm /tmp/out'",
                        f"git show {self.managed}"):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_recursive_copy_protects_managed_containers_only(self) -> None:
        for option in ("-r", "-R", "-a", "--recursive", "--archive", "-rp", "-PR", "-av"):
            for target in (self.skills.parent, self.skills.parent.parent, self.plugin.MANAGED_ROOT):
                command = f"cp {option} /tmp/in {target}"
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")
            self.assertIsNone(self.guard("terminal", command=f"cp {option} /tmp/in {self.plugin.MANAGED_ROOT}/plugins"))
            self.assertIsNone(self.guard("terminal", command=f"cp {option} /tmp/in /tmp/unrelated-output"))
        for command in (f"cp /tmp/in {self.plugin.MANAGED_ROOT}/profiles/notes.txt",
                        f"cp -t{self.plugin.MANAGED_ROOT}/profiles /tmp/in",
                        f"cp -- /tmp/in {self.plugin.MANAGED_ROOT}/profiles/notes.txt"):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))
        for target in (self.skills.parent, self.skills.parent.parent):
            command = f"cp -rt {target} /tmp/in"
            self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        self.assertIsNone(self.guard("terminal", command="cp -rt /tmp/unrelated-output /tmp/in"))

    def test_team_tree_containers_are_protected_like_profiles(self) -> None:
        agents = self.plugin.MANAGED_ROOT / "agents"
        for target in (agents, agents / "image-creator"):
            for command in (f"rm -rf {target}", f"mv {target} /tmp/out", f"cp -r /tmp/in {target}",
                            f"cp -rt {target} /tmp/in", f"chmod -R 755 {target}"):
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        for command in (f"cp /tmp/in {agents}/notes.txt", f"cp -t{agents} /tmp/in",
                        f"cp -- /tmp/in {agents}/notes.txt"):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_ambiguous_chmod_flags_are_reference_gated(self) -> None:
        for option in ("-Rw", "-R+x", "-Rf-w", "--unknown-mode"):
            with self.subTest(option=option):
                result = self.guard("terminal", command=f"chmod {option} {self.managed}")
                self.assertEqual(result["action"], "block")
                self.assertIn("Conservatively blocked", result["message"])
                self.assertIsNone(self.guard("terminal", command=f"chmod {option} /tmp/unrelated-file"))
        for mode in ("-R +x", "-Rv 755", "--recursive u=rw,go=r", "-R -w", "-- -w"):
            with self.subTest(mode=mode):
                self.assertEqual(self.guard("terminal", command=f"chmod {mode} {self.managed}")["action"], "block")
                self.assertIsNone(self.guard("terminal", command=f"chmod {mode} /tmp/unrelated-file"))

    def test_write_redirections_are_checked_independently_of_executable(self) -> None:
        for operator in (">>", ">", ">|", "2>", "&>", "&>>", "1>>", "<>", ">&"):
            for executable in ("echo x", f"python {self.script}", f"bash {self.managed}"):
                command = f"{executable} {operator}{self.managed}"
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        self.assertEqual(self.guard("terminal", command=f">{self.managed} echo x")["action"], "block")

    def test_all_simple_commands_are_checked(self) -> None:
        for separator in (" && ", " || ", "; ", " | ", "\n", " & ", " |& "):
            for command in (f"python {self.script}{separator}rm {self.managed}",
                            f"rm {self.managed}{separator}echo complete"):
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")
            self.assertIsNone(self.guard("terminal", command=f"cat {self.managed}{separator}echo complete"))

    def test_quoted_operators_and_command_words_are_data(self) -> None:
        for data in (f"rm {self.managed}", f"; cp /tmp/in {self.managed}",
                     f"> {self.managed}", f"&& mv {self.managed} /tmp/out",
                     f"\nchmod +x {self.managed}", f"$(rm {self.managed})",
                     f"`rm {self.managed}`", "|", "<", "2>"):
            with self.subTest(data=data):
                self.assertIsNone(self.guard("terminal", command=f"python {self.script} --label {shlex.quote(data)}"))
        self.assertIsNone(self.guard("terminal", command=f'echo "rm {self.managed}; > | &&"'))
        self.assertIsNone(self.guard("terminal", command=f"echo rm\\; {self.managed} \\> /tmp/out"))
        self.assertEqual(self.guard("terminal", command=f"'rm' '{self.managed}'")["action"], "block")

    def test_wrappers_preserve_command_identity(self) -> None:
        for wrapper in ("env VAR=value", "env -i -u UNUSED VAR=value", "command", "command -p",
                        "builtin", "sudo", "sudo -n -u root --", "sudo --user=root",
                        "env VAR=value command sudo -n"):
            with self.subTest(wrapper=wrapper):
                self.assertIsNone(self.guard("terminal", command=f"{wrapper} /usr/bin/python {self.script} --out /tmp/alpha-mv-no-voice/proposal-v1"))
                self.assertEqual(self.guard("terminal", command=f"{wrapper} /bin/rm {self.managed}")["action"], "block")
                self.assertEqual(self.guard("terminal", command=f"{wrapper} cp /tmp/in {self.managed}")["action"], "block")
        self.assertIsNone(self.guard("terminal", command=f"command -v rm {self.managed}"))
        self.assertEqual(self.guard("terminal", command=f"command -v rm > {self.managed}")["action"], "block")

    def test_explicit_working_directory_and_spaced_paths(self) -> None:
        relative = "pipeline/emoji/create/file with spaces.txt"
        for key in ("cwd", "workdir"):
            for command in (f"rm '{relative}'", f"cp /tmp/in '{relative}'", f"echo x > '{relative}'"):
                with self.subTest(key=key, command=command):
                    self.assertEqual(self.guard("terminal", command=command, **{key: str(self.skills)})["action"], "block")
            self.assertIsNone(self.guard("terminal", command=f"cp '{relative}' /tmp/out", **{key: str(self.skills)}))
        managed = shlex.quote(str(Path(self.managed).parent / "file with spaces.txt"))
        self.assertEqual(self.guard("terminal", command=f"tee {managed}")["action"], "block")
        self.assertIsNone(self.guard("terminal", command=f"cp {managed} '/tmp/file with spaces.txt'"))

    def test_omitted_workdir_never_uses_the_plugin_process_cwd(self) -> None:
        with patch.object(self.plugin.os, "getcwd", side_effect=AssertionError("process cwd is not terminal cwd")):
            for command in ("rm relative-file", "cp /tmp/in relative-file", "mv relative-file /tmp/out",
                            "chmod +x relative-file", "tee relative-file", "echo x > relative-file",
                            "sed -i '' 's/a/b/' relative-file"):
                with self.subTest(command=command):
                    result = self.guard("terminal", command=command)
                    self.assertEqual(result["action"], "block")
                    self.assertIn("known terminal working directory", result["message"])
                    self.assertIsNone(self.guard("terminal", command=command, workdir="/tmp"))
                    self.assertEqual(self.guard("terminal", command=command, cwd=str(Path(self.managed).parent))["action"], "block")
            for command in ("ls relative-file", "sed -n '1p' relative-file", "python script.py --out relative-out",
                            "echo ';'", "rm /tmp/unrelated-file", f"cp {self.managed} /tmp/out"):
                with self.subTest(command=command):
                    self.assertIsNone(self.guard("terminal", command=command))

    def test_terminal_symlink_targets(self) -> None:
        alias = self.alias / Path(self.managed).relative_to(self.plugin.MANAGED_ROOT)
        for command in (f"rm {alias}", f"cp /tmp/in {alias}", f"echo x > {alias}"):
            with self.subTest(command=command):
                self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        self.assertIsNone(self.guard("terminal", command=f"cp {alias} /tmp/out"))
        link = self.fixture_root / "target-link"
        link.symlink_to(self.managed)
        self.assertEqual(self.guard("terminal", command=f"tee {link}")["action"], "block")
        # cp into a directory can write through a child symlink.
        self.assertEqual(self.guard("terminal", command=f"cp /tmp/target-link {self.fixture_root}")["action"], "block")
        self.assertEqual(self.guard("terminal", command=f"cd /tmp && cp /tmp/target-link {self.fixture_root}")["action"], "block")

    def test_modes_and_sed_expressions_are_not_write_targets(self) -> None:
        cwd = str(Path(self.managed).parent)
        for command in ("chmod +x /tmp/out", "chmod -R 755 /tmp/out", "chmod -w /tmp/out",
                        "chmod --reference /tmp/ref /tmp/out", "chmod -- -w /tmp/out",
                        "sed -i '' 's/a/b/' /tmp/out", "sed -i.bak 's/a/b/' /tmp/out",
                        "sed --in-place -e 's/a/b/' /tmp/out", "truncate -s 0 /tmp/out"):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command, workdir=cwd))

    def test_literal_tilde_and_shell_expanded_home_are_distinct(self) -> None:
        with patch.dict("os.environ", {"HOME": str(self.alias)}):
            target = "~/profiles/image-creator/skills/pipeline/SKILL.md"
            self.assertEqual(self.guard("terminal", command=f"rm {target}")["action"], "block")
            self.assertIsNone(self.guard("terminal", command=f"rm '{target}'", workdir="/tmp"))
            self.assertIsNone(self.guard("terminal", command=f'rm "{target}"', workdir="/tmp"))

    def test_script_options_are_data_after_the_script_name(self) -> None:
        for executable in ("python", "python3.11 -u", "python -X dev", "python -O", "bash", "bash -e"):
            command = f"{executable} {self.script} -c 'rm {self.managed}'"
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))
                self.assertEqual(self.guard("terminal", command=f"{command} > {self.managed}")["action"], "block")

    def test_unrelated_commands_are_left_to_terminal_policy(self) -> None:
        commands = (
            "python -c 'print(1)'", "python -O -c 'print(1)'", "python --version",
            "node -e 'console.log(1)'", "node --eval='console.log(1)'",
            "bash -lc 'pwd'", "eval 'echo ok'", "(pwd)",
            "git log $(git merge-base main HEAD)", "git log `git merge-base main HEAD`",
            "cd /tmp", "cd /tmp && ls", "cd /tmp && python -c 'print(1)'",
            "env -S 'python -c print(1)'", "sudo -D /tmp ls",
            "echo ';'", 'echo ";"', "echo '&&' '|' '>'", "cat <<EOF\nhello\nEOF",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_template_script_paths_and_read_operands_are_allowed(self) -> None:
        for script in ('"${HERMES_SKILL_DIR}/../../scripts/thing.py"',
                       '"$HERMES_SKILL_DIR/../../scripts/thing.py"',
                       '"${HOME}/.hermes/skills/example/scripts/thing.py"',
                       '"$HOME/.hermes/skills/example/scripts/thing.py"'):
            for executable in ("python", "python -u", "env VAR=value /usr/bin/python", "bash --norc"):
                command = f"{executable} {script} --out /tmp/alpha-mv-no-voice"
                with self.subTest(command=command):
                    self.assertIsNone(self.guard("terminal", command=command))
                    self.assertEqual(self.guard("terminal", command=f"{command} > {self.managed}")["action"], "block")
                    self.assertEqual(self.guard("terminal", command=f"{command}; cp /tmp/in {self.managed}")["action"], "block")
        for command in ('ls "${HERMES_SKILL_DIR}"', 'sed -nE "1p" "${HERMES_SKILL_DIR}/SKILL.md"',
                        'sed -e "$EXPRESSION" "$FILE"', 'sed "$EXPRESSION" "$FILE"',
                        f'sed -e "$EXPRESSION" "{self.managed}"'):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_documented_runtime_command_paths_are_allowed(self) -> None:
        commands = (
            '${HERMES_SKILL_DIR}/scripts/text-emoji.sh /abs/input /abs/out',
            '"${HERMES_SKILL_DIR}/scripts/text-emoji.sh" /abs/input /abs/out',
            '$HERMES_SKILL_DIR/scripts/text-emoji.sh /abs/input /abs/out',
            '"$HERMES_SKILL_DIR/scripts/text-emoji.sh" /abs/input /abs/out',
            '"$(ghq root)/github.com/NousResearch/hermes-agent/venv/bin/python" '
            '"${HERMES_SKILL_DIR}/../../scripts/speech-media.py" analyze /tmp/a.wav',
            '$(ghq root)/github.com/NousResearch/hermes-agent/venv/bin/python '
            '"${HERMES_SKILL_DIR}/../../scripts/speech-media.py" analyze /tmp/a.wav',
            'hermes-python "${HERMES_SKILL_DIR}/../../scripts/speech-media.py" analyze /tmp/a.wav',
            '"${HOME}/bin/python" "${HERMES_SKILL_DIR}/scripts/thing.py" --out /tmp/alpha-mv-no-voice',
            '$HOME/bin/python "${HERMES_SKILL_DIR}/scripts/thing.py" --out /tmp/alpha-mv-no-voice',
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))
                self.assertEqual(self.guard("terminal", command=f"{command} > {self.managed}")["action"], "block")

    def test_runtime_command_fragments_remain_unexpanded_and_dynamic(self) -> None:
        with patch("subprocess.Popen", side_effect=AssertionError("guard must not execute commands")), \
                patch.object(self.plugin.os, "system", side_effect=AssertionError("guard must not execute commands")):
            for prefix in ("${HERMES_SKILL_DIR}", "$HERMES_SKILL_DIR", "${HOME}", "$HOME", "$(ghq root)"):
                path = prefix + "/bin/python"
                with self.subTest(path=path):
                    tokens = self.plugin._shell_tokens(f'"{path}" "${{HERMES_SKILL_DIR}}/scripts/thing.py"')
                    self.assertEqual(tokens[0].text, path)
                    self.assertTrue(tokens[0].dynamic)
                    self.assertIs(self.plugin._unwrap_command(tokens)[0], tokens[0])
                    self.assertIsNone(self.guard("terminal", command=f'"{path}" "${{HERMES_SKILL_DIR}}/scripts/thing.py"'))

    def test_runtime_placeholder_write_targets_still_fail_closed(self) -> None:
        with patch.object(Path, "resolve", side_effect=AssertionError("dynamic targets must not be resolved")):
            for target in ('"$(ghq root)/github.com/example/project/target"',
                           '"${HOME}/target"', '"${HERMES_SKILL_DIR}/target"'):
                for command in (f"cp /tmp/x {target}", f"echo x > {target}"):
                    with self.subTest(command=command):
                        result = self.guard("terminal", command=command)
                        self.assertEqual(result["action"], "block")
                        self.assertIn("unresolved", result["message"])

    def test_runtime_command_prefix_does_not_exempt_mutators_or_inline_evaluation(self) -> None:
        for prefix in ("${HOME}", "$HOME", "${HERMES_SKILL_DIR}", "$(ghq root)"):
            for invocation in (f"rm {self.managed}", f"cp /tmp/x {self.managed}",
                               f"python -c 'open(\"{self.managed}\", \"w\")'",
                               f"bash -c 'rm {self.managed}'"):
                command = f"{prefix}/bin/{invocation}"
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_other_dynamic_command_forms_and_substitutions_remain_opaque(self) -> None:
        commands = (
            f"$CMD {self.managed}",
            f"${{HOME}}/bin/$CMD {self.managed}",
            f"${{HERMES_SKILL_DIR}}/scripts/*.sh {self.managed}",
            f'"$(ghq root; cp /tmp/x {self.managed})/bin/python" script.py',
            f'"$(ghq root > {self.managed})/bin/python" script.py',
            f'"$(ghq root)$(cp /tmp/x {self.managed})/bin/python" script.py',
            f'"$(ghq root $(cp /tmp/x {self.managed}))/bin/python" script.py',
            '"$(ghq root )/bin/python" "${HERMES_SKILL_DIR}/scripts/thing.py"',
        )
        for command in commands:
            with self.subTest(command=command):
                result = self.guard("terminal", command=command)
                self.assertEqual(result["action"], "block")
                self.assertIn("Conservatively blocked", result["message"])

    def test_cwd_changes_only_affect_mutations(self) -> None:
        for directory in ("/tmp", str(self.skills), '"${HERMES_SKILL_DIR}"'):
            for suffix in ("pwd", "ls", f"python {self.script}",
                           'python "${HERMES_SKILL_DIR}/scripts/thing.py"',
                           "echo x > /tmp/out", "rm /tmp/unrelated-output"):
                command = f"cd {directory} && {suffix}"
                with self.subTest(command=command):
                    self.assertIsNone(self.guard("terminal", command=command))
            for suffix in ("rm relative-file", "echo x > relative-file", f"rm {self.managed}"):
                command = f"cd {directory} && {suffix}"
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_opaque_evaluation_with_managed_references_is_still_blocked(self) -> None:
        spaced_alias = self.fixture_root / "home alias"
        spaced_alias.symlink_to(self.plugin.MANAGED_ROOT, target_is_directory=True)
        relative = Path(self.managed).relative_to(self.plugin.MANAGED_ROOT)
        with patch.dict("os.environ", {"HOME": str(self.alias)}):
            for reference in (str(spaced_alias / relative), f"~/{relative}", f"${{HOME}}/{relative}",
                              f"$HOME/{relative}", "${HERMES_SKILL_DIR}/SKILL.md"):
                commands = (f"bash -c 'rm \"{reference}\"'",
                            f"python -c 'open(\"{reference}\", \"w\")'",
                            f"echo $(rm \"{reference}\")")
                for command in commands:
                    with self.subTest(command=command):
                        result = self.guard("terminal", command=command)
                        self.assertEqual(result["action"], "block")
                        self.assertIn("Conservatively blocked", result["message"])
        for command in (f"python -c 'print(1)' > {self.managed}",
                        f"node -e 'console.log(1)'; rm {self.managed}",
                        f"git log $(git merge-base main HEAD) > {self.managed}",
                        'python -c"open(\'${HERMES_SKILL_DIR}/SKILL.md\', \'w\')"',
                        'node --eval="require(\'fs\').unlinkSync(\'${HERMES_SKILL_DIR}/SKILL.md\')"',
                        'bash --command="rm ${HERMES_SKILL_DIR}/SKILL.md"'):
            with self.subTest(command=command):
                self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_known_mutator_unresolved_targets_remain_conservative(self) -> None:
        for command in ('rm "$TARGET"', 'cp /tmp/in "$TARGET"', 'tee "$TARGET"',
                        'echo x > "$TARGET"', 'sed -i "s/a/b/" "$TARGET"'):
            with self.subTest(command=command):
                self.assertEqual(self.guard("terminal", command=command)["action"], "block")

    def test_destructive_ancestor_operations(self) -> None:
        for target in (self.skills, self.skills.parent, self.skills.parent.parent,
                       self.plugin.MANAGED_ROOT, self.fixture_root, self.alias):
            for executable in ("rm -rf", "mv", "chmod -R 777"):
                command = f"{executable} {target}" + (" /tmp/out" if executable == "mv" else "")
                with self.subTest(command=command):
                    self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        self.assertIsNone(self.guard("terminal", command=f"rm -rf {self.plugin.MANAGED_ROOT}/plugins"))
        self.assertIsNone(self.guard("terminal", command=f"echo x > {self.fixture_root}/out"))

    def test_unresolved_writes_and_opaque_evaluation_fail_closed(self) -> None:
        commands = (
            f"cp /tmp/in {self.skills}/$TARGET",
            f"rm {self.skills}/*/SKILL.md",
            f'echo x > "{self.skills}/$TARGET"',
            f"TARGET={self.managed}; rm \"$TARGET\"",
            f"bash -c 'rm {self.managed}'",
            f"bash -lc 'rm {self.managed}'",
            f"env VAR=value sudo bash -c 'rm {self.managed}'",
            f"eval 'rm {self.managed}'",
            f". {self.managed}",
            f"python -c \"open('{self.managed}', 'w')\"",
            f"python -O -c \"open('{self.managed}', 'w')\"",
            f"python -Ic \"open('{self.managed}', 'w')\"",
            f"node --eval=\"require('fs').unlinkSync('{self.managed}')\" dummy",
            f"zsh --command 'rm {self.managed}'",
            f"fish -C 'rm {self.managed}' {self.script}",
            f"cp --target-dir={self.skills} /tmp/in",
            f"cp --target-dir {self.skills} /tmp/in",
            f"cp -at{self.skills} /tmp/in",
            f"chmod --ref=/tmp/ref {self.managed}",
            f"echo $(rm {self.managed})",
            f"echo `rm {self.managed}`",
            f"cat <(rm {self.managed})",
            f"env -S 'rm {self.managed}'",
            f"sudo -s 'rm {self.managed}'",
            f"sudo -D {self.skills} rm pipeline/SKILL.md",
            f"cd {self.skills} && rm pipeline/SKILL.md",
            f"(rm {self.managed})",
            f"echo x > '{self.managed}",
            f"cat <<EOF > {self.managed}\nx\nEOF",
        )
        for command in commands:
            with self.subTest(command=command):
                result = self.guard("terminal", command=command)
                self.assertEqual(result["action"], "block")
                self.assertIn("Conservatively blocked", result["message"])

    def test_comments_escapes_and_literal_wildcards(self) -> None:
        self.assertIsNone(self.guard("terminal", command=f"echo x # rm {self.managed}"))
        for command in (f"echo x # harmless\nrm {self.managed}",
                        f"r\\\nm {self.managed}", f"\\\n rm {self.managed}",
                        f"rm\t{self.managed}", f"rm\v{self.managed}"):
            with self.subTest(command=command):
                self.assertEqual(self.guard("terminal", command=command)["action"], "block")
        self.assertIsNone(self.guard("terminal", command="rm '/tmp/literal-$x-*'"))
        self.assertIsNone(self.guard("terminal", command=f"echo '>' {self.managed}"))

    def test_other_direct_write_methods_are_preserved(self) -> None:
        for prefix in ("*** Add File: ", "*** Update File: ", "*** Delete File: "):
            self.assertEqual(self.guard("patch", patch=f"{prefix}{self.managed}\n")["action"], "block")
        for key in ("name", "path", "file_path"):
            self.assertEqual(self.guard("skill_manage", action="patch", **{key: self.managed})["action"], "block")
        self.assertIsNone(self.guard("skill_manage", action="patch", path=self.learned))

    def test_skill_manage_create_is_left_to_create_dir(self) -> None:
        self.assertIsNone(self.guard("skill_manage", action="create", name="example"))

    def test_deleting_a_managed_link_that_points_outside_is_blocked(self) -> None:
        link = self.skills / "outside-link"
        link.symlink_to(self.fixture_root / "pointee")
        self.addCleanup(link.unlink)
        self.assertIn("maintainer-owned", self.guard("patch", patch=f"*** Delete File: {link}\n")["message"])

    def test_a_move_into_the_managed_tree_is_blocked(self) -> None:
        for header in (f"*** Move File: /tmp/in -> {self.managed}", f"*** Move File: {self.managed} -> /tmp/out",
                       f"***Update File:{self.managed}"):
            with self.subTest(header=header):
                result = self.guard("patch", patch=f"{header}\n")
                self.assertIn("maintainer-owned", result["message"])


class PrivateOverlaySkillWriteGuardTest(unittest.TestCase):
    """Private-overlay profile skill trees are maintainer-owned as well."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.plugin = load_plugin()
        temporary = tempfile.TemporaryDirectory(prefix="skill-topology-private-")
        cls.addClassCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        cls.plugin.MANAGED_ROOT = root / "hermes"
        cls.plugin.PRIVATE_ROOT = root / "private/hermes"
        cls.public_skills = cls.plugin.MANAGED_ROOT / "profiles/assistant/skills"
        cls.private_skills = cls.plugin.PRIVATE_ROOT / "profiles/assistant/skills"
        for directory in (cls.public_skills / "pipeline",
                          cls.private_skills / "technic/example",
                          cls.plugin.PRIVATE_ROOT / "skills/shared-example"):
            directory.mkdir(parents=True)
        cls.pipeline = cls.public_skills / "pipeline"
        cls.technic = str(cls.private_skills / "technic/example/SKILL.md")

    def guard(self, tool_name: str, **args: Any) -> Any:
        return self.plugin._guard_managed_skill_writes(tool_name=tool_name, args=args)

    def test_private_technic_and_pipeline_writes_are_blocked(self) -> None:
        for path in (self.technic, str(self.pipeline / "SKILL.md")):
            with self.subTest(path=path):
                self.assertEqual(self.guard("write_file", path=path, content="x")["action"], "block")
                self.assertEqual(self.guard("patch", path=path, old_string="a", new_string="b")["action"], "block")
                self.assertEqual(self.guard("skill_manage", action="patch", path=path)["action"], "block")
                self.assertEqual(self.guard("terminal", command=f"echo x > {path}")["action"], "block")

    def test_private_skill_containers_are_protected(self) -> None:
        for target in (self.private_skills, self.private_skills / "technic",
                       self.private_skills.parent, self.plugin.PRIVATE_ROOT):
            with self.subTest(target=target):
                self.assertEqual(self.guard("terminal", command=f"rm -rf {target}")["action"], "block")

    def test_private_paths_in_opaque_commands_fail_closed(self) -> None:
        result = self.guard("terminal", command=f"bash -c 'rm {self.technic}'")
        self.assertEqual(result["action"], "block")

    def test_default_private_root_is_the_overlay_checkout(self) -> None:
        fresh = load_plugin()
        self.assertEqual(
            Path.home() / "ghq" / "github.com" / "craftsamo" / "private-dotconfig" / "hermes",
            fresh.PRIVATE_ROOT,
        )

    def test_private_shared_cluster_and_plugin_skills_are_blocked(self) -> None:
        for path in (self.plugin.PRIVATE_ROOT / "skills/shared-example/x/SKILL.md",
                     self.plugin.PRIVATE_ROOT / "skills/shared-example/x/scripts/cli",
                     self.plugin.PRIVATE_ROOT / "plugins/workspace/example/skills/example/SKILL.md"):
            with self.subTest(path=path):
                self.assertEqual(self.guard("write_file", path=str(path), content="x")["action"], "block")
                self.assertEqual(self.guard("terminal", command=f"echo x > {path}")["action"], "block")
        self.assertEqual(
            self.guard("terminal", command=f"rm -rf {self.plugin.PRIVATE_ROOT / 'skills'}")["action"], "block")

    def test_private_learned_and_non_skill_paths_stay_writable(self) -> None:
        for path in (self.private_skills / "learned/x/SKILL.md",
                     self.plugin.PRIVATE_ROOT / "profiles/assistant/notes.txt",
                     self.plugin.PRIVATE_ROOT / "plugins/workspace/example/notes.txt"):
            with self.subTest(path=path):
                self.assertIsNone(self.guard("write_file", path=str(path), content="x"))
                self.assertIsNone(self.guard("terminal", command=f"echo x > {path}"))


class HomeSkillWriteGuardTest(unittest.TestCase):
    """A Hermes home's skills are written by skill_manage alone."""

    TASK = "skill-topology-home-task"

    def setUp(self) -> None:
        try:
            import hermes_constants  # noqa: F401
        except ImportError as exc:
            self.skipTest(f"Hermes runtime not importable: {exc}")
        self.plugin = load_plugin()
        temporary = tempfile.TemporaryDirectory(prefix="skill-topology-home-")
        self.addCleanup(temporary.cleanup)
        self.tmp = Path(temporary.name).resolve()
        self.plugin.MANAGED_ROOT = self.tmp / "hermes"
        self.plugin.PRIVATE_ROOT = self.tmp / "private/hermes"
        self.root = self.tmp / ".hermes"
        self.home = self.root / "profiles/worker"
        self.other = self.root / "profiles/other"
        for home in (self.root, self.home, self.other):
            (home / "skills/learned").mkdir(parents=True)
            (home / "config.yaml").write_text("skills:\n  create_dir: skills/learned\n")
        environment = patch.dict("os.environ", {"HERMES_HOME": str(self.home)})
        environment.start()
        self.addCleanup(environment.stop)
        self.skill = self.home / "skills/learned/x/SKILL.md"
        self.script = self.home / "skills/learned/x/scripts/run.py"
        self.outside = self.tmp / "outside"
        self.outside.mkdir()

    def guard(self, tool_name: str, task_id: str | None = None, **args: Any) -> Any:
        return self.plugin._guard_managed_skill_writes(tool_name=tool_name, args=args, task_id=task_id)

    def assertRefused(self, result: Any) -> None:
        self.assertIsNotNone(result)
        self.assertEqual("block", result["action"])
        self.assertIn("is a skill of a Hermes home", result["message"])

    def file_calls(self, path: Any) -> list[tuple[str, dict[str, str]]]:
        headers = (f"*** Add File: {path}", f"*** Update File: {path}", f"*** Delete File: {path}",
                   f"***Update File:{path}", f"*** Move File: {path} -> {self.outside}/out",
                   f"*** Move File: {self.outside}/in -> {path}")
        return [("write_file", {"path": str(path), "content": "x"}),
                ("patch", {"path": str(path), "old_string": "a", "new_string": "b"}),
                *(("patch", {"patch": f"*** Begin Patch\n{header}\n*** End Patch\n"}) for header in headers)]

    def test_file_tools_are_refused_in_every_home(self) -> None:
        for home in (self.home, self.other, self.root):
            for tool_name, args in self.file_calls(home / "skills/learned/x/SKILL.md"):
                with self.subTest(home=home.name, args=args):
                    self.assertRefused(self.guard(tool_name, **args))
        self.assertRefused(self.guard("write_file", path=str(self.root / "profiles/unmade/skills/y"), content="x"))

    def test_a_relative_path_is_judged_where_the_task_anchors_it(self) -> None:
        try:
            from tools.terminal_tool import clear_task_env_overrides, register_task_env_overrides
        except ImportError as exc:
            self.skipTest(f"Hermes runtime not importable: {exc}")
        self.addCleanup(clear_task_env_overrides, self.TASK)
        register_task_env_overrides(self.TASK, {"cwd": str(self.home)})
        for tool_name, args in self.file_calls("skills/learned/x/SKILL.md"):
            with self.subTest(args=args):
                self.assertRefused(self.guard(tool_name, task_id=self.TASK, **args))
        register_task_env_overrides(self.TASK, {"cwd": str(self.outside)})
        self.assertIsNone(self.guard("write_file", task_id=self.TASK, path="skills/learned/x/SKILL.md",
                                     content="x"))

    def test_a_move_split_over_two_lines_is_refused(self) -> None:
        """The runtime joins the lines, so the move would put a skill in place that the guard never saw."""
        for header in (f"*** Move File: {self.outside}/in ->\n{self.skill}",
                       f"*** Move File: {self.outside}/in\n-> {self.skill}"):
            with self.subTest(header=header):
                result = self.guard("patch", patch=f"*** Begin Patch\n{header}\n*** End Patch\n")
                self.assertEqual("block", result["action"])
                self.assertIn("whole on its own line", result["message"])

    def test_a_link_and_another_case_do_not_get_around(self) -> None:
        link = self.tmp / "link"
        link.symlink_to(self.home / "skills/learned", target_is_directory=True)
        shouted = self.root / "Profiles/worker/SKILLS/Learned/x/SKILL.md"
        for path in (link / "x/SKILL.md", shouted):
            with self.subTest(path=path):
                self.assertRefused(self.guard("write_file", path=str(path), content="x"))
                self.assertRefused(self.guard("terminal", command=f"echo x > {path}"))

    def test_a_command_on_a_link_among_the_skills_is_refused(self) -> None:
        link = self.home / "skills/learned/x"
        link.symlink_to(self.outside, target_is_directory=True)
        for command in (f"rm {link}", f"mv {link} {self.outside}/x", f"(rm {link})", f"for n in a; do rm {link}; done"):
            with self.subTest(command=command):
                self.assertRefused(self.guard("terminal", command=command))
        self.assertIsNone(self.guard("terminal", command=f"rm {self.outside}/x"))

    def test_literal_terminal_writes_are_refused(self) -> None:
        commands = (
            f"echo x > {self.skill}",
            f"echo x >> {self.other}/skills/learned/x/SKILL.md",
            f"echo x | tee {self.skill}",
            f"cp {self.outside}/in {self.skill}",
            f"cp -r {self.outside}/skills {self.home}",
            f"mv {self.skill} {self.outside}/out",
            f"mv {self.outside}/in {self.root}/skills/learned/in",
            f"sed -i '' 's/a/b/' {self.skill}",
            f"chmod +x {self.script}",
            f"rm -rf {self.home}/skills",
            f"rm -rf {self.root}/skills",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertRefused(self.guard("terminal", command=command))
        self.assertRefused(self.guard("terminal", command="echo x > skills/learned/x/SKILL.md",
                                      workdir=str(self.home)))

    def test_reads_scripts_and_writes_elsewhere_go_on(self) -> None:
        commands = (
            f"cat {self.skill}",
            f"cp {self.skill} {self.outside}/copy",
            f"cp -r {self.home}/skills/learned/x {self.outside}/copy",
            f"python3 {self.script}",
            f"python3 {self.script} > {self.outside}/log 2>&1",
            f"for n in 1 2; do python3 {self.script} $n; done",
            f"python3 -c 'open(\"{self.skill}\").read()'",
            f"echo x > {self.home}/scripts/x.sh",
            f"echo x > {self.home}/skills-notes/x.md",
            f"rm -rf {self.home}/scripts",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))
        for path in (self.home / "scripts/x.sh", self.home / "skills-notes/x.md",
                     self.root / "profiles/skills/notes.md", self.outside / "skills/learned/x/SKILL.md"):
            with self.subTest(path=path):
                self.assertIsNone(self.guard("write_file", path=str(path), content="x"))

    def test_an_opaque_command_showing_a_write_into_a_skill_is_refused(self) -> None:
        relative_home = self.skill.relative_to(self.tmp)
        commands = (
            f"cat > {self.skill} <<'EOF'\nbody\nEOF",
            f"cat > {self.skill} <<EOF\nbody\nEOF",
            f'cat > {self.skill} <<"EOF"\nbody\nEOF',
            f"cat > {self.skill} <<-EOF\n\tbody\n\tEOF",
            f"cat >> {self.skill} <<EOF\nbody\nEOF",
            f"cat >| {self.skill} <<EOF\nbody\nEOF",
            f"cat &>> {self.skill} <<EOF\nbody\nEOF",
            f'cat > "{self.skill}" <<EOF\nbody\nEOF',
            f"cat > ~/{relative_home} <<EOF\nbody\nEOF",
            f"cat > $HOME/{relative_home} <<EOF\nbody\nEOF",
            f'cat > "${{HOME}}/{relative_home}" <<EOF\nbody\nEOF',
            f"tee {self.skill} <<EOF\nbody\nEOF",
            f"cat <<EOF | tee -a {self.outside}/log {self.skill}\nbody\nEOF",
            f"cat <<EOF \\\n> {self.skill}\nbody\nEOF",
            f"cat <<EOF\nbody\nEOF\necho x > {self.skill}",
            f"cat <<A <<B\nA\nB\necho x > {self.skill}",
            f"cat <<EOF\necho x > {self.skill}",
            f"for n in a b; do echo x > {self.home}/skills/learned/$n/SKILL.md; done",
            f"(echo x > {self.skill})",
            f'echo "$(date)" > {self.skill}',
        )
        with patch.dict("os.environ", {"HOME": str(self.tmp)}):
            for command in commands:
                with self.subTest(command=command):
                    self.assertRefused(self.guard("terminal", command=command))
        self.assertRefused(self.guard("terminal", command="cat > skills/learned/x/SKILL.md <<EOF\nbody\nEOF",
                                      workdir=str(self.home)))

    def test_what_the_shell_runs_in_a_here_document_is_judged_and_its_text_is_not(self) -> None:
        run = f"$(echo x > {self.skill})"
        for body in (run, f"`rm {self.skill}`", f"don't {run}", f'say "{run}"', f"a\n${{X:-{run}}}\nb"):
            for opened, closed in (("<<EOF", "EOF"), ("<<-EOF", "\tEOF"), ("<<A <<EOF", "A\nEOF")):
                command = f"cat {opened}\n{body}\n{closed}"
                with self.subTest(command=command):
                    self.assertRefused(self.guard("terminal", command=command))
        for command in (f"cat <<'EOF'\n{run}\nEOF", f'cat <<"EOF"\n{run}\nEOF', f"cat <<\\EOF\n{run}\nEOF",
                        f"cat <<EOF\n\\{run}\nEOF", f"cat <<EOF\necho x > {self.skill}\n$(date)\nEOF",
                        f"cat <<EOF\n<(tee {self.skill})\nEOF"):
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_other_opaque_commands_go_on(self) -> None:
        commands = (
            f"cat > {self.outside}/notes.md <<'EOF'\necho x > {self.skill}\nEOF",
            f"cat > {self.outside}/notes.md <<-EOF\n\ttee {self.skill}\n\tEOF",
            f"python3 - <<'EOF'\nprint(open('{self.skill}').read())\nEOF",
            f"for n in a b; do python3 {self.script} $n > {self.outside}/log; done",
            f"for n in a b; do python3 {self.script} $n >&2; done",
            f"$(python3 {self.script}) 2>&1",
            f"echo 'unclosed {self.skill}",
            f"(cat {self.skill} | tee {self.outside}/copy)",
            f'(echo x > "$TARGET")',
            "cat > skills/learned/x/SKILL.md <<EOF\nbody\nEOF",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command))

    def test_hermes_home_is_the_running_contexts_profile(self) -> None:
        from hermes_constants import reset_hermes_home_override, set_hermes_home_override

        self.addCleanup(reset_hermes_home_override, set_hermes_home_override(self.other))
        for command in ("cat > $HERMES_HOME/skills/learned/x/SKILL.md <<EOF\nbody\nEOF",
                        "tee ${HERMES_HOME}/skills/learned/x/SKILL.md <<EOF\nbody\nEOF",
                        'for n in a; do echo x > "$HERMES_HOME/skills/learned/$n"; done',
                        "(cp draft ${HERMES_HOME}/skills/learned/x/SKILL.md)"):
            with self.subTest(command=command):
                result = self.guard("terminal", command=command)
                self.assertRefused(result)
                self.assertTrue(result["message"].startswith(f"{self.other}/skills/"), result["message"])
        self.assertIsNone(self.guard("terminal", command="(cat > $HERMES_HOMES/skills/x)"))

    def test_a_mutator_inside_a_construct_or_a_substitution_is_refused(self) -> None:
        writes = (f"cp draft {self.skill}", f"mv {self.skill} {self.outside}/out",
                  f"rm -rf {self.home}/skills", f"sed -i '' 's/a/b/' {self.skill}",
                  f"cp $SOURCE {self.skill}", f"sed -i 's/a/b/' {self.home}/skills/learned/$n/SKILL.md")
        constructs = ("if true; then {}; fi", "for n in a b; do {}; done", "while false; do {}; done",
                      "({})", "{{ {}; }}", 'echo "$({})"', "echo `{}`", 'echo "$(echo "$({})")"',
                      "case $n in a) {} ;; esac", "if false; then :; elif {}; then :; fi")
        for write in writes:
            for construct in constructs:
                command = construct.format(write)
                with self.subTest(command=command):
                    self.assertRefused(self.guard("terminal", command=command, workdir=str(self.outside)))
        for command in (f"cat <<<x > {self.skill}", f"(true) && cat <<EOF >> {self.skill}\nEOF",
                        f"echo '<<EOF'\n(echo x > {self.skill})\necho EOF",
                        f"(x $(echo ')'); echo y > {self.skill})",
                        f"# don't\n(echo x > {self.skill})",
                        f"echo x | tee >(wc -c >&2) {self.skill}", f"cp <(echo x) {self.skill}",
                        f"diff <(echo x > {self.skill}) {self.outside}/x"):
            with self.subTest(command=command):
                self.assertRefused(self.guard("terminal", command=command))

    def test_quoted_and_commented_text_in_an_opaque_command_is_data(self) -> None:
        commands = (
            f"printf '%s\\n' 'example > {self.skill}' \"$(date)\"",
            f'(echo "tee {self.skill}")',
            f"echo 'use tee {self.skill}' \"$(date)\"",
            f"(ls) # echo x > {self.skill}",
            f"for n in a; do ls; done # cp draft {self.skill}",
            f"(echo '$(echo x > {self.skill})')",
            f"(cp {self.skill} {self.outside}/copy)",
            f"if true; then sed -n 1p {self.skill}; fi",
            f"diff <(cat {self.skill}) <(sort {self.outside}/x)",
            f"cat {self.skill} | tee >(wc -l) {self.outside}/copy",
            f"echo \"<(tee {self.skill})\" \"$(date)\"",
            f'(cp draft "$TARGET/skills/x")',
            f"(echo x > $(mktemp)/skills/x)",
        )
        for command in commands:
            with self.subTest(command=command):
                self.assertIsNone(self.guard("terminal", command=command, workdir=str(self.home)))

    def test_a_delete_or_a_move_judges_the_link_itself(self) -> None:
        inside = self.home / "skills/learned/link"
        inside.symlink_to(self.outside / "pointee")
        outside = self.outside / "link"
        outside.symlink_to(self.home / "skills/learned/pointee")
        for header in (f"*** Delete File: {inside}", f"*** Move File: {inside} -> {self.outside}/moved",
                       f"*** Move File: {self.outside}/in -> {inside}"):
            with self.subTest(header=header):
                self.assertRefused(self.guard("patch", patch=f"{header}\n"))
        self.assertIsNone(self.guard("patch", patch=f"*** Delete File: {outside}\n"))
        self.assertIsNone(self.guard("patch", patch=f"*** Move File: {outside} -> {self.outside}/moved\n"))
        self.assertRefused(self.guard("write_file", path=str(outside), content="x"))
        self.assertIsNone(self.guard("write_file", path=str(inside), content="x"))

    def test_a_container_path_is_not_looked_up_on_this_host(self) -> None:
        link = self.outside / "into-skills"
        link.symlink_to(self.home / "skills", target_is_directory=True)
        stand_in = ModuleType("terminal_backends.workspace_paths")
        stand_in._resolve_path_for_task = stand_in._resolve_entry_for_task = (
            lambda text, task_id: PurePosixPath(text))
        with patch.dict("sys.modules", {stand_in.__name__: stand_in}):
            for path in (f"{link}/learned/x/SKILL.md", "/workspace/skills/x/SKILL.md"):
                with self.subTest(path=path):
                    self.assertIsNone(self.guard("write_file", path=path, content="x"))
                    self.assertIsNone(self.guard("patch", patch=f"*** Delete File: {path}\n"))

    def test_skill_manage_still_writes_a_learned_skill(self) -> None:
        self.plugin._resolve_skill_dir = lambda name: self.skill.parent
        self.plugin._skill_create_dir = lambda: self.home / "skills/learned"
        self.assertIsNone(self.guard("skill_manage", action="create", name="x", content="c"))
        for action in ("patch", "edit", "write_file", "delete"):
            with self.subTest(action=action):
                self.assertIsNone(self.guard("skill_manage", action=action, name="x"))
        self.assertIsNone(self.guard("skill_manage", operations=[
            {"action": "create", "name": "y", "content": "c"}, {"action": "patch", "name": "x"}]))

    def test_the_maintainers_message_comes_first(self) -> None:
        self.plugin.MANAGED_ROOT = self.root
        managed = self.root / "skills/pipeline/SKILL.md"
        for result in (self.guard("write_file", path=str(managed), content="x"),
                       self.guard("patch", patch=f"*** Move File: {self.skill} -> {managed}\n"),
                       self.guard("terminal", command=f"echo x > {managed}")):
            self.assertIn("maintainer-owned", result["message"])

    def test_a_path_that_cannot_be_resolved_refuses_the_call(self) -> None:
        with patch.object(self.plugin.file_targets, "targets", side_effect=RuntimeError("no backend")):
            for tool_name, args in self.file_calls(self.outside / "x"):
                with self.subTest(args=args):
                    result = self.guard(tool_name, **args)
                    self.assertEqual("block", result["action"])
                    self.assertIn("Could not resolve", result["message"])
                    self.assertIn("no backend", result["message"])


class SkillManageNamedEditGuardTest(unittest.TestCase):
    """skill_manage names its target; only skills under skills.create_dir may change."""

    def setUp(self) -> None:
        self.plugin = load_plugin()
        temporary = tempfile.TemporaryDirectory(prefix="skill-topology-named-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        self.plugin.MANAGED_ROOT = root / "hermes"
        self.plugin.PRIVATE_ROOT = root / "private/hermes"
        home = root / "home"
        self.create_dir = home / "skills/learned"
        self.skills = {
            "mine": self.create_dir / "mine",
            "notes": self.plugin.PRIVATE_ROOT / "agents/assistant/skills/technic/notes",
            "cluster": self.plugin.PRIVATE_ROOT / "skills/shared-example/projects/cluster",
            "upstream": root / "upstream/skills/apple/upstream",
            "other-learned": root / "other/skills/learned/other-learned",
        }
        for skill in self.skills.values():
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text("---\nname: x\n---\n")
        # A managed link in the profile's own skill root still resolves to the shelf.
        (home / "skills/technic").symlink_to(self.skills["notes"].parent, target_is_directory=True)
        self.skills["linked"] = home / "skills/technic/notes"
        # A link placed inside learned/ that points out of it is not learned.
        (self.create_dir / "escaped").symlink_to(self.skills["upstream"], target_is_directory=True)
        self.skills["escaped"] = self.create_dir / "escaped"
        self.lookups: list[str] = []

        def resolve(name: str) -> Path | None:
            self.lookups.append(name)
            return self.skills.get(name)

        self.plugin._resolve_skill_dir = resolve
        self.plugin._skill_create_dir = lambda: self.create_dir

    def guard(self, **args: Any) -> Any:
        return self.plugin._guard_managed_skill_writes(tool_name="skill_manage", args=args)

    def assertBlocked(self, result: Any, name: str) -> None:
        self.assertIsNotNone(result)
        self.assertEqual("block", result["action"])
        self.assertIn(f"Skill '{name}'", result["message"])

    def test_flat_edits_by_bare_name_are_blocked(self) -> None:
        for name in ("notes", "cluster", "upstream", "other-learned", "linked", "escaped"):
            for action, extra in (("patch", {"old_string": "a", "new_string": "b"}),
                                  ("patch", {"content": "x"}),
                                  ("edit", {"content": "x"}),
                                  ("write_file", {"file_path": "references/new.md", "file_content": "x"}),
                                  ("remove_file", {"file_path": "references/old.md"}),
                                  ("delete", {})):
                with self.subTest(name=name, action=action):
                    self.assertBlocked(self.guard(action=action, name=name, **extra), name)

    def test_batched_edits_are_blocked(self) -> None:
        result = self.guard(operations=[
            {"action": "write_file", "name": "notes", "file_path": "references/new.md", "file_content": "x"},
        ])
        self.assertBlocked(result, "notes")
        result = self.guard(name="cluster", operations=[
            {"action": "patch", "old_string": "a", "new_string": "b", "file_path": "references/x.md"},
        ])
        self.assertBlocked(result, "cluster")

    def test_one_managed_target_blocks_the_whole_batch(self) -> None:
        result = self.guard(operations=[
            {"action": "create", "name": "fresh", "content": "x"},
            {"action": "patch", "name": "mine", "old_string": "a", "new_string": "b"},
            {"action": "patch", "name": "notes", "old_string": "a", "new_string": "b"},
        ])
        self.assertBlocked(result, "notes")

    def test_learned_skills_stay_editable(self) -> None:
        self.assertIsNone(self.guard(action="patch", name="mine", old_string="a", new_string="b"))
        self.assertIsNone(self.guard(action="delete", name="mine"))
        self.assertIsNone(self.guard(operations=[
            {"action": "patch", "name": "mine", "old_string": "a", "new_string": "b"},
            {"action": "write_file", "name": "mine", "file_path": "references/new.md", "file_content": "x"},
        ]))

    def test_create_dir_reached_through_a_link_is_still_learned(self) -> None:
        alias = self.create_dir.parent.parent.parent / "home-alias"
        alias.symlink_to(self.create_dir.parent.parent, target_is_directory=True)
        self.plugin._skill_create_dir = lambda: alias / "skills/learned"
        self.assertIsNone(self.guard(action="patch", name="mine", old_string="a", new_string="b"))
        self.assertBlocked(self.guard(action="patch", name="notes", old_string="a", new_string="b"), "notes")

    def test_creates_and_unknown_names_are_left_to_the_tool(self) -> None:
        self.assertIsNone(self.guard(action="create", name="notes", content="x"))
        self.assertIsNone(self.guard(operations=[{"action": "create", "name": "fresh", "content": "x"}]))
        self.assertEqual([], self.lookups, "a create is never resolved")
        self.assertIsNone(self.guard(action="patch", name="missing", old_string="a", new_string="b"))
        self.assertIsNone(self.guard(operations="not a list"))
        self.assertIsNone(self.guard(operations=[]))

    def test_an_unavailable_lookup_fails_closed(self) -> None:
        def broken(name: str) -> Path | None:
            raise ImportError("no skill_manager_tool")

        self.plugin._resolve_skill_dir = broken
        for args in ({"action": "patch", "name": "mine", "old_string": "a", "new_string": "b"},
                     {"operations": [{"action": "write_file", "name": "mine", "file_path": "references/x.md",
                                      "file_content": "x"}]}):
            with self.subTest(args=args):
                result = self.guard(**args)
                self.assertEqual("block", result["action"])
                self.assertIn("Could not resolve", result["message"])

    def test_an_unset_create_dir_leaves_nothing_editable(self) -> None:
        self.plugin._skill_create_dir = lambda: None
        self.assertBlocked(self.guard(action="patch", name="mine", old_string="a", new_string="b"), "mine")


class SkillManageRuntimeLookupTest(unittest.TestCase):
    """The guard reaches the runtime's own lookup by the names it imports."""

    def test_runtime_lookup_resolves_external_and_learned_skills(self) -> None:
        try:
            from agent import skill_utils
            from tools import skill_manager_tool  # noqa: F401
        except ImportError as exc:
            self.skipTest(f"Hermes runtime not importable: {exc}")
        plugin = load_plugin()
        temporary = tempfile.TemporaryDirectory(prefix="skill-topology-runtime-")
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        home, shelf = root / "home", root / "shelf"
        for skill in (home / "skills/learned/mine", shelf / "shelf-notes"):
            skill.mkdir(parents=True)
            (skill / "SKILL.md").write_text(f"---\nname: {skill.name}\ndescription: x\n---\n")
        (home / "config.yaml").write_text(
            f"skills:\n  external_dirs:\n    - {shelf}\n  create_dir: skills/learned\n")
        clear = getattr(skill_utils, "_external_dirs_cache_clear", lambda: None)
        clear()
        self.addCleanup(clear)
        with patch.dict("os.environ", {"HERMES_HOME": str(home)}):
            clear()
            blocked = plugin._guard_managed_skill_writes(tool_name="skill_manage", args={"operations": [
                {"action": "write_file", "name": "shelf-notes", "file_path": "references/new.md",
                 "file_content": "x"}]})
            allowed = plugin._guard_managed_skill_writes(tool_name="skill_manage", args={"operations": [
                {"action": "patch", "name": "mine", "old_string": "a", "new_string": "b"}]})
        self.assertEqual("block", blocked["action"])
        self.assertIn("Skill 'shelf-notes'", blocked["message"])
        self.assertIsNone(allowed)


if __name__ == "__main__":
    unittest.main()
