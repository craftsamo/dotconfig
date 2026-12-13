from __future__ import annotations

import importlib.util
import json
import shlex
import re
import shutil
from pathlib import Path
from typing import Any

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
SKILLS = HERMES / "profiles/marketer/skills"
ROOT = SKILLS / "pipeline"
SPEC = importlib.util.spec_from_file_location("marketer_validator", HERMES / "scripts/validate-profile-skills.py")
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)

KERNEL = "marketer-pipeline"
# One workflow per deliverable at <mode>/<deliverable>, named <mode>-<deliverable>.
WORKFLOWS = {
    "plan-discovery": "plan/discovery",
    "plan-positioning": "plan/positioning",
    "plan-offer": "plan/offer",
    "plan-channels": "plan/channels",
    "plan-campaign": "plan/campaign",
    "review-strategy": "review/strategy",
    "review-content": "review/content",
    "analyze-outcomes": "analyze/outcomes",
}
# One technic per service, the X ranking knowledge and the strategy check, at technic/<name>.
TECHNICS = ("x-channel", "substack-channel", "note-channel", "zenn-channel", "x-ranking", "strategy-check")
SERVICE_TECHNICS = ("x-channel", "substack-channel", "note-channel", "zenn-channel")
# The workflows that also require the strategy-check technic.
STRATEGY_CHECKED = ("plan-discovery", "plan-positioning", "plan-offer", "plan-channels", "plan-campaign",
                    "review-strategy")
KERNEL_BLOCKS = ("Goal", "Client", "Workflows", "Plan", "Review", "Analyze", "Boundaries", "Delivery")
KERNEL_REFERENCES = ("state.md", "browsing.md")
HELPER = "scripts/browser-lease.py"
TECHNIC_PATH = "${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md"

# What every workflow's <ReadBeforeWork> must say: the kernel and the workflow in current context,
# and the paths each is recovered from.
READ_PHRASES = (
    'skill_view(name="marketer-pipeline")',
    "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md",
    "the full `marketer-pipeline` kernel",
    "as Marketer",
    "on each user turn or completion",
    "before a mode, target, platform or scope-changing action",
    "current context",
    "reuse full-body instructions",
    "never a past load, preload or summary",
    "${HERMES_SKILL_DIR}/SKILL.md",
    TECHNIC_PATH,
    "does not restart the job, reset approvals or expand a grant",
    "unchanged",
    "the earlier body is unavailable",
    "read_file",
    "next_offset",
    "If the body remains missing, stop the affected action",
)

# Old reference and entry paths that must not come back.
RETIRED_DOCUMENTS = (
    "references/x-ranking.md",
    "references/platforms/x.md",
    "references/platforms/substack.md",
    "references/platforms/note.md",
    "references/platforms/zenn.md",
    "plan/references/discovery.md",
    "plan/references/strategy.md",
    "review/references/content.md",
    "analyze/references/measurement.md",
)


def mode_of(workflow: str) -> str:
    return workflow.split("-", 1)[0]


def text(path: Path | str) -> str:
    return " ".join((SKILLS / path).read_text().split())


def kernel_block(tag: str) -> str:
    """The kernel's ``<tag>`` block, whitespace-flattened."""
    body = (ROOT / "SKILL.md").read_text()
    match = re.search(rf"^<{tag}>$(.*?)^</{tag}>$", body, re.S | re.M)
    assert match, tag
    return " ".join(match.group(1).split())


@pytest.fixture
def candidate(tmp_path, monkeypatch):
    """A copy of Marketer's skills root the validator reads as the profile's own."""
    skills = tmp_path / "profiles/marketer/skills"
    shutil.copytree(SKILLS, skills, ignore=shutil.ignore_patterns("__pycache__"))
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", tmp_path)
    # Learned skills live in the profile HOME, not in the tree.
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", tmp_path / ".hermes")
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda *args: None)
    monkeypatch.setattr(VALIDATOR, "validate_plugin_enabled", lambda *args: None)
    return skills


def errors(skills):
    found: list[str] = []
    VALIDATOR.validate_worker("marketer", found)
    return found


def has_error(skills, needle):
    return any(needle in error for error in errors(skills))


def read_frontmatter(path: Path) -> dict[str, Any]:
    raw = path.read_text(encoding="utf-8")
    return yaml.safe_load(raw[4:raw.index("\n---\n", 4)])


def set_category(path: Path, category: str) -> None:
    metadata = read_frontmatter(path)["metadata"]
    metadata["hermes"]["category"] = category
    edit_frontmatter(path, metadata=metadata)


