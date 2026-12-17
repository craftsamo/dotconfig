"""Offline integration of this checkout's Assistant pipeline with real Hermes source.

Run with the Hermes venv and source PYTHONPATH. The tree under test is this
checkout's own; nothing falls back to ~/.config or a live Hermes profile.

Only assistant-pipeline Markdown is copied, never config/persona/runtime state.
The Writer acceptance contract is the writer-commissioning technic's own
reference, copied with it: its absence is a load failure, not permission to
waive acceptance. Portable topology validation
owns configured external-root/ownership exceptions separately; these tests do
not disable or replace the real scanner, index, lookup, or read-dedup paths.

Each case runs in a fresh child with HOME/HERMES_HOME set before Hermes imports.
Only plugin discovery/hooks, usage bookkeeping and terminal backend acquisition
are isolated. The file backend is the real native ShellFileOperations reader.
No agent, provider, chat, credential, session DB or model is started. In particular,
local transcript pruning is NOT evidence about Codex's hidden provider context.

Optional HERMES_ENTRY_ARTIFACT_DIR writes the rendered index and a small probe
manifest outside the repository, under the OS temporary directory only. They
are inputs for separate fresh-context selection probes, not chat-test results.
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


# The workflow skills this checkout's tree must expose, listed one by one: one deliverable each, at
# <domain>/<destination>/<format>. The Assistant has no entry skill.
WRITING_WORKFLOWS = {"x-post", "x-article", "note-article", "zenn-article", "substack-article", "mail-message",
                     "chat-message", "github-issue", "github-pull-request"}
RESEARCH_WORKFLOWS = {"investigate-evidence-pack", "compare-tradeoff-matrix", "verify-fact-check",
                      "verify-claim-check", "verify-evidence-screen", "advise-guidance", "lookup-answer",
                      "lookup-fact-pack", "sweep-list", "hunt-source-map"}
ENGINEERING_WORKFLOWS = {"explain-code", "survey-report", "diagnose-failure", "review-change", "change-repository",
                         "build-product", "create-repository"}
CREATIVE_WORKFLOWS = {
    f"commission-{subject}" for subject in (
        "card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration",
        "clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story", "pixel-animation",
        "speech", "sfx", "music", "mix",
    )
}
# The marketing workflows: Marketer's eight, with the same names, at marketing/<verb>/<object>.
MARKETING_WORKFLOWS = {"plan-discovery", "plan-positioning", "plan-offer", "plan-channels", "plan-campaign",
                       "review-strategy", "review-content", "analyze-outcomes"}
WORKFLOWS = (WRITING_WORKFLOWS | RESEARCH_WORKFLOWS | ENGINEERING_WORKFLOWS | CREATIVE_WORKFLOWS
             | MARKETING_WORKFLOWS)
# The workflows that also load the article technic.
ARTICLE_WORKFLOWS = {"x-article", "note-article", "zenn-article", "substack-article"}
EXPECTED = WORKFLOWS | {"assistant-pipeline"}
COUNT = len(EXPECTED)
# The technics the workflows load, and the contract files the first and the last of them hold.
TECHNICS = {"writer-commissioning", "article-commissioning", "research-commissioning", "engineering-commissioning",
            "creative-commissioning", "marketing-commissioning", "service-drafts"}
# How an engineering, a creative or a marketing workflow documents the path of its technic, relative to its own
# directory.
ENGINEERING_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/engineering-commissioning/SKILL.md"
CREATIVE_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/creative-commissioning/SKILL.md"
MARKETING_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/marketing-commissioning/SKILL.md"
SERVICE_DRAFTS_TECHNIC_RECOVERY = "${HERMES_SKILL_DIR}/../../../technic/service-drafts/SKILL.md"
# The recovery cases: the technic, the workflows that load it and the path each documents for it.
RECOVERY = {
    "engineering_recovery": ("engineering-commissioning", ENGINEERING_WORKFLOWS, ENGINEERING_TECHNIC_RECOVERY),
    "creative_recovery": ("creative-commissioning", CREATIVE_WORKFLOWS, CREATIVE_TECHNIC_RECOVERY),
    "marketing_recovery": ("marketing-commissioning", MARKETING_WORKFLOWS, MARKETING_TECHNIC_RECOVERY),
    "service_drafts_recovery": ("service-drafts", {"plan-campaign"}, SERVICE_DRAFTS_TECHNIC_RECOVERY),
}
# The files under a recovered technic's references/ that are read through its own name and recovered from disk.
RECOVERY_REFERENCES = {
    "marketing-commissioning": ("references/funnel.md", "references/marketing-state.md",
                                "references/offer-channels.md"),
    "service-drafts": ("references/publish-ops.md",),
}
ACCEPTANCE_FILES = ("index", "prose", "script")
ACCEPTANCE_PATHS = {f"references/acceptance/{stem}.md" for stem in ACCEPTANCE_FILES}
RESEARCH_ACCEPTANCE_FILES = ("evidence-pack", "tradeoff-matrix", "fact-check", "guidance", "lookup", "sweep",
                             "hunt")
RESEARCH_ACCEPTANCE_PATHS = {f"references/acceptance/{stem}.md" for stem in RESEARCH_ACCEPTANCE_FILES}


def workflow_dir(name):
    """A workflow's directory relative to the Assistant's skills directory."""
    from assistant_paths import VALIDATOR  # only the child calls this, after it imported the module

    return VALIDATOR.assistant_workflow_rel(name).as_posix()


def workflow_destination_format(name):
    """A workflow's destination and format, the last two parts of its directory."""
    from assistant_paths import VALIDATOR  # only the child calls this, after it imported the module

    return VALIDATOR.assistant_workflow_rel(name).parts[1:]


