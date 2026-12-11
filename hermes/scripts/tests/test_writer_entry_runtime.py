"""Offline candidate integration; run with the Hermes venv and source PYTHONPATH.

Each case imports real discovery/index/registry/dedup in a fresh child HOME.
Only candidate Writer Markdown is copied. Caller configs are parsed BEFORE the
child audit, passing only disabled-name lists, never full config or runtime state.
Plugin discovery/hooks, IPv6 probing, usage and terminal acquisition are isolated;
read_file uses the real native ShellFileOperations backend and pagination.
These are runtime plumbing and textual-contract tests, NOT LLM selection,
context-retention, production execution, acceptance or live-cutover evidence.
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


ROOT = "writer-pipeline"
# The kernel is the one skill of `pipeline/`: no leaf, no advisory entry.
KERNEL_DIR = "pipeline"
KERNEL_PATH = "SKILL.md"
ACCEPTANCE_BRANCHES = ("index", "prose", "script")
# The entries Writer retired: the Assistant's config still lists them disabled in this layer.
RETIRED_ENTRIES = {"consult-writer", *(f"{verb}-{subject}"
                                       for verb in ("write", "edit", "analyze")
                                       for subject in ("post", "article", "document", "message", "copy", "script"))}
# Writer's workflows sit beside the pipeline in the profile's skills dir, where install.sh
# links every entry of skills/; the path is from that dir.
WORKFLOWS = {
    "x-post": "x/post/SKILL.md",
    "x-article": "x/article/SKILL.md",
    "note-article": "note/article/SKILL.md",
    "zenn-article": "zenn/article/SKILL.md",
    "substack-article": "substack/article/SKILL.md",
    "mail-message": "mail/message/SKILL.md",
    "chat-message": "chat/message/SKILL.md",
    "github-issue": "github/issue/SKILL.md",
    "github-pull-request": "github/pull-request/SKILL.md",
    "script-narration": "script/narration/SKILL.md",
    "script-screenplay": "script/screenplay/SKILL.md",
    "script-storyboard": "script/storyboard/SKILL.md",
    "script-comic": "script/comic/SKILL.md",
    "script-slides": "script/slides/SKILL.md",
}
# The destination directories of Writer's skills dir that hold the workflows.
WORKFLOW_DESTINATIONS = sorted({path.split("/")[0] for path in WORKFLOWS.values()})
# How each workflow's description opens (the line of its skill list).
WORKFLOW_DESCRIPTIONS = {
    "x-post": "X post or thread:", "x-article": "X Article:", "note-article": "note article:",
    "zenn-article": "Zenn article:", "substack-article": "Substack article:",
    "mail-message": "Email, a new mail or a reply:", "chat-message": "Chat message, usually a reply:",
    "github-issue": "GitHub issue:",
    "github-pull-request": "GitHub pull request:",
    "script-narration": "Narration script:", "script-screenplay": "Screenplay:",
    "script-storyboard": "Storyboard text:", "script-comic": "Comic script:",
    "script-slides": "Slide script:",
}
# Writer's technics sit on the `technic` shelf of the same skills dir. Each is named by the workflows
# listed here, every one of which renders the path that recovers it, and ends on a clause the
# recovery check looks for. The article technics also carry the references their SKILL.md lists.
TECHNIC_SHELF = "technic"
TECHNICS = {name: f"{TECHNIC_SHELF}/{name}/SKILL.md"
            for name in ("github-markdown", "article-approach", "article-assets", "script-production")}
ARTICLE_WORKFLOWS = ("x-article", "note-article", "zenn-article", "substack-article")
TECHNIC_WORKFLOWS = {
    "github-markdown": ("github-issue", "github-pull-request"),
    "article-approach": ARTICLE_WORKFLOWS,
    "article-assets": ARTICLE_WORKFLOWS,
    "script-production": tuple(name for name in WORKFLOWS if name.startswith("script-")),
}
TECHNIC_MARKERS = {
    "github-markdown": "never assume either way",
    "article-approach": 'file_path="references/comparison.md")`',
    "article-assets": 'file_path="references/analyze.md")`',
    "script-production": "Do not claim a rewrite, timing update or production approval.",
}
TECHNIC_REFERENCES = {
    "article-approach": ("explanation", "tutorial", "experience", "comparison"),
    "article-assets": ("write", "edit", "analyze"),
}
# Every shelf of the skills dir that is linked beside the pipeline, and every non-kernel skill on them.
SHELVES = (*WORKFLOW_DESTINATIONS, TECHNIC_SHELF)
SHELF_SKILLS = {**WORKFLOWS, **TECHNICS}
INDEXED = 1 + len(WORKFLOWS) + len(TECHNICS)
# A source longer than this must come back over several read_file pages at the case's
# file_read_max_chars (1500); a shorter one may fit a single page.
PAGINATED_FROM = 3000
# The Assistant's own workflows beside its kernel, which share the `x-post`, `x-article`,
# `note-article`, `zenn-article` and `substack-article` names with Writer's: it attaches Writer's
# pipeline alone, so these are what its names mean.
ASSISTANT_WORKFLOWS = {
    "chat-message": "writing/chat/message/SKILL.md",
    "github-issue": "writing/github/issue/SKILL.md",
    "github-pull-request": "writing/github/pull-request/SKILL.md",
    "mail-message": "writing/mail/message/SKILL.md",
    "note-article": "writing/note/article/SKILL.md",
    "substack-article": "writing/substack/article/SKILL.md",
    "x-article": "writing/x/article/SKILL.md",
    "x-post": "writing/x/post/SKILL.md",
    "zenn-article": "writing/zenn/article/SKILL.md",
}
# The tail of the Assistant's `skills.external_dirs` entry that attaches Writer's pipeline.
WRITER_SKILLS_PART = "profiles/writer/skills"
WRITER_MOUNT_TAIL = f"{WRITER_SKILLS_PART}/pipeline"
HERMES_HOME_PREFIX = "~/.hermes/"
CASES = ("discovery", "owner_reads", "caller_assistant")


@pytest.mark.parametrize("case", CASES)
def test_writer_entry_runtime(case):
    public = Path(__file__).resolve().parents[3]
    candidate = public / "hermes/profiles/writer/skills/pipeline"
    roots = [Path(p).resolve() for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    source = next((p for p in roots if (p / "agent/skill_utils.py").is_file()), None)
    assert source is not None, "PYTHONPATH must explicitly include the Hermes source checkout"
    disabled = []
    mount = ""
    if case.startswith("caller_"):
        import hermes_yaml as yaml

        caller = case.removeprefix("caller_")
        filename = "config.example.yaml" if caller == "assistant" else "config.yaml"
        config = public / "hermes/profiles" / caller / filename
        assert not config.is_symlink(), "Use the public candidate config, not a live link"
        skills_config = yaml.safe_load(config.read_text(encoding="utf-8"))["skills"]
        disabled = skills_config["disabled"]
        assert isinstance(disabled, list) and all(isinstance(n, str) for n in disabled)
        assert RETIRED_ENTRIES <= set(disabled) and ROOT not in disabled
        assert not set(ASSISTANT_WORKFLOWS) & set(disabled)
        external = skills_config["external_dirs"]
        mounts = [entry for entry in external if entry.endswith(WRITER_MOUNT_TAIL)]
        assert len(mounts) == 1 and mounts[0].startswith(HERMES_HOME_PREFIX), external
        # Only Writer's pipeline is attached: every entry reaching into Writer's skills dir is that mount.
        reaching = [entry for entry in external if WRITER_SKILLS_PART in entry]
        assert reaching == mounts, external
        mount = mounts[0].removeprefix(HERMES_HOME_PREFIX)
    with tempfile.TemporaryDirectory(prefix="writer-entry-runtime-") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        (home / ".hermes").mkdir(parents=True)
        env = {
            "HOME": str(home), "HERMES_HOME": str(home / ".hermes"),
            "XDG_CONFIG_HOME": str(home / ".config"), "XDG_CACHE_HOME": str(home / ".cache"),
            "TMPDIR": str(sandbox), "PATH": "/usr/bin:/bin", "PYTHONPATH": str(source),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "LANG": "en_US.UTF-8",
            "TERMINAL_ENV": "local", "TERMINAL_CWD": str(home),
            "HERMES_NATIVE_FILE_READ": "1", "HERMES_PLATFORM": "a2a",
        }
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--child", case,
             str(sandbox), str(candidate), str(source), json.dumps(disabled), mount],
            cwd=home, env=env, text=True, capture_output=True, timeout=120,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads(result.stdout) == {"case": case, "passed": True}


def _child(case, sandbox, candidate, source, disabled, mount):
    import logging
    import socket
    from contextlib import ExitStack
    from unittest.mock import patch

    from skill_roots import index_rows  # the child runs as a script: its directory is on sys.path

    logging.disable(logging.CRITICAL)
    home = sandbox / "home"
    hermes = home / ".hermes"
    shelves = {shelf: candidate.parent / shelf for shelf in SHELVES}
    assistant_writing = candidate.parents[2] / "assistant/skills/writing"
    assert Path.home().resolve() == home and Path(os.environ["HERMES_HOME"]).resolve() == hermes
    assert not any(n == "agent" or n.startswith("tools.") for n in sys.modules)
    code_roots = (source, Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve(),
                  Path("/usr"), Path("/System/Library"), Path("/Library/Apple"))
    violations, writes = [], []

    def deny(*args, **kwargs):
        violations.append("network/process")
        raise AssertionError("Network and subprocesses forbidden")

    def audit(event, args):
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto",
                     "subprocess.Popen", "os.system", "os.posix_spawn", "os.exec", "os.fork"}:
            deny()
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0])).resolve()
            mode, flags = args[1:3]
            write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC))
            if path == hermes / ".env" and not write:
                # skill_view snapshots the isolated profile's own .env for secret
                # capture; it never exists here and is asserted absent below.
                return
            if path.name in {".env", "auth.json", "jobs.json", "state.db", "executions.db"}:
                allowed = False
            elif path.is_relative_to(sandbox):
                if write:
                    writes.append(str(path))
                return
            else:
                allowed = not write and (
                    # Container detection probes (absent on macOS), read via load_config.
                    path in {Path(__file__).resolve(), Path("/proc/1/cgroup"), Path("/proc/self/mountinfo")}
                    or any(path.is_relative_to(root) for root in (candidate, *shelves.values(), assistant_writing))
                    and path.suffix == ".md"
                    or path.name not in {"config.yaml", "SOUL.md"}
                    and any(path.is_relative_to(root) for root in code_roots))
            if not allowed:
                violations.append(str(path))
                raise AssertionError(f"Non-fixture file access forbidden: {path}")

    # Importing the native file backend pulls in hermes_cli.auth, whose constants
    # resolve Hermes' own provenance with `git` once per process. Resolve it before
    # the sandbox is armed; nothing under test may spawn a command afterwards.
    from hermes_cli.version_info import get_version_info

    get_version_info()
    sys.addaudithook(audit)
    with ExitStack() as stack:
        # urllib3's import-time IPv6 probe binds loopback; no socket is needed here.
        stack.enter_context(patch.object(socket, "has_ipv6", False))
        for name in ("connect", "connect_ex", "sendto"):
            stack.enter_context(patch.object(socket.socket, name, deny))
        for name in ("create_connection", "getaddrinfo"):
            stack.enter_context(patch.object(socket, name, deny))
        caller = case.startswith("caller_")
        local = hermes / "skills"
        # A caller's config attaches Writer's pipeline at `mount`; Writer's own skills dir holds the
        # workflows and technics beside it as installed, and the caller's own workflows sit in its skills dir.
        tree = hermes / mount if caller else local / KERNEL_DIR
        skills = tree.parent if caller else local
        sources = [(candidate, tree), *((shelf, skills / name) for name, shelf in shelves.items())]
        if caller:
            sources.append((assistant_writing, local / "writing"))
        for source_root, destination in sources:
            for path in source_root.rglob("*.md"):
                assert not path.is_symlink() and path.resolve().is_relative_to(source_root)
                target = destination / path.relative_to(source_root)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
        (hermes / "config.yaml").write_text(json.dumps({
            "skills": {"external_dirs": [str(tree)] if caller else [], "disabled": disabled,
                       "template_vars": True, "inline_shell": False},
            "plugins": {"enabled": []}, "file_read_max_chars": 1500,
        }), encoding="utf-8")

        import hermes_cli.plugins as plugins

        stack.enter_context(patch.object(plugins.PluginManager, "discover_and_load", return_value=None))
        for name in ("discover_plugins", "start_background_plugin_discovery", "invoke_hook"):
            stack.enter_context(patch.object(plugins, name, return_value=[]))
        from agent import skill_utils as su
        from agent import prompt_builder as pb
        from tools import skills_tool as st, skills_tool_plugin as sp, skill_usage

        find_all_skills = getattr(st, "find_all_skills", None) or st._find_all_skills  # renamed in newer runtimes
        from tools.registry import registry

        stack.enter_context(patch.object(su, "get_project_skills_dirs", return_value=[]))
        for name in ("bump_use", "bump_view"):
            stack.enter_context(patch.object(skill_usage, name, return_value=None))
        for module in (st, sp):
            stack.enter_context(patch.object(module, "_mark_background_review_read", return_value=None))
        st._SKILLS_CACHE.clear()
        st.reset_skill_view_dedup()
        pb.clear_skills_system_prompt_cache(clear_snapshot=True)

        def view(name, file_path=None, task="writer-owner"):
            assert registry.get_entry("skill_view").handler is st._skill_view_with_bump
            return json.loads(registry.dispatch("skill_view", {"name": name, "file_path": file_path}, task_id=task))

        def body(payload, path):
            assert payload.get("success") and "content" in payload, payload
            expected = path.read_text(encoding="utf-8")
            if path.name == "SKILL.md":
                expected = expected.replace("${HERMES_SKILL_DIR}", str(path.parent))
            assert payload["content"] == expected

        def unchanged(payload):
            assert payload["status"] == "unchanged" and payload["content_returned"] is False
            assert "content" not in payload

        prompt = pb.build_skills_system_prompt(
            available_tools={"skills_list", "skill_view", "read_file"}, available_toolsets={"skills", "file"})
        rows = index_rows(prompt)
        expected = {ROOT} | set(ASSISTANT_WORKFLOWS) if caller else {ROOT} | set(WORKFLOWS) | set(TECHNICS)
        assert len(rows) == len(expected) and {n for n, _ in rows} == expected
        found = find_all_skills()
        assert len(found) == len(expected) and {s["name"] for s in found} == expected
        # A caller attaches Writer's pipeline alone: nothing it discovered is a Writer technic or sits
        # under a workflow destination or the technic shelf; the owner discovers each technic.
        discovered = {s["name"]: Path(view(s["name"], task="writer-discovered")["skill_dir"]) for s in found}
        if caller:
            assert not set(TECHNICS) & set(discovered)
            assert not any(path.is_relative_to(skills / shelf) for path in discovered.values() for shelf in SHELVES)
        else:
            assert {name: discovered.get(name) for name in TECHNICS} == {
                name: (skills / path).parent for name, path in TECHNICS.items()}
        listing = json.loads(registry.dispatch("skills_list", {}, task_id="writer-index"))
        assert listing["count"] == len(expected) and {s["name"] for s in listing["skills"]} == expected

        if case == "discovery":
            files = list(su.iter_skill_index_files(hermes / "skills", "SKILL.md"))
            assert len(files) == len({p.resolve() for p in files}) == INDEXED == 19
            assert {p.relative_to(skills).as_posix() for p in files} == (
                {f"{KERNEL_DIR}/{KERNEL_PATH}"} | set(WORKFLOWS.values()) | set(TECHNICS.values()))
            assert len({d for _, d in rows}) == INDEXED
            # Writer's whole snapshot is the kernel, its workflows and its technics: no production leaf and
            # no advisory entry survive on any shelf.
            assert {name for name, _ in rows}.isdisjoint(RETIRED_ENTRIES)
            assert [p for p in (skills / KERNEL_DIR).rglob("SKILL.md")] == [tree / KERNEL_PATH]
            # Each shelf files its skill under its own directory: the technic under `technic`, a workflow
            # under its destination.
            assert {s["name"]: s["category"] for s in found if s["name"] in {*WORKFLOWS, *TECHNICS}} == {
                **{name: path.split("/")[0] for name, path in WORKFLOWS.items()},
                **{name: TECHNIC_SHELF for name in TECHNICS},
            }
            for name, desc in rows:
                path = skills / SHELF_SKILLS[name] if name in SHELF_SKILLS else tree / KERNEL_PATH
                text = path.read_text(encoding="utf-8")
                fm, _ = su.parse_frontmatter(text)
                assert su.parse_frontmatter(text[:4000])[0] == fm
                assert fm["name"] == name and 0 < len(desc) <= 60
                assert desc == su.extract_skill_description(fm)
                loaded = view(name)
                body(loaded, path)
                if name == ROOT:
                    assert "the `HERMES_SKILL_DIR` placeholder" in loaded["content"]
                assert loaded["skill_dir"] == str(path.parent)
                assert loaded["path"] == str(path.relative_to(hermes / "skills"))
                assert loaded["metadata"] == fm["metadata"]
                if name in WORKFLOWS:
                    flat = " ".join(text.split())
                    assert "<ReadBeforeWork>" in text and "</ReadBeforeWork>" in text
                    assert "as Writer" in text and "next_offset" in text
                    assert "stop the affected action and report it" in flat
                    assert "A Client reading this workflow for briefing does not execute this procedure" in flat
                    assert (fm["author"], fm["license"]) == ("CraftSamo", "MIT") and fm["version"]
                    assert fm["metadata"]["hermes"]["category"] == "writing"
                    assert "form" not in fm["metadata"]["hermes"]
                    assert desc.startswith(WORKFLOW_DESCRIPTIONS[name])
                    for operation in ("Inputs", "Write", "Edit", "Analyze"):
                        assert f"\n## {operation}\n" in text
                if name in TECHNICS:
                    assert (fm["author"], fm["license"]) == ("CraftSamo", "MIT") and fm["version"]
                    assert fm["metadata"]["hermes"]["category"] == TECHNIC_SHELF
                    assert "<ReadBeforeWork>" not in text
            for name in RETIRED_ENTRIES:
                result = view(name, task="retired-entry")
                assert result.get("success") is False and "content" not in result, (name, result)

        elif caller:
            assert set(su.get_external_skills_dirs()) == {tree}
            # Through the mount the Assistant sees no Writer execution entry: the attached tree holds the
            # kernel's SKILL.md alone, so the retired names its config still disables resolve to nothing.
            for name in sorted(RETIRED_ENTRIES):
                result = view(name)
                assert result.get("success") is False and "content" not in result, result
                assert "not found" in result["error"].lower(), result
            assert list(tree.rglob("SKILL.md")) == [tree / KERNEL_PATH]
            assert Path(discovered[ROOT]) == tree
            assert set(discovered) - set(ASSISTANT_WORKFLOWS) == {ROOT}
            for name in TECHNICS:
                result = view(name)
                assert result.get("success") is False and "content" not in result, (name, result)
            # What it reads from the kernel is the acceptance references it commissions against.
            for branch in ACCEPTANCE_BRANCHES:
                relative = f"references/acceptance/{branch}.md"
                body(view(ROOT, relative), tree / relative)
            body(view(ROOT), tree / KERNEL_PATH)
            # `x-post`, `x-article`, `note-article`, `zenn-article` and `substack-article` mean the
            # caller's own workflows, never Writer's, whose files sit in the same install but outside
            # the attached pipeline.
            for name, relative in ASSISTANT_WORKFLOWS.items():
                own = local / relative
                loaded = view(name)
                body(loaded, own)
                assert loaded["skill_dir"] == str(own.parent)
                assert loaded["path"] == str(own.relative_to(local))
                if name in WORKFLOWS:
                    writers = skills / WORKFLOWS[name]
                    assert writers.is_file() and loaded["skill_dir"] != str(writers.parent)
                    assert loaded["content"] != writers.read_text(encoding="utf-8").replace(
                        "${HERMES_SKILL_DIR}", str(writers.parent))
            for name in sorted(set(WORKFLOWS) - set(ASSISTANT_WORKFLOWS)):
                result = view(name)
                assert result.get("success") is False and "content" not in result, (name, result)
            missing = tree / "references/acceptance/script.md"
            missing.unlink()
            result = view(ROOT, "references/acceptance/script.md")
            assert result.get("success") is False and "content" not in result
            assert "never accept on resemblance" in (tree / "references/acceptance/index.md").read_text()

        elif case == "owner_reads":
            body(view(ROOT), tree / KERNEL_PATH)
            unchanged(view(ROOT))
            kernel_paths = {}
            technic_paths = {}
            for workflow_name, workflow_path in WORKFLOWS.items():
                workflow = view(workflow_name)
                body(workflow, skills / workflow_path)
                unchanged(view(workflow_name))
                flat = " ".join(workflow["content"].split())
                # The workflow's kernel recovery path, rendered, lands on the kernel beside it.
                kernel_recovery = re.findall(rf"`([^`\s]+/{KERNEL_DIR}/{re.escape(KERNEL_PATH)})`", flat)
                assert kernel_recovery
                assert {Path(path).resolve() for path in kernel_recovery} == {(tree / KERNEL_PATH).resolve()}
                kernel_paths[workflow_name] = kernel_recovery[0]
                # A technic the workflow names renders the path that recovers it, beside the workflow's own
                # (a script workflow also names its technic in its read contract).
                for technic, technic_path in TECHNICS.items():
                    named = re.findall(rf"`([^`\s]+/{re.escape(technic_path)})`", flat)
                    if workflow_name not in TECHNIC_WORKFLOWS[technic]:
                        assert named == [], (workflow_name, technic)
                        continue
                    assert named and {Path(path).resolve() for path in named} == {(skills / technic_path).resolve()}
                    technic_paths[technic, workflow_name] = named[0]
            assert set(technic_paths) == {
                (technic, workflow_name) for technic, names in TECHNIC_WORKFLOWS.items() for workflow_name in names}
            assert set(TECHNICS) == set(TECHNIC_WORKFLOWS)
            for technic, technic_path in TECHNICS.items():
                loaded_technic = view(technic)
                body(loaded_technic, skills / technic_path)
                assert loaded_technic["path"] == technic_path
                unchanged(view(technic))
            # A technic's reference is read through its own name and file_path; a second read comes back unchanged.
            assert set(TECHNIC_REFERENCES) <= set(TECHNICS)
            for technic, references in TECHNIC_REFERENCES.items():
                for reference in references:
                    relative = f"references/{reference}.md"
                    body(view(technic, relative), (skills / TECHNICS[technic]).parent / relative)
                    unchanged(view(technic, relative))
            # A briefing-only workflow read cannot recursively load/execute the kernel.
            before = len(writes)
            with patch.object(st, "skill_view", wraps=st.skill_view) as calls:
                briefing = view("x-article", task="readonly-advice")
                body(briefing, skills / WORKFLOWS["x-article"])
                assert calls.call_count == 1 and len(writes) == before
            clause = " ".join(briefing["content"].split())
            assert "When executing this workflow as Writer" in clause
            assert "A Client reading this workflow for briefing does not execute this procedure" in clause
            body(view(ROOT, task="readonly-advice"), tree / KERNEL_PATH)

            from agent.conversation_compression import _reset_read_dedup_caches
            from tools import file_tools as ft, file_tools_paths as fp, skill_manager_guards
            from tools.environments.local import LocalEnvironment
            from tools.file_operations import ShellFileOperations

            backend = ShellFileOperations(object.__new__(LocalEnvironment), cwd=str(home))
            backend.env.cwd = str(home)
            assert backend._native_read_enabled()
            stack.enter_context(patch.object(ft, "_get_file_ops", return_value=backend))
            stack.enter_context(patch.object(fp, "_terminal_env_type_for_task", return_value="local"))
            stack.enter_context(patch.object(skill_manager_guards, "mark_background_review_skill_read", return_value=None))

            def read(target, offset=1):
                assert registry.get_entry("read_file").handler is ft._handle_read_file
                return json.loads(registry.dispatch("read_file", {"path": str(target), "offset": offset}, task_id="writer-owner"))

            # Discarded earlier bodies are NOT recovered by an unchanged stub.
            unchanged(view(ROOT))
            for skill_name in (*WORKFLOWS, *TECHNICS):
                unchanged(view(skill_name))
            # The kernel and each technic by the path each workflow that names them renders; each workflow
            # by its own file, the canonical document its read contract points to.
            for target, source_file, marker in (
                *((Path(recovery), tree / KERNEL_PATH, "stop and report the missing body")
                  for recovery in kernel_paths.values()),
                *((skills / path, skills / path, "stop the affected action") for path in WORKFLOWS.values()),
                *((Path(recovery), skills / TECHNICS[technic], TECHNIC_MARKERS[technic])
                  for (technic, _), recovery in technic_paths.items()),
            ):
                source_text = source_file.read_text(encoding="utf-8")
                source_lines = source_text.splitlines()
                for recovery in range(2):
                    numbered, offset = [], 1
                    while True:
                        page = read(target, offset)
                        assert not page.get("error") and "content" in page
                        for line in page["content"].splitlines():
                            m = re.match(r"^(\d+)\|(.*)$", line)
                            assert m, f"unnumbered page line: {line!r}"
                            numbered.append((int(m.group(1)), m.group(2)))
                        truncated = page.get("truncated")
                        if not truncated:
                            break
                        assert page["next_offset"] > offset
                        offset = page["next_offset"]
                    if len(source_text) > PAGINATED_FROM:
                        assert offset > 1, "Exercise real char-budget truncation, not artificial ranges"
                    # The final page may carry a trailing EOF marker line (one past the
                    # real source, empty, no further offset) that is not real content.
                    if numbered and numbered[-1] == (len(source_lines) + 1, "") and not page.get("truncated"):
                        numbered.pop()
                    assert [number for number, _ in numbered] == list(range(1, len(source_lines) + 1))
                    chunks = [text for _, text in numbered]
                    assert chunks == source_lines
                    unchanged(read(target))
                    blocked = read(target)
                    assert "BLOCKED" in blocked["error"] and "content" not in blocked
                    assert marker in " ".join(source_text.split())
                    _reset_read_dedup_caches("writer-owner")
                    body(view(ROOT), tree / KERNEL_PATH)
                    for skill_name, skill_path in SHELF_SKILLS.items():
                        body(view(skill_name), skills / skill_path)
        assert not violations, violations
        assert not (hermes / ".env").exists()


if __name__ == "__main__":
    assert len(sys.argv) == 8 and sys.argv[1] == "--child"
    _child(sys.argv[2], *(Path(p).resolve() for p in sys.argv[3:6]), json.loads(sys.argv[6]), sys.argv[7])
    print(json.dumps({"case": sys.argv[2], "passed": True}))
