"""Writer leaf validation; fixtures never contain private caller contracts."""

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


def read_contract():
    return (
        '<ReadBeforeWork>\nWhen executing as Writer, require the kernel in current context.\n'
        'skill_view(name="writer-pipeline")\n${HERMES_SKILL_DIR}/../../SKILL.md\n'
        'A past load or summary is not its body. Re-evaluate the operation.\n'
        'Reuse full bodies; if unchanged without the body, use read_file and next_offset.\n'
        'If unavailable, stop the affected action. A Client reading a form does not\n'
        "inherit Writer's role.\n</ReadBeforeWork>\n"
    )


def consultation(root):
    source = SCRIPT.parent.parent / "profiles/writer/skills/pipeline/consult-writer/SKILL.md"
    path = root / "consult-writer/SKILL.md"
    path.parent.mkdir(parents=True)
    path.write_text(source.read_text())
    return path


def leaf(root, location="article/write", **overrides):
    path = root / location / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "name": "-".join(reversed(location.split("/"))),
        "description": "Write an article draft, not a published post.",
        "metadata": {"hermes": {
            "category": "writing", "output": "Complete draft at the requested path",
            "form": {"note": {"required": False, "label": "Other constraints"}},
        }},
    }
    data.update(overrides)
    path.write_text("---\n" + yaml.safe_dump(data) + "---\n" + read_contract() +
                    "<Procedure>\nDraft.\n</Procedure>\n"
                    "<QA>\nRead the draft.\n</QA>\n"
                    "<Report>\nPath and evidence.\n</Report>\n")
    return path, data


def update(path, data, suffix=""):
    body = path.read_text().split("---", 2)[2]
    path.write_text("---\n" + yaml.safe_dump(data) + "---" + body + suffix)


def errors(root):
    found = []
    VALIDATOR.validate_writer_leaves(root, found)
    return found


def test_empty_migration_is_valid(tmp_path):
    assert errors(tmp_path) == []


@pytest.mark.parametrize("verb", ["write", "edit", "analyze"])
def test_operation_leaf_is_valid(tmp_path, verb):
    leaf(tmp_path, f"article/{verb}")
    assert errors(tmp_path) == []


@pytest.mark.parametrize("location", ["article/generate", "article/write/zenn", "Article/write"])
def test_invalid_location(tmp_path, location):
    leaf(tmp_path, location)
    assert errors(tmp_path)


def test_name_category_and_output(tmp_path):
    path, data = leaf(tmp_path, name="other")
    data["metadata"]["hermes"]["category"] = "hands"
    data["metadata"]["hermes"].pop("output")
    update(path, data)
    result = errors(tmp_path)
    assert any("name must be write-article" in error for error in result)
    assert any("category must be writing" in error for error in result)
    assert any("metadata.hermes.output" in error for error in result)


@pytest.mark.parametrize("field", [
    {"required": "yes", "label": "Topic"},
    {"required": True, "label": "Topic", "type": "list"},
    {"required": True},
    {"required": False, "label": "Tool", "options": [True, False]},
    {"required": True, "label": "Platform", "other": "yes"},
])
def test_invalid_field(tmp_path, field):
    path, data = leaf(tmp_path)
    data["metadata"]["hermes"]["form"]["topic"] = field
    update(path, data)
    assert errors(tmp_path)


@pytest.mark.parametrize("directory", ["references", "references/platform"])
def test_explicit_reference_mapping_and_link(tmp_path, directory):
    path, data = leaf(tmp_path)
    data["metadata"]["hermes"]["form"]["platform"] = {
        "required": False, "label": "Destination", "options": ["zenn"],
        "other": True, "references": f"{directory}/*.md",
    }
    update(path, data)
    assert any("no local reference" in error for error in errors(tmp_path))
    backing = path.parent / directory / "zenn.md"
    backing.parent.mkdir(parents=True, exist_ok=True)
    backing.write_text("# Zenn\n")
    assert any("direct body link" in error for error in errors(tmp_path))
    update(path, data, f"\n[Zenn]({directory}/zenn.md)\n")
    assert errors(tmp_path) == []