def kernel_dir():
    """The kernel's directory relative to the Assistant's skills directory."""
    from assistant_paths import VALIDATOR  # only the child calls this, after it imported the module

    return VALIDATOR.ASSISTANT_KERNEL_DIR


ALLOW = {"skills_list", "skill_view", "read_file"}
CASES = (
    "discovery", "entry_reads", "contained_paths", "writer_present",
    "writer_missing_skill", "writer_missing_file", "engineering_recovery", "creative_recovery",
    "marketing_recovery", "service_drafts_recovery", "dedup_reset", "proactive_prune", "index_cache", "relocation",
)


@pytest.mark.parametrize("case", CASES)
def test_assistant_entry_runtime(case):
    from .assistant_paths import KERNEL, SKILLS, owned_dirs  # the child runs as a script: no relative import there

    candidate = Path(__file__).resolve().parents[3]
    if not (KERNEL / "SKILL.md").is_file() or any(directory.is_symlink() for directory in owned_dirs()):
        pytest.fail(f"this checkout must track the Assistant pipeline below {SKILLS}")
    # Resolve source without importing Hermes (imports can capture HOME).
    roots = [Path(p).resolve() for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    source = next((p for p in roots if (p / "agent/skill_utils.py").is_file()), None)
    if source is None:
        pytest.fail("PYTHONPATH must explicitly include the Hermes source checkout")
    with tempfile.TemporaryDirectory(prefix="assistant-entry-runtime-") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        home.mkdir()
        hermes_home = home / ".hermes"
        hermes_home.mkdir()
        # Do not inherit tokens, config selectors, plugin paths or session IDs.
        env = {
            "HOME": str(home), "HERMES_HOME": str(hermes_home),
            "XDG_CONFIG_HOME": str(home / ".config"),
            "XDG_CACHE_HOME": str(home / ".cache"),
            "TMPDIR": str(sandbox), "PATH": "/usr/bin:/bin",
            "PYTHONPATH": str(source), "PYTHONDONTWRITEBYTECODE": "1",
            "PYTHONNOUSERSITE": "1", "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1",
            "TERMINAL_ENV": "local", "TERMINAL_CWD": str(home),
            "HERMES_NATIVE_FILE_READ": "1", "HERMES_PLATFORM": "telegram",
            "LANG": "en_US.UTF-8",
        }
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--child",
             case, str(sandbox), str(SKILLS), str(source)],
            cwd=home, env=env, text=True, capture_output=True, timeout=120,
        )
        # Child emits only case/name/count diagnostics, never entry bodies.
        assert result.returncode == 0, result.stdout
        report = json.loads(result.stdout)
        assert report == {"case": case, "assistant_names": sorted(EXPECTED), "count": COUNT}
        if case == "discovery" and "HERMES_ENTRY_ARTIFACT_DIR" in os.environ:
            output = Path(os.environ["HERMES_ENTRY_ARTIFACT_DIR"]).resolve()
            temp_root = Path(tempfile.gettempdir()).resolve()
            public = Path(__file__).resolve().parents[3]
            assert output.is_relative_to(temp_root), "Artifacts must stay in OS temporary storage"
            assert not output.is_relative_to(public) and not output.is_relative_to(candidate)
            assert output.is_dir(), "Artifact directory must already exist"
            for name in ("assistant-entry-index.txt", "assistant-entry-cases.json"):
                target = output / name
                assert not target.is_symlink(), "Refuse artifact symlinks"
                shutil.copyfile(sandbox / name, target)


