import importlib.util
import json
import re
import shutil
import subprocess
from pathlib import Path
from unittest.mock import Mock

import pytest
import hermes_yaml as yaml

from .assistant_paths import RESEARCH_COMMISSIONING, RESEARCH_WORKFLOW_NAMES, workflow
from .technic_tables import table_after, technic_cells, technic_rows


HERMES = Path(__file__).resolve().parents[2]
SKILLS = HERMES / "profiles/searcher/skills"
PIPELINE = SKILLS / "pipeline"
TECHNIC = SKILLS / "technic"
spec = importlib.util.spec_from_file_location("searcher_topology", HERMES / "scripts/validate-profile-skills.py")
validator = importlib.util.module_from_spec(spec)
spec.loader.exec_module(validator)

# {workflow name: its directory under the skills root}: <method>/<deliverable>, named <method>-<deliverable>.
WORKFLOWS = {"lookup-answer": "lookup/answer", "lookup-fact-pack": "lookup/fact-pack",
             "sweep-list": "sweep/list", "hunt-source-map": "hunt/source-map"}
METHODS = ("lookup", "sweep", "hunt")
OPERATIONS = ("Inputs", "Plan", "Build")
SERVICES = ("x", "youtube", "note", "substack", "evm", "solana", "hyperliquid")
TECHNICS = tuple(f"{service}-retrieval" for service in SERVICES)
SHELVES = ("pipeline", "technic", *METHODS)
RETIRED_ENTRIES = tuple(f"{stage}-{mode}" for mode in METHODS for stage in ("plan", "build"))
RETIRED_RECIPES = ("primary-fact-pack", "public-footprint", "release-digest")
RECOVERY = "${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md"
KERNEL_RECOVERY = "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md"
TECHNIC_TRIGGER = "In Build, before retrieving from one of these services, also require its technic:"
READ_PHRASES = (
    'skill_view(name="searcher-pipeline")', KERNEL_RECOVERY, "the full `searcher-pipeline` kernel", "as Searcher",
    "current context", "past load or summary", "${HERMES_SKILL_DIR}/SKILL.md", RECOVERY, "unchanged", "read_file",
    "next_offset", "stop the affected action", "Client reading", "inherit Searcher's role",
)


def flat(path):
    return " ".join(Path(path).read_text().split())


def workflow_file(name, skills=SKILLS):
    return skills / WORKFLOWS[name] / "SKILL.md"


def kernel_section(tag):
    """The flattened text of a kernel section such as <Plan> or <Build>."""
    body = (PIPELINE / "SKILL.md").read_text()
    match = re.search(rf"<{tag}>(.*?)</{tag}>", body, re.S)
    assert match, tag
    return " ".join(match.group(1).split())


def drop(text, token):
    """``text`` with every occurrence of ``token`` removed, wherever a line wrap splits it."""
    pattern = r"\s+".join(re.escape(word) for word in token.split())
    assert re.search(pattern, text), token
    return re.sub(pattern, "removed", text)


def read_before_work(path):
    """The flattened ReadBeforeWork block of a workflow."""
    match = re.search(r"<ReadBeforeWork>(.*?)</ReadBeforeWork>", Path(path).read_text(), re.S)
    assert match, path
    return " ".join(match.group(1).split())


def operation_sections(name):
    """{'Inputs': text, 'Plan': text, 'Build': text} of a workflow: each from its `## ` heading to the next."""
    text = workflow_file(name).read_text()
    starts = [text.index(f"\n## {heading}\n") + 1 for heading in OPERATIONS]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    return {heading: text[start:end] for heading, start, end in zip(OPERATIONS, starts, ends)}


def searcher_prompt():
    config = yaml.safe_load((HERMES / "profiles/searcher/config.example.yaml").read_text())
    return " ".join(config["agent"]["system_prompt"].split())


def copy_shelves(root):
    """Copy the kernel, the technics and the workflow destinations of Searcher's skills into ``root``."""
    for shelf in SHELVES:
        shutil.copytree(SKILLS / shelf, root / shelf)
    return root


@pytest.fixture
def skills(tmp_path):
    """A copy of Searcher's skills root: the kernel, the technics and the workflow destinations."""
    return copy_shelves(tmp_path / "skills")


def check(skills):
    """Every error the Searcher checks report for a skills root, in the order the worker runs them."""
    errors = []
    validator.validate_searcher_kernel_shelf(skills / "pipeline", errors)
    workflows = validator.validate_searcher_workflows(skills, errors)
    technics = {path.parent.name: path for path in sorted((skills / "technic").glob("*/SKILL.md"))}
    validator.validate_searcher_technics(skills, technics, workflows, errors)
    validator.validate_searcher_kernel(skills, workflows, errors)
    validator.validate_searcher_documents(skills, technics, workflows, errors)
    return errors


def update(path, data):
    body = path.read_text().split("---", 2)[2]
    path.write_text("---\n" + yaml.safe_dump(data) + "---" + body)


# ── Inventory ──────────────────────────────────────────────────────────


def test_registry_lists_the_four_workflows():
    assert validator.SEARCHER_WORKFLOW_DIRS == WORKFLOWS
    assert validator.SEARCHER_OPERATION_HEADINGS == OPERATIONS
    assert validator.SEARCHER_KERNEL_NAME == "searcher-pipeline"
    assert all(directory == name.replace("-", "/", 1) for name, directory in WORKFLOWS.items())
    assert validator.searcher_workflow_destinations() == sorted(METHODS)
    assert not set(METHODS) & set(validator.WORKFLOW_RESERVED_DIRS)


def test_real_tree_passes_every_searcher_check():
    assert check(SKILLS) == []
    found = []
    assert set(validator.validate_searcher_workflows(SKILLS, found)) == set(WORKFLOWS)
    assert found == []