def edit_frontmatter(path: Path, **overrides: Any) -> None:
    raw = path.read_text(encoding="utf-8")
    end = raw.index("\n---\n", 4)
    data = yaml.safe_load(raw[4:end])
    body = raw[end + 5:]
    data.update(overrides)
    path.write_text("---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body, encoding="utf-8")


def break_read_phrase(path: Path, phrase: str) -> None:
    """Replace every occurrence of ``phrase`` inside the workflow's <ReadBeforeWork> block."""
    doc = path.read_text(encoding="utf-8")
    match = re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", doc, re.S)
    pattern = re.compile(r"\s+".join(re.escape(word) for word in phrase.split()))
    block, count = pattern.subn("REDACTED", match.group(1))
    assert count, phrase
    path.write_text(doc[: match.start(1)] + block + doc[match.end(1):], encoding="utf-8")


def replace_all(path: Path, pattern: str, replacement: str) -> None:
    doc = path.read_text(encoding="utf-8")
    doc, count = re.subn(pattern, replacement, doc)
    assert count, pattern
    path.write_text(doc, encoding="utf-8")


def workflow_path(skills: Path, workflow: str) -> Path:
    return skills / WORKFLOWS[workflow] / "SKILL.md"


# ── The shape on disk ───────────────────────────────────────────────────


def test_roots_names_and_counts(candidate):
    assert errors(candidate) == []
    roots = sorted(p.relative_to(candidate).as_posix() for p in candidate.rglob("SKILL.md"))
    assert roots == sorted(
        ["pipeline/SKILL.md", *(f"{directory}/SKILL.md" for directory in WORKFLOWS.values()),
         *(f"technic/{name}/SKILL.md" for name in TECHNICS)]
    )
    assert len(roots) == 1 + len(WORKFLOWS) + len(TECHNICS) == 15
    assert VALIDATOR.MARKETER_WORKFLOW_DIRS == WORKFLOWS
    assert VALIDATOR.marketer_workflow_destinations() == ["analyze", "plan", "review"]
    found: list[str] = []
    assert VALIDATOR.validate_worker("marketer", found) == (14, 0)
    assert found == []
    assert VALIDATOR.worker_summary("marketer", 14, 0) == "marketer=14 workflows and technics/0 learned"


def test_every_skill_declares_its_name_and_category():
    for name, directory in WORKFLOWS.items():
        data = read_frontmatter(SKILLS / directory / "SKILL.md")
        assert data["name"] == name
        assert data["metadata"]["hermes"]["category"] == "marketing"
        assert data["metadata"]["hermes"]["tags"] == ["marketing", mode_of(name), name.split("-", 1)[1]]
        assert data["description"].startswith(f"{mode_of(name).capitalize()}:")
        assert isinstance(data["version"], str) and data["version"].strip()
    for name in TECHNICS:
        data = read_frontmatter(SKILLS / "technic" / name / "SKILL.md")
        assert data["name"] == name
        assert data["metadata"]["hermes"]["category"] == "technic"
    kernel = read_frontmatter(ROOT / "SKILL.md")
    assert kernel["name"] == KERNEL
    assert kernel["metadata"]["hermes"]["category"] == "marketing"


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_missing_workflow_fails(candidate, workflow):
    workflow_path(candidate, workflow).unlink()
    assert has_error(candidate, f"missing marketer workflow skill: {workflow_path(candidate, workflow)}")


@pytest.mark.parametrize("relative", [f"references/{name}" for name in KERNEL_REFERENCES] + [HELPER])
def test_missing_kernel_document_fails(candidate, relative):
    (candidate / "pipeline" / relative).unlink()
    assert has_error(candidate, f"missing marketer document: {relative}")


@pytest.mark.parametrize("technic", TECHNICS)
def test_missing_technic_fails_where_a_workflow_names_it(candidate, technic):
    shutil.rmtree(candidate / "technic" / technic)
    assert has_error(candidate, f"names a missing technic: {technic}")
    assert has_error(candidate, f"missing marketer technic: {technic}")


def test_technic_named_by_no_workflow_fails(candidate):
    orphan = candidate / "technic/orphan-channel/SKILL.md"
    orphan.parent.mkdir()
    shutil.copy(candidate / "technic/note-channel/SKILL.md", orphan)
    edit_frontmatter(orphan, name="orphan-channel")
    assert has_error(candidate, "marketer technic is named by no workflow: orphan-channel")
    assert has_error(candidate, "marketer kernel does not name technic: orphan-channel")


def test_the_expected_technics_are_declared():
    assert VALIDATOR.MARKETER_TECHNICS == TECHNICS


@pytest.mark.parametrize("technic", TECHNICS)
def test_technic_removed_with_every_mention_is_reported_missing(candidate, technic):
    shutil.rmtree(candidate / "technic" / technic)
    for doc in (candidate / "pipeline/SKILL.md", *(workflow_path(candidate, name) for name in WORKFLOWS)):
        doc.write_text(doc.read_text().replace(f"`{technic}`", technic))
    found = errors(candidate)
    assert f"missing marketer technic: {technic}" in found
    assert not any("names a missing technic" in error for error in found)


@pytest.mark.parametrize("technic", TECHNICS)
def test_technic_without_description_fails(candidate, technic):
    edit_frontmatter(candidate / "technic" / technic / "SKILL.md", description="")
    assert has_error(candidate, "marketer technic must carry a description")


def test_technic_wrong_category_fails(candidate):
    set_category(candidate / "technic/x-ranking/SKILL.md", "marketing")
    assert has_error(candidate, "metadata.hermes.category must be technic")


# ── Retired shape ───────────────────────────────────────────────────────


@pytest.mark.parametrize("mode", ["plan", "review", "analyze"])
def test_retired_entries_under_pipeline_fail(candidate, mode):
    entry = candidate / "pipeline" / mode / "SKILL.md"
    entry.parent.mkdir()
    entry.write_text(f"---\nname: {mode}-marketer\n---\n")
    assert has_error(candidate, "retired Marketer entry under pipeline/ (workflows sit at <mode>/<deliverable>)")


@pytest.mark.parametrize("relative", RETIRED_DOCUMENTS)
def test_retired_reference_paths_fail_if_re_added(candidate, relative):
    path = candidate / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Retired\n")
    assert f"unexpected marketer document: {relative}" in "\n".join(errors(candidate))


def test_old_publish_engine_fails(candidate):
    (candidate / "pipeline/references/publish.md").write_text("# Old publishing\n")
    assert "unexpected marketer document: references/publish.md" in errors(candidate)


@pytest.mark.parametrize("entry, reference", [("build-marketer", "draft.md"), ("qa-marketer", "saved-draft.md")])
def test_retired_draft_entries_fail(candidate, entry, reference):
    mode = mode_of(entry)
    path = candidate / "pipeline" / mode / "references" / reference
    path.parent.mkdir(parents=True)
    path.write_text("# Retired\n")
    (candidate / "pipeline" / mode / "SKILL.md").write_text(f"---\nname: {entry}\n---\n")
    found = "\n".join(errors(candidate))
    assert f"{candidate / 'pipeline' / mode / 'SKILL.md'}" in found
    assert f"unexpected marketer document: {mode}/references/{reference}" in found


@pytest.mark.parametrize("relative", ["plan/references/rogue/SKILL.md", "rogue/SKILL.md"])
def test_unlisted_workflow_skill_fails(candidate, relative):
    rogue = candidate / relative
    rogue.parent.mkdir(parents=True)
    rogue.write_text("---\nname: rogue\n---\n")
    assert has_error(candidate, f"unexpected marketer workflow skill: {rogue}")
    assert has_error(candidate, f"unexpected skill root: {rogue}")


def test_nested_technic_skill_fails(candidate):
    rogue = candidate / "technic/x-channel/rogue/SKILL.md"
    rogue.parent.mkdir()
    rogue.write_text("---\nname: rogue\n---\n")
    assert has_error(candidate, f"unexpected skill root: {rogue}")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_unexpected_workflow_child_fails(candidate, workflow):
    (workflow_path(candidate, workflow).parent / "notes.md").write_text("# Stray\n")
    assert "unexpected marketer workflow child: " + f"{workflow}/notes.md" in "\n".join(errors(candidate))


def test_duplicate_skill_name_fails(candidate, tmp_path):
    learned = tmp_path / ".hermes/profiles/marketer/skills/learned/plan-offer/SKILL.md"
    learned.parent.mkdir(parents=True)
    learned.write_text("---\nname: plan-offer\ndescription: Duplicate.\n---\n")
    assert "duplicate marketer skill name: plan-offer" in errors(candidate)


# ── Symlinks and documents ──────────────────────────────────────────────


@pytest.mark.parametrize("link, target, message", [
    ("pipeline/references/state-link.md", "state.md", "marketer pipeline must not contain symlinks"),
    ("pipeline/scripts/lease-link.py", "browser-lease.py", "marketer pipeline must not contain symlinks"),
    ("technic/x-channel/link.md", "SKILL.md", "marketer technic shelf must not contain symlinks"),
    ("plan/discovery/link.md", "SKILL.md", "marketer plan shelf must not contain symlinks"),
    ("review/content/link.md", "SKILL.md", "marketer review shelf must not contain symlinks"),
    ("analyze/outcomes/link.md", "SKILL.md", "marketer analyze shelf must not contain symlinks"),
])
def test_symlinks_fail(candidate, link, target, message):
    path = candidate / link
    path.symlink_to(path.parent / target)
    assert has_error(candidate, message)


@pytest.mark.parametrize("relative", ["references/notes.txt", "scripts/notes.txt", "plan/references/notes.txt"])
def test_non_markdown_documents_fail(candidate, relative):
    path = candidate / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("not markdown")
    assert f"unexpected marketer document: {relative}" in "\n".join(errors(candidate))


@pytest.mark.parametrize("doc", [
    "pipeline/SKILL.md", "pipeline/references/state.md", "pipeline/references/browsing.md",
    "plan/discovery/SKILL.md", "review/content/SKILL.md", "analyze/outcomes/SKILL.md", "technic/x-channel/SKILL.md",
])
@pytest.mark.parametrize("link, message", [
    ("../../../../missing.md", "marketer link escapes the skills root"),
    ("../scripts/missing.py", "broken marketer link"),
])
def test_broken_and_escaping_links_fail(candidate, doc, link, message):
    path = candidate / doc
    path.write_text(path.read_text() + f"\n[bad]({link})\n")
    assert has_error(candidate, message)


def test_pipeline_documents_never_use_goal_mode(candidate):
    path = candidate / "pipeline/references/state.md"
    path.write_text(path.read_text() + "\ngoal_mode\n")
    assert has_error(candidate, "marketer has no goal_mode loop")


# ── The kernel ──────────────────────────────────────────────────────────


def test_kernel_owns_its_blocks_and_lists_every_workflow():
    for tag in KERNEL_BLOCKS:
        assert kernel_block(tag), tag
    workflows = kernel_block("Workflows")
    for name, directory in WORKFLOWS.items():
        assert f"[{name}](../{directory}/SKILL.md) | {mode_of(name).capitalize()} |" in workflows, name
    for technic in (*SERVICE_TECHNICS, "x-ranking"):
        assert f"`{technic}`" in workflows, technic
    assert TECHNIC_PATH.replace("../../", "../") in workflows
    # The strategy check is named where the kernel's Plan and Review procedures use it.
    assert "`strategy-check`" in kernel_block("Plan") and "`strategy-check`" in kernel_block("Review")


def test_plan_confirms_the_selected_workflow_and_reselects_only_if_it_does_not_fit():
    plan = kernel_block("Plan")
    assert ("2. Confirm that the selected workflow fits the decision step 1 established, "
            "and reselect if it does not: `plan-discovery` for unknown audience or offering;") in plan
    for name in WORKFLOWS:
        if mode_of(name) == "plan":
            assert f"`{name}`" in plan, name
    assert "Select the relevant procedure" not in plan


def test_review_applies_the_selected_workflow_and_qualifies_routing_for_a_piece():
    review = kernel_block("Review")
    assert ("Apply the selected workflow: `review-content` for a content candidate, a draft or a published piece, "
            "or `review-strategy`, whose `strategy-check` technic checks a strategy someone else wrote.") in review
    assert "for a piece, words go to Writer and media to Creator, through the client" in review
    assert "A strategy someone else wrote is checked with the `strategy-check` technic" not in review


@pytest.mark.parametrize("tag", ["Workflows", "Plan", "Review", "Analyze"])
def test_kernel_missing_block_fails(candidate, tag):
    kernel = candidate / "pipeline/SKILL.md"
    kernel.write_text(kernel.read_text().replace(f"\n<{tag}>\n", f"\n<{tag}x>\n", 1))
    assert has_error(candidate, f"marketer kernel must own the <{tag}> section")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_root_unlinking_workflow_route_fails(candidate, workflow):
    kernel = candidate / "pipeline/SKILL.md"
    needle = f"[{workflow}](../{WORKFLOWS[workflow]}/SKILL.md)"
    doc = kernel.read_text(encoding="utf-8")
    assert needle in doc
    kernel.write_text(doc.replace(needle, workflow), encoding="utf-8")
    assert has_error(candidate, f"marketer kernel does not route {workflow}")


@pytest.mark.parametrize("reference", KERNEL_REFERENCES)
def test_unlinked_kernel_reference_fails(candidate, reference):
    kernel = candidate / "pipeline/SKILL.md"
    name = reference.removesuffix(".md")
    replace_all(kernel, rf"\[{name}\]\(references/{re.escape(reference)}\)", name)
    assert has_error(candidate, f"marketer kernel does not link reference: {reference}")


@pytest.mark.parametrize("technic", TECHNICS)
def test_kernel_not_naming_a_technic_fails(candidate, technic):
    replace_all(candidate / "pipeline/SKILL.md", rf"`{technic}`", technic)
    assert has_error(candidate, f"marketer kernel does not name technic: {technic}")


# ── The workflows ───────────────────────────────────────────────────────


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_requires_the_kernel_and_its_modes_procedure(workflow):
    raw = (SKILLS / WORKFLOWS[workflow] / "SKILL.md").read_text()
    flat = " ".join(raw.split())
    block = " ".join(re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", raw, re.S).group(1).split())
    for phrase in READ_PHRASES:
        assert phrase in block, phrase
    mode = mode_of(workflow).capitalize()
    assert f"The kernel's `<{mode}>` procedure applies" in flat
    assert "`<Plan>`, `<Review>` or `<Analyze>` procedure for this workflow's mode" in block
    assert TECHNIC_PATH in flat


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_names_every_service_technic_with_the_canonical_recovery_path(workflow):
    body = text(f"{WORKFLOWS[workflow]}/SKILL.md")
    for technic in (*SERVICE_TECHNICS, "x-ranking"):
        assert f"`{technic}`" in body, technic
    assert f"recover it with `read_file` on `{TECHNIC_PATH}`" in body
    assert "following `next_offset`" in body
    assert "[state](../../pipeline/references/state.md)" in body
    assert "[browsing](../../pipeline/references/browsing.md)" in body


@pytest.mark.parametrize("workflow", STRATEGY_CHECKED)
def test_plan_workflows_and_strategy_review_require_strategy_check(workflow):
    assert "Also require `strategy-check`" in text(f"{WORKFLOWS[workflow]}/SKILL.md")


def test_required_technics_follow_the_workflow():
    for workflow in WORKFLOWS:
        required = VALIDATOR.marketer_required_technics(workflow, TECHNICS)
        assert sorted(required) == sorted(TECHNICS if workflow in STRATEGY_CHECKED else set(TECHNICS) - {"strategy-check"})


@pytest.mark.parametrize("workflow", STRATEGY_CHECKED)
def test_workflow_not_naming_strategy_check_fails(candidate, workflow):
    replace_all(workflow_path(candidate, workflow), r"`strategy-check`", "strategy-check")
    assert has_error(candidate, f"marketer workflow {workflow} does not name the technic strategy-check")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
@pytest.mark.parametrize("technic", [*SERVICE_TECHNICS, "x-ranking"])
def test_workflow_not_naming_a_technic_fails(candidate, workflow, technic):
    replace_all(workflow_path(candidate, workflow), rf"`{technic}`", technic)
    assert has_error(candidate, f"marketer workflow {workflow} does not name the technic {technic}")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_without_the_recovery_path_fails(candidate, workflow):
    replace_all(workflow_path(candidate, workflow), re.escape("${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md"), "REDACTED")
    assert has_error(candidate, f"marketer workflow {workflow} must name the technic file {TECHNIC_PATH}")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_wrong_name_fails(candidate, workflow):
    edit_frontmatter(workflow_path(candidate, workflow), name="wrong-name")
    assert has_error(candidate, f"frontmatter name must be {workflow}")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_wrong_category_fails(candidate, workflow):
    set_category(workflow_path(candidate, workflow), "writing")
    assert has_error(candidate, "metadata.hermes.category must be marketing")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_bad_description_fails(candidate, workflow):
    edit_frontmatter(workflow_path(candidate, workflow), description="Not prefixed with the mode at all.")
    mode = mode_of(workflow).capitalize()
    assert f"marketer workflow description must frontload {mode}: {workflow}" in errors(candidate)


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
@pytest.mark.parametrize("version", [1, "", "   "])
def test_workflow_bad_version_fails(candidate, workflow, version):
    edit_frontmatter(workflow_path(candidate, workflow), version=version)
    assert f"marketer workflow needs a version: {workflow}" in errors(candidate)


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
@pytest.mark.parametrize("phrase", READ_PHRASES)
def test_workflow_missing_read_phrase_fails(candidate, workflow, phrase):
    break_read_phrase(workflow_path(candidate, workflow), phrase)
    assert has_error(candidate, f"marketer ReadBeforeWork missing {phrase}: {workflow_path(candidate, workflow)}")


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
def test_workflow_not_applying_its_modes_procedure_fails(candidate, workflow):
    mode = mode_of(workflow).capitalize()
    replace_all(workflow_path(candidate, workflow), rf"The\s+kernel's\s+`<{mode}>`\s+procedure\s+applies",
                f"The kernel's `<Other>` procedure applies")
    assert f"marketer workflow must apply the kernel's <{mode}> procedure: {workflow}" in errors(candidate)


@pytest.mark.parametrize("workflow", sorted(WORKFLOWS))
@pytest.mark.parametrize("reference", ("state", "browsing"))
def test_workflow_unlinking_a_kernel_reference_fails(candidate, workflow, reference):
    replace_all(workflow_path(candidate, workflow), rf"\[{reference}\]\(\.\./\.\./pipeline/references/{reference}\.md\)", reference)
    assert f"marketer workflow does not link reference: {workflow}: {reference}.md" in errors(candidate)


# ── Git ownership ───────────────────────────────────────────────────────


def test_marketer_workflow_directories_are_managed_and_checked_for_untracked_files(candidate, monkeypatch):
    managed: list[Path] = []
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda paths, learned, found: managed.extend(paths))
    VALIDATOR.validate_worker("marketer", [])
    assert {path.name for path in managed} >= {"pipeline", "technic", "plan", "review", "analyze"}
    assert all(path.parent == candidate for path in managed)

    calls: list[list[str]] = []

    class Done:
        stdout = ""

    monkeypatch.setattr(VALIDATOR.subprocess, "run", lambda command, **kwargs: calls.append(command) or Done())
    VALIDATOR.untracked_managed_files()
    patterns = calls[0]
    for mode in ("plan", "review", "analyze"):
        assert f"hermes/profiles/marketer/skills/{mode}/**" in patterns


# ── Profile contract ────────────────────────────────────────────────────


def test_validate_worker_rejects_an_unknown_root(candidate):
    rogue = candidate / "rogue" / "SKILL.md"
    rogue.parent.mkdir()
    rogue.write_text("---\nname: rogue\n---\n")
    assert has_error(candidate, "unexpected skill root")


def test_actual_config_is_a_read_only_advisor():
    config = yaml.safe_load((HERMES / "profiles/marketer/config.example.yaml").read_text())
    assert config["specialist_call"]["resident_targets"] == ["researcher", "searcher"]
    assert set(config["a2a_agents"]) == {"researcher"}
    assert config["a2a_agents"]["researcher"]["timeout"] == 310
    assert "specialist-call" in config["plugins"]["enabled"]
    assert "a2a" not in config["toolsets"]
    assert config["platforms"]["a2a"]["enabled"] is True
    # No bot: the human reaches Marketer in a CLI session, clients over specialist_call.
    assert not config["platforms"].get("telegram")
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    for platform in ("cli", "a2a"):
        tools = config["platform_toolsets"][platform]
        assert "specialist" in tools and "a2a" not in tools and "no_mcp" in tools
        assert "x_access" not in tools and "substack_access" not in tools
        for reader in ("x_search", "youtube_access", "note_access", "web"):
            assert reader in tools
        if platform == "a2a":
            assert not {"browser", "terminal", "delegation"} & set(tools)
        else:
            assert "browser" in tools and "terminal" in tools
    assert "x_access" not in config["toolsets"] and "x_access" not in config
    assert "x-access" not in config["plugins"]["enabled"]
    assert "substack_access" not in config["toolsets"]
    assert "substack-access" not in config["plugins"]["enabled"]
    substack_settings = config["plugins"]["entries"]["substack-tools"]["settings"]
    assert substack_settings["toolsets"] == ["account", "posts", "inbox", "publication", "drafts"]
    assert substack_settings["read_only"] is True
    assert substack_settings["require_plugins"] == ["substack-tools-guard"]
    x_settings = config["plugins"]["entries"]["x-tools"]["settings"]
    assert x_settings["toolsets"] == ["account", "posts", "users", "lists", "communities", "trends"]
    assert x_settings["read_only"] is True
    assert x_settings["require_plugins"] == ["x-tools-guard"]
    google_settings = config["plugins"]["entries"]["google-tools"]["settings"]
    assert google_settings["toolsets"] == ["account", "youtube"]
    assert google_settings["read_only"] is True
    assert google_settings["require_plugins"] == ["google-tools-guard"]
    assert "clarify" in config["platform_toolsets"]["cli"]
    assert config["browser"]["use_real_profile"] is True
    assert config["browser"]["real_profile_pin"] == "Profile 13"
    # Writer's pipeline is no longer read: the client owns acceptance.
    assert config["skills"]["external_dirs"] == [
        "~/ghq/github.com/craftsamo/private-dotconfig/hermes/skills/operations/hermes-browser-relaunch",
    ]
    assert config["skills"]["disabled"] == ["google-tools:youtube"]
    prompt = " ".join(config["agent"]["system_prompt"].split())
    for retired in ("plan-marketer", "review-marketer", "analyze-marketer", "build-marketer", "qa-marketer",
                    "save package", "remote-save approval"):
        assert retired not in prompt
    assert ("Each user turn or specialist completion, select the workflow for what the client asks "
            "from the available skills") in prompt
    assert "apply the marketer-pipeline kernel's procedure for that workflow's mode with it" in prompt
    assert "Re-evaluate before a mode, target, platform or scope-changing action" in prompt
    assert ("Reuse the full marketer-pipeline kernel and selected workflow only while "
            "their bodies are in current context") in prompt
    assert "never from a past load, preload label or summary alone" in prompt
    assert "then each technic the workflow names for the platform or check at hand" in prompt
    assert "A technic never replaces the workflow and is never selected alone" in prompt
    assert "the kernel and the selected workflow are the required bodies" in prompt
    assert "You are an advisor" in prompt
    assert "Read-only toward every service, even before skill loading" in prompt
    assert "enter an editor or composer, create or save a draft" in prompt
    assert "Old Publish/P1 grants and old draft jobs authorize nothing" in prompt
    assert "Inbound A2A is inquiry-only" in prompt
    assert "Acquire the pipeline's profile-wide browser lease before any navigation" in prompt
    assert "Use specialist_call/specialist_session only for researcher and searcher" in prompt
    assert "Before a conversation ends, keep what should outlast it" in prompt
    tools = config["timeouts"]["tools"]
    assert tools["sequential_call"] == tools["concurrent_batch"] == 5460


# ── Contracts the moved text keeps ──────────────────────────────────────


def test_direct_client_discovery_and_bounded_requests():
    kernel = text("pipeline/SKILL.md")
    assert "the Assistant, Creator and the human" in kernel
    assert "A product need not exist at intake" in kernel
    assert "not mandatory consecutive stages" in kernel
    assert "A short question finishes in one reply" in kernel
    discovery = text("plan/discovery/SKILL.md")
    assert "absent offer is a valid starting state" in discovery
    assert "actual purchase" in discovery
    assert "No automatic outreach" in discovery


def test_kernel_and_workflows_never_operate_a_service():
    kernel = text("pipeline/SKILL.md")
    for boundary in ("Read-only toward the outside world",
                     "enter an editor, save a draft, submit a form",
                     "reach only Researcher and Searcher",
                     "never a substitute public manuscript"):
        assert boundary in kernel
    for doc in sorted(SKILLS.rglob("*.md")):
        body = " ".join(doc.read_text().split())
        for retired in ("save package", "remote-save approval relay", "Commission a clear released unit",
                        "[parts]", "saved-draft QA", "save-approved"):
            assert retired not in body, (doc, retired)
    review = kernel_block("Review")
    assert "This is advice" in review and "a clean review is not acceptance" in review
    assert "their editors, which you never open" in review
    content = text("review/content/SKILL.md")
    assert "Do not score prose craft, shorten, strengthen, add urgency or run a humanizer" in content
    assert "never a legality guarantee" in content
    assert "never probe a publish, schedule or share control" in content
    plan = kernel_block("Plan")
    assert "Marketer starts none of them" in plan
    assert "brief for the client to commission" in plan
    campaign = text("plan/campaign/SKILL.md")
    assert "brief it can commission from Writer or Creator" in campaign


def test_browsing_is_read_only_and_leased():
    browsing = text("pipeline/references/browsing.md")
    for requirement in ("It never writes", "never type into an editor or composer",
                        "never create or open a new draft", "never generate a sharing or preview link",
                        "never submit a form", "holds the profile-wide lease", "No timeout-based stealing",
                        "Any nonzero acquire exit means do not proceed to the browser",
                        "do not assume Python variables or the active tab persist",
                        "is an incident: stop, keep the lease", "inbound A2A inquiry has no browser"):
        assert requirement in browsing, requirement


def test_browsing_resolves_lease_from_kernel_not_shell_environment():
    browsing = (ROOT / "references/browsing.md").read_text()
    commands = re.findall(r"```sh\n(.*?)\n```", browsing, re.S)
    assert len(commands) == 2
    for command, operation in zip(commands, ("acquire", "release")):
        assert "$" not in command
        argv = shlex.split(command.replace("<marketer-pipeline-directory>", str(ROOT)))
        assert Path(argv[1]) == ROOT / HELPER
        assert Path(argv[1]).is_file()
        assert argv[2] == operation


@pytest.mark.parametrize("platform", ["x", "substack", "note", "zenn"])
def test_platform_technics_advise_and_read_without_saving(platform):
    technic = text(f"technic/{platform}-channel/SKILL.md")
    assert "Reviewed 2026-" in technic
    assert "https://" in technic
    assert "the user publishes" in technic.lower() or "the user posts" in technic.lower()
    for retired in ("Browser procedure", "Follow [draft]", "saved-draft QA", "create_draft", "Save by"):
        assert retired not in technic


def test_platform_specific_hazards_survive():
    x = text("technic/x-channel/SKILL.md")
    assert "per-post approval or draft-only work is not a stated exception" in x
    assert "analytics pages only, never the timeline, composer, notifications or messages" in x
    assert "email delivery are separate effects" in text("technic/substack-channel/SKILL.md")
    note = text("technic/note-channel/SKILL.md")
    assert "for Marketer it has no save" in note and "open editor.note.com" in note
    zenn = text("technic/zenn-channel/SKILL.md")
    assert "notify other members" in zenn
    assert "default scope must be inspected" in zenn
    assert "never open the editor" in zenn


def test_record_keeps_strategy_and_outlasting_lessons():
    state = text("pipeline/references/state.md")
    assert "Marketer maintains the strategy record" in state
    assert "Write only inside that record location" in state
    assert "Before the conversation ends" in state
    assert "Task state, manuscripts, account records, reader data and approvals never do" in state
    assert "an unfinished save in them goes to the Assistant to reconcile" in state
    assert "Before the conversation ends, keep what should outlast it" in kernel_block("Delivery")


def test_measurement_does_not_turn_missing_data_into_success():
    measure = text("analyze/outcomes/SKILL.md")
    for state in ("measured zero", "not measured", "retrieval failed", "not comparable"):
        assert state in measure
    assert "Prefer the tools, which need no browser and no lease" in measure
    analysis = kernel_block("Analyze")
    assert "Sparse data remains inconclusive" in analysis
    assert "No universal sample count" in analysis
    assert "Zero changes is legitimate" in analysis
    assert "recommend, never start them" in analysis


def test_real_skill_discovery_and_shared_reference_loading(monkeypatch):
    from tools import skills_tool, skills_tool_plugin

    from .skill_roots import find_all_skills, search_dirs_name, search_dirs_result

    roots = search_dirs_result(SKILLS)
    monkeypatch.setattr(skills_tool, search_dirs_name(), lambda: roots)
    monkeypatch.setattr(skills_tool, "_is_skill_disabled", lambda *args, **kwargs: False)
    monkeypatch.setattr(skills_tool, "_get_disabled_skill_names", lambda: set())
    monkeypatch.setattr(skills_tool, "_SKILLS_CACHE", {})
    monkeypatch.setattr(skills_tool_plugin, "_mark_background_review_read", lambda *args: None)
    names = [s["name"] for s in find_all_skills()]
    for name in (KERNEL, *WORKFLOWS, *TECHNICS):
        assert names.count(name) == 1, name
    assert len(names) == 15
    for retired in ("plan-marketer", "review-marketer", "analyze-marketer", "build-marketer", "qa-marketer",
                    "writer-pipeline"):
        assert retired not in names
    for name in (KERNEL, *WORKFLOWS, *TECHNICS):
        result = json.loads(skills_tool.skill_view(name, preprocess=False))
        assert result["success"] is True, name
        assert result["content"]
    for relative in ("references/state.md", "references/browsing.md"):
        result = json.loads(skills_tool.skill_view(KERNEL, relative, preprocess=False))
        assert result["success"] is True
        assert result["file"] == relative
        assert result["content"]
