"""Opt-in, offline integration with the real Hermes source and the public
Searcher candidate docs (kernel + 4 workflows + 7 service technics), no private
checkout.

Empty PYTHONPATH skips (offline default); an explicit PYTHONPATH lacking a
real Hermes source checkout fails. The candidate tree resolves relative to
this file in the public repo, never an absolute /Users path or live HOME.
Missing or unexpected candidate instructions fail rather than skip.

Only Searcher's skills Markdown is copied, never config/persona/runtime
state; no synthetic SKILL.md fixtures land in the tracked tree - everything
lives under a temporary directory for the run.

Each case runs in a fresh child with HOME/HERMES_HOME set before Hermes
imports. Only plugin discovery/hooks and usage bookkeeping are mocked; the
scanner, index, lookup, read-dedup paths, and native file-read backend are
real - structural fixtures, not proof of model behavior.
"""

from __future__ import annotations

import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

import pytest


# Workflow name -> its directory under the skills root: <method>/<deliverable>.
WORKFLOW_DIR = {"lookup-answer": "lookup/answer", "lookup-fact-pack": "lookup/fact-pack",
                "sweep-list": "sweep/list", "hunt-source-map": "hunt/source-map"}
WORKFLOWS = tuple(WORKFLOW_DIR)
SERVICES = ("x", "youtube", "note", "substack", "evm", "solana", "hyperliquid")
TECHNICS = tuple(f"{service}-retrieval" for service in SERVICES)
KERNEL = "searcher-pipeline"
EXPECTED = {KERNEL} | set(WORKFLOWS) | set(TECHNICS)
DOCUMENTS = {"pipeline/SKILL.md", *(f"{directory}/SKILL.md" for directory in WORKFLOW_DIR.values()),
             *(f"technic/{name}/SKILL.md" for name in TECHNICS)}
ALLOW = {"skills_list", "skill_view", "read_file"}
CASES = ("discovery", "reads_and_reuse", "recovery", "relocation")
TREE = Path("hermes/profiles/searcher/skills")