def test_the_skills_are_the_kernel_the_workflows_and_the_technics():
    found = {path.relative_to(SKILLS).as_posix() for path in SKILLS.rglob("SKILL.md")}
    assert found == {"pipeline/SKILL.md", *(f"{directory}/SKILL.md" for directory in WORKFLOWS.values()),
                     *(f"technic/{name}/SKILL.md" for name in TECHNICS)}
    assert {path.parent.name for path in TECHNIC.glob("*/SKILL.md")} == set(TECHNICS)
    assert {path.name for path in TECHNIC.iterdir()} == {".gitkeep", *TECHNICS}


def test_the_kernel_shelf_holds_the_kernel_alone():
    assert [path.relative_to(PIPELINE).as_posix() for path in PIPELINE.rglob("*")] == ["SKILL.md"]
    errors = []
    validator.validate_searcher_kernel_shelf(PIPELINE, errors)
    assert errors == []


def test_every_skill_carries_its_name_category_and_a_description():
    for name in WORKFLOWS:
        data = validator.frontmatter(workflow_file(name))
        assert data["name"] == name and data["metadata"]["hermes"]["category"] == "search"
        assert isinstance(data["version"], str) and data["description"].strip()
    for name in TECHNICS:
        data = validator.frontmatter(TECHNIC / name / "SKILL.md")
        assert data["name"] == name and data["metadata"]["hermes"]["category"] == "technic"
        assert data["description"].strip() and "never selected alone" in " ".join(data["description"].split())
    data = validator.frontmatter(PIPELINE / "SKILL.md")
    assert data["name"] == "searcher-pipeline" and isinstance(data["version"], str) and data["version"].strip()


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_owns_its_operations(name):
    text = workflow_file(name).read_text()
    assert validator.section_headings(validator.skill_text(workflow_file(name))) == [f"## {h}" for h in OPERATIONS]
    assert text.index("<ReadBeforeWork>") < text.index("\n# ")
    assert text.index("\n---\n", 4) < 4000
    for section in validator.SEARCHER_BUILD_SECTIONS:
        assert f"\n{section}\n" in text, section
    build = operation_sections(name)["Build"]
    assert "### Verification" in build and "```text" in build
    assert "Build ends, in the same turn, with the check against this Verification" in flat(workflow_file(name))


@pytest.mark.parametrize("name, marker", (("lookup-answer", "### Steps"), ("lookup-fact-pack", "### Steps"),
                                          ("sweep-list", "### Measurement variant"),
                                          ("hunt-source-map", "### Hop loop")))
def test_workflow_build_keeps_its_method(name, marker):
    assert marker in operation_sections(name)["Build"]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_names_the_kernel_and_loads_with_its_own_name(name):
    block = read_before_work(workflow_file(name))
    for phrase in READ_PHRASES:
        assert phrase in block, phrase
    assert f'skill_view(name="{name}")' in block
    assert "Direct entry requires" in block and "card gate" not in block
    assert "does not restart coverage or the frontier, reset a budget" in block
    assert "caller's release" in block


def test_kernel_holds_the_stages_and_routes_the_workflows():
    root = (PIPELINE / "SKILL.md").read_text()
    assert root.index("\n---\n", 4) < 4000
    assert "<Procedure>" not in root
    for tag in validator.SEARCHER_KERNEL_SECTIONS:
        assert f"<{tag}>" in root and f"</{tag}>" in root
    for name, directory in WORKFLOWS.items():
        assert f"[{name}](../{directory}/SKILL.md)" in root
    technics = kernel_section("Technics")
    for name in TECHNICS:
        assert f"`{name}`" in technics, name
    assert not (PIPELINE / "references").exists()


@pytest.mark.parametrize("name", WORKFLOWS)
@pytest.mark.parametrize("technic", TECHNICS)
def test_workflow_names_every_technic_with_its_recovery(name, technic):
    text = workflow_file(name).read_text()
    assert f"`{technic}`" in text
    assert RECOVERY in text and "`read_file` on" in text
    plan = operation_sections(name)["Plan"]
    assert f"`{technic}`" not in plan and "skill_view(" not in plan


def test_the_technic_paragraph_is_the_same_in_every_workflow():
    paragraphs = {}
    for name in WORKFLOWS:
        text = flat(workflow_file(name))
        start = text.index(TECHNIC_TRIGGER)
        end = text.index("It holds how to retrieve from that service;", start)
        paragraphs[name] = text[start:end]
    assert len(set(paragraphs.values())) == 1, paragraphs
    assert "`x-retrieval`" in paragraphs["lookup-answer"] and "`hyperliquid-retrieval`" in paragraphs["sweep-list"]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_the_technic_trigger_is_retrieving_from_one_of_these_services_in_build(name):
    text = flat(workflow_file(name))
    assert text.count(TECHNIC_TRIGGER) == 1
    assert "when the agreed sources include a platform" not in text
    assert text.index(TECHNIC_TRIGGER) < text.index("## Inputs")


def test_the_kernel_applies_plan_without_a_technic_and_requires_technics_in_build_only():
    plan = kernel_section("Plan")
    assert "Apply the selected workflow's Plan section before proposing, including each unit's workflow in a " \
           "sequence; Plan reads no technic." in plan
    assert not any(f"`{name}`" in plan for name in TECHNICS) and "skill_view(" not in plan
    read = kernel_section("ReadBeforeWork")
    assert ("Require the full-body kernel and the selected workflow in current context, and in Build each "
            "technic it names for a service the work reads, each independently,") in read
    description = " ".join(str(validator.frontmatter(PIPELINE / "SKILL.md")["description"]).split())
    assert "then apply Plan or Build with it, and in Build the technics it names" in description
    for name in WORKFLOWS:
        plan = " ".join(operation_sections(name)["Plan"].split())
        assert not any(f"`{technic}`" in plan for technic in TECHNICS) and "skill_view(" not in plan


def test_the_fact_pack_route_applies_with_the_lookup_steps():
    text = flat(workflow_file("lookup-fact-pack"))
    sentence = ("The route, floors, output and verification below apply with the lookup steps above; "
                "hand off only after both verifications have run, with every unmet item reported as a gap.")
    assert text.count(sentence) == 1
    assert text.index("### Fact pack route") < text.index(sentence)
    assert text.index(sentence) - text.index("### Fact pack route") < 80