def test_reference_cannot_escape(tmp_path):
    path, data = leaf(tmp_path)
    data["metadata"]["hermes"]["form"]["platform"] = {
        "required": False, "label": "Destination", "options": ["outside"],
        "references": "references/../../*.md",
    }
    update(path, data)
    assert any("local references" in error for error in errors(tmp_path))


def test_leaf_must_own_qa(tmp_path):
    path, _ = leaf(tmp_path)
    path.write_text(path.read_text().replace("<QA>", "<Review>"))
    assert any("own <QA>" in error for error in errors(tmp_path))


def test_creator_verbs_are_unchanged():
    assert "write" not in VALIDATOR.HANDS_VERBS
    assert "writer" not in VALIDATOR.HANDS_PROFILES
    assert VALIDATOR.WRITER_VERBS == ("write", "edit", "analyze")


def test_consultation_is_separate_from_production_leaves(tmp_path):
    path = consultation(tmp_path)
    leaf(tmp_path)
    found = []
    assert set(VALIDATOR.validate_writer_leaves(tmp_path, found)) == {"write-article"}
    assert VALIDATOR.validate_writer_consultation(tmp_path, found) == {"consult-writer": path}
    assert found == []
    meta = VALIDATOR.hermes_meta(VALIDATOR.frontmatter(path))
    assert "form" not in meta


def test_consultation_is_required_and_rejects_old_copy(tmp_path):
    found = []
    assert VALIDATOR.validate_writer_consultation(tmp_path, found) == {}
    assert any("missing Writer advisory entry" in error for error in found)
    consultation(tmp_path)
    old = tmp_path / "references/consultation.md"
    old.parent.mkdir()
    old.write_text("# Obsolete duplicate\n")
    found = []
    VALIDATOR.validate_writer_consultation(tmp_path, found)
    assert any("must not duplicate" in error for error in found)


@pytest.mark.parametrize("field,value", [("name", "other"), ("description", "General advice")])
def test_consultation_metadata_is_checked(tmp_path, field, value):
    path = consultation(tmp_path)
    data = VALIDATOR.frontmatter(path)
    data[field] = value
    update(path, data)
    found = []
    VALIDATOR.validate_writer_consultation(tmp_path, found)
    assert found


def test_consultation_cannot_acquire_a_production_form(tmp_path):
    path = consultation(tmp_path)
    data = VALIDATOR.frontmatter(path)
    data["metadata"]["hermes"]["form"] = {"note": {"required": False, "label": "Note"}}
    update(path, data)
    found = []
    VALIDATOR.validate_writer_consultation(tmp_path, found)
    assert any("not a production form" in error for error in found)


@pytest.mark.parametrize("required", [
    'skill_view(name="writer-pipeline")', "../../SKILL.md", "as Writer",
    "current context", "past load or summary", "Re-evaluate", "Reuse",
    "unchanged", "read_file", "next_offset", "stop the affected action", "Client reading",
    "inherit Writer's role",
])
def test_leaf_missing_read_contract_is_rejected(tmp_path, required):
    path, _ = leaf(tmp_path)
    path.write_text(path.read_text().replace(required, "REMOVED"))
    assert any("ReadBeforeWork missing" in error for error in errors(tmp_path))


def test_worker_accepts_leaves_and_rejects_duplicate_learned_name(tmp_path, monkeypatch):
    skills = tmp_path / "profiles/writer/skills"
    root = skills / "pipeline"
    root.mkdir(parents=True)
    (root / "SKILL.md").write_text("---\nname: writer-pipeline\n---\n")
    (skills / "technic").mkdir()
    leaf(root)
    consultation(root)
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", {})
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", tmp_path)
    # Learned skills live in the profile HOME, beside the links into the tree.
    home = tmp_path / ".hermes"
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", home)
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda *args: None)
    monkeypatch.setattr(VALIDATOR, "validate_plugin_enabled", lambda *args: None)
    found = []
    assert VALIDATOR.validate_worker("writer", found) == (1, 0)
    assert found == []
    learned = home / "profiles/writer/skills/learned"
    duplicate = learned / "write-article/SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text("---\nname: write-article\n---\n")
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name" in error for error in found)
    duplicate.unlink()
    duplicate = learned / "consult-writer/SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text("---\nname: consult-writer\n---\n")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name: consult-writer" in error for error in found)


