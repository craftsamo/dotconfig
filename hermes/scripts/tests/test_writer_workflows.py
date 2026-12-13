"""Writer workflow validation; fixtures never contain private caller contracts."""

import importlib.util
import json
from pathlib import Path
import shutil
import subprocess

import pytest
import hermes_yaml as yaml


SCRIPT = Path(__file__).resolve().parents[1] / "validate-profile-skills.py"
SPEC = importlib.util.spec_from_file_location("writer_validator", SCRIPT)
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)

REAL_SKILLS = SCRIPT.parent.parent / "profiles/writer/skills"
WORKFLOW_TABLE = {"x-post": "x/post"}
TWO_DESTINATIONS = {"x-post": "x/post", "script-slides": "script/slides"}
KERNEL_PATH = "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md"
OPERATIONS = ["## Inputs", "## Write", "## Edit", "## Analyze"]


def read_contract(kernel_path=KERNEL_PATH):
    return (
        "<ReadBeforeWork>\n"
        "When executing this workflow as Writer, require the full `writer-pipeline` kernel and this\n"
        "workflow in the current context. Load a missing kernel with\n"
        'skill_view(name="writer-pipeline"); a past load or summary is not its body.\n'
        "Re-evaluate the operation on each turn. Reuse bodies still present.\n"
        f"If `skill_view` returns unchanged without the earlier body, use `read_file` on `{kernel_path}`.\n"
        "Follow `next_offset` to complete a truncated read. If a required body remains unavailable,\n"
        "stop the affected action and report it. A Client reading this workflow for briefing does not\n"
        "inherit Writer's role.\n</ReadBeforeWork>\n"
    )


def write_workflow(skills, location="x/post", name="x-post", sections=OPERATIONS, **overrides):
    """Write a workflow whose body is ``sections`` (each a heading, or a block carrying its own)."""
    path = skills / location / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "name": name,
        "description": "X post rules for every operation.",
        "metadata": {"hermes": {"category": "writing"}},
    }
    data.update(overrides)
    body = "\n\nRules.\n\n".join(sections)
    path.write_text("---\n" + yaml.safe_dump(data) + "---\n" + read_contract() + f"\n# Post\n\n{body}\n\nRules.\n")
    return path


def update(path, data):
    body = path.read_text().split("---", 2)[2]
    path.write_text("---\n" + yaml.safe_dump(data) + "---" + body)


def workflow_tree(tmp_path, monkeypatch, table=None):
    """A Writer skills root holding the `x-post` workflow (or the workflows of ``table``)."""
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", dict(WORKFLOW_TABLE if table is None else table))
    skills = tmp_path / "profiles/writer/skills"
    return skills, write_workflow(skills)


def workflow_errors(skills):
    found = []
    VALIDATOR.validate_writer_workflows(skills, found)
    return found


def heading_errors(tmp_path, monkeypatch, sections):
    skills, _ = workflow_tree(tmp_path, monkeypatch)
    write_workflow(skills, sections=sections)
    return workflow_errors(skills)


# ── Registry and the real tree ─────────────────────────────────────────


def test_creator_verbs_are_unchanged():
    assert "write" not in VALIDATOR.HANDS_VERBS
    assert "writer" not in VALIDATOR.HANDS_PROFILES
    assert VALIDATOR.WRITER_VERBS == ("write", "edit", "analyze")
    assert VALIDATOR.WRITER_OPERATION_HEADINGS == ("Inputs", "Write", "Edit", "Analyze")


def test_registry_lists_the_fourteen_workflows():
    table = VALIDATOR.WRITER_WORKFLOW_DIRS
    assert len(table) == 14
    assert {name for name in table if name.startswith("script-")} == {
        "script-narration", "script-screenplay", "script-storyboard", "script-comic", "script-slides"}
    assert all(directory == name.replace("-", "/", 1) for name, directory in table.items())
    assert "script" in VALIDATOR.writer_workflow_destinations()