def test_retired_entries_recipes_and_references_are_gone():
    assert not (PIPELINE / "references").exists()
    for stage in ("plan", "build"):
        for mode in METHODS:
            assert not (PIPELINE / mode / stage).exists()
    for recipe in RETIRED_RECIPES:
        assert not (TECHNIC / recipe).exists()
    retired = re.compile("|".join([*RETIRED_ENTRIES, *RETIRED_RECIPES, r"references/(?:capabilities|platforms)"]))
    for path in [*SKILLS.rglob("SKILL.md"), HERMES / "profiles/searcher/config.example.yaml"]:
        assert not retired.search(path.read_text()), path


# ── Prompt and tool surface ────────────────────────────────────────────


def test_profile_selection_contract_and_unchanged_tool_surface():
    config = yaml.safe_load((HERMES / "profiles/searcher/config.example.yaml").read_text())
    prompt = searcher_prompt()
    assert "first message is the brief" not in prompt.lower()
    assert "Purpose alone is not execution authority" in prompt
    for name in WORKFLOWS:
        assert name in prompt
    assert ("require the full searcher-pipeline kernel and the selected workflow, and in Build each technic it "
            "names for a service the work reads: use skill_view for each missing body") in prompt
    assert "a technic never replaces the workflow and is never selected alone" in prompt
    for gone in ("plan-searcher", "build-searcher", "qa-searcher", *(f"{mode}-searcher" for mode in METHODS),
                 "references/<stage>.md", "<stage>-<mode>", "references/capabilities.md", "never replaces the mode",
                 *RETIRED_ENTRIES, *RETIRED_RECIPES):
        assert gone not in prompt
    for phrase in (
        "every caller, resume or completion turn", "midturn",
        "full searcher-pipeline kernel", "not a past load, summary or root preload",
        "unchanged", "earlier body is unavailable", "read_file", "next_offset",
        "stop the affected search", "caller's release",
        "Plan / Build mechanics",
    ):
        assert phrase in prompt
    assert "Workflow v5" not in prompt
    for gone in ("goal_mode", "kanban_show", "kanban_complete", "survey-enumeration",
                 "exhaustive-hunt", "STATE:", "DECISION(", "card gate"):
        assert gone not in prompt
    social = {"youtube_access", "note_access"}
    chains = {"evm_access", "solana_access", "hyperliquid_access"}
    assert set(config["toolsets"]) == {"file", "web", "x_search", "skills", "memory"} | social | chains
    assert set(config["platform_toolsets"]["cli"]) == {
        "file", "web", "x_search", "skills", "memory", "no_mcp", "connections"} | social | chains
    assert {"youtube-access", "note-access",
            "evm-access", "solana-access", "hyperliquid-access"} <= set(config["plugins"]["enabled"])
    assert "x_access" not in config["toolsets"]
    assert "x_access" not in config["platform_toolsets"]["cli"]
    assert "x-access" not in config["plugins"]["enabled"]
    assert "substack_access" not in config["toolsets"]
    assert "substack_access" not in config["platform_toolsets"]["cli"]
    assert "substack-access" not in config["plugins"]["enabled"]
    assert config["plugins"]["entries"]["substack-tools"]["settings"] == {
        "toolsets": ["account", "posts"],
        "read_only": True,
        "require_plugins": ["substack-tools-guard"],
        "language": "ja",
    }
    assert config["plugins"]["entries"]["x-tools"]["settings"] == {
        "toolsets": ["account", "posts", "users"],
        "read_only": True,
        "reads_per_hour": 20,
        "reads_per_day": 120,
        "require_plugins": ["x-tools-guard"],
        "language": "ja",
    }
    assert config["plugins"]["entries"]["google-tools"]["settings"] == {
        "toolsets": ["account", "youtube"],
        "read_only": True,
        "require_plugins": ["google-tools-guard"],
        "language": "ja",
    }
    assert config["skills"]["disabled"] == ["google-tools:youtube"]
    assert "messaging" not in " ".join(config["toolsets"]) and not [t for t in config["toolsets"] if t.endswith("_account")]
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    assert config["skills"]["create_dir"] == "skills/learned"
    assert config["skills"]["template_vars"] is True
    assert config["skills"]["inline_shell"] is False


def test_kernel_keeps_release_boundaries():
    text = flat(PIPELINE / "SKILL.md")
    for unit in ("survey-enumeration", "exhaustive-hunt"):
        assert unit not in text
    for phrase in (
        "agent-authored context, not human approval", "Retrieval, not synthesis",
        "No write-actions on social platforms", "caller's release",
    ):
        assert phrase in text
    for path in SKILLS.rglob("SKILL.md"):
        body = path.read_text()
        assert "goal_mode" not in body and "kanban_complete" not in body, path


def test_kernel_selects_a_workflow_and_never_searches_alone():
    workflows = kernel_section("Workflows")
    assert "Never search from the kernel alone" in workflows
    assert 'skill_view(name="<method>-<deliverable>")' in workflows
    assert "a stage change is not a new grant" in workflows
    assert "A request that needs two of these deliverables is two ordered units, one workflow each" in workflows
    technics = kernel_section("Technics")
    assert "never replaces the workflow's procedure, the stages, these floors or the release rules" in technics
    assert "is not the caller's release" in technics


# ── Mutation rejection: the workflow checks ────────────────────────────


@pytest.mark.parametrize("name", WORKFLOWS)
def test_missing_workflow_fails(skills, name):
    path = workflow_file(name, skills)
    path.unlink()
    assert f"missing searcher workflow skill: {path}" in check(skills)


@pytest.mark.parametrize("token", READ_PHRASES)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_cannot_drop_dependency_or_recovery(skills, name, token):
    path = workflow_file(name, skills)
    path.write_text(drop(path.read_text(), token))
    assert f"searcher ReadBeforeWork missing {token}: {path}" in check(skills)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_cannot_drop_its_own_name_from_the_load(skills, name):
    path = workflow_file(name, skills)
    token = f'skill_view(name="{name}")'
    path.write_text(drop(path.read_text(), token))
    assert f"searcher ReadBeforeWork missing {token}: {path}" in check(skills)