WORKFLOW_TABLE = {"x-post": "x/post"}
WORKFLOW_KERNEL_PATH = "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md"
WORKFLOW_FILE_PATH = "${HERMES_SKILL_DIR}/../../../x/post/SKILL.md"
INSTAGRAM_LINK = "[Instagram](references/instagram.md)"
WORKFLOW_INSTRUCTION = (
    f'For X: skill_view(name="x-post"); recover it with read_file on {WORKFLOW_FILE_PATH}'
)
FIXTURE_PROCEDURE = "<Procedure>\nDraft.\n</Procedure>"
WORKFLOW_PROCEDURE = f"<Procedure>\n{INSTAGRAM_LINK}\n{WORKFLOW_INSTRUCTION}\n</Procedure>"


def write_workflow(skills, location="x/post", name="x-post", leaves="`write-post`"):
    path = skills / location / "SKILL.md"
    path.parent.mkdir(parents=True, exist_ok=True)
    data = {
        "name": name,
        "description": "X post rules for every operation.",
        "metadata": {"hermes": {"category": "writing"}},
    }
    contract = read_contract().replace("${HERMES_SKILL_DIR}/../../SKILL.md", WORKFLOW_KERNEL_PATH)
    headings = "".join(
        f"\n## {leaf.strip('`').split('-')[0].capitalize()} ({leaf})\n" for leaf in leaves.split(", ") if leaf
    )
    path.write_text("---\n" + yaml.safe_dump(data) + "---\n" + contract + f"Serves {leaves}.\n" + headings)
    return path


def workflow_tree(tmp_path, monkeypatch, table=None):
    """A Writer skills root with one leaf whose `x` option is served by the `x-post` workflow."""
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", dict(WORKFLOW_TABLE if table is None else table))
    skills = tmp_path / "profiles/writer/skills"
    path, data = leaf(skills / "pipeline", "post/write")
    data["metadata"]["hermes"]["form"]["platform"] = {
        "required": False, "label": "Destination", "options": ["x", "instagram"],
        "references": "references/*.md", "workflows": {"x": "x-post"},
    }
    update(path, data)
    path.write_text(path.read_text().replace(FIXTURE_PROCEDURE, WORKFLOW_PROCEDURE))
    (path.parent / "references").mkdir()
    (path.parent / "references/instagram.md").write_text("# Instagram\n")
    workflow = write_workflow(skills)
    return skills, path, data, workflow


def workflow_errors(skills):
    found, served = [], {}
    VALIDATOR.validate_writer_leaves(skills / "pipeline", found, served)
    VALIDATOR.validate_writer_workflows(skills, served, found)
    return found


def test_workflow_served_option_is_valid(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    found, served = [], {}
    assert set(VALIDATOR.validate_writer_leaves(skills / "pipeline", found, served)) == {"write-post"}
    assert served == {"write-post": {"x-post"}}
    assert set(VALIDATOR.validate_writer_workflows(skills, served, found)) == {"x-post"}
    assert found == []


def test_all_options_served_may_omit_references(tmp_path, monkeypatch):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch)
    (path.parent / "references/instagram.md").unlink()
    data["metadata"]["hermes"]["form"]["platform"] = {
        "required": False, "label": "Destination", "options": ["x"], "workflows": {"x": "x-post"},
    }
    update(path, data)
    assert workflow_errors(skills) == []


@pytest.mark.parametrize("mapping,expected", [
    ({"threads": "x-post"}, "must be one of the field options"),
    ({"x": "x-thread"}, "not listed in WRITER_WORKFLOW_DIRS"),
    ({}, "non-empty mapping"),
    (["x"], "non-empty mapping"),
])
def test_leaf_workflow_mapping_is_checked(tmp_path, monkeypatch, mapping, expected):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch)
    data["metadata"]["hermes"]["form"]["platform"]["workflows"] = mapping
    update(path, data)
    assert any(expected in error for error in workflow_errors(skills))


