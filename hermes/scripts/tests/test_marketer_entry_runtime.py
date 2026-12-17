"""Offline integration with the current public candidate and real Hermes source.

Run with the provisioned Hermes venv and source PYTHONPATH. The Marketer tree
comes from this test's own checkout, not a private overlay or live profile.
Only the Markdown of the Marketer skills (kernel, workflows, technics) is copied,
never config/persona/runtime state.

Each case runs in a fresh child with HOME/HERMES_HOME set before Hermes imports.
Only plugin discovery/hooks, usage bookkeeping and terminal backend acquisition
are isolated; the file backend is the real native ShellFileOperations reader. No
agent, provider, chat, credential, session DB or model is started. Assertions
exercise the actual scanner/index/lookup/read-dedup contracts, never a
simulated model turn or LLM entry-selection outcome.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile

import pytest


# The kernel, eight workflows at <mode>/<deliverable> and six technics at technic/<name>.
KERNEL = "marketer-pipeline"
WORKFLOWS = {
    "plan-discovery": "plan/discovery", "plan-positioning": "plan/positioning",
    "plan-offer": "plan/offer", "plan-channels": "plan/channels", "plan-campaign": "plan/campaign",
    "review-strategy": "review/strategy", "review-content": "review/content",
    "analyze-outcomes": "analyze/outcomes",
}
TECHNICS = ("x-channel", "substack-channel", "note-channel", "zenn-channel", "x-ranking", "strategy-check")
SKILL_DIRS = {
    KERNEL: "pipeline", **WORKFLOWS, **{name: f"technic/{name}" for name in TECHNICS},
}
EXPECTED = set(SKILL_DIRS)
COUNT = len(EXPECTED)
ALLOW = {"skills_list", "skill_view", "read_file"}
CASES = ("discovery", "entry_reads", "contained_paths", "recovery_paths", "dedup_reset", "index_cache")
TREE = Path("hermes/profiles/marketer/skills")
# State and browsing stay beside the kernel; a workflow carries no references of its own.
KERNEL_REFS = ("references/state.md", "references/browsing.md")


@pytest.mark.parametrize("case", CASES)
def test_marketer_entry_runtime(case):
    candidate = Path(__file__).resolve().parents[3]
    assert (candidate / TREE / "pipeline/SKILL.md").is_file()
    # Resolve source without importing Hermes (imports can capture HOME).
    roots = [Path(p).resolve() for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    source = next((p for p in roots if (p / "agent/skill_utils.py").is_file()), None)
    if source is None:
        pytest.fail("PYTHONPATH must explicitly include the Hermes source checkout")
    with tempfile.TemporaryDirectory(prefix="marketer-entry-runtime-") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        home.mkdir()
        (home / ".hermes").mkdir()
        # Do not inherit tokens, config selectors, plugin paths or session IDs.
        env = {
            "HOME": str(home), "HERMES_HOME": str(home / ".hermes"),
            "XDG_CONFIG_HOME": str(home / ".config"), "XDG_CACHE_HOME": str(home / ".cache"),
            "TMPDIR": str(sandbox), "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(source), "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "TERMINAL_ENV": "local", "TERMINAL_CWD": str(home),
            "HERMES_NATIVE_FILE_READ": "1", "HERMES_PLATFORM": "telegram", "LANG": "en_US.UTF-8",
        }
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--child",
             case, str(sandbox), str(candidate / TREE), str(source)],
            cwd=home, env=env, text=True, capture_output=True, timeout=120,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        report = json.loads(result.stdout)
        assert report == {"case": case, "marketer_names": sorted(EXPECTED), "count": COUNT}


def same_text(read_full, path, expected, task):
    """``path`` read through the real ``read_file`` equals the document ``expected``, ignoring trailing newlines."""
    assert read_full(path, task).rstrip("\n") == expected.read_text(encoding="utf-8").rstrip("\n")


def _child(case, sandbox, candidate_tree, source):
    import logging
    import socket
    from contextlib import ExitStack
    from unittest.mock import patch

    from runtime_files import file_modules  # imported here: the sandbox's audit hook refuses later reads of tests/
    from skill_roots import index_rows  # the child runs as a script: its directory is on sys.path

    logging.disable(logging.CRITICAL)
    home = sandbox / "home"
    assert Path.home().resolve() == home
    assert Path(os.environ["HERMES_HOME"]).resolve() == home / ".hermes"
    assert not any(name == "agent" or name.startswith("tools.") for name in sys.modules)

    def deny_network(*args, **kwargs):
        raise AssertionError("Network is forbidden in candidate integration")

    # Defense in depth: even dependencies bypassing the patched socket methods
    # cannot connect/bind, spawn a command, or open live user files.
    code_roots = (source, Path(sys.base_prefix).resolve(), Path(sys.prefix).resolve(),
                  Path("/usr"), Path("/System/Library"), Path("/Library/Apple"))

    def audit(event, args):
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto",
                     "subprocess.Popen", "os.system", "os.posix_spawn"}:
            raise AssertionError("External execution/network forbidden")
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0])).resolve()
            if path in {Path("/proc/1/cgroup"), Path("/proc/self/mountinfo")} and args[1] == "r":
                return  # load_config's read-only container probe; refusing it fails config open
            mode, flags = args[1:3]
            write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
            )
            if path.is_relative_to(sandbox):
                return
            if write:
                raise AssertionError("Write outside isolated temporary HOME forbidden")
            if path.is_relative_to(candidate_tree) and path.suffix == ".md":
                return
            if path.name in {".env", "auth.json", "config.yaml", "SOUL.md"}:
                raise AssertionError("Non-fixture configuration/credentials forbidden")
            if any(path.is_relative_to(root) for root in code_roots):
                return
            raise AssertionError("Read outside candidate docs/source/runtime forbidden")

    # Importing the native file backend pulls in hermes_cli.auth, whose constants
    # resolve Hermes' own provenance with `git` once per process. Resolve it before
    # the sandbox is armed; nothing under test may spawn a command afterwards.
    from hermes_cli.version_info import get_version_info

    get_version_info()
    sys.addaudithook(audit)
    with ExitStack() as stack:
        for name in ("connect", "connect_ex", "sendto"):
            stack.enter_context(patch.object(socket.socket, name, deny_network))
        for name in ("create_connection", "getaddrinfo"):
            stack.enter_context(patch.object(socket, name, deny_network))

        skills = home / ".hermes/skills"
        tree = skills
        kernel_tree = tree / SKILL_DIRS[KERNEL]
        for path in candidate_tree.rglob("*.md"):
            assert not path.is_symlink() and path.resolve().is_relative_to(candidate_tree)
            target = tree / path.relative_to(candidate_tree)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        assert (kernel_tree / "SKILL.md").is_file()
        # Synthetic, not copied from either candidate's private config.
        (home / ".hermes/config.yaml").write_text(
            "skills:\n  external_dirs: []\n  disabled: []\n  template_vars: true\n"
            "  inline_shell: false\nplugins:\n  enabled: []\n", encoding="utf-8",
        )

        import hermes_cli.plugins as plugins

        stack.enter_context(patch.object(plugins.PluginManager, "discover_and_load", return_value=None))
        stack.enter_context(patch.object(plugins, "discover_plugins", return_value=None))
        stack.enter_context(patch.object(plugins, "start_background_plugin_discovery", return_value=None))
        stack.enter_context(patch.object(plugins, "invoke_hook", return_value=[]))

        from agent import skill_utils as su

        stack.enter_context(patch.object(su, "get_external_skills_dirs", return_value=[]))
        stack.enter_context(patch.object(su, "get_project_skills_dirs", return_value=[]))

        from agent import prompt_builder as pb
        from tools import skills_tool as st
        from tools import skills_tool_plugin as sp

        find_all_skills = getattr(st, "find_all_skills", None) or st._find_all_skills  # renamed in newer runtimes
        from tools import skill_usage
        from tools.registry import registry

        for name in ("bump_use", "bump_view"):
            stack.enter_context(patch.object(skill_usage, name, return_value=None))
        stack.enter_context(patch.object(sp, "_mark_background_review_read", return_value=None))
        stack.enter_context(patch.object(st, "_mark_background_review_read", return_value=None))
        st._SKILLS_CACHE.clear()
        st.reset_skill_view_dedup()
        pb.clear_skills_system_prompt_cache(clear_snapshot=True)

        def index():
            return pb.build_skills_system_prompt(available_tools=ALLOW, available_toolsets={"skills", "file"})

        def rows(prompt):
            return dict(index_rows(prompt))

        def view(name, file_path=None, task="entry-runtime"):
            assert registry.get_entry("skill_view").handler is st._skill_view_with_bump
            return json.loads(registry.dispatch("skill_view", {"name": name, "file_path": file_path}, task_id=task))

        def body_matches(payload, path, *, rendered=False):
            assert payload.get("success"), "Expected real skill body"
            expected = path.read_text(encoding="utf-8")
            if rendered:
                expected = expected.replace("${HERMES_SKILL_DIR}", str(path.parent))
            assert payload.get("content") == expected, "Body must match the candidate document"

        def check_discovery():
            files = list(su.iter_skill_index_files(skills, "SKILL.md"))
            assert len(files) == COUNT
            assert {su.parse_frontmatter(p.read_text(encoding="utf-8"))[0]["name"] for p in files} == EXPECTED
            found = find_all_skills()
            assert len(found) == COUNT and {s["name"] for s in found} == EXPECTED
            prompt = index()
            visible = rows(prompt)
            assert len(visible) == COUNT and set(visible) == EXPECTED and len(set(visible.values())) == COUNT
            for name, desc in visible.items():
                assert 0 < len(desc) <= 60
                path = tree / SKILL_DIRS[name] / "SKILL.md"
                fm, _ = su.parse_frontmatter(path.read_text(encoding="utf-8"))
                assert desc == su.extract_skill_description(fm)
                assert "skill" not in desc.lower(), "A Marketer skill must not describe itself as a generic skill"
                if name in WORKFLOWS:
                    assert name.split("-", 1)[0] in desc[:60].lower(), "Mode must be distinguishable up front"
            listing = json.loads(st.skills_list())
            assert listing["count"] == COUNT and {s["name"] for s in listing["skills"]} == EXPECTED
            return prompt

        def workflow_turn(name, task):
            payload = view(name, task=task)
            body_matches(payload, tree / WORKFLOWS[name] / "SKILL.md", rendered=True)
            return payload

        def arm_file_reads():
            """The real native ``read_file`` against the sandbox; returns ``read_full``, the cache reset and the tracker."""
            from agent.conversation_compression import _reset_read_dedup_caches
            from tools import skill_manager_guards
            from tools.environments.local import LocalEnvironment

            ft, fp, tracking, operations = file_modules()
            ShellFileOperations = operations.ShellFileOperations

            # No terminal environment creation/cleanup thread. The real native
            # backend reads the actual temp file, retaining pagination/redaction.
            backend = ShellFileOperations(object.__new__(LocalEnvironment), cwd=str(home))
            backend.env.cwd = str(home)
            assert backend._native_read_enabled()
            stack.enter_context(patch.object(ft, "_get_file_ops", return_value=backend))
            stack.enter_context(patch.object(fp, "_terminal_env_type_for_task", return_value="local"))
            stack.enter_context(patch.object(skill_manager_guards, "mark_background_review_skill_read", return_value=None))

            def read_full(path, task):
                assert registry.get_entry("read_file").handler is ft._handle_read_file
                offset, chunks = 1, []
                while True:
                    payload = json.loads(registry.dispatch("read_file", {"path": str(path), "offset": offset}, task_id=task))
                    assert not payload.get("error")
                    chunks.append(re.sub(r"^\d+\|", "", payload["content"], flags=re.MULTILINE))
                    if not payload.get("truncated"):
                        return "".join(chunks)
                    offset = payload["next_offset"]  # real hint only, never guessed or respelled

            return read_full, _reset_read_dedup_caches, tracking

        try:
            if case == "discovery":
                check_discovery()

            elif case == "entry_reads":
                # A scripted sequence of real tool calls, not a simulated model
                # turn or evidence about LLM entry-selection.
                task = "scripted-followups"
                kernel = view(KERNEL, task=task)
                body_matches(kernel, kernel_tree / "SKILL.md", rendered=True)
                workflow_turn("plan-campaign", task)
                review = workflow_turn("review-content", task)
                assert "which owns acceptance" in " ".join(review["content"].split())
                analysis = workflow_turn("analyze-outcomes", task)
                assert "measured zero" in analysis["content"]
                for reference in KERNEL_REFS:
                    body_matches(view(KERNEL, reference, task), kernel_tree / reference)
                # The harness retained the complete kernel, so later turns need
                # no kernel read. This assertion tests tool behavior, not intent.
                assert kernel["content"]
                assert view(KERNEL, task=task)["content_returned"] is False

                # A target platform change only loads the changed technic.
                note = view("note-channel", task="target-change")
                body_matches(note, tree / SKILL_DIRS["note-channel"] / "SKILL.md")
                zenn = view("zenn-channel", task="target-change")
                body_matches(zenn, tree / SKILL_DIRS["zenn-channel"] / "SKILL.md")
                assert note["content"] != zenn["content"]
                repeat_note = view("note-channel", task="target-change")
                assert repeat_note["content_returned"] is False

            elif case == "contained_paths":
                deep = max(kernel_tree.rglob("*.md"), key=lambda p: len(p.relative_to(kernel_tree).parts))
                assert len(deep.relative_to(kernel_tree).parts) >= 2
                body_matches(json.loads(st.skill_view(KERNEL, str(deep.relative_to(kernel_tree)))), deep)
                synthetic = kernel_tree / "references/depth/one/two/three/doc.md"
                synthetic.parent.mkdir(parents=True)
                synthetic.write_text("Synthetic deeply contained body.\n", encoding="utf-8")
                body_matches(view(KERNEL, str(synthetic.relative_to(kernel_tree))), synthetic)
                outside = skills / "outside.md"
                outside.write_text("Synthetic outside body.\n", encoding="utf-8")
                (kernel_tree / "escape.md").symlink_to(outside)
                for name, bad in (
                    (KERNEL, "../outside.md"), (KERNEL, str(outside)),
                    (KERNEL, "escape.md"), (KERNEL, "missing/deep/doc.md"),
                    ("review-content", "references/missing-file.md"),
                    ("x-channel", "references/missing-file.md"),
                ):
                    result = json.loads(st.skill_view(name, bad))
                    assert result.get("success") is False and "content" not in result

            elif case == "recovery_paths":
                from agent.skill_preprocessing import substitute_template_vars

                read_full, _, tracking = arm_file_reads()

                def documented(owner, template, technic=None):
                    """The path ``owner`` documents, resolved as the runtime resolves its tokens."""
                    owner_dir = tree / SKILL_DIRS[owner]
                    assert template in (owner_dir / "SKILL.md").read_text(encoding="utf-8")
                    resolved = substitute_template_vars(template, owner_dir, None)
                    return Path(resolved.replace("<name>", technic) if technic else resolved)

                for workflow in WORKFLOWS:
                    task = f"documented-recovery-{workflow}"
                    own_path = tree / WORKFLOWS[workflow] / "SKILL.md"

                    # The workflow: loaded, unchanged on repeat, recovered from its own documented path.
                    body_matches(view(workflow, task=task), own_path, rendered=True)
                    repeat = view(workflow, task=task)
                    assert repeat["status"] == "unchanged" and repeat["content_returned"] is False
                    same_text(read_full, documented(workflow, "${HERMES_SKILL_DIR}/SKILL.md"), own_path, task)

                    # The kernel, recovered from the workflow through ../../pipeline/SKILL.md.
                    body_matches(view(KERNEL, task=task), kernel_tree / "SKILL.md", rendered=True)
                    assert view(KERNEL, task=task)["status"] == "unchanged"
                    kernel_path = documented(workflow, "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md")
                    assert kernel_path.resolve() == (kernel_tree / "SKILL.md").resolve()
                    same_text(read_full, kernel_path, kernel_tree / "SKILL.md", task)

                    # Each technic, recovered from the workflow through ../../technic/<name>/SKILL.md.
                    for technic in TECHNICS:
                        technic_path = tree / SKILL_DIRS[technic] / "SKILL.md"
                        body_matches(view(technic, task=task), technic_path)
                        assert view(technic, task=task)["status"] == "unchanged"
                        recovered = documented(workflow, "${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md", technic)
                        assert recovered.resolve() == technic_path.resolve()
                        same_text(read_full, recovered, technic_path, task)
                tracking._read_tracker.clear()

            elif case == "dedup_reset":
                read_full, _reset_read_dedup_caches, tracking = arm_file_reads()

                task = "isolated-recovery"
                root_path = kernel_tree / "SKILL.md"
                child_ref = "references/browsing.md"
                child_path = kernel_tree / child_ref

                body_matches(view(KERNEL, task=task), root_path, rendered=True)
                body_matches(view(KERNEL, child_ref, task), child_path)
                # Root and child dedup independently: both were just loaded, so
                # both repeats are now unchanged with no content.
                for name, ref in ((KERNEL, None), (KERNEL, child_ref)):
                    repeat = view(name, ref, task)
                    assert repeat["status"] == "unchanged" and repeat["content_returned"] is False
                    assert "content" not in repeat

                same_text(read_full, root_path, root_path, task)
                same_text(read_full, child_path, child_path, task)
                assert view(KERNEL, task=task)["status"] == "unchanged"
                reread = json.loads(registry.dispatch("read_file", {"path": str(root_path)}, task_id=task))
                assert reread["status"] == "unchanged" and reread["content_returned"] is False
                blocked = json.loads(registry.dispatch("read_file", {"path": str(root_path)}, task_id=task))
                assert "BLOCKED" in blocked["error"]

                _reset_read_dedup_caches(task)
                body_matches(view(KERNEL, task=task), root_path, rendered=True)
                body_matches(view(KERNEL, child_ref, task), child_path)
                same_text(read_full, root_path, root_path, task)
                _reset_read_dedup_caches(task)
                tracking._read_tracker.clear()

            elif case == "index_cache":
                before = check_discovery()
                added = tree / "synthetic-new-entry/SKILL.md"
                added.parent.mkdir()
                added.write_text(
                    "---\nname: synthetic-new-entry\ndescription: Synthetic cache invalidation probe.\n---\n# Probe\n",
                    encoding="utf-8",
                )
                assert added in set(su.iter_skill_index_files(skills, "SKILL.md"))
                # Older runtimes keep the cached index until it is cleared; newer ones notice
                # the new file on their own. Either is fine; a half-updated index is not.
                assert set(rows(index())) in (set(rows(before)), EXPECTED | {"synthetic-new-entry"})
                pb.clear_skills_system_prompt_cache(clear_snapshot=True)
                assert set(rows(index())) == EXPECTED | {"synthetic-new-entry"}
            else:
                raise AssertionError("Unknown test case")
        finally:
            st.reset_skill_view_dedup()
            st._SKILLS_CACHE.clear()
            pb.clear_skills_system_prompt_cache(clear_snapshot=True)


if __name__ == "__main__":
    # Do not let assertion rewriting or traceback locals expose candidate text.
    import traceback

    try:
        assert len(sys.argv) == 6 and sys.argv[1] == "--child"
        _child(sys.argv[2], *(Path(p).resolve() for p in sys.argv[3:]))
        print(json.dumps({"case": sys.argv[2], "marketer_names": sorted(EXPECTED), "count": COUNT}))
    except BaseException as error:
        frames = [(frame.f_code.co_name, line) for frame, line in traceback.walk_tb(error.__traceback__)]
        print(json.dumps({"case": sys.argv[2], "error_type": type(error).__name__, "frames": frames}))
        sys.exit(1)