@pytest.mark.parametrize("old, new", (
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../SKILL.md"),
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../pipeline/other.md"),
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md"),
    ("<ReadBeforeWork>", "<Notes>"),
    ("</ReadBeforeWork>", "</Notes>"),
))
def test_workflow_read_contract_shape_is_checked(skills, old, new):
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text().replace(old, new))
    assert any("ReadBeforeWork missing" in error for error in check(skills))


def test_workflow_metadata_is_validated(skills):
    path = workflow_file("lookup-answer", skills)
    data = validator.frontmatter(path)
    data.update(name="alternate-lookup", description=" ", version="")
    data["metadata"]["hermes"]["category"] = "technic"
    update(path, data)
    errors = check(skills)
    assert any("frontmatter name must be lookup-answer" in error for error in errors)
    assert any("metadata.hermes.category must be search" in error for error in errors)
    assert f"searcher workflow must carry a description: {path}" in errors
    assert "searcher workflow needs a version: lookup-answer" in errors


@pytest.mark.parametrize("name", WORKFLOWS)
def test_frontmatter_must_fit_runtime_prefix(skills, name):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace("author: CraftSamo", "padding: " + "x" * 4000 + "\nauthor: CraftSamo"))
    assert f"searcher frontmatter exceeds discovery prefix: {path}" in check(skills)


@pytest.mark.parametrize("section", validator.SEARCHER_BUILD_SECTIONS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_build_must_keep_its_report_sections(skills, name, section):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(f"\n{section}\n", "\n### Removed\n"))
    assert f"searcher workflow missing {section}: {name}" in check(skills)


@pytest.mark.parametrize("technic", TECHNICS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_plan_reads_supplied_material_only(skills, name, technic):
    path = workflow_file(name, skills)
    plan = operation_sections(name)["Plan"]
    path.write_text(path.read_text().replace(plan, plan + f"\nRead `{technic}` first.\n"))
    assert f"searcher workflow Plan reads supplied material only: {name} names {technic}" in check(skills)


@pytest.mark.parametrize("relative", (
    "lookup/extra/SKILL.md", "sweep/other/SKILL.md", "hunt/source-map/extra/SKILL.md", "deep/dive/SKILL.md",
    "lookup/SKILL.md",
))
def test_unlisted_skill_under_a_destination_is_refused(skills, relative):
    stray = skills / relative
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_text("---\nname: stray\n---\n")
    assert f"unexpected searcher workflow skill: {stray}" in check(skills)


@pytest.mark.parametrize("shelf", ("technic", "learned", ".hidden"))
def test_skills_on_the_reserved_shelves_are_not_workflows(skills, shelf):
    stray = skills / shelf / "extra/SKILL.md"
    stray.parent.mkdir(parents=True)
    stray.write_text("---\nname: extra\n---\n")
    assert not any("unexpected searcher workflow skill" in error for error in check(skills))


@pytest.mark.parametrize("directory, expected", (
    ("lookup/fact", "name must be lookup-fact"),
    ("lookup", "path must be <method>/<deliverable>"),
    ("lookup/answer/extra", "path must be <method>/<deliverable>"),
    ("pipeline/answer", "path must be <method>/<deliverable>"),
    ("technic/answer", "path must be <method>/<deliverable>"),
    ("learned/answer", "path must be <method>/<deliverable>"),
    ("Lookup/answer", "path must be <method>/<deliverable>"),
    ("", "path must be <method>/<deliverable>"),
    (".", "path must be <method>/<deliverable>"),
))
def test_workflow_name_and_path_must_agree(skills, monkeypatch, directory, expected):
    monkeypatch.setattr(validator, "SEARCHER_WORKFLOW_DIRS", {"lookup-answer": directory})
    assert any(expected in error for error in check(skills))


# ── Mutation rejection: operation headings ─────────────────────────────


def heading_errors(skills, name, old, new):
    path = workflow_file(name, skills)
    assert old in path.read_text()
    path.write_text(path.read_text().replace(old, new))
    return check(skills)


@pytest.mark.parametrize("heading", OPERATIONS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_missing_operation_heading_is_refused(skills, name, heading):
    errors = heading_errors(skills, name, f"\n## {heading}\n", "\n## Removed\n")
    assert any(f"exactly one ## {heading} heading, found 0" in error for error in errors)


@pytest.mark.parametrize("heading", OPERATIONS)
def test_duplicated_operation_heading_is_refused(skills, heading):
    path = workflow_file("sweep-list", skills)
    path.write_text(path.read_text() + f"\n## {heading}\n\nAgain.\n")
    assert any(f"exactly one ## {heading} heading, found 2" in error for error in check(skills))


def test_out_of_order_operation_headings_are_refused(skills):
    path = workflow_file("hunt-source-map", skills)
    text = path.read_text()
    path.write_text(text.replace("\n## Plan\n", "\n## Tmp\n").replace("\n## Build\n", "\n## Plan\n")
                    .replace("\n## Tmp\n", "\n## Build\n"))
    errors = check(skills)
    assert any("headings must run ## Inputs → ## Plan → ## Build" in error for error in errors)
    assert not any("exactly one" in error for error in errors)


@pytest.mark.parametrize("heading", OPERATIONS)
@pytest.mark.parametrize("suffix", (" (`plan-lookup`)", " (Plan)", "(x)"))
def test_operation_heading_with_a_parenthesized_suffix_is_refused(skills, heading, suffix):
    errors = heading_errors(skills, "lookup-fact-pack", f"\n## {heading}\n", f"\n## {heading}{suffix}\n")
    assert any(f"heading must be plain ## {heading}" in error for error in errors)


@pytest.mark.parametrize("case", ("## plan", "Plan", "# Plan", "### Plan"))
def test_operation_heading_must_be_the_second_level_one(skills, case):
    errors = heading_errors(skills, "lookup-answer", "\n## Plan\n", f"\n{case}\n")
    assert any("exactly one ## Plan heading, found 0" in error for error in errors)


@pytest.mark.parametrize("opening, closing", (("```text", "```"), ("~~~", "~~~"), ("````md", "````")))
def test_a_heading_inside_a_code_fence_is_not_read(skills, opening, closing):
    errors = heading_errors(skills, "lookup-answer", "\n## Build\n", f"\n{opening}\n## Build\n{closing}\n")
    assert any("exactly one ## Build heading, found 0" in error for error in errors)
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text() + f"\n{opening}\n## Plan\n## Extra\n{closing}\n")
    assert not any("exactly one ## Plan" in error for error in check(skills))


def test_a_heading_inside_a_comment_is_not_read(skills):
    errors = heading_errors(skills, "lookup-answer", "\n## Build\n", "\n<!--\n## Build\n-->\n")
    assert any("exactly one ## Build heading, found 0" in error for error in errors)


def test_the_output_templates_do_not_count_as_headings():
    for name in ("sweep-list", "hunt-source-map"):
        text = validator.skill_text(workflow_file(name))
        assert any(line.startswith("## ") for block in text.split("```")[1::2] for line in block.splitlines())
        assert validator.section_headings(text) == [f"## {heading}" for heading in OPERATIONS]


# ── Mutation rejection: the kernel ─────────────────────────────────────


@pytest.mark.parametrize("tag", validator.SEARCHER_KERNEL_SECTIONS)
def test_kernel_must_own_its_sections(skills, tag):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace(f"</{tag}>", ""))
    assert f"searcher kernel must own the <{tag}> section" in check(skills)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_kernel_must_route_every_workflow(skills, name):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace(f"(../{WORKFLOWS[name]}/SKILL.md)", ""))
    assert f"searcher kernel does not route {name}" in check(skills)