def test_option_cannot_have_local_reference_and_workflow(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    (path.parent / "references/x.md").write_text("# X\n")
    assert any("both a local reference and a workflow" in error for error in workflow_errors(skills))


def test_leaf_body_must_name_the_workflow(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    path.write_text(path.read_text().replace('skill_view(name="x-post")', "x-post"))
    assert any('must name skill_view(name="x-post")' in error for error in workflow_errors(skills))


@pytest.mark.parametrize("replacement", [
    "",
    "${HERMES_SKILL_DIR}/../../x/post/SKILL.md",
    "${HERMES_SKILL_DIR}/../../../x/article/SKILL.md",
    "../../../x/post/SKILL.md",
])
def test_leaf_body_must_name_the_workflow_file_from_its_own_directory(tmp_path, monkeypatch, replacement):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    path.write_text(path.read_text().replace(WORKFLOW_FILE_PATH, replacement))
    expected = f"writer option x must name the workflow file {WORKFLOW_FILE_PATH}: {path}"
    assert expected in workflow_errors(skills)


def test_workflow_file_path_the_validator_computes_resolves_to_the_workflow(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    path.write_text(path.read_text().replace(WORKFLOW_FILE_PATH, ""))
    (message,) = [error for error in workflow_errors(skills) if "must name the workflow file" in error]
    computed = message.removeprefix("writer option x must name the workflow file ").removesuffix(f": {path}")
    assert (path.parent / computed.removeprefix("${HERMES_SKILL_DIR}/")).resolve() == (
        skills / "x/post/SKILL.md").resolve()


def procedure_only(path, replacement):
    """Replace the leaf's workflow instruction with ``replacement``, keeping the rest of the Procedure."""
    path.write_text(path.read_text().replace(WORKFLOW_INSTRUCTION, replacement))


LOAD_ERROR = 'must name skill_view(name="x-post")'
FILE_ERROR = "must name the workflow file"
RECOVER_ERROR = "must recover the workflow file with read_file"


@pytest.mark.parametrize("where", ["comment", "frontmatter", "note"])
def test_workflow_instructions_must_be_real_procedure_text(tmp_path, monkeypatch, where):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch)
    if where == "comment":
        procedure_only(path, f"<!-- {WORKFLOW_INSTRUCTION} -->")
    else:
        procedure_only(path, "Draft.")
        if where == "frontmatter":
            data["description"] = WORKFLOW_INSTRUCTION
            update(path, data)
        else:
            path.write_text(path.read_text() + f"\nNote: {WORKFLOW_INSTRUCTION}\n")
    found = workflow_errors(skills)
    assert any(LOAD_ERROR in error for error in found)
    assert any(FILE_ERROR in error for error in found)


@pytest.mark.parametrize("replacement", [
    f"recover it from {WORKFLOW_FILE_PATH}",
    f"read_file for the notes. Path: {WORKFLOW_FILE_PATH}",
])
def test_workflow_file_path_needs_read_file(tmp_path, monkeypatch, replacement):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    procedure_only(path, f'skill_view(name="x-post"); {replacement}')
    found = workflow_errors(skills)
    assert any(RECOVER_ERROR in error for error in found)
    assert not any(FILE_ERROR in error or LOAD_ERROR in error for error in found)


def test_workflow_instruction_may_wrap_across_lines(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    procedure_only(path, WORKFLOW_INSTRUCTION.replace("recover it with ", "recover it\nwith ").replace(" on ", "\n  on "))
    assert workflow_errors(skills) == []


def test_unserved_options_keep_local_reference_rules(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    (path.parent / "references/instagram.md").unlink()
    assert any("option instagram has no local reference" in error for error in workflow_errors(skills))


def test_missing_workflow_file(tmp_path, monkeypatch):
    skills, _, _, workflow = workflow_tree(tmp_path, monkeypatch)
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


@pytest.mark.parametrize("directory", ["", "."])
def test_worker_reports_a_workflow_path_without_a_part(tmp_path, monkeypatch, directory):
    writer_worker(tmp_path, monkeypatch, {"x-post": directory})
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("path must be <destination>/<format>" in error for error in found)


def test_workflow_frontmatter_is_checked(tmp_path, monkeypatch):
    skills, _, _, workflow = workflow_tree(tmp_path, monkeypatch)
    data = VALIDATOR.frontmatter(workflow)
    data["name"] = "other"
    data["description"] = " "
    data["metadata"]["hermes"]["category"] = "pipeline"
    update(workflow, data)
    found = workflow_errors(skills)
    assert any("name must be x-post" in error for error in found)
    assert any("category must be writing" in error for error in found)
    assert any("workflow must carry a description" in error for error in found)


@pytest.mark.parametrize("old,new", [
    (WORKFLOW_KERNEL_PATH, "${HERMES_SKILL_DIR}/../../SKILL.md"),
    (WORKFLOW_KERNEL_PATH, "${HERMES_SKILL_DIR}/../../pipeline/other.md"),
    (WORKFLOW_KERNEL_PATH, "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md"),
    ("<ReadBeforeWork>", "<Notes>"),
    ("</ReadBeforeWork>", "</Notes>"),
    ('skill_view(name="writer-pipeline")', "REMOVED"),
])
def test_workflow_read_contract_is_checked(tmp_path, monkeypatch, old, new):
    skills, _, _, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text().replace(old, new))
    assert any("ReadBeforeWork missing" in error for error in workflow_errors(skills))


def test_workflow_served_by_no_leaf_is_an_orphan(tmp_path, monkeypatch):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch)
    (path.parent / "references/x.md").write_text("# X\n")
    del data["metadata"]["hermes"]["form"]["platform"]["workflows"]
    update(path, data)
    assert any("served by no leaf: x-post" in error for error in workflow_errors(skills))


def test_workflow_must_name_its_leaf(tmp_path, monkeypatch):
    skills, _, _, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text().replace("`write-post`", "write-post"))
    assert any("does not name leaf write-post" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("old,new", [
    ("## Write (`write-post`)", "## Write (write-post)"),
    ("## Write (`write-post`)", "## Draft (`write-post`)"),
    ("## Write (`write-post`)", "## write (`write-post`)"),
    ("## Write (`write-post`)", "Write (`write-post`)"),
    ("## Write (`write-post`)", "### Write (`write-post`)"),
])
def test_workflow_needs_a_heading_for_each_leaf(tmp_path, monkeypatch, old, new):
    skills, _, _, workflow = workflow_tree(tmp_path, monkeypatch)
    workflow.write_text(workflow.read_text().replace(old, new))
    expected = f"writer workflow lacks the heading ## Write (`write-post`): {workflow}"
    assert expected in workflow_errors(skills)


def test_post_leaf_on_an_article_workflow_lacks_its_heading(tmp_path, monkeypatch):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch, {"x-article": "x/article"})
    article = write_workflow(skills, "x/article", "x-article", leaves="`write-article`")
    data["metadata"]["hermes"]["form"]["platform"]["workflows"] = {"x": "x-article"}
    update(path, data)
    path.write_text(path.read_text().replace("x-post", "x-article").replace("x/post", "x/article"))
    expected = f"writer workflow lacks the heading ## Write (`write-post`): {article}"
    assert expected in workflow_errors(skills)


def test_workflow_served_by_leaves_of_different_subjects_is_refused(tmp_path, monkeypatch):
    skills, path, data, _ = workflow_tree(tmp_path, monkeypatch)
    article, article_data = leaf(skills / "pipeline", "article/write")
    article_data["metadata"]["hermes"]["form"]["platform"] = {
        "required": False, "label": "Destination", "options": ["x"], "workflows": {"x": "x-post"},
    }
    update(article, article_data)
    article.write_text(article.read_text().replace(FIXTURE_PROCEDURE, WORKFLOW_PROCEDURE))
    workflow = write_workflow(skills, leaves="`write-post`, `write-article`")
    expected = f"writer workflow x-post is served by leaves of different subjects: article, post: {workflow}"
    assert expected in workflow_errors(skills)


def test_workflow_named_for_another_format_than_its_subject_is_valid(tmp_path, monkeypatch):
    monkeypatch.setattr(VALIDATOR, "WRITER_WORKFLOW_DIRS", {"github-issue": "github/issue"})
    skills = tmp_path / "profiles/writer/skills"
    instruction = (
        'For issues: skill_view(name="github-issue"); recover it with read_file on '
        "${HERMES_SKILL_DIR}/../../../github/issue/SKILL.md"
    )
    for verb in ("write", "edit", "analyze"):
        path, data = leaf(skills / "pipeline", f"document/{verb}")
        data["metadata"]["hermes"]["form"]["format"] = {
            "required": False, "label": "Format", "options": ["issue"], "workflows": {"issue": "github-issue"},
        }
        update(path, data)
        path.write_text(path.read_text().replace(
            FIXTURE_PROCEDURE, f"<Procedure>\n{instruction}\n</Procedure>"))
    write_workflow(
        skills, "github/issue", "github-issue",
        leaves="`write-document`, `edit-document`, `analyze-document`",
    )
    assert workflow_errors(skills) == []


def test_workflow_serves_every_operation_of_its_subject(tmp_path, monkeypatch):
    skills, path, *_ = workflow_tree(tmp_path, monkeypatch)
    for verb in ("edit", "analyze"):
        sibling = path.parent.parent / verb / "SKILL.md"
        shutil.copytree(path.parent, sibling.parent)
        sibling.write_text(sibling.read_text().replace("write-post", f"{verb}-post"))
    workflow = write_workflow(skills, leaves="`write-post`, `edit-post`, `analyze-post`")
    assert workflow_errors(skills) == []
    workflow.write_text(workflow.read_text().replace("## Analyze (`analyze-post`)", "## Analyze"))
    assert f"writer workflow lacks the heading ## Analyze (`analyze-post`): {workflow}" in workflow_errors(skills)


@pytest.mark.parametrize("location", ["x/article", "y/post"])
def test_unlisted_skill_under_a_destination_is_refused(tmp_path, monkeypatch, location):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    stray = write_workflow(skills, location, "x-article")
    assert any(f"unexpected writer workflow skill: {stray}" in error for error in workflow_errors(skills))


@pytest.mark.parametrize("shelf", ["technic", "learned", ".hidden"])
def test_skills_on_the_reserved_shelves_are_not_workflows(tmp_path, monkeypatch, shelf):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    write_workflow(skills, f"{shelf}/post", "x-article")
    assert workflow_errors(skills) == []


def writer_worker(tmp_path, monkeypatch, table=None):
    skills, *_ = workflow_tree(tmp_path, monkeypatch, table)
    (skills / "pipeline/SKILL.md").write_text("---\nname: writer-pipeline\n---\n")
    (skills / "technic").mkdir()
    consultation(skills / "pipeline")
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", tmp_path / ".hermes")
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda *args: None)
    monkeypatch.setattr(VALIDATOR, "validate_plugin_enabled", lambda *args: None)
    return skills, tmp_path / ".hermes/profiles/writer/skills/learned"