def _child(case, sandbox, candidate_skills, source):
    import logging
    import socket
    from contextlib import ExitStack
    from unittest.mock import patch

    from runtime_files import file_modules  # imported here: the sandbox's audit hook refuses later reads of tests/
    from skill_roots import index_rows  # the child runs as a script: its directory is on sys.path
    import assistant_paths  # load it before the sandbox is armed: workflow_dir() reads its cached module

    # The candidate's directories that hold the kernel and the workflows, never technic/.
    owned = [candidate_skills / directory.relative_to(assistant_paths.SKILLS)
             for directory in assistant_paths.owned_dirs()]
    # Only the writer_* cases read them: the technics the writing workflows load, which those cases place
    # in the sandbox.
    commissioning = tuple(candidate_skills / f"technic/{name}" for name in sorted(TECHNICS))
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
            if path.suffix == ".md" and any(path.is_relative_to(directory) for directory in (*owned, *commissioning)):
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
        tree = skills / kernel_dir()
        # The installed shape: install.sh links each owned directory into the
        # skills root; the files themselves live in a checkout outside it.
        checkout = sandbox / "checkout"
        skills.mkdir(parents=True)
        for directory in owned:
            for path in directory.rglob("*.md"):
                assert not path.is_symlink() and path.resolve().is_relative_to(candidate_skills)
                target = checkout / path.relative_to(candidate_skills)
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(path.read_bytes())
            (skills / directory.relative_to(candidate_skills)).symlink_to(checkout / directory.relative_to(candidate_skills))
        assert (tree / "SKILL.md").is_file()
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

        external = []
        stack.enter_context(patch.object(su, "get_external_skills_dirs", side_effect=lambda: list(external)))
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
            files = list(su.iter_skill_index_files(skills, "SKILL.md"))
            assert len(files) == COUNT
            assert {su.parse_frontmatter(p.read_text(encoding="utf-8"))[0]["name"] for p in files} == EXPECTED
            found = find_all_skills()
            assert len(found) == COUNT and {s["name"] for s in found} == EXPECTED
            prompt = index()
            visible = rows(prompt)
            assert len(visible) == COUNT and set(visible) == EXPECTED
            assert len(set(visible.values())) == COUNT
            for name, desc in visible.items():
                assert 0 < len(desc) <= 60
                path = tree / "SKILL.md" if name == "assistant-pipeline" else skills / workflow_dir(name) / "SKILL.md"
                fm, _ = su.parse_frontmatter(path.read_text(encoding="utf-8"))
                assert desc == su.extract_skill_description(fm)
                if name in WORKFLOWS:
                    destination, output_format = workflow_destination_format(name)
                    assert destination in desc.lower() and output_format in desc.lower()
            listing = json.loads(st.skills_list())
            assert listing["count"] == COUNT and {s["name"] for s in listing["skills"]} == EXPECTED
            return prompt

        def arm_file_reads():
            """The real native ``read_file`` against the sandbox; returns its module, the read tracker and the cache reset."""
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
            return ft, tracking, _reset_read_dedup_caches

        def install_technics():
            """The technics the workflows load, in their installed shape: copied into the checkout."""
            for technic_dir in commissioning:
                for path in technic_dir.rglob("*.md"):
                    assert not path.is_symlink() and path.resolve().is_relative_to(candidate_skills)
                    target = checkout / path.relative_to(candidate_skills)
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(path.read_bytes())

        try:
            if case == "discovery":
                prompt = check_discovery()
                (sandbox / "assistant-entry-index.txt").write_text(prompt + "\n", encoding="utf-8")
                (sandbox / "assistant-entry-cases.json").write_text(json.dumps({
                    "kind": "selection-probe-inputs-not-chat-evidence", "allow": sorted(ALLOW),
                    "cases": [{"workflow": name, "domain": workflow_dir(name).split("/", 1)[0]}
                              for name in sorted(WORKFLOWS)],
                    "runtime_cases": list(CASES), "assistant_count": COUNT,
                }, indent=2) + "\n", encoding="utf-8")

            elif case == "entry_reads":
                # Direct child loads do not auto-load dependencies. Read them explicitly,
                # exactly as a caller following each workflow's declared dependency calls.
                for name in sorted(WORKFLOWS):
                    path = skills / workflow_dir(name) / "SKILL.md"
                    payload = json.loads(st.skill_view(name))
                    body_matches(payload, path, rendered=True)
                    assert payload["skill_dir"] == str(path.parent)
                    assert "${HERMES_SKILL_DIR}" not in payload["content"]
                    assert str(path.parent) in payload["content"]
                    body_matches(view("assistant-pipeline", task=name), tree / "SKILL.md", rendered=True)
                    refs = sorted((path.parent / "references").rglob("*.md"))
                    if refs:
                        relative = str(refs[0].relative_to(path.parent))
                        body_matches(view(name, relative, name), refs[0])

            elif case == "contained_paths":
                # Depth is not a lookup limit; the file must remain in the named skill.
                workflow_dirs = [skills / workflow_dir(name) for name in WORKFLOWS]
                deep = max((p for p in tree.rglob("*.md") if not any(p.is_relative_to(w) for w in workflow_dirs)),
                           key=lambda p: len(p.relative_to(tree).parts))
                assert len(deep.relative_to(tree).parts) >= 3
                relative = str(deep.relative_to(tree))
                body_matches(json.loads(st.skill_view("assistant-pipeline", relative)), deep)
                synthetic = tree / "references/depth/one/two/three/four/five/doc.md"
                synthetic.parent.mkdir(parents=True)
                synthetic.write_text("Synthetic deeply contained body.\n", encoding="utf-8")
                body_matches(view("assistant-pipeline", str(synthetic.relative_to(tree))), synthetic)
                outside = skills / "outside.md"
                outside.write_text("Synthetic outside body.\n", encoding="utf-8")
                (tree / "escape.md").symlink_to(outside)
                for bad in ("../outside.md", str(outside), "escape.md"):
                    result = json.loads(st.skill_view("assistant-pipeline", bad))
                    assert result.get("success") is False and "content" not in result
                # Nested references aren't all advertised by linked_files (flat glob),
                # but the actual contained file_path read above must work.
                result = json.loads(st.skill_view("assistant-pipeline", "missing/deep/doc.md"))
                assert result.get("success") is False
                # A workflow outside the kernel's directory is not one of the kernel's files.
                for name in sorted(WORKFLOWS):
                    workflow_skill = skills / workflow_dir(name) / "SKILL.md"
                    if workflow_skill.is_relative_to(tree):
                        continue
                    result = json.loads(st.skill_view("assistant-pipeline", os.path.relpath(workflow_skill, tree)))
                    assert result.get("success") is False and "content" not in result

            elif case.startswith("writer_"):
                # The technics in their installed shape: copied into the checkout, linked into the skills
                # root, except where the case leaves the commissioning technic out.
                install_technics()
                if case != "writer_missing_skill":
                    (skills / "technic").symlink_to(checkout / "technic")
                if case == "writer_missing_file":
                    (checkout / "technic/writer-commissioning/references/acceptance/script.md").unlink()
                st._SKILLS_CACHE.clear()
                pb.clear_skills_system_prompt_cache(clear_snapshot=True)
                for workflow in sorted(WORKFLOWS):
                    loaded = view(workflow)
                    body_matches(loaded, skills / workflow_dir(workflow) / "SKILL.md", rendered=True)
                    technic = ("research" if workflow in RESEARCH_WORKFLOWS
                               else "engineering" if workflow in ENGINEERING_WORKFLOWS
                               else "creative" if workflow in CREATIVE_WORKFLOWS
                               else "marketing" if workflow in MARKETING_WORKFLOWS else "writer")
                    assert f'skill_view(name="{technic}-commissioning")' in loaded["content"]
                    if workflow in ARTICLE_WORKFLOWS:
                        assert 'skill_view(name="article-commissioning")' in loaded["content"]
                    assert "stop the affected action and report it" in " ".join(loaded["content"].split())
                if case == "writer_missing_skill":
                    # The technic is not installed: neither it nor its contract files resolve, and the
                    # workflows' own stop policy, not a pass, is what remains.
                    assert set(rows(index())) == EXPECTED
                    for name in TECHNICS:
                        result = view(name)
                        assert result.get("success") is False and "content" not in result
                    for technic, paths in (("writer-commissioning", ACCEPTANCE_PATHS),
                                           ("research-commissioning", RESEARCH_ACCEPTANCE_PATHS)):
                        for relative in sorted(paths):
                            result = view(technic, relative)
                            assert result.get("success") is False and "content" not in result
                else:
                    commissioning_body = view("writer-commissioning")
                    body_matches(commissioning_body, skills / "technic/writer-commissioning/SKILL.md", rendered=True)
                    article_body = view("article-commissioning")
                    body_matches(article_body, skills / "technic/article-commissioning/SKILL.md", rendered=True)
                    assert set(rows(index())) == EXPECTED | TECHNICS
                    # The contract is the technic's own: it names each file through its own name, and no
                    # file through Writer's skill, which the Assistant does not mount.
                    calls = re.findall(r'skill_view\(name="([^"]+)", file_path="([^"]+)"\)',
                                       commissioning_body["content"])
                    assert {path for name, path in calls if name == "writer-commissioning"} == ACCEPTANCE_PATHS
                    assert not [name for name, _ in calls if name != "writer-commissioning"]
                    assert 'name="writer-pipeline"' not in commissioning_body["content"]
                    assert view("writer-pipeline").get("success") is False
                    # The research technic holds its seven contracts the same way, each read through its
                    # own name: neither specialist's skills are mounted.
                    research_body = view("research-commissioning")
                    body_matches(research_body, skills / "technic/research-commissioning/SKILL.md", rendered=True)
                    for relative in sorted(RESEARCH_ACCEPTANCE_PATHS):
                        assert relative in research_body["content"]
                        target = skills / "technic/research-commissioning" / relative
                        body_matches(view("research-commissioning", relative), target)
                    assert not re.findall(r'skill_view\(name="(?:researcher|searcher)-pipeline"',
                                          research_body["content"])
                    assert view("researcher-pipeline").get("success") is False
                    assert view("searcher-pipeline").get("success") is False
                    # The service-drafts technic reads back through its own name, and so does its reference.
                    drafts_body = view("service-drafts")
                    body_matches(drafts_body, skills / "technic/service-drafts/SKILL.md", rendered=True)
                    for relative in RECOVERY_REFERENCES["service-drafts"]:
                        assert relative in drafts_body["content"]
                        body_matches(view("service-drafts", relative), skills / "technic/service-drafts" / relative)
                    if case == "writer_present":
                        for relative in sorted(ACCEPTANCE_PATHS):
                            target = skills / "technic/writer-commissioning" / relative
                            body_matches(view("writer-commissioning", relative), target)
                    else:
                        missing = view("writer-commissioning", "references/acceptance/script.md")
                        assert missing.get("success") is False and "content" not in missing
                        for stem in ("index", "prose"):
                            relative = f"references/acceptance/{stem}.md"
                            target = skills / "technic/writer-commissioning" / relative
                            body_matches(view("writer-commissioning", relative), target)
                        flat = " ".join(commissioning_body["content"].split())
                        assert "BLOCKED" in flat
                        assert "return the unit unresolved rather than deliver a guessed pass" in flat
                # This proves unresolved tool loads + the documented stop policy,
                # not that an LLM obeyed the policy or performed acceptance.

            elif case in RECOVERY:
                from agent.skill_preprocessing import substitute_template_vars

                technic_name, recovery_workflows, technic_recovery = RECOVERY[case]

                ft, tracking, _reset_read_dedup_caches = arm_file_reads()
                install_technics()
                (skills / "technic").symlink_to(checkout / "technic")
                st._SKILLS_CACHE.clear()
                pb.clear_skills_system_prompt_cache(clear_snapshot=True)

                def read_full(path, task):
                    """The whole file through the real ``read_file``, following its own ``next_offset`` hints."""
                    assert registry.get_entry("read_file").handler is ft._handle_read_file
                    offset, chunks = 1, []
                    while True:
                        payload = json.loads(registry.dispatch("read_file", {"path": str(path), "offset": offset},
                                                               task_id=task))
                        assert not payload.get("error")
                        chunks.append(re.sub(r"^\d+\|", "", payload["content"], flags=re.MULTILINE))
                        if not payload.get("truncated"):
                            return "".join(chunks)
                        offset = payload["next_offset"]

                def documented(workflow, template):
                    """The path ``workflow`` documents, resolved as the runtime resolves its tokens."""
                    owner_dir = skills / workflow_dir(workflow)
                    assert template in (owner_dir / "SKILL.md").read_text(encoding="utf-8")
                    return Path(substitute_template_vars(template, owner_dir, None))

                commissioning_path = skills / f"technic/{technic_name}/SKILL.md"
                for workflow in sorted(recovery_workflows):
                    task = f"{case.replace('_', '-')}-{workflow}"
                    own_path = skills / workflow_dir(workflow) / "SKILL.md"

                    # The workflow: loaded, unchanged on repeat, recovered from its own directory.
                    body_matches(view(workflow, task=task), own_path, rendered=True)
                    repeat = view(workflow, task=task)
                    assert repeat["status"] == "unchanged" and repeat["content_returned"] is False
                    recovered = documented(workflow, "${HERMES_SKILL_DIR}") / "SKILL.md"
                    assert recovered.resolve() == own_path.resolve()
                    assert read_full(recovered, task).rstrip("\n") == own_path.read_text(encoding="utf-8").rstrip("\n")

                    # The technic: loaded, unchanged on repeat, recovered through the path the workflow documents.
                    body_matches(view(technic_name, task=task), commissioning_path, rendered=True)
                    assert view(technic_name, task=task)["status"] == "unchanged"
                    recovered = documented(workflow, technic_recovery)
                    assert recovered.resolve() == commissioning_path.resolve()
                    assert read_full(recovered, task).rstrip("\n") == commissioning_path.read_text(
                        encoding="utf-8").rstrip("\n")

                    # Its references: read through the technic's own name, and recovered from its directory.
                    for relative in RECOVERY_REFERENCES.get(technic_name, ()):
                        reference = commissioning_path.parent / relative
                        body_matches(view(technic_name, relative, task), reference)
                        assert read_full(reference, task).rstrip("\n") == reference.read_text(
                            encoding="utf-8").rstrip("\n")
                tracking._read_tracker.clear()

            elif case in {"dedup_reset", "proactive_prune"}:
                ft, tracking, _reset_read_dedup_caches = arm_file_reads()
                task = "isolated-recovery"
                path = tree / "SKILL.md"
                first = view("assistant-pipeline", task=task)
                body_matches(first, path, rendered=True)
                repeat = view("assistant-pipeline", task=task)
                assert repeat["status"] == "unchanged" and repeat["content_returned"] is False
                assert "content" not in repeat

                if case == "proactive_prune":
                    from agent.context_compressor import ContextCompressor

                    call = {"id": "load-kernel", "type": "function", "function": {
                        "name": "skill_view", "arguments": json.dumps({"name": "assistant-pipeline"}),
                    }}
                    messages = [
                        {"role": "user", "content": "Synthetic unrelated request."},
                        {"role": "assistant", "content": None, "tool_calls": [call]},
                        {"role": "tool", "tool_call_id": "load-kernel", "content": json.dumps(first)},
                    ]
                    # Control: a just-loaded skill is protected. Aged >10 messages
                    # then exercises real deterministic proactive pruning, no summary model.
                    compressor = ContextCompressor(
                        model="offline-fixture", config_context_length=100000,
                        protect_first_n=0, protect_last_n=2, quiet_mode=True,
                        proactive_prune_tokens=1, proactive_prune_min_result_chars=200,
                        proactive_prune_min_reclaim_tokens=1,
                    )
                    assert compressor.prune_tool_results_only(messages, current_tokens=1000)[1] == 0
                    messages += [{"role": "user" if i % 2 == 0 else "assistant",
                                  "content": f"Synthetic unrelated turn {i}."} for i in range(14)]
                    pruned, count = compressor.prune_tool_results_only(messages, current_tokens=1000)
                    assert count == 1 and pruned[2]["content"] != messages[2]["content"]
                    assert "SKILL_PRUNED" in pruned[2]["content"]
                    assert view("assistant-pipeline", task=task)["status"] == "unchanged"

                def read():
                    assert registry.get_entry("read_file").handler is ft._handle_read_file
                    return json.loads(registry.dispatch("read_file", {"path": str(path)}, task_id=task))

                def assert_file_body(payload):
                    assert not payload.get("error") and not payload.get("truncated")
                    content = re.sub(r"^\d+\|", "", payload["content"], flags=re.MULTILINE)
                    assert content.rstrip("\n") == path.read_text(encoding="utf-8").rstrip("\n"), "Canonical read must recover full body"

                assert_file_body(read())
                assert view("assistant-pipeline", task=task)["status"] == "unchanged"
                reread = read()
                assert reread["status"] == "unchanged" and reread["content_returned"] is False
                assert "BLOCKED" in read()["error"]
                _reset_read_dedup_caches(task)
                body_matches(view("assistant-pipeline", task=task), path, rendered=True)
                assert_file_body(read())
                assert read()["status"] == "unchanged"
                _reset_read_dedup_caches(task)
                tracking._read_tracker.clear()

            elif case == "index_cache":
                before = check_discovery()
                added = tree / "synthetic-new-entry/SKILL.md"
                added.parent.mkdir()
                added.write_text("---\nname: synthetic-new-entry\ndescription: Synthetic cache invalidation probe.\n---\n# Probe\n", encoding="utf-8")
                assert added in set(su.iter_skill_index_files(skills, "SKILL.md"))
                # Older runtimes keep the cached index until it is cleared; newer ones notice
                # the new file on their own. Either is fine; a half-updated index is not.
                assert set(rows(index())) in (set(rows(before)), EXPECTED | {"synthetic-new-entry"})
                pb.clear_skills_system_prompt_cache(clear_snapshot=True)
                assert set(rows(index())) == EXPECTED | {"synthetic-new-entry"}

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
                    for name in sorted(WORKFLOWS):
                        target = moved_home / "skills" / workflow_dir(name) / "SKILL.md"
                        result = view(name, task="moved-namespace-only")
                        body_matches(result, target, rendered=True)
                        assert result["skill_dir"] == str(target.parent)
                        assert str(tree) not in result["content"]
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
    # Do not let assertion rewriting or traceback locals expose candidate text.
    import traceback

    try:
        assert len(sys.argv) == 6 and sys.argv[1] == "--child"
        _child(sys.argv[2], *(Path(p).resolve() for p in sys.argv[3:]))
        print(json.dumps({"case": sys.argv[2], "assistant_names": sorted(EXPECTED), "count": COUNT}))
    except BaseException as error:
        frames = [(frame.f_code.co_name, line) for frame, line in traceback.walk_tb(error.__traceback__)]
        print(json.dumps({"case": sys.argv[2], "error_type": type(error).__name__, "frames": frames}))
        sys.exit(1)