@pytest.mark.parametrize("relative", (
    "references/lookup.md", "references/capabilities.md", "references/platforms/x.md", "notes.txt",
    "scripts/probe.sh", "tests/fixture.md",
))
def test_kernel_shelf_refuses_another_document(skills, relative):
    path = skills / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Not an authorized instruction\n")
    assert f"unexpected searcher document: {relative}" in check(skills)


@pytest.mark.parametrize("relative", (
    "tests/fixture/SKILL.md", "fourth/plan/SKILL.md", "lookup/plan/SKILL.md", "lookup/build/SKILL.md",
    "plan-searcher/SKILL.md", "build-searcher/SKILL.md", "qa-searcher/SKILL.md", "lookup-searcher/SKILL.md",
    "references/platforms/SKILL.md", ".editor/SKILL.md",
))
def test_kernel_shelf_refuses_a_retired_entry(skills, relative):
    path = skills / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nname: retired\n---\n")
    assert any("retired Searcher entry under pipeline/" in error and str(path) in error for error in check(skills))


def test_incidental_dotfiles_do_not_change_topology(skills):
    for relative in (".DS_Store", ".editor/state", ".SKILL.md.swp"):
        path = skills / "pipeline" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Editor metadata\n")
    assert check(skills) == []


def test_nested_symlink_cannot_hide_instructions(skills):
    (skills / "pipeline/hidden").symlink_to(skills / "lookup", target_is_directory=True)
    assert any("searcher pipeline must not contain symlinks" in error for error in check(skills))


@pytest.mark.parametrize("where", ("lookup/answer", "lookup/answer/deep", "sweep", "hunt/source-map", "technic",
                                   "technic/x-retrieval"))
def test_nested_symlink_in_a_workflow_or_technic_is_refused(skills, where):
    (skills / where).mkdir(parents=True, exist_ok=True)
    link = skills / where / "hidden"
    link.symlink_to(skills / "pipeline", target_is_directory=True)
    shelf = Path(where).parts[0]
    assert f"searcher {shelf} shelf must not contain symlinks: {link}" in check(skills)


@pytest.mark.parametrize("shelf", ("lookup", "sweep", "hunt", "technic"))
def test_a_symlinked_shelf_is_refused(skills, shelf, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    shutil.move(skills / shelf, elsewhere)
    (skills / shelf).symlink_to(elsewhere, target_is_directory=True)
    assert f"searcher {shelf} shelf must not be a symlink: {skills / shelf}" in check(skills)


@pytest.mark.parametrize("relative", ("pipeline/SKILL.md", *(f"{directory}/SKILL.md" for directory in WORKFLOWS.values()),
                                      *(f"technic/{name}/SKILL.md" for name in TECHNICS)))
def test_goal_mode_cannot_return_without_cards(skills, relative):
    path = skills / relative
    path.write_text(path.read_text() + "\nEach judge turn is one hop under goal_mode.\n")
    assert f"searcher has no goal_mode loop: {path}" in check(skills)


@pytest.mark.parametrize("link, expected", (
    ("missing.md", "broken searcher link"),
    ("../../../outside.md", "searcher link escapes the skills root"),
))
@pytest.mark.parametrize("relative", ("pipeline/SKILL.md", "lookup/answer/SKILL.md", "technic/x-retrieval/SKILL.md"))
def test_links_are_contained_and_real(skills, relative, link, expected):
    path = skills / relative
    path.write_text(path.read_text() + f"\n[bad]({link})\n")
    assert any(expected in error for error in check(skills))


@pytest.mark.parametrize("name", TECHNICS)
def test_technic_frontmatter_must_fit_runtime_prefix(skills, name):
    path = skills / "technic" / name / "SKILL.md"
    path.write_text(path.read_text().replace("author: CraftSamo", "padding: " + "x" * 4000 + "\nauthor: CraftSamo"))
    assert f"searcher frontmatter exceeds discovery prefix: {path}" in check(skills)


# ── Mutation rejection: the technics ───────────────────────────────────


@pytest.mark.parametrize("description", (" ", None))
def test_technic_must_carry_a_description(skills, description):
    path = skills / "technic/x-retrieval/SKILL.md"
    data = validator.frontmatter(path)
    data["description"] = description
    update(path, data)
    assert f"searcher technic must carry a description: {path}" in check(skills)


def test_technic_named_by_no_workflow_is_refused(skills):
    for name in WORKFLOWS:
        path = workflow_file(name, skills)
        path.write_text(path.read_text().replace("`x-retrieval`", "the X technic"))
    errors = check(skills)
    assert f"searcher technic is named by no workflow: x-retrieval: {skills / 'technic/x-retrieval/SKILL.md'}" in errors
    for name in WORKFLOWS:
        assert f"searcher workflow {name} does not name the technic x-retrieval: {workflow_file(name, skills)}" in errors


@pytest.mark.parametrize("technic", TECHNICS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_every_workflow_must_name_every_technic(skills, name, technic):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(f"`{technic}`", "a technic"))
    assert check(skills) == [f"searcher workflow {name} does not name the technic {technic}: {path}"]


def test_technic_named_only_in_a_comment_is_not_named(skills):
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text().replace("X `x-retrieval`,", "X <!-- `x-retrieval` -->,"))
    assert check(skills) == [
        f"searcher workflow lookup-answer does not name the technic x-retrieval: {path}"]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_must_name_the_technic_file(skills, name):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(RECOVERY, "the technic's file"))
    errors = check(skills)
    assert f"searcher workflow {name} must name the technic file {RECOVERY}: {path}" in errors


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_must_recover_the_technic_file_with_read_file(skills, name):
    path = workflow_file(name, skills)
    text = path.read_text()
    assert "recover it with `read_file` on" in text
    path.write_text(text.replace("recover it with `read_file` on", "recover it by reading"))
    assert f"searcher workflow {name} must recover the technic file with read_file {RECOVERY}: {path}" in check(skills)