@pytest.mark.parametrize("case", CASES)
def test_searcher_entry_runtime(case):
    raw = os.environ.get("PYTHONPATH", "")
    if not raw:
        pytest.skip("Set PYTHONPATH to the Hermes source checkout for runtime integration")
    roots = [Path(p).resolve() for p in raw.split(os.pathsep) if p]
    source = next((p for p in roots if (p / "agent/skill_utils.py").is_file()), None)
    if source is None:
        pytest.fail("PYTHONPATH must explicitly include the Hermes source checkout")

    repo_root = Path(__file__).resolve().parents[3]
    candidate_tree = (repo_root / TREE).resolve()
    docs = sorted(candidate_tree.rglob("*.md"))
    assert {p.relative_to(candidate_tree).as_posix() for p in docs} == DOCUMENTS, (
        "Searcher must have exactly its kernel, four workflows and seven service technics"
    )

    with tempfile.TemporaryDirectory(prefix="searcher-entry-runtime-") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        home.mkdir()
        hermes_home = home / ".hermes"
        hermes_home.mkdir()
        # Do not inherit tokens, config selectors, plugin paths or session IDs.
        env = {
            "HOME": str(home), "HERMES_HOME": str(hermes_home), "TMPDIR": str(sandbox),
            "XDG_CONFIG_HOME": str(home / ".config"), "XDG_CACHE_HOME": str(home / ".cache"),
            "PATH": "/usr/bin:/bin", "PYTHONPATH": str(source), "LANG": "en_US.UTF-8",
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "TERMINAL_ENV": "local",
            "TERMINAL_CWD": str(home), "HERMES_NATIVE_FILE_READ": "1",
            "HERMES_PLATFORM": "telegram",
        }
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--child",
             case, str(sandbox), str(candidate_tree), str(source)],
            cwd=home, env=env, text=True, capture_output=True, timeout=120,
        )
        # Child emits only public case/name/count diagnostics, never file bodies.
        assert result.returncode == 0, result.stdout
        report = json.loads(result.stdout)
        assert report == {"case": case, "searcher_names": sorted(EXPECTED), "count": len(EXPECTED)}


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
        for target, name in ((socket.socket, "connect"), (socket.socket, "connect_ex"),
                             (socket.socket, "sendto"), (socket, "create_connection"),
                             (socket, "getaddrinfo")):
            stack.enter_context(patch.object(target, name, deny_network))

        skills = home / ".hermes/skills"
        docs = sorted(candidate_tree.rglob("*.md"))
        assert len(docs) == len(DOCUMENTS), "Candidate tree must hold the kernel, workflows and technics"
        for path in docs:
            assert not path.is_symlink() and path.resolve().is_relative_to(candidate_tree)
            target = skills / path.relative_to(candidate_tree)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(path.read_bytes())
        root_path = skills / "pipeline/SKILL.md"
        workflow_path = {name: skills / directory / "SKILL.md" for name, directory in WORKFLOW_DIR.items()}
        technic_path = {name: skills / "technic" / name / "SKILL.md" for name in TECHNICS}
        assert root_path.is_file() and all(p.is_file() for p in (*workflow_path.values(), *technic_path.values()))

        def skill_path(name):
            if name == KERNEL:
                return root_path
            return workflow_path[name] if name in workflow_path else technic_path[name]

        # Synthetic, not copied from any private config.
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
            return json.loads(registry.dispatch("skill_view",
                {"name": name, "file_path": file_path}, task_id=task,
            ))

        def body_matches(payload, path, *, rendered=False):
            assert payload.get("success"), "Expected real skill body"
            expected = path.read_text(encoding="utf-8")
            if rendered:
                expected = expected.replace("${HERMES_SKILL_DIR}", str(path.parent))
            assert payload.get("content") == expected, "Body must match the candidate document"

        def check_discovery():
            count = len(EXPECTED)
            files = list(su.iter_skill_index_files(skills, "SKILL.md"))
            assert len(files) == count
            assert {su.parse_frontmatter(p.read_text(encoding="utf-8"))[0]["name"] for p in files} == EXPECTED
            found = find_all_skills()
            assert len(found) == count and {s["name"] for s in found} == EXPECTED
            prompt = index()
            visible = rows(prompt)
            assert len(visible) == count and set(visible) == EXPECTED
            assert len(set(visible.values())) == count
            for name, desc in visible.items():
                assert 0 < len(desc) <= 60
                path = skill_path(name)
                fm, _ = su.parse_frontmatter(path.read_text(encoding="utf-8"))
                assert su.parse_frontmatter(path.read_text(encoding="utf-8")[:4000])[0] == fm
                assert desc == su.extract_skill_description(fm)
                if name in WORKFLOWS:
                    assert name.split("-", 1)[0].lower() in desc.lower()
            listing = json.loads(st.skills_list())
            assert listing["count"] == count and {s["name"] for s in listing["skills"]} == EXPECTED
            return prompt

        try:
            if case == "discovery":
                check_discovery()

            elif case == "reads_and_reuse":
                # Direct workflow loads render their own ${HERMES_SKILL_DIR}, not the kernel's.
                for name in WORKFLOWS:
                    path = workflow_path[name]
                    payload = json.loads(st.skill_view(name))
                    body_matches(payload, path, rendered=True)
                    assert payload["skill_dir"] == str(path.parent)
                    assert "${HERMES_SKILL_DIR}" not in payload["content"]

                task = "workflow-switch"
                body_matches(view(KERNEL, task=task), root_path, rendered=True)
                repeat_root = view(KERNEL, task=task)
                assert repeat_root["status"] == "unchanged" and repeat_root["content_returned"] is False

                # Scripted workflow switching and technic loading proves read mechanics, not
                # model routing or agreement compliance.
                for name in WORKFLOWS:
                    body_matches(view(name, task=task), workflow_path[name], rendered=True)
                contents = []
                for name in ("x-retrieval", "evm-retrieval"):
                    result = view(name, task=task)
                    body_matches(result, technic_path[name], rendered=True)
                    contents.append(result["content"])
                    repeat = view(name, task=task)
                    assert repeat["status"] == "unchanged" and repeat["content_returned"] is False
                assert len(set(contents)) == 2

                root_again = view(KERNEL, task=task)
                assert root_again["status"] == "unchanged" and root_again["content_returned"] is False

                workflow_again = view("hunt-source-map", task=task)
                assert workflow_again["status"] == "unchanged" and workflow_again["content_returned"] is False

            elif case == "recovery":
                from agent.conversation_compression import _reset_read_dedup_caches
                from tools import skill_manager_guards
                from tools.environments.local import LocalEnvironment

                ft, fp, _tracking, operations = file_modules()
                ShellFileOperations = operations.ShellFileOperations

                # No terminal environment creation/cleanup thread. The real native
                # backend reads the actual temp file, retaining pagination/dedup.
                backend = ShellFileOperations(object.__new__(LocalEnvironment), cwd=str(home))
                backend.env.cwd = str(home)
                assert backend._native_read_enabled()
                stack.enter_context(patch.object(ft, "_get_file_ops", return_value=backend))
                stack.enter_context(patch.object(fp, "_terminal_env_type_for_task", return_value="local"))
                stack.enter_context(patch.object(skill_manager_guards, "mark_background_review_skill_read", return_value=None))

                def read(path, task, **extra):
                    assert registry.get_entry("read_file").handler is ft._handle_read_file
                    args = {"path": str(path), **extra}
                    return json.loads(registry.dispatch("read_file", args, task_id=task))

                def strip_lines(content):
                    return re.sub(r"^\d+\|", "", content, flags=re.MULTILINE)

                def assert_file_body(payload, path):
                    assert not payload.get("error") and not payload.get("truncated")
                    content = strip_lines(payload["content"])
                    assert content.rstrip("\n") == path.read_text(encoding="utf-8").rstrip("\n")

                # Real tools can exhaust recovery. This is not model-compliance evidence.
                documents = [(name, skill_path(name)) for name in (KERNEL, *WORKFLOWS, *TECHNICS)]

                # Every recovery path a workflow names renders to a real document: its own
                # SKILL.md, the kernel and, with the technic's name filled in, every technic.
                for name in WORKFLOWS:
                    content = view(name, task="recovery-paths")["content"]
                    assert f"`{workflow_path[name]}`" in content
                    kernel_rendered = re.search(r"`([^`]*/pipeline/SKILL\.md)`", content).group(1)
                    assert Path(kernel_rendered).resolve() == root_path.resolve()
                    technic_rendered = re.search(r"`([^`]*/technic/<name>/SKILL\.md)`", content).group(1)
                    for technic in TECHNICS:
                        assert Path(technic_rendered.replace("<name>", technic)).resolve() == technic_path[technic]
                st.reset_skill_view_dedup()
                for name, path in documents:
                    task = f"recovery-{name}"
                    body_matches(view(name, task=task), path, rendered=True)
                    repeat = view(name, task=task)
                    assert repeat["status"] == "unchanged" and repeat["content_returned"] is False

                    assert_file_body(read(path, task), path)
                    assert view(name, task=task)["status"] == "unchanged"
                    reread = read(path, task)
                    assert reread["status"] == "unchanged" and reread["content_returned"] is False
                    assert "BLOCKED" in read(path, task)["error"]
                    _reset_read_dedup_caches(task)
                    body_matches(view(name, task=task), path, rendered=True)
                    assert_file_body(read(path, task), path)
                    _reset_read_dedup_caches(task)

                missing = json.loads(st.skill_view(KERNEL, "missing/kernel/doc.md"))
                assert missing.get("success") is False and "content" not in missing

                # A chosen line limit uses a textual offset hint; structured
                # next_offset is returned by the character-budget cap instead.
                config = home / ".hermes/config.yaml"
                config.write_text(config.read_text() + "file_read_max_chars: 1200\n", encoding="utf-8")
                assert ft._get_max_read_chars() == 1200
                for path in (root_path, workflow_path["hunt-source-map"], workflow_path["lookup-answer"],
                             technic_path["x-retrieval"]):
                    page_task = f"recovery-pagination-{path}"
                    lines, offset, pages = [], 1, 0
                    while True:
                        page = read(path, page_task, offset=offset)
                        assert not page.get("error")
                        # Preserve blank lines at actual character-budget boundaries.
                        lines.extend(strip_lines(line) for line in page["content"].splitlines())
                        pages += 1
                        if not page.get("truncated"):
                            break
                        assert page["next_offset"] > offset
                        offset = page["next_offset"]
                    assert pages > 1
                    expected_lines = path.read_text(encoding="utf-8").splitlines()
                    # The final page may or may not carry an empty EOF marker line.
                    assert lines in (expected_lines, expected_lines + [""])
                    _reset_read_dedup_caches(page_task)

            elif case == "relocation":
                check_discovery()
                from hermes_constants import set_hermes_home_override, reset_hermes_home_override

                moved_home = sandbox / "moved-namespace"
                moved_home.mkdir()
                shutil.move(str(skills), str(moved_home / "skills"))
                token = set_hermes_home_override(str(moved_home))
                try:
                    assert set(rows(index())) == EXPECTED
                    assert {s["name"] for s in find_all_skills()} == EXPECTED
                    moved = moved_home / "skills"
                    for name in (*WORKFLOWS, *TECHNICS):
                        target = moved / skill_path(name).relative_to(skills)
                        result = view(name, task="moved-namespace-only")
                        body_matches(result, target, rendered=True)
                        assert result["skill_dir"] == str(target.parent)
                        assert str(skills) not in result["content"]
                    body_matches(view(KERNEL, task="moved-namespace-only"), moved / "pipeline/SKILL.md", rendered=True)
                finally:
                    pb.clear_skills_system_prompt_cache(clear_snapshot=True)
                    reset_hermes_home_override(token)
            else:
                raise AssertionError("Unknown test case")
        finally:
            st.reset_skill_view_dedup()
            st._SKILLS_CACHE.clear()
            pb.clear_skills_system_prompt_cache(clear_snapshot=True)


if __name__ == "__main__":
    # Do not let assertion rewriting or traceback locals expose fixture text.
    import traceback

    try:
        assert len(sys.argv) == 6 and sys.argv[1] == "--child"
        _child(sys.argv[2], *(Path(p).resolve() for p in sys.argv[3:]))
        print(json.dumps({"case": sys.argv[2], "searcher_names": sorted(EXPECTED), "count": len(EXPECTED)}))
    except BaseException as error:
        frames = [(frame.f_code.co_name, line) for frame, line in traceback.walk_tb(error.__traceback__)]
        print(json.dumps({"case": sys.argv[2], "error_type": type(error).__name__, "frames": frames}))
        sys.exit(1)