def test_real_workflows_pass_the_workflow_checks():
    found = []
    workflows = VALIDATOR.validate_writer_workflows(REAL_SKILLS, found)
    assert found == []
    assert set(workflows) == set(VALIDATOR.WRITER_WORKFLOW_DIRS)


def test_real_kernel_shelf_holds_only_the_kernel():
    found = []
    VALIDATOR.validate_writer_kernel_shelf(REAL_SKILLS / "pipeline", found)
    assert found == []
    assert [path.relative_to(REAL_SKILLS / "pipeline").as_posix()
            for path in (REAL_SKILLS / "pipeline").rglob("SKILL.md")] == ["SKILL.md"]


def test_worker_summary_says_what_it_counts():
    assert VALIDATOR.worker_summary("writer", 18, 1) == "writer=18 workflows and technics/1 learned"
    assert VALIDATOR.worker_summary("marketer", 14, 0) == "marketer=14 workflows and technics/0 learned"
    assert VALIDATOR.worker_summary("searcher", 11, 0) == "searcher=11 workflows and technics/0 learned"
    assert VALIDATOR.worker_summary("researcher", 9, 0) == "researcher=9 workflows and technics/0 learned"


# ── The kernel shelf ───────────────────────────────────────────────────


def kernel_errors(pipeline):
    found = []
    VALIDATOR.validate_writer_kernel_shelf(pipeline, found)
    return found


def test_kernel_shelf_with_only_the_kernel_is_valid(tmp_path):
    (tmp_path / "SKILL.md").write_text("---\nname: writer-pipeline\n---\n")
    acceptance = tmp_path / "references/acceptance"
    acceptance.mkdir(parents=True)
    (acceptance / "index.md").write_text("# Acceptance\n")
    assert kernel_errors(tmp_path) == []


@pytest.mark.parametrize("location", [
    "consult-writer", "post/write", "article/edit", "references/acceptance/leaf", "x/post",
])
def test_retired_skill_under_pipeline_is_refused(tmp_path, location):
    (tmp_path / "SKILL.md").write_text("---\nname: writer-pipeline\n---\n")
    retired = tmp_path / location / "SKILL.md"
    retired.parent.mkdir(parents=True)
    retired.write_text("---\nname: retired\n---\n")
    assert any("retired Writer entry under pipeline/" in error and str(retired) in error
               for error in kernel_errors(tmp_path))


# ── One workflow ───────────────────────────────────────────────────────


def test_workflow_is_valid(tmp_path, monkeypatch):
    skills, _ = workflow_tree(tmp_path, monkeypatch)
    found = []
    assert set(VALIDATOR.validate_writer_workflows(skills, found)) == {"x-post"}
    assert found == []