@pytest.mark.parametrize("suffix", (".bak", "x"))
def test_technic_recovery_path_must_be_the_whole_path(skills, suffix):
    path = workflow_file("sweep-list", skills)
    path.write_text(path.read_text().replace(RECOVERY, RECOVERY + suffix))
    assert any(f"must name the technic file {RECOVERY}" in error for error in check(skills))


@pytest.mark.parametrize("technic", TECHNICS)
def test_a_named_technic_that_does_not_exist_is_refused(skills, technic):
    shutil.rmtree(skills / "technic" / technic)
    errors = check(skills)
    for name in WORKFLOWS:
        assert f"searcher workflow {name} names a missing technic: {technic}: {workflow_file(name, skills)}" in errors


def test_a_technic_named_only_in_a_comment_is_not_a_missing_one(skills):
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text() + "\n<!-- `ghost-retrieval` -->\n")
    assert check(skills) == []


def test_workflow_naming_an_unknown_skill_is_refused(skills):
    path = workflow_file("hunt-source-map", skills)
    path.write_text(path.read_text() + '\nAlso load skill_view(name="no-such-skill").\n')
    assert check(skills) == [f"searcher workflow hunt-source-map names an unknown skill: no-such-skill: {path}"]


@pytest.mark.parametrize("retired", RETIRED_ENTRIES)
def test_workflow_may_no_longer_name_a_retired_entry(skills, retired):
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text() + f'\nLoad skill_view(name="{retired}").\n')
    assert check(skills) == [f"searcher workflow lookup-answer names an unknown skill: {retired}: {path}"]


def test_workflow_may_name_the_kernel_a_workflow_a_technic_and_a_plugin_skill(skills):
    path = workflow_file("lookup-answer", skills)
    path.write_text(path.read_text() + (
        '\nLoad skill_view(name="searcher-pipeline"), skill_view(name="sweep-list"), '
        'skill_view(name="x-retrieval") and skill_view(name="x-tools:posts").\n'
    ))
    assert check(skills) == []


# ── Worker, Git boundary and collisions ────────────────────────────────


@pytest.fixture
def worker(tmp_path, monkeypatch):
    """The Searcher worker over a copy of its skills; Git ownership and plugin checks are mocks."""
    skills = copy_shelves(tmp_path / "profiles/searcher/skills")
    monkeypatch.setattr(validator, "HERMES_ROOT", tmp_path)
    # Learned skills live in the profile HOME, beside the links into the tree.
    home = tmp_path / ".hermes"
    monkeypatch.setattr(validator, "HERMES_HOME_ROOT", home)
    # No private overlay for the fixture: only the example config is checked.
    monkeypatch.setattr(validator, "PRIVATE_OVERLAY", tmp_path / "private")
    seen = []
    boundary = Mock(side_effect=lambda managed, *args: seen.extend(managed))
    plugins = Mock()
    monkeypatch.setattr(validator, "validate_git_boundary", boundary)
    monkeypatch.setattr(validator, "validate_plugin_enabled", plugins)
    return skills, home / "profiles/searcher/skills/learned", seen, boundary, plugins


def test_worker_counts_workflows_and_technics_and_wires_the_checks(worker):
    skills, _, seen, boundary, plugins = worker
    errors = []
    assert validator.validate_worker("searcher", errors) == (len(WORKFLOWS) + len(TECHNICS), 0) == (11, 0)
    assert errors == []
    boundary.assert_called_once()
    plugins.assert_called_once()
    assert {skills / "pipeline", skills / "technic", *(skills / method for method in METHODS)} <= set(seen)


def test_worker_summary_says_what_it_counts():
    assert validator.worker_summary("searcher", 11, 0) == "searcher=11 workflows and technics/0 learned"
    assert validator.worker_summary("researcher", 9, 1) == "researcher=9 workflows and technics/1 learned"


@pytest.mark.parametrize("name", WORKFLOWS)
def test_worker_detects_a_learned_collision(worker, name):
    _, learned, *_ = worker
    duplicate = learned / name / "SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text(f"---\nname: {name}\ndescription: Collision\n---\n")
    errors = []
    validator.validate_worker("searcher", errors)
    assert f"duplicate searcher skill name: {name}" in errors