def test_worker_accepts_workflows_and_checks_unlisted_skills(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    found = []
    assert VALIDATOR.validate_worker("writer", found) == (1, 0)
    assert found == []
    write_workflow(skills, "x/article", "x-article")
    VALIDATOR.validate_worker("writer", found)
    assert any("unexpected writer workflow skill" in error for error in found)


def test_writer_git_boundary_covers_the_workflow_shelf(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    seen = []
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda managed, *args: seen.extend(managed))
    VALIDATOR.validate_worker("writer", [])
    assert skills / "x" in seen


TWO_DESTINATIONS = {"x-post": "x/post", "github-issue": "github/issue"}


def test_writer_git_boundary_covers_every_workflow_destination(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch, TWO_DESTINATIONS)
    seen = []
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", lambda managed, *args: seen.extend(managed))
    VALIDATOR.validate_worker("writer", [])
    assert skills / "x" in seen and skills / "github" in seen


def test_strict_git_sees_the_writer_workflow_shelf(tmp_path, monkeypatch):
    hermes = tmp_path / "hermes"
    workflow = write_workflow(hermes / "profiles/writer/skills")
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
    workflows = [write_workflow(skills), write_workflow(skills, "github/issue", "github-issue")]
    monkeypatch.setattr(VALIDATOR, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", hermes)
    monkeypatch.setattr(VALIDATOR, "ASSISTANT_SKILLS", hermes / "profiles/assistant/skills")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    untracked = VALIDATOR.untracked_managed_files()
    assert all(workflow.relative_to(tmp_path).as_posix() in untracked for workflow in workflows)


def test_workflow_name_cannot_collide_with_a_leaf_or_learned_skill(tmp_path, monkeypatch):
    table = {**WORKFLOW_TABLE, "write-post": "write/post"}
    skills, learned = writer_worker(tmp_path, monkeypatch, table)
    write_workflow(skills, "write/post", "write-post", leaves="")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name: write-post" in error for error in found)
    duplicate = learned / "x-post/SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text("---\nname: x-post\n---\n")
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert any("duplicate writer skill name: x-post" in error for error in found)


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


def technic_errors(skills, others=("write-post", "consult-writer")):
    found = []
    technics = {path.parent.name: path for path in sorted((skills / "technic").glob("*/SKILL.md"))}
    workflows = {name: skills / directory / "SKILL.md" for name, directory in VALIDATOR.WRITER_WORKFLOW_DIRS.items()}
    VALIDATOR.validate_writer_technics(skills, technics, workflows, set(others), found)
    return found


def test_technic_named_by_a_workflow_is_valid(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    write_technic(skills)
    name_technic(skills / "x/post/SKILL.md")
    found = []
    assert VALIDATOR.validate_worker("writer", found) == (2, 0)
    assert found == []


def test_technic_named_by_no_workflow_is_refused(tmp_path, monkeypatch):
    skills, _ = writer_worker(tmp_path, monkeypatch)
    technic = write_technic(skills)
    found = []
    VALIDATOR.validate_worker("writer", found)
    assert f"writer technic is named by no workflow: {TECHNIC}: {technic}" in found


def test_technic_named_only_in_a_comment_is_named_by_no_workflow(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    technic = write_technic(skills)
    workflow = skills / "x/post/SKILL.md"
    name_technic(workflow)
    workflow.write_text(workflow.read_text().replace(TECHNIC_INSTRUCTION.format(name=TECHNIC, up="../.."), "")
                        + "<!--\n" + TECHNIC_INSTRUCTION.format(name=TECHNIC, up="../..") + "-->\n")
    assert technic_errors(skills) == [f"writer technic is named by no workflow: {TECHNIC}: {technic}"]


def test_workflow_naming_a_technic_must_name_its_file(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    workflow = skills / "x/post/SKILL.md"
    name_technic(workflow)
    assert technic_errors(skills) == []
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    expected = f"writer workflow x-post must name the technic file {recovery}: {workflow}"
    workflow.write_text(workflow.read_text().replace(TECHNIC_RECOVERY.format(name=TECHNIC, up="../.."), ""))
    assert technic_errors(skills) == [expected]
    workflow.write_text(workflow.read_text() + f"File: ${{HERMES_SKILL_DIR}}/../../../technic/{TECHNIC}/SKILL.md\n")
    assert technic_errors(skills) == [expected]


def test_workflow_naming_a_technic_must_recover_its_file_with_read_file(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    workflow = skills / "x/post/SKILL.md"
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    workflow.write_text(workflow.read_text() + TECHNIC_LOAD.format(name=TECHNIC) + f" (its file is {recovery})\n")
    expected = f"writer workflow x-post must recover the technic file with read_file {recovery}: {workflow}"
    assert technic_errors(skills) == [expected]


@pytest.mark.parametrize("suffix", [".bak", "x"])
def test_technic_recovery_path_must_be_the_whole_path(tmp_path, monkeypatch, suffix):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    write_technic(skills)
    workflow = skills / "x/post/SKILL.md"
    name_technic(workflow)
    recovery = f"${{HERMES_SKILL_DIR}}/../../technic/{TECHNIC}/SKILL.md"
    workflow.write_text(workflow.read_text().replace(recovery, recovery + suffix))
    found = technic_errors(skills)
    assert len(found) == 1
    assert f"must name the technic file {recovery}" in found[0]


def test_workflow_naming_a_missing_plugin_skill_is_not_checked(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    workflow = skills / "x/post/SKILL.md"
    workflow.write_text(workflow.read_text() + 'Also load skill_view(name="no-such-plugin:skill").\n')
    assert technic_errors(skills) == []


def test_workflow_naming_an_unknown_skill_is_refused(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    workflow = skills / "x/post/SKILL.md"
    workflow.write_text(workflow.read_text() + 'Also load skill_view(name="no-such-skill").\n')
    assert technic_errors(skills) == [f"writer workflow x-post names an unknown skill: no-such-skill: {workflow}"]


def test_workflow_may_name_the_kernel_a_leaf_and_a_plugin_skill(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    workflow = skills / "x/post/SKILL.md"
    workflow.write_text(workflow.read_text() + (
        'Load skill_view(name="writer-pipeline"), skill_view(name="write-post"), '
        'skill_view(name="consult-writer"), skill_view(name="x-post") '
        'and skill_view(name="writing-tools:japanese-writing").\n'
    ))
    assert technic_errors(skills) == []


@pytest.mark.parametrize("overrides", [{"description": "  "}, {"description": None}])
def test_technic_must_carry_a_description(tmp_path, monkeypatch, overrides):
    skills, *_ = workflow_tree(tmp_path, monkeypatch)
    technic = write_technic(skills, **overrides)
    name_technic(skills / "x/post/SKILL.md")
    assert technic_errors(skills) == [f"writer technic must carry a description: {technic}"]


def test_two_workflows_may_name_the_same_technic(tmp_path, monkeypatch):
    skills, *_ = workflow_tree(tmp_path, monkeypatch, TWO_DESTINATIONS)
    write_technic(skills)
    other = write_workflow(skills, "github/issue", "github-issue")
    name_technic(skills / "x/post/SKILL.md")
    name_technic(other)
    assert technic_errors(skills) == []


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
    source = SCRIPT.parent.parent / "profiles/writer/skills/pipeline"
    target = local / "pipeline"
    shutil.copytree(source, target)
    leaf(target, "fixture/analyze")
    monkeypatch.setattr(skills_tool, "SKILLS_DIR", local)
    monkeypatch.setattr(skill_utils, "get_project_skills_dirs", lambda: [])
    monkeypatch.setattr(hermes_config, "load_config", lambda *args, **kwargs: config)
    skill_utils._external_dirs_cache_clear()
    skills_tool._SKILLS_CACHE.clear()
    try:
        names = {item["name"] for item in find_all_skills()}
        assert {"writer-pipeline", "analyze-fixture"} <= names
        assert 'skill_view(name="writing-tools:japanese-writing")' in (source / "SKILL.md").read_text()
        for skill in target.rglob("SKILL.md"):
            data = VALIDATOR.frontmatter(skill)
            result = json.loads(skills_tool.skill_view(data["name"], preprocess=False))
            assert result["success"], result
            assert Path(result["skill_dir"]) == skill.parent
            for reference in (skill.parent / "references").glob("**/*.md"):
                relative = reference.relative_to(skill.parent).as_posix()
                viewed = json.loads(skills_tool.skill_view(data["name"], file_path=relative, preprocess=False))
                assert viewed["success"], viewed
                assert viewed["content"] == reference.read_text()
    finally:
        skill_utils._external_dirs_cache_clear()
        skills_tool._SKILLS_CACHE.clear()