def test_missing_workflow_file(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.unlink()
    assert any("missing writer workflow skill" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("directory,expected", [
    ("x/article", "name must be x-article"),
    ("x", "path must be <destination>/<format>"),
    ("x/post/extra", "path must be <destination>/<format>"),
    ("pipeline/post", "path must be <destination>/<format>"),
    ("technic/post", "path must be <destination>/<format>"),
    ("learned/post", "path must be <destination>/<format>"),
    ("X/post", "path must be <destination>/<format>"),
])
def test_workflow_name_and_path_must_agree(tmp_path, monkeypatch, directory, expected):
    skills, *_ = workflow_tree(tmp_path, monkeypatch, {"x-post": directory})
    write_workflow(skills, directory)
    assert any(expected in error for error in workflow_errors(skills))


@pytest.mark.parametrize("directory", ["", "."])
def test_workflow_path_without_a_part_is_reported_not_raised(tmp_path, monkeypatch, directory):
    skills, *_ = workflow_tree(tmp_path, monkeypatch, {"x-post": directory})
    assert any("path must be <destination>/<format>" in error for error in workflow_errors(skills))
    assert VALIDATOR.writer_workflow_destinations() == []


def test_workflow_frontmatter_is_checked(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    data = VALIDATOR.frontmatter(workflow)
    data["name"] = "other"
    data["description"] = " "
    data["metadata"]["hermes"]["category"] = "pipeline"
    update(workflow, data)
    found = workflow_errors(skills)
    assert any("name must be x-post" in error for error in found)
    assert any("category must be writing" in error for error in found)
    assert any("workflow must carry a description" in error for error in found)


@pytest.mark.parametrize("required", [
    'skill_view(name="writer-pipeline")', KERNEL_PATH, "the full `writer-pipeline` kernel", "as Writer",
    "current context", "past load or summary", "Re-evaluate", "Reuse", "unchanged", "read_file",
    "next_offset", "stop the affected action", "Client reading", "inherit Writer's role",
])
def test_workflow_missing_read_contract_phrase_is_rejected(tmp_path, monkeypatch, required):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text().replace(required, "REMOVED"))
    assert any(f"ReadBeforeWork missing {required}" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("old,new", [
    (KERNEL_PATH, "${HERMES_SKILL_DIR}/../../SKILL.md"),
    (KERNEL_PATH, "${HERMES_SKILL_DIR}/../../pipeline/other.md"),
    (KERNEL_PATH, "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md"),
    ("<ReadBeforeWork>", "<Notes>"),
    ("</ReadBeforeWork>", "</Notes>"),
])
def test_workflow_read_contract_shape_is_checked(tmp_path, monkeypatch, old, new):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text().replace(old, new))
    assert any("ReadBeforeWork missing" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("location", ["x/article", "y/post", "x/post/extra"])
def test_unlisted_skill_under_a_destination_is_refused(tmp_path, monkeypatch, location):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    stray = write_workflow(skills, location, "x-article")
    assert any(f"unexpected writer workflow skill: {stray}" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("shelf", ["technic", "learned", ".hidden"])
def test_skills_on_the_reserved_shelves_are_not_workflows(tmp_path, monkeypatch, shelf):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    write_workflow(skills, f"{shelf}/post", "x-article")
    assert workflow_errors(skills) == []


# ── Operation headings ─────────────────────────────────────────────────


@pytest.mark.parametrize("missing", OPERATIONS)
def test_missing_operation_heading_is_refused(tmp_path, monkeypatch, missing):
    sections = [heading for heading in OPERATIONS if heading != missing]
    found = heading_errors(tmp_path, monkeypatch, sections)
    assert any(f"exactly one {missing} heading, found 0" in error for error in found)


@pytest.mark.parametrize("repeated", OPERATIONS)
def test_duplicated_operation_heading_is_refused(tmp_path, monkeypatch, repeated):
    found = heading_errors(tmp_path, monkeypatch, [*OPERATIONS, repeated])
    assert any(f"exactly one {repeated} heading, found 2" in error for error in found)


@pytest.mark.parametrize("order", [
    ["## Inputs", "## Edit", "## Write", "## Analyze"],
    ["## Inputs", "## Write", "## Analyze", "## Edit"],
    ["## Write", "## Inputs", "## Edit", "## Analyze"],
    ["## Analyze", "## Edit", "## Write", "## Inputs"],
])
def test_out_of_order_operation_headings_are_refused(tmp_path, monkeypatch, order):
    found = heading_errors(tmp_path, monkeypatch, order)
    assert any("headings must run ## Inputs → ## Write → ## Edit → ## Analyze" in error for error in found)
    assert not any("exactly one" in error for error in found)


@pytest.mark.parametrize("suffix", [" (`write-post`)", " (write-post)", "(`write-post`)", " (Write)"])
def test_operation_heading_with_a_parenthesized_suffix_is_refused(tmp_path, monkeypatch, suffix):
    sections = ["## Inputs", f"## Write{suffix}", "## Edit", "## Analyze"]
    found = heading_errors(tmp_path, monkeypatch, sections)
    assert any("heading must be plain ## Write" in error for error in found)


@pytest.mark.parametrize("heading", ["## Edit (`edit-post`)", "## Analyze (x)", "## Inputs (per operation)"])
def test_every_operation_heading_must_be_plain(tmp_path, monkeypatch, heading):
    name = heading.split()[1]
    sections = [heading if section.startswith(f"## {name}") else section for section in OPERATIONS]
    found = heading_errors(tmp_path, monkeypatch, sections)
    assert any(f"heading must be plain ## {name}" in error for error in found)


@pytest.mark.parametrize("case", ["## write", "Write", "# Write", "### Write"])
def test_operation_heading_must_be_the_second_level_one(tmp_path, monkeypatch, case):
    sections = [case if section == "## Write" else section for section in OPERATIONS]
    found = heading_errors(tmp_path, monkeypatch, sections)
    assert any("exactly one ## Write heading, found 0" in error for error in found)


def test_other_sections_may_sit_between_the_operations(tmp_path, monkeypatch):
    sections = ["## Inputs", "## X posts and threads", "## Write", "### Craft decisions", "## Edit",
                "### Write", "## Analyze", "## Appendix"]
    assert heading_errors(tmp_path, monkeypatch, sections) == []


@pytest.mark.parametrize("opening,inner,closing", [
    ("```text", "", "```"),
    ("~~~", "", "~~~"),
    ("````md", "```\n", "````"),
    ("```", "~~~\n", "```"),
])
def test_headings_inside_a_code_fence_are_ignored(tmp_path, monkeypatch, opening, inner, closing):
    example = f"{opening}\n{inner}## Write (`write-post`)\n## Edit\n## Analyze\n{closing}"
    # Examples neither duplicate a heading nor trip the plain-heading rule.
    assert heading_errors(tmp_path, monkeypatch, [*OPERATIONS, example]) == []
    # Nor can an example stand in for a real heading.
    found = heading_errors(tmp_path, monkeypatch, ["## Inputs", "## Write", example, "## Analyze"])
    assert any("exactly one ## Edit heading, found 0" in error for error in found)
    assert not any("must be plain" in error for error in found)


def test_a_code_fence_closes_and_headings_after_it_count(tmp_path, monkeypatch):
    sections = ["## Inputs", "## Write\n\n```text\n## Edit\n```", "## Edit", "## Analyze"]
    assert heading_errors(tmp_path, monkeypatch, sections) == []


def test_an_unclosed_code_fence_hides_the_rest(tmp_path, monkeypatch):
    found = heading_errors(tmp_path, monkeypatch, ["## Inputs", "## Write", "```text\n## Edit", "## Analyze"])
    assert any("exactly one ## Edit heading, found 0" in error for error in found)
    assert any("exactly one ## Analyze heading, found 0" in error for error in found)


def test_headings_inside_a_comment_are_ignored(tmp_path, monkeypatch):
    found = heading_errors(tmp_path, monkeypatch, [*OPERATIONS, "<!--\n## Edit\n-->"])
    assert found == []
    sections = ["## Inputs", "## Write", "<!--\n## Edit\n-->", "## Analyze"]
    assert any("exactly one ## Edit heading, found 0" in error
               for error in heading_errors(tmp_path, monkeypatch, sections))


def test_a_comment_opener_inside_a_fence_opens_no_comment(tmp_path, monkeypatch):
    example = "```html\n<!-- an example that never closes\n```"
    sections = ["## Inputs", example, "## Write", "## Edit", "## Analyze", "<!-- a real comment -->"]
    assert heading_errors(tmp_path, monkeypatch, sections) == []


def test_a_heading_inside_a_real_comment_after_a_fence_is_ignored(tmp_path, monkeypatch):
    sections = [*OPERATIONS, "```html\n<!-- open\n```", "<!--\n## Edit\n-->"]
    assert heading_errors(tmp_path, monkeypatch, sections) == []


def test_a_fence_opener_inside_a_comment_hides_nothing(tmp_path, monkeypatch):
    sections = ["## Inputs", "<!--\n```text\n-->", "## Write", "## Edit", "## Analyze"]
    assert heading_errors(tmp_path, monkeypatch, sections) == []


def test_a_heading_in_the_frontmatter_is_not_read(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    data = VALIDATOR.frontmatter(workflow)
    data["description"] = "X post rules.\n## Edit\n"
    update(workflow, data)
    assert workflow_errors(skills) == []


# ── Worker, Git boundary and collisions ────────────────────────────────


def writer_worker(tmp_path, monkeypatch, table=None):
    skills, *_ = workflow_tree(tmp_path, monkeypatch, table)
    (skills / "pipeline").mkdir()
    (skills / "pipeline/SKILL.md").write_text("---\nname: writer-pipeline\n---\n")
    (skills / "technic").mkdir()
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", tmp_path / ".hermes")
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda *args: None)
    monkeypatch.setattr(VALIDATOR, "validate_plugin_enabled", lambda *args: None)
    return skills, tmp_path / ".hermes/profiles/writer/skills/learned"


def test_worker_counts_workflows_and_technics(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    found = []
    assert VALIDATOR.validate_worker("writer", found) == (1, 0)
    assert found == []
    write_technic(skills)
    name_technic(skills / "x/post/SKILL.md")
    assert VALIDATOR.validate_worker("writer", found) == (2, 0)
    assert found == []


def test_worker_checks_unlisted_skills(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    write_workflow(skills, "x/article", "x-article")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("unexpected writer workflow skill" in error for error in found)


@pytest.mark.parametrize("location", ["consult-writer", "post/write", "copy/analyze"])
def test_worker_refuses_a_retired_skill_under_pipeline(tmp_path, monkeypatch, location):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    retired = skills / "pipeline" / location / "SKILL.md"
    retired.parent.mkdir(parents=True)
    retired.write_text(f"---\nname: {location.replace('/', '-')}\n---\n")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("retired Writer entry under pipeline/" in error and str(retired) in error for error in found)
    assert any(f"unexpected skill root: {retired}" in error for error in found)


@pytest.mark.parametrize("directory", ["", "."])
def test_worker_reports_a_workflow_path_without_a_part(tmp_path, monkeypatch, directory):
    writer_worker(tmp_path, monkeypatch, {"x-post": directory})
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("path must be <destination>/<format>" in error for error in found)


def test_writer_git_boundary_covers_the_workflow_shelf(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    seen = []
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda managed, *args: seen.extend(managed))
    VALIDATOR.validate_worker("writer", [])
    assert skills / "x" in seen


def test_writer_git_boundary_covers_every_workflow_destination(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch, TWO_DESTINATIONS)
    seen = []
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda managed, *args: seen.extend(managed))
    VALIDATOR.validate_worker("writer", [])
    assert skills / "x" in seen and skills / "script" in seen


def test_strict_git_sees_the_writer_workflow_shelf(tmp_path, monkeypatch):
    hermes = tmp_path / "hermes"
    workflow = write_workflow(hermes / "profiles/writer/skills")
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", dict(WORKFLOW_TABLE))
    monkeypatch.setattr(VALIDATOR, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", hermes)
    monkeypatch.setattr(VALIDATOR, "ASSISTANT_SKILLS", hermes / "profiles/assistant/skills")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    tracked = workflow.relative_to(tmp_path).as_posix()
    assert tracked in VALIDATOR.untracked_managed_files()
    subprocess.run(["git", "add", "--", tracked], cwd=tmp_path, check=True)
    assert tracked not in VALIDATOR.untracked_managed_files()


def test_strict_git_sees_every_workflow_destination(tmp_path, monkeypatch):
    hermes = tmp_path / "hermes"
    skills = hermes / "profiles/writer/skills"
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", dict(TWO_DESTINATIONS))
    workflows = [write_workflow(skills), write_workflow(skills, "script/slides", "script-slides")]
    monkeypatch.setattr(VALIDATOR, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", hermes)
    monkeypatch.setattr(VALIDATOR, "ASSISTANT_SKILLS", hermes / "profiles/assistant/skills")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    untracked = VALIDATOR.untracked_managed_files()
    assert all(workflow.relative_to(tmp_path).as_posix() in untracked for workflow in workflows)


def test_workflow_name_cannot_collide_with_a_technic_or_learned_skill(tmp_path, monkeypatch):
    skills, learned = writer_worker(tmp_path, monkeypatch)
    write_technic(skills, "x-post")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name: x-post" in error for error in found)
    (skills / "technic/x-post/SKILL.md").unlink()
    duplicate = learned / "x-post/SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text("---\nname: x-post\n---\n")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name: x-post" in error for error in found)


# ── Technics ───────────────────────────────────────────────────────────


TECHNIC = "github-markdown"
TECHNIC_LOAD = (
    "Every job also requires the `{name}` technic: load skill_view(name=\"{name}\") unless its "
    "full body is in the current context."
)
TECHNIC_RECOVERY = (
    " If `skill_view` returns unchanged without the earlier body, recover it with `read_file` on "
    "${{HERMES_SKILL_DIR}}/{up}/technic/{name}/SKILL.md, following `next_offset`."
)
TECHNIC_INSTRUCTION = TECHNIC_LOAD + TECHNIC_RECOVERY + "\n"


def write_technic(skills, name=TECHNIC, **overrides):
    path = skills / "technic" / name / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "name": name,
        "description": "How to write GitHub-flavored Markdown well.",
        "metadata": {"hermes": {"category": "technic"}},
    }
    data.update(overrides)
    path.write_text("---\n" + yaml.safe_dump(data) + "---\nBody.\n")
    return path


def name_technic(workflow, name=TECHNIC, up="../.."):
    workflow.write_text(workflow.read_text() + TECHNIC_INSTRUCTION.format(name=name, up=up))


def technic_errors(skills):
    found = []
    technics = {path.parent.name: path for path in sorted((skills / "technic").glob("*/SKILL.md"))}
    workflows = {name: skills / directory / "SKILL.md" for name, directory in VALIDATOR.WRITER_WORKFLOW_DIRS.items()}
    VALIDATOR.validate_writer_technics(skills, technics, workflows, found)
    return found


def test_technic_named_by_a_workflow_is_valid(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    name_technic(workflow)
    assert technic_errors(skills) == []


def test_technic_named_by_no_workflow_is_refused(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    technic = write_technic(skills)
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert f"writer technic is named by no workflow: {TECHNIC}: {technic}" in found


def test_technic_named_only_in_a_comment_is_named_by_no_workflow(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    technic = write_technic(skills)
    workflow.write_text(workflow.read_text() + "<!--\n" + TECHNIC_INSTRUCTION.format(name=TECHNIC, up="../..") + "-->\n")
    assert technic_errors(skills) == [f"writer technic is named by no workflow: {TECHNIC}: {technic}"]


def test_workflow_naming_a_technic_must_name_its_file(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    name_technic(workflow)
    assert technic_errors(skills) == []
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    expected = f"writer workflow x-post must name the technic file {recovery}: {workflow}"
    workflow.write_text(workflow.read_text().replace(TECHNIC_RECOVERY.format(name=TECHNIC, up="../.."), ""))
    assert technic_errors(skills) == [expected]
    workflow.write_text(workflow.read_text() + f"File: ${{HERMES_SKILL_DIR}}/../../../technic/{TECHNIC}/SKILL.md\n")
    assert technic_errors(skills) == [expected]


def test_workflow_naming_a_technic_must_recover_its_file_with_read_file(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    workflow.write_text(workflow.read_text() + TECHNIC_LOAD.format(name=TECHNIC) + f" (its file is {recovery})\n")
    expected = f"writer workflow x-post must recover the technic file with read_file {recovery}: {workflow}"
    assert technic_errors(skills) == [expected]


@pytest.mark.parametrize("suffix", [".bak", "x"])
def test_technic_recovery_path_must_be_the_whole_path(tmp_path, monkeypatch, suffix):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    name_technic(workflow)
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    workflow.write_text(workflow.read_text().replace(recovery, recovery + suffix))
    found = technic_errors(skills)
    assert len(found) == 1
    assert f"must name the technic file {recovery}" in found[0]


def test_workflow_naming_a_missing_plugin_skill_is_not_checked(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text() + 'Also load skill_view(name="no-such-plugin:skill").\n')
    assert technic_errors(skills) == []


def test_workflow_naming_an_unknown_skill_is_refused(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text() + 'Also load skill_view(name="no-such-skill").\n')
    assert technic_errors(skills) == [f"writer workflow x-post names an unknown skill: no-such-skill: {workflow}"]


def test_workflow_may_name_the_kernel_a_workflow_and_a_plugin_skill(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text() + (
        'Load skill_view(name="writer-pipeline"), skill_view(name="x-post") '
        'and skill_view(name="writing-tools:japanese-writing").\n'
    ))
    assert technic_errors(skills) == []


@pytest.mark.parametrize("retired", ["write-post", "consult-writer"])
def test_workflow_may_no_longer_name_a_retired_leaf_or_the_advisory_entry(tmp_path, monkeypatch, retired):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text() + f'Load skill_view(name="{retired}").\n')
    assert technic_errors(skills) == [f"writer workflow x-post names an unknown skill: {retired}: {workflow}"]


@pytest.mark.parametrize("overrides", [{"description": "  "}, {"description": None}])
def test_technic_must_carry_a_description(tmp_path, monkeypatch, overrides):
    skills, workflow = workflow_tree(tmp_path, monkeypatch)
    technic = write_technic(skills, **overrides)
    name_technic(workflow)
    assert technic_errors(skills) == [f"writer technic must carry a description: {technic}"]


def test_two_workflows_may_name_the_same_technic(tmp_path, monkeypatch):
    skills, workflow = workflow_tree(tmp_path, monkeypatch, TWO_DESTINATIONS)
    write_technic(skills)
    other = write_workflow(skills, "script/slides", "script-slides")
    name_technic(workflow)
    name_technic(other)
    assert technic_errors(skills) == []


# ── Hermes discovery ───────────────────────────────────────────────────


def test_hermes_discovers_writer_and_serves_its_references(tmp_path, monkeypatch):
    # Stub ambient configuration, not Hermes' actual discovery/file serving.
    home = tmp_path / ".hermes"
    local = home / "skills"
    local.mkdir(parents=True)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("HERMES_HOME", str(home))
    from agent import skill_utils
    from hermes_cli import config as hermes_config
    from tools import skills_tool

    from .skill_roots import find_all_skills

    config = {"skills": {"external_dirs": [], "project_discovery": False}}
    (home / "config.yaml").write_text(yaml.safe_dump(config))
    kernel = local / "pipeline"
    shutil.copytree(REAL_SKILLS / "pipeline", kernel)
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", dict(WORKFLOW_TABLE))
    write_workflow(local)
    technic = write_technic(local)
    reference = technic.parent / "references/guide.md"
    reference.parent.mkdir()
    reference.write_text("# Guide\n")
    monkeypatch.setattr(skills_tool, "SKILLS_DIR", local)
    monkeypatch.setattr(skill_utils, "get_project_skills_dirs", lambda: [])
    monkeypatch.setattr(hermes_config, "load_config", lambda *args, **kwargs: config)
    skill_utils._external_dirs_cache_clear()
    skills_tool._SKILLS_CACHE.clear()
    try:
        names = {item["name"] for item in find_all_skills()}
        assert names == {"writer-pipeline", "x-post", TECHNIC}
        assert 'skill_view(name="writing-tools:japanese-writing")' in (kernel / "SKILL.md").read_text()
        for skill in local.rglob("SKILL.md"):
            data = VALIDATOR.frontmatter(skill)
            result = json.loads(skills_tool.skill_view(data["name"], preprocess=False))
            assert result["success"], result
            assert Path(result["skill_dir"]) == skill.parent
            for file in (skill.parent / "references").glob("**/*.md"):
                relative = file.relative_to(skill.parent).as_posix()
                viewed = json.loads(skills_tool.skill_view(data["name"], file_path=relative, preprocess=False))
                assert viewed["success"], viewed
                assert viewed["content"] == file.read_text()
    finally:
        skill_utils._external_dirs_cache_clear()
        skills_tool._SKILLS_CACHE.clear()