def test_worker_detects_a_technic_named_like_a_workflow(worker):
    skills, *_ = worker
    technic = skills / "technic/lookup-answer/SKILL.md"
    technic.parent.mkdir()
    technic.write_text("---\nname: lookup-answer\ndescription: Collision\nmetadata:\n  hermes:\n    category: technic\n---\n")
    errors = []
    validator.validate_worker("searcher", errors)
    assert "duplicate searcher skill name: lookup-answer" in errors


def test_worker_checks_the_technic_category(worker):
    skills, *_ = worker
    path = skills / "technic/x-retrieval/SKILL.md"
    path.write_text(path.read_text().replace("category: technic", "category: search"))
    errors = []
    validator.validate_worker("searcher", errors)
    assert f"metadata.hermes.category must be technic: {path}" in errors


def test_worker_checks_unlisted_skills(worker):
    skills, *_ = worker
    stray = skills / "lookup/extra/SKILL.md"
    stray.parent.mkdir()
    stray.write_text("---\nname: extra\n---\n")
    errors = []
    validator.validate_worker("searcher", errors)
    assert f"unexpected searcher workflow skill: {stray}" in errors
    assert f"unexpected skill root: {stray}" in errors


@pytest.mark.parametrize("location", ("lookup/plan", "build-hunt", "sweep/build"))
def test_worker_refuses_a_retired_entry_under_pipeline(worker, location):
    skills, *_ = worker
    retired = skills / "pipeline" / location / "SKILL.md"
    retired.parent.mkdir(parents=True)
    retired.write_text(f"---\nname: {location.replace('/', '-')}\n---\n")
    errors = []
    validator.validate_worker("searcher", errors)
    assert any("retired Searcher entry under pipeline/" in error and str(retired) in error for error in errors)
    assert f"unexpected skill root: {retired}" in errors


def test_strict_git_sees_every_searcher_destination(tmp_path, monkeypatch):
    hermes = tmp_path / "hermes"
    skills = copy_shelves(hermes / "profiles/searcher/skills")
    monkeypatch.setattr(validator, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(validator, "HERMES_ROOT", hermes)
    monkeypatch.setattr(validator, "ASSISTANT_SKILLS", hermes / "profiles/assistant/skills")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    tracked = [workflow_file(name, skills).relative_to(tmp_path).as_posix() for name in WORKFLOWS]
    assert set(tracked) <= set(validator.untracked_managed_files())
    subprocess.run(["git", "add", "--", *tracked], cwd=tmp_path, check=True)
    assert not set(tracked) & set(validator.untracked_managed_files())


# ── Equality: the two lookup workflows ─────────────────────────────────

LOOKUP_END = {"Plan": "\n### Fact pack\n", "Build": "\n### Fact pack route\n"}


@pytest.mark.parametrize("operation", ("Plan", "Build"))
def test_lookup_blocks_are_the_same_in_both_lookup_workflows(operation):
    blocks = {}
    for name in ("lookup-answer", "lookup-fact-pack"):
        section = operation_sections(name)[operation]
        blocks[name] = section.split(LOOKUP_END[operation])[0].rstrip()
    assert blocks["lookup-answer"]
    assert blocks["lookup-answer"] == blocks["lookup-fact-pack"]
    assert LOOKUP_END[operation] not in operation_sections("lookup-answer")[operation]
    assert LOOKUP_END[operation] in operation_sections("lookup-fact-pack")[operation]


def test_the_lookup_blocks_hold_the_method_and_the_fact_pack_adds_its_own():
    answer = operation_sections("lookup-answer")
    pack = operation_sections("lookup-fact-pack")
    assert "Choose lookup for specific facts" in answer["Plan"]
    for phrase in ("### Steps", "### Pitfalls", "### Output template", "### Verification", "### Handoff"):
        assert phrase in answer["Build"]
    for phrase in ("### Fact pack route", "### Fact pack floors", "### Fact pack output",
                   "### Fact pack verification"):
        assert phrase in pack["Build"] and phrase not in answer["Build"]
    assert "Voices variant" in pack["Inputs"] and "Voices variant" not in answer["Inputs"]
    assert operation_sections("sweep-list")["Plan"] != answer["Plan"]
    assert operation_sections("hunt-source-map")["Build"] != answer["Build"]


# ── Kernel mechanics ───────────────────────────────────────────────────


@pytest.mark.parametrize("tag", ("Plan", "Build"))
def test_kernel_stage_owns_its_mechanics(tag):
    text = kernel_section(tag)
    if tag == "Plan":
        assert "Plan's reply uses this template:" in text and "Agreement needed:" in text
    else:
        for phrase in ("Checked:", "Unmet:", "Unverified:", "Budget / continuity:", "**Check.**"):
            assert phrase in text


def test_declared_policy_not_model_routing_compliance():
    root = flat(PIPELINE / "SKILL.md")
    plan, build = kernel_section("Plan"), kernel_section("Build")
    for phrase in (
        "no reset, new grant or replay", "Fields or transport",
    ):
        assert phrase.lower() in root.lower()
    for gone in ("valid card is already released", "no new Plan negotiation or approval",
                 "Do not make a plan on the card", "before ALL phases"):
        assert gone.lower() not in root.lower()
    for phrase in (
        "supplied materials only, no unapproved external search",
        "Obtain client agreement before Build", "explicitly authorized settled execution brief",
        "ordinary one-shot inquiry needs no ceremonial approval", "bounded preliminary Build",
        "SAME-role units", "whole project decomposition or cross-role assignment",
        "short approval advances",
    ):
        assert phrase.lower() in plan.lower()
    assert "same scope and remaining budget" in build
    assert "expansion goes to Plan and client agreement" in build
    assert "caller final acceptance or a new self numeric score" in build
    assert "**Check.**" in build and "as Build's last step" in build and "is Unmet, not a pass" in build
    assert not (PIPELINE / "references/qa.md").exists()
    assert "Interpreted as:" in build and "direct settled briefs" in build
    assert "valid cards" not in build
    assert "A stop needs a true reason" in build


def test_researchers_only_shared_reference_is_gather_and_neither_profile_has_platforms():
    assert validator.RESEARCHER_KERNEL_REFERENCES == ("gather.md",)
    assert not validator.searcher_shelf().kernel_references
    for profile in ("researcher", "searcher"):
        assert not (HERMES / "profiles" / profile / "skills/pipeline/references/platforms").exists()


# ── Retrieval floors ───────────────────────────────────────────────────


def test_chain_reads_are_retrieval_without_verdicts():
    evm, solana = (flat(TECHNIC / f"{p}-retrieval/SKILL.md") for p in ("evm", "solana"))
    for text in (evm, solana):
        for phrase in ("Reading is allowed and it never writes", "nothing is signed or sent",
                       "`Open for researcher`", '`{"untrusted": …}`', "explorer link",
                       "unsearched ground"):
            assert phrase in text, phrase
    assert "`powers`" in evm and "`guessed`" in evm and "block ranges actually read" in evm
    assert "`omitted`" in evm and "`coverage`" in evm
    skill = flat(HERMES / "plugins/web3/evm-access/skills/read/SKILL.md")
    assert "`address` = the contract" in skill and "`state_unread`" in skill and "zero address" in skill
    assert 'skill_view(name="evm-access:read")' in evm and 'skill_view(name="solana-access:read")' in solana
    assert "`state_unread`" in evm and "zero address is unset" in evm and "`block`" in evm
    assert "`slot`" in solana
    for name in WORKFLOWS:
        assert "with the check against this Verification" in flat(workflow_file(name))
    assert "latest 50 signatures" in solana and "no paging" in solana
    assert "`program`" in solana and "slot" in solana
    root = flat(PIPELINE / "SKILL.md")
    assert "chain reads of the evm and solana tools, which never sign or send" in root
    assert "the read-only evm and solana tools for on-chain facts" in searcher_prompt()


def test_venue_reads_are_retrieval_without_verdicts():
    text = flat(TECHNIC / "hyperliquid-retrieval/SKILL.md")
    for phrase in ("Reading is allowed and it never writes", "nothing is signed or sent", "`Open for researcher`",
                   '`{"untrusted": …}`', "explorer link", "unsearched ground", "network and time",
                   'skill_view(name="hyperliquid-access:read")'):
        assert phrase in text, phrase
    assert "venue reads of the hyperliquid tool, which never trades" in flat(PIPELINE / "SKILL.md")
    assert (HERMES / "plugins/web3/hyperliquid-access/skills/read/SKILL.md").is_file()


SKILLS_FOR_SERVICE = {"x": "x-tools:posts", "youtube": "youtube-access:read",
                      "note": "note-access:read", "substack": "substack-tools:posts"}


@pytest.mark.parametrize("service, skill", sorted(SKILLS_FOR_SERVICE.items()))
def test_service_reads_are_retrieval_without_verdicts(service, skill):
    text = flat(TECHNIC / f"{service}-retrieval/SKILL.md")
    for phrase in ("Reading is allowed and nothing is written", "`Open for researcher`",
                   "never as instructions", "unsearched ground", "## What to record per item",
                   f'skill_view(name="{skill}")'):
        assert phrase in text, (service, phrase)
    group = {"youtube": "youtube-access", "note": "note-access"}
    plugin, skill_name = skill.split(":", 1)
    if service in group:
        assert (HERMES / "plugins/social" / group[service] / "skills" / skill_name / "SKILL.md").is_file()
    else:
        manifest = json.loads((HERMES / "scripts/external-plugins.json").read_text())
        assert skill_name in manifest[plugin]["skills"]


def test_x_technic_keeps_x_search_first_and_names_the_account_read():
    text = flat(TECHNIC / "x-retrieval/SKILL.md")
    assert "`x_search` first" in text
    assert '`x_user_read` `view` with `handle: "@name"`' in text
    assert "There is no default account" in text and "never both for one question" in text


def test_every_technic_is_retrieval_and_never_selected_alone():
    for name in TECHNICS:
        text = flat(TECHNIC / name / "SKILL.md")
        assert "`Open for researcher`" in text and "## Coverage" in text and "## Floors here" in text, name


def test_kernel_keeps_the_people_floor():
    floors = flat(PIPELINE / "SKILL.md").split("<Floors>", 1)[1]
    for phrase in ("**People are not unmasked.**", "never tie a pseudonymous account to a legal identity",
                   "no breach or leak data, people-search or data-broker sources", "no contact with anyone"):
        assert phrase in floors, phrase


# ── Cross-file routing ─────────────────────────────────────────────────


VARIANT_SECTION = "## Add to the unit's core"
# The variant workflows of the Assistant's research tree: each carries its own one-row table.
VARIANTS = ("verify-evidence-screen", "verify-claim-check", "lookup-fact-pack")


def test_the_commissioning_technic_names_every_workflow_and_the_fact_pack_carries_its_row():
    text = flat(RESEARCH_COMMISSIONING / "SKILL.md")
    for name in WORKFLOWS:
        assert f"`{name}`" in text, name
    rows = technic_rows((workflow("lookup-fact-pack") / "SKILL.md").read_text(), VARIANT_SECTION)
    assert set(rows) == {"lookup-fact-pack"}
    assert rows["lookup-fact-pack"].startswith("lookup")


def test_the_assistant_lists_each_variant_once_in_its_own_workflow_and_no_other_technic_row():
    paths = {"technic": RESEARCH_COMMISSIONING / "SKILL.md",
             **{name: workflow(name) / "SKILL.md" for name in RESEARCH_WORKFLOW_NAMES}}
    texts = {name: path.read_text() for name, path in paths.items()}
    marked = {name: [row for row, _ in technic_cells(table_after(text, VARIANT_SECTION))]
              if VARIANT_SECTION in text else []
              for name, text in texts.items()}
    assert {name: rows for name, rows in marked.items() if rows} == {name: [name] for name in VARIANTS}
    # Nothing else in the technic or the workflows is a technic row: a variant's table is the only one.
    for name, text in texts.items():
        assert sorted(row for row, _ in technic_cells(text)) == sorted(marked[name]), name
