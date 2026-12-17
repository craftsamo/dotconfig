"""Researcher topology (a kernel, six workflows, three technics) and offline real-runtime reads, not model-selection evidence."""

import importlib.util
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from unittest.mock import Mock

import pytest
import hermes_yaml as yaml


HERMES = Path(__file__).resolve().parents[2]
PROFILE = HERMES / "profiles/researcher"
SKILLS = PROFILE / "skills"
TREE = SKILLS / "pipeline"
TECHNIC = SKILLS / "technic"
SPEC = importlib.util.spec_from_file_location(
    "researcher_validator", HERMES / "scripts/validate-profile-skills.py"
)
VALIDATOR = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(VALIDATOR)


# {workflow name: its directory under the skills root}: <mode>/<deliverable>, named <mode>-<deliverable>.
WORKFLOWS = {
    "investigate-evidence-pack": "investigate/evidence-pack",
    "compare-tradeoff-matrix": "compare/tradeoff-matrix",
    "verify-fact-check": "verify/fact-check",
    "verify-claim-check": "verify/claim-check",
    "verify-evidence-screen": "verify/evidence-screen",
    "advise-guidance": "advise/guidance",
}
MODES = ("investigate", "compare", "verify", "advise")
OPERATIONS = ("Inputs", "Plan", "Build")
TECHNICS = ("evm-evidence", "solana-evidence", "hyperliquid-evidence")
SHELVES = ("pipeline", "technic", *MODES)
KERNEL = "researcher-pipeline"
KERNEL_VERSION = "14.0.0"
DOCUMENTS = {
    "pipeline/SKILL.md", "pipeline/references/gather.md",
    *(f"{directory}/SKILL.md" for directory in WORKFLOWS.values()),
    *(f"technic/{name}/SKILL.md" for name in TECHNICS),
}
EXTENDED = ("verify-claim-check", "verify-evidence-screen")
BUILD_SECTIONS = ("### Output template", "### Verification", "### Handoff")
RECOVERY = "${HERMES_SKILL_DIR}/../../technic/<name>/SKILL.md"
KERNEL_RECOVERY = "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md"
GATHER_RECOVERY = "${HERMES_SKILL_DIR}/../../pipeline/references/gather.md"
GATHER_VIEW = 'skill_view(name="researcher-pipeline", file_path="references/gather.md")'
TECHNIC_TRIGGER = "In Build, before relying on evidence from one of these chains or venues, also require its technic:"
TECHNIC_END = "Plan uses supplied material only and reads no technic."
ROUTE_SENTENCE = ("The route, floors, output and verification below apply with the fact-check steps above; "
                  "hand off only after both verifications have run, with every unmet item in the reply's gaps.")
SCREEN_INTRO = ("The fact-check blocks below apply to a screen as \"How the fact check applies to a screen\" sets out: "
                "the claims are the items × the rubric's criteria, and the sources are the supplied files. Allowed "
                "actions bound every gathering step, the kernel's Gather included.")
PLAN_EXTENSION_SENTENCE = ("Plan settles the added inputs above, or a settled brief carries them. Its fields are "
                           "proposed in Plan like any other, and a settled brief that names this workflow still "
                           "needs the authorization Build requires.")
# The subsections an extended verify workflow adds after the fact check's Plan and Build, in order.
PLAN_EXTENSION = {"verify-claim-check": "### Claim check", "verify-evidence-screen": "### Evidence screen"}
BUILD_EXTENSION = {
    "verify-claim-check": ("### Claim check route", "### Claim check per-claim record", "### Claim check floors",
                           "### Claim check output", "### Claim check verification"),
    "verify-evidence-screen": ("### How the fact check applies to a screen", "### Evidence screen route",
                               "### Evidence screen floors", "### Evidence screen output",
                               "### Evidence screen verification"),
}
INPUTS_EXTENSION = {"verify-claim-check": "The claim check adds these inputs; Plan settles them, or a settled brief carries them:",
                    "verify-evidence-screen": "The evidence screen adds these inputs; Plan settles them, or a settled brief carries them:"}
# The read phrases every one of the six workflows' <ReadBeforeWork> blocks shares.
READ_PHRASES = (
    'skill_view(name="researcher-pipeline")', KERNEL_RECOVERY, "the full `researcher-pipeline` kernel",
    "as Researcher", "current context", "past load, preload or summary", "${HERMES_SKILL_DIR}/SKILL.md",
    RECOVERY, GATHER_VIEW, GATHER_RECOVERY, "unchanged", "read_file", "next_offset",
    "stop the affected action", "Client reading", "inherit Researcher's role",
)
RETIRED_ENTRIES = tuple(f"{stage}-{mode}" for mode in MODES for stage in ("plan", "build"))
RETIRED_PATHS = ("references/capabilities.md", "references/platforms", "technic/claim-check",
                 "technic/evidence-screen", *(f"pipeline/{mode}" for mode in MODES))
# How a caller used to name a Researcher recipe in its brief.
TECHNIC_BRIEF = r"technic: (?:<name>|claim-check|evidence-screen)"
RETIRED_TEXT = re.compile("|".join([
    *map(re.escape, RETIRED_ENTRIES), *(f"{mode}-researcher" for mode in MODES),
    r"plan-researcher", r"build-researcher", r"qa-researcher", re.escape("<stage>-<mode>"),
    r"capabilities\.md", r"references/platforms", r"technic/claim-check", r"technic/evidence-screen",
    TECHNIC_BRIEF, re.escape("references/<stage>.md"),
]))


def flat(path):
    return " ".join(Path(path).read_text().split())


def workflow_file(name, skills=SKILLS):
    return skills / WORKFLOWS[name] / "SKILL.md"


def kernel_section(tag):
    """The flattened text of the kernel's <Plan>, <Build> or another tagged section."""
    match = re.search(rf"<{tag}>(.*?)</{tag}>", (TREE / "SKILL.md").read_text(), re.S)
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


def operation_sections(name, skills=SKILLS):
    """{'Inputs': text, 'Plan': text, 'Build': text} of a workflow: each from its `## ` heading to the next."""
    text = workflow_file(name, skills).read_text()
    starts = [text.index(f"\n## {heading}\n") + 1 for heading in OPERATIONS]
    assert starts == sorted(starts)
    ends = [*starts[1:], len(text)]
    return {heading: text[start:end] for heading, start, end in zip(OPERATIONS, starts, ends)}


def subsection_opening(section, heading):
    """The flattened text that follows ``heading`` (a ``### `` line) inside ``section``."""
    return " ".join(section.split(f"\n{heading}\n", 1)[1].split())


def deliverable_parts(name):
    """Flattened (plan, build up to its output template, output template, verification) of a workflow."""
    sections = operation_sections(name)
    build = sections["Build"]
    template = build.split("### Output template", 1)[1].split("\n### Verification", 1)[0]
    checks = build.split("\n### Verification", 1)[1].split("\n### Handoff", 1)[0]
    plan, before_template = (" ".join(part.split()) for part in (sections["Plan"], build.split("### Output template", 1)[0]))
    return plan, before_template, template, " ".join(checks.split())


def researcher_prompt():
    config = yaml.safe_load((PROFILE / "config.example.yaml").read_text())
    return " ".join(config["agent"]["system_prompt"].split())


def copy_shelves(root):
    """Copy the kernel, the technics and the mode shelves of Researcher's skills into ``root``."""
    for shelf in SHELVES:
        shutil.copytree(SKILLS / shelf, root / shelf)
    return root


@pytest.fixture
def skills(tmp_path):
    """A copy of Researcher's skills root: the kernel, the technics and the mode shelves."""
    return copy_shelves(tmp_path / "skills")


def check(skills):
    """Every error the Researcher checks report for a skills root, in the order the worker runs them."""
    errors = []
    VALIDATOR.validate_researcher_kernel_shelf(skills / "pipeline", errors)
    workflows = VALIDATOR.validate_researcher_workflows(skills, errors)
    technics = {path.parent.name: path for path in sorted((skills / "technic").glob("*/SKILL.md"))}
    VALIDATOR.validate_researcher_technics(skills, technics, workflows, errors)
    VALIDATOR.validate_researcher_kernel(skills, workflows, technics, errors)
    VALIDATOR.validate_researcher_documents(skills, technics, workflows, errors)
    return errors


def update(path, data):
    body = path.read_text().split("---", 2)[2]
    path.write_text("---\n" + yaml.safe_dump(data) + "---" + body)


# ── Inventory ──────────────────────────────────────────────────────────


def test_registry_lists_the_six_workflows():
    assert VALIDATOR.RESEARCHER_WORKFLOW_DIRS == WORKFLOWS
    assert VALIDATOR.RESEARCHER_OPERATION_HEADINGS == OPERATIONS
    assert VALIDATOR.RESEARCHER_KERNEL_NAME == KERNEL
    assert VALIDATOR.RESEARCHER_KERNEL_SECTIONS == ("Workflows", "Plan", "Build")
    assert VALIDATOR.RESEARCHER_BUILD_SECTIONS == BUILD_SECTIONS
    assert VALIDATOR.RESEARCHER_KERNEL_REFERENCES == ("gather.md",)
    assert all(directory == name.replace("-", "/", 1) for name, directory in WORKFLOWS.items())
    assert VALIDATOR.researcher_workflow_destinations() == sorted(MODES)
    assert not set(MODES) & set(VALIDATOR.WORKFLOW_RESERVED_DIRS)
    shelf = VALIDATOR.researcher_shelf()
    assert shelf.part_names == ("mode", "deliverable") and shelf.category == "research"
    assert shelf.templated_technics and shelf.kernel_links_technics
    assert VALIDATOR.worker_summary("researcher", 9, 0) == "researcher=9 workflows and technics/0 learned"


def test_the_skills_hold_exactly_the_kernel_gather_the_workflows_and_the_technics():
    found = {path.relative_to(SKILLS).as_posix() for path in SKILLS.rglob("*")
             if path.is_file() and not any(part.startswith(".") or part == "learned"
                                           for part in path.relative_to(SKILLS).parts)}
    assert found == DOCUMENTS
    assert len(DOCUMENTS) == 1 + 1 + len(WORKFLOWS) + len(TECHNICS) == 11
    assert {path.parent.name for path in TECHNIC.glob("*/SKILL.md")} == set(TECHNICS)
    assert {path.name for path in TECHNIC.iterdir() if not path.name.startswith(".")} == set(TECHNICS)
    assert {path.name for path in TREE.iterdir() if not path.name.startswith(".")} == {"SKILL.md", "references"}
    assert [path.name for path in (TREE / "references").iterdir()] == ["gather.md"]
    for retired in RETIRED_PATHS:
        assert not (SKILLS / retired).exists() and not (TREE / retired).exists(), retired


def test_real_tree_passes_every_researcher_check():
    assert check(SKILLS) == []
    found = []
    assert set(VALIDATOR.validate_researcher_workflows(SKILLS, found)) == set(WORKFLOWS)
    assert found == []


def test_every_skill_carries_its_name_category_version_and_a_description():
    assert VALIDATOR.frontmatter(TREE / "SKILL.md")["name"] == KERNEL
    assert VALIDATOR.frontmatter(TREE / "SKILL.md")["version"] == KERNEL_VERSION
    for name in WORKFLOWS:
        path = workflow_file(name)
        data = VALIDATOR.frontmatter(path)
        assert data["name"] == name and data["metadata"]["hermes"]["category"] == "research"
        assert data["version"] == "1.0.0" and re.fullmatch(r"\d+\.\d+\.\d+", data["version"])
        assert data["description"].strip() and 4 <= path.read_text().find("\n---", 4) < 4000
    for name in TECHNICS:
        path = TECHNIC / name / "SKILL.md"
        data = VALIDATOR.frontmatter(path)
        assert data["name"] == name and data["metadata"]["hermes"]["category"] == "technic"
        assert "mode" not in data["metadata"]["hermes"]
        assert "never selected alone" in " ".join(data["description"].split())
        assert 4 <= path.read_text().find("\n---", 4) < 4000


def test_the_descriptions_lead_with_their_mode():
    for name in WORKFLOWS:
        description = VALIDATOR.frontmatter(workflow_file(name))["description"]
        assert description.lower().startswith(name.split("-", 1)[0]), name


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_owns_its_operations(name):
    text = workflow_file(name).read_text()
    assert VALIDATOR.section_headings(VALIDATOR.skill_text(workflow_file(name))) == [f"## {h}" for h in OPERATIONS]
    assert text.index("<ReadBeforeWork>") < text.index("\n# ")
    build = operation_sections(name)["Build"]
    positions = [build.index(f"\n{section}\n") for section in BUILD_SECTIONS]
    assert positions == sorted(positions)
    assert "Build ends, in the same turn, with the self-check against this workflow's Verification" in flat(
        workflow_file(name))
    assert "never a silent switch" in flat(workflow_file(name))
    assert "references/qa.md" not in text


def test_the_kernel_is_the_only_skill_under_pipeline_beside_gather():
    assert [path.relative_to(TREE).as_posix() for path in sorted(TREE.rglob("*")) if path.is_file()] == [
        "SKILL.md", "references/gather.md"]
    errors = []
    VALIDATOR.validate_researcher_kernel_shelf(TREE, errors)
    assert errors == []


# ── Read contract, technics and the Plan ───────────────────────────────


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_names_the_kernel_and_loads_with_its_own_name(name):
    block = read_before_work(workflow_file(name))
    for phrase in READ_PHRASES:
        assert phrase in block, phrase
    assert f'skill_view(name="{name}")' in block
    assert "Direct entry requires" in block and "card gate" not in block
    assert "every inbound caller, resume or completion turn and before a midturn workflow, stage or scope change" in block
    assert "a past load, preload or summary is not a body" in block
    assert "Selection/resume is not a new grant, budget reset or permission to replay work" in block
    assert "Never evade dedup with alternate paths or artificial ranges" in block
    assert "Plan uses supplied material only, so no gathering reference is needed there" in block
    assert "Reading strategy does not authorize searches" in block
    assert "in Build the technic of each chain or venue whose evidence the work relies on" in block
    assert "Client reading this workflow for briefing does not execute this procedure" in block
    assert [phrase for phrase in VALIDATOR.researcher_read_phrases(name, "../../pipeline/SKILL.md")
            if phrase not in block] == []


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
        paragraphs[name] = text[start:text.index(TECHNIC_END, start) + len(TECHNIC_END)]
    assert len(set(paragraphs.values())) == 1, paragraphs
    paragraph = paragraphs["verify-fact-check"]
    for technic in TECHNICS:
        assert f"`{technic}`" in paragraph
    assert f"`{RECOVERY}`" in paragraph and "following `next_offset`" in paragraph
    assert 'Load each with `skill_view(name="<name>")` unless its full body is in the current context' in paragraph


@pytest.mark.parametrize("name", WORKFLOWS)
def test_the_technic_trigger_comes_once_in_build_terms_before_inputs(name):
    text = flat(workflow_file(name))
    assert text.count(TECHNIC_TRIGGER) == 1
    assert text.index(TECHNIC_TRIGGER) < text.index("## Inputs") < text.index("## Plan") < text.index("## Build")
    assert text.index("</ReadBeforeWork>") < text.index(TECHNIC_TRIGGER)


def test_the_kernel_applies_plan_without_a_technic_and_requires_technics_in_build_only():
    plan = kernel_section("Plan")
    assert "including each unit's workflow in a sequence; Plan reads no technic." in plan
    assert not any(f"`{name}`" in plan for name in TECHNICS) and "skill_view(" not in plan
    read = kernel_section("ReadBeforeWork")
    assert ("Require the full-body kernel and the selected workflow in current context, and in Build each "
            "technic it names for evidence the work relies on, each independently,") in read
    description = " ".join(str(VALIDATOR.frontmatter(TREE / "SKILL.md")["description"]).split())
    assert "then apply Plan or Build with it, and in Build the technics it names" in description
    for name in WORKFLOWS:
        plan = " ".join(operation_sections(name)["Plan"].split())
        assert not any(f"`{technic}`" in plan for technic in TECHNICS) and "skill_view(" not in plan


def test_the_kernel_lists_links_and_routes_everything():
    root = (TREE / "SKILL.md").read_text()
    assert root.index("\n---\n", 4) < 4000
    for tag in ("Workflows", "Plan", "Build", "Technics", "ReadBeforeWork"):
        assert f"<{tag}>" in root and f"</{tag}>" in root
    assert "(references/gather.md)" in root
    table = {}
    for line in kernel_section("Workflows").split("| "):
        match = re.match(r"\[([a-z-]+)\]\(\.\./([a-z/-]+)/SKILL\.md\)", line)
        if match:
            table[match.group(1)] = match.group(2)
    assert table == WORKFLOWS
    description = " ".join(str(VALIDATOR.frontmatter(TREE / "SKILL.md")["description"]).split())
    for name, directory in WORKFLOWS.items():
        assert f"[{name}](../{directory}/SKILL.md)" in root
        assert f"(../{directory}/SKILL.md)" in kernel_section("Workflows")
        assert name in description
    technics = kernel_section("Technics")
    for name in TECHNICS:
        assert f"[`{name}`](../technic/{name}/SKILL.md)" in technics, name
    assert not any(path.name in {"plan", "build"} for path in TREE.rglob("*"))


def test_the_kernel_selects_a_workflow_by_purpose_and_never_executes_alone():
    workflows = kernel_section("Workflows")
    assert 'skill_view(name="<mode>-<deliverable>")' in workflows
    assert "Select by purpose, not by opener or label" in workflows
    assert "A purpose that fits two of these is two ordered units, one workflow each" in workflows
    assert "a stage change is not a new grant" in workflows
    assert "Never execute or deliver from the kernel alone" in kernel_section("ReadBeforeWork")
    technics = kernel_section("Technics")
    assert "never replaces the workflow's procedure, the stages, these floors or the release rules" in technics
    assert "is not the caller's release" in technics


def test_retired_entries_references_and_technics_are_gone():
    for path in [*SKILLS.rglob("*.md"), PROFILE / "config.example.yaml", PROFILE / "profile.yaml"]:
        assert not RETIRED_TEXT.search(path.read_text()), (path, RETIRED_TEXT.search(path.read_text()))
    assert not any((TREE / mode).exists() for mode in MODES)
    for gone in ("claim-check", "evidence-screen", ".gitkeep"):
        assert not (TECHNIC / gone).exists()


# ── Prompt, profile and tool surface ───────────────────────────────────


def test_profile_selection_contract_and_unchanged_tool_surface():
    config = yaml.safe_load((PROFILE / "config.example.yaml").read_text())
    prompt = researcher_prompt()
    assert "first message is the brief" not in prompt.lower()
    assert "Purpose alone is not execution authority" in prompt
    for name in WORKFLOWS:
        assert name in prompt
    for phrase in (
        "Every inbound turn/completion, and before any mid-turn workflow, stage or scope change: select the "
        "workflow for what the client should receive",
        "from the available skill index, and its current Plan / Build stage",
        "Before every stage, require the full researcher-pipeline kernel, whose <Plan> and <Build> sections own "
        "the stage mechanics, and the selected workflow, and in Build each technic it names for evidence the work "
        "relies on: use skill_view for each missing body",
        "direct entry still requires the kernel first",
        "load references/gather.md the same way when the workflow calls for it in Build",
        "Each workflow owns its deliverable's inputs and what Plan and Build mean for it; a technic never replaces "
        "the workflow and is never selected alone",
        "read_file", "next_offset", "stop the affected action", "A selection change is not a new grant",
        "Never evade dedup with alternate paths or artificial ranges",
        "artifact-vs-brief quality verdicts", "<Plan>", "<Build>",
    ):
        assert phrase in prompt, phrase
    for gone in ("plan-researcher", "build-researcher", "qa-researcher", "card gate", "Workflow v5",
                 *(f"{mode}-researcher" for mode in MODES), "references/<stage>.md", "<stage>-<mode>",
                 "references/capabilities.md", "never replaces the mode", *RETIRED_ENTRIES):
        assert gone not in prompt
    for token in ("every", "turn", "completion", "mid", "workflow", "stage", "read_file",
                  "next_offset", "stop", "scope", "budget"):
        assert token in prompt.lower()
    assert "the read-only evm and solana tools for on-chain evidence" in prompt
    assert "terminal" not in config["toolsets"]
    assert set(config["toolsets"]) == {"file", "web", "vision", "video", "audio_analyze", "skills", "memory",
                                       "delegation", "evm_access", "solana_access", "hyperliquid_access",
                                       "stripe_access"}
    assert {"evm-access", "solana-access", "hyperliquid-access", "stripe-access",
            "audio-analyze"} <= set(config["plugins"]["enabled"])
    cf_settings = config["plugins"]["entries"]["cloudflare-tools"]["settings"]
    assert cf_settings["read_only"] is True
    assert cf_settings["require_plugins"] == ["cloudflare-tools-guard"]
    for platform in ("cli", "a2a"):
        assert set(config["platform_toolsets"][platform]) == set(config["toolsets"]) | {"no_mcp", "connections"}
    assert config["platform_toolsets"]["telegram"] == []
    assert config["platform_toolsets"]["discord"] == []
    assert not config.get("a2a_agents")


def test_profile_description_names_the_six_workflows():
    description = " ".join(yaml.safe_load((PROFILE / "profile.yaml").read_text())["description"].split())
    for name in WORKFLOWS:
        assert name in description, name
    assert "Six workflows" in description
    for retired in ("investigate / compare / verify / advise units", *RETIRED_ENTRIES):
        assert retired not in description


@pytest.mark.parametrize("caller", ("marketer",))
def test_primary_relays_acceptance_baseline_without_transferring_handle(caller):
    root = HERMES / "profiles" / caller
    source = (root / "skills/pipeline/SKILL.md").read_text()
    text = " ".join(source.split())
    for field in ("questions", "done criteria", "source policy", "budget", "approved changes",
                  "explicitly none when unchanged", "conclusions", "consuming primary"):
        assert field in text
    assert "handle" in text
    assert "Assistant's handle" in text or "handle stays yours" in text


def test_creator_advisor_reaches_only_researcher_and_searcher_for_evidence():
    root = HERMES / "profiles/creator"
    config = yaml.safe_load((root / "config.example.yaml").read_text())
    assert config["specialist_call"]["resident_targets"] == ["researcher", "searcher"]
    assert set(config["a2a_agents"]) == {"researcher"}
    text = " ".join(config["agent"]["system_prompt"].split())
    for phrase in ("only for researcher and searcher", "purpose, consumer, constraints and budget",
                   "evidence, not a decision", "never retry an unknown result",
                   "Searcher retrieves sourced links"):
        assert phrase in text
    kernel = " ".join((root / "skills/pipeline/SKILL.md").read_text().split())
    assert "`specialist_call` reaches Researcher" in kernel and "and Searcher, for references" in kernel


@pytest.mark.parametrize("profile", ("creator", "marketer"))
def test_breadth_goes_from_the_client_to_searcher(profile):
    pipeline = flat(HERMES / "profiles" / profile / "skills/pipeline/SKILL.md")
    assert "When Researcher reports that a question needs breadth, release that retrieval to Searcher" in pipeline
    gather = flat(TREE / "references/gather.md")
    assert "releases to Searcher directly" in gather
    assert "the advisor client (creator, marketer or another)" in gather
    searcher = flat(HERMES / "profiles/searcher/skills/pipeline/SKILL.md")
    assert "the Assistant, Creator, Marketer or another advisor profile, whichever opened the conversation" in searcher
    prompt = " ".join(yaml.safe_load((HERMES / "profiles/searcher/config.example.yaml").read_text())
                      ["agent"]["system_prompt"].split())
    assert "client (the Assistant, Creator, Marketer or another advisor profile)" in prompt
    if profile == "marketer":
        assert "within your existing grant" in pipeline and "never self-approved" in pipeline
    else:
        assert "only within the budget the Assistant granted" in pipeline
    assert "coverage statement" in pipeline and "no inquiry endpoint" in pipeline


def test_searcher_workflow_names_stay_in_sync_where_copied():
    names = set(VALIDATOR.SEARCHER_WORKFLOW_DIRS)
    gather = flat(TREE / "references/gather.md")
    listed = re.search(r"Searcher's workflow \(([^)]*)\)", gather).group(1)
    copied = set(re.findall(r"`([a-z0-9-]+)`", listed))
    assert copied and copied <= names
    marketer = (HERMES / "profiles/marketer/skills/pipeline/SKILL.md").read_text()
    searcher_bullet = " ".join(marketer.split("- Searcher:", 1)[1].split("\n- ", 1)[0].split())
    assert {name for name in names if f"`{name}`" in searcher_bullet} == copied
    # The default lookup needs no naming: a caller names a workflow only when its purpose fixes one.
    assert names - copied == {"lookup-answer"}


# ── Mutation rejection: worker wiring and Git ownership ────────────────


@pytest.fixture
def worker(tmp_path, monkeypatch):
    """The Researcher worker over a copy of its skills; Git ownership and plugin checks are mocks."""
    root = tmp_path / "hermes"
    skills = copy_shelves(root / "profiles/researcher/skills")
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", root)
    # Learned skills live in the profile HOME, beside the links into the tree.
    home = tmp_path / ".hermes"
    monkeypatch.setattr(VALIDATOR, "HERMES_HOME_ROOT", home)
    monkeypatch.setattr(VALIDATOR, "PRIVATE_OVERLAY", tmp_path / "private")
    seen = []
    boundary = Mock(side_effect=lambda managed, *args: seen.extend(managed))
    plugins = Mock()
    monkeypatch.setattr(VALIDATOR, "validate_git_boundary", boundary)
    monkeypatch.setattr(VALIDATOR, "validate_plugin_enabled", plugins)
    return skills, home / "profiles/researcher/skills/learned", seen, boundary, plugins


def test_worker_counts_workflows_and_technics_and_wires_the_checks(worker):
    skills, _, seen, boundary, plugins = worker
    errors = []
    assert VALIDATOR.validate_worker("researcher", errors) == (len(WORKFLOWS) + len(TECHNICS), 0) == (9, 0)
    assert errors == []
    boundary.assert_called_once()
    plugins.assert_called_once()
    assert {skills / "pipeline", skills / "technic", *(skills / mode for mode in MODES)} <= set(seen)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_worker_detects_a_learned_collision(worker, name):
    _, learned, *_ = worker
    duplicate = learned / name / "SKILL.md"
    duplicate.parent.mkdir(parents=True)
    duplicate.write_text(f"---\nname: {name}\ndescription: Collision\n---\n")
    errors = []
    VALIDATOR.validate_worker("researcher", errors)
    assert f"duplicate researcher skill name: {name}" in errors


def test_worker_detects_a_technic_named_like_a_workflow(worker):
    skills, *_ = worker
    technic = skills / "technic/verify-fact-check/SKILL.md"
    technic.parent.mkdir()
    technic.write_text("---\nname: verify-fact-check\ndescription: Collision\nmetadata:\n  hermes:\n    category: technic\n---\n")
    errors = []
    VALIDATOR.validate_worker("researcher", errors)
    assert "duplicate researcher skill name: verify-fact-check" in errors


def test_worker_checks_the_technic_category(worker):
    skills, *_ = worker
    path = skills / "technic/evm-evidence/SKILL.md"
    path.write_text(path.read_text().replace("category: technic", "category: research"))
    errors = []
    VALIDATOR.validate_worker("researcher", errors)
    assert f"metadata.hermes.category must be technic: {path}" in errors


def test_worker_checks_unlisted_skills(worker):
    skills, *_ = worker
    stray = skills / "verify/extra/SKILL.md"
    stray.parent.mkdir()
    stray.write_text("---\nname: extra\n---\n")
    errors = []
    VALIDATOR.validate_worker("researcher", errors)
    assert f"unexpected researcher workflow skill: {stray}" in errors
    assert f"unexpected skill root: {stray}" in errors


@pytest.mark.parametrize("location", ("verify/plan", "build-advise", "investigate/build"))
def test_worker_refuses_a_retired_entry_under_pipeline(worker, location):
    skills, *_ = worker
    retired = skills / "pipeline" / location / "SKILL.md"
    retired.parent.mkdir(parents=True)
    retired.write_text(f"---\nname: {location.replace('/', '-')}\n---\n")
    errors = []
    VALIDATOR.validate_worker("researcher", errors)
    assert any("retired Researcher entry under pipeline/" in error and str(retired) in error for error in errors)
    assert f"unexpected skill root: {retired}" in errors


def test_strict_git_sees_every_researcher_destination(tmp_path, monkeypatch):
    hermes = tmp_path / "hermes"
    skills = copy_shelves(hermes / "profiles/researcher/skills")
    monkeypatch.setattr(VALIDATOR, "REPO_ROOT", tmp_path)
    monkeypatch.setattr(VALIDATOR, "HERMES_ROOT", hermes)
    monkeypatch.setattr(VALIDATOR, "ASSISTANT_SKILLS", hermes / "profiles/assistant/skills")
    subprocess.run(["git", "init", "-q"], cwd=tmp_path, check=True)
    tracked = [workflow_file(name, skills).relative_to(tmp_path).as_posix() for name in WORKFLOWS]
    assert set(tracked) <= set(VALIDATOR.untracked_managed_files())
    managed = [(skills / path).relative_to(tmp_path).as_posix() for path in DOCUMENTS]
    assert set(managed) <= set(VALIDATOR.untracked_managed_files())
    subprocess.run(["git", "add", "--", *tracked], cwd=tmp_path, check=True)
    assert not set(tracked) & set(VALIDATOR.untracked_managed_files())
    assert set(managed) - set(tracked) <= set(VALIDATOR.untracked_managed_files())


# ── Mutation rejection: the workflow checks ────────────────────────────


@pytest.mark.parametrize("name", WORKFLOWS)
def test_missing_workflow_fails(skills, name):
    path = workflow_file(name, skills)
    path.unlink()
    assert f"missing researcher workflow skill: {path}" in check(skills)


@pytest.mark.parametrize("token", READ_PHRASES)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_cannot_drop_dependency_or_recovery(skills, name, token):
    path = workflow_file(name, skills)
    path.write_text(drop(path.read_text(), token))
    assert f"researcher ReadBeforeWork missing {token}: {path}" in check(skills)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_cannot_drop_its_own_name_from_the_load(skills, name):
    path = workflow_file(name, skills)
    token = f'skill_view(name="{name}")'
    path.write_text(drop(path.read_text(), token))
    assert f"researcher ReadBeforeWork missing {token}: {path}" in check(skills)


@pytest.mark.parametrize("old, new", (
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../SKILL.md"),
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../pipeline/other.md"),
    (KERNEL_RECOVERY, "${HERMES_SKILL_DIR}/../../../pipeline/SKILL.md"),
    (GATHER_RECOVERY, "${HERMES_SKILL_DIR}/../../references/gather.md"),
    ("<ReadBeforeWork>", "<Notes>"),
    ("</ReadBeforeWork>", "</Notes>"),
))
def test_workflow_read_contract_shape_is_checked(skills, old, new):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text().replace(old, new))
    assert any("ReadBeforeWork missing" in error for error in check(skills))


def test_workflow_metadata_is_validated(skills):
    path = workflow_file("verify-fact-check", skills)
    data = VALIDATOR.frontmatter(path)
    data.update(name="alternate-check", description=" ", version="")
    data["metadata"]["hermes"]["category"] = "technic"
    update(path, data)
    errors = check(skills)
    assert any("frontmatter name must be verify-fact-check" in error for error in errors)
    assert any("metadata.hermes.category must be research" in error for error in errors)
    assert f"researcher workflow must carry a description: {path}" in errors
    assert "researcher workflow needs a version: verify-fact-check" in errors


@pytest.mark.parametrize("name", WORKFLOWS)
def test_frontmatter_must_fit_runtime_prefix(skills, name):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace("author: CraftSamo", "padding: " + "x" * 4000 + "\nauthor: CraftSamo"))
    assert f"researcher frontmatter exceeds discovery prefix: {path}" in check(skills)


@pytest.mark.parametrize("name", TECHNICS)
def test_technic_frontmatter_must_fit_runtime_prefix(skills, name):
    path = skills / "technic" / name / "SKILL.md"
    path.write_text(path.read_text().replace("author: CraftSamo", "padding: " + "x" * 4000 + "\nauthor: CraftSamo"))
    assert f"researcher frontmatter exceeds discovery prefix: {path}" in check(skills)


@pytest.mark.parametrize("section", BUILD_SECTIONS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_build_must_keep_its_report_sections(skills, name, section):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(f"\n{section}\n", "\n### Removed\n"))
    assert f"researcher workflow missing {section}: {name}" in check(skills)


@pytest.mark.parametrize("technic", TECHNICS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_plan_reads_supplied_material_only(skills, name, technic):
    path = workflow_file(name, skills)
    plan = operation_sections(name)["Plan"]
    path.write_text(path.read_text().replace(plan, plan + f"\nRead `{technic}` first.\n"))
    assert f"researcher workflow Plan reads supplied material only: {name} names {technic}" in check(skills)


@pytest.mark.parametrize("technic", TECHNICS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_plan_may_not_load_a_technic_either(skills, name, technic):
    path = workflow_file(name, skills)
    plan = operation_sections(name)["Plan"]
    path.write_text(path.read_text().replace(plan, plan + f'\nLoad skill_view(name="{technic}") first.\n'))
    assert f"researcher workflow Plan reads supplied material only: {name} names {technic}" in check(skills)


GATHER_LOADS = (
    "Read references/gather.md first.",
    f"Load {GATHER_VIEW} first.",
    "See [Gather](../../pipeline/references/gather.md).",
    "Read `${HERMES_SKILL_DIR}/../../pipeline/references/gather.md` first.",
)


@pytest.mark.parametrize("load", GATHER_LOADS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_plan_does_not_load_gather(skills, name, load):
    path = workflow_file(name, skills)
    plan = operation_sections(name)["Plan"]
    path.write_text(path.read_text().replace(plan, plan + f"\n{load}\n"))
    assert f"researcher workflow Plan reads supplied material only: {name} loads Gather" in check(skills)


@pytest.mark.parametrize("load", GATHER_LOADS)
@pytest.mark.parametrize("name", EXTENDED)
def test_a_plan_subsection_does_not_load_gather(skills, name, load):
    path = workflow_file(name, skills)
    heading = f"\n{PLAN_EXTENSION[name]}\n"
    text = path.read_text()
    assert text.count(heading) == 1
    path.write_text(text.replace(heading, f"{heading}\n{load}\n"))
    assert f"researcher workflow Plan reads supplied material only: {name} loads Gather" in check(skills)


def test_the_bare_word_gather_and_a_load_in_build_are_not_refused(skills):
    path = workflow_file("verify-fact-check", skills)
    plan = operation_sections("verify-fact-check")["Plan"]
    path.write_text(path.read_text().replace(plan, plan + "\nGather nothing here; the kernel's Gather is for Build.\n"))
    assert check(skills) == []
    build = operation_sections("verify-fact-check")["Build"]
    path.write_text(path.read_text().replace(build, build + f"\nLoad {GATHER_VIEW} when gathering.\n"))
    assert check(skills) == []


def test_no_real_workflow_plan_names_the_gather_path():
    for name in WORKFLOWS:
        assert "references/gather.md" not in operation_sections(name)["Plan"], name


@pytest.mark.parametrize("relative", (
    "verify/extra/SKILL.md", "investigate/other/SKILL.md", "advise/guidance/extra/SKILL.md", "deep/dive/SKILL.md",
    "compare/SKILL.md", "verify/claim-check/nested/SKILL.md",
))
def test_unlisted_skill_under_a_shelf_is_refused(skills, relative):
    stray = skills / relative
    stray.parent.mkdir(parents=True, exist_ok=True)
    stray.write_text("---\nname: stray\n---\n")
    assert f"unexpected researcher workflow skill: {stray}" in check(skills)


@pytest.mark.parametrize("shelf", ("technic", "learned", ".hidden"))
def test_skills_on_the_reserved_shelves_are_not_workflows(skills, shelf):
    stray = skills / shelf / "extra/SKILL.md"
    stray.parent.mkdir(parents=True)
    stray.write_text("---\nname: extra\n---\n")
    assert not any("unexpected researcher workflow skill" in error for error in check(skills))


@pytest.mark.parametrize("directory, expected", (
    ("verify/fact", "name must be verify-fact"),
    ("verify", "path must be <mode>/<deliverable>"),
    ("verify/fact-check/extra", "path must be <mode>/<deliverable>"),
    ("pipeline/fact-check", "path must be <mode>/<deliverable>"),
    ("technic/fact-check", "path must be <mode>/<deliverable>"),
    ("learned/fact-check", "path must be <mode>/<deliverable>"),
    ("Verify/fact-check", "path must be <mode>/<deliverable>"),
    ("", "path must be <mode>/<deliverable>"),
    (".", "path must be <mode>/<deliverable>"),
))
def test_workflow_name_and_path_must_agree(skills, monkeypatch, directory, expected):
    monkeypatch.setattr(VALIDATOR, "RESEARCHER_WORKFLOW_DIRS", {"verify-fact-check": directory})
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
    path = workflow_file("compare-tradeoff-matrix", skills)
    path.write_text(path.read_text() + f"\n## {heading}\n\nAgain.\n")
    assert any(f"exactly one ## {heading} heading, found 2" in error for error in check(skills))


@pytest.mark.parametrize("name", WORKFLOWS)
def test_out_of_order_operation_headings_are_refused(skills, name):
    path = workflow_file(name, skills)
    text = path.read_text()
    path.write_text(text.replace("\n## Plan\n", "\n## Tmp\n").replace("\n## Build\n", "\n## Plan\n")
                    .replace("\n## Tmp\n", "\n## Build\n"))
    errors = check(skills)
    assert any("headings must run ## Inputs → ## Plan → ## Build" in error for error in errors)
    assert not any("exactly one" in error for error in errors)


@pytest.mark.parametrize("heading", OPERATIONS)
@pytest.mark.parametrize("suffix", (" (`plan-verify`)", " (Plan)", "(x)"))
def test_operation_heading_with_a_parenthesized_suffix_is_refused(skills, heading, suffix):
    errors = heading_errors(skills, "verify-claim-check", f"\n## {heading}\n", f"\n## {heading}{suffix}\n")
    assert any(f"heading must be plain ## {heading}" in error for error in errors)


@pytest.mark.parametrize("case", ("## plan", "Plan", "# Plan", "### Plan"))
def test_operation_heading_must_be_the_second_level_one(skills, case):
    errors = heading_errors(skills, "verify-fact-check", "\n## Plan\n", f"\n{case}\n")
    assert any("exactly one ## Plan heading, found 0" in error for error in errors)


@pytest.mark.parametrize("opening, closing", (("```text", "```"), ("~~~", "~~~"), ("````md", "````")))
def test_a_heading_inside_a_code_fence_is_not_read(skills, opening, closing):
    errors = heading_errors(skills, "verify-fact-check", "\n## Build\n", f"\n{opening}\n## Build\n{closing}\n")
    assert any("exactly one ## Build heading, found 0" in error for error in errors)
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + f"\n{opening}\n## Plan\n## Extra\n{closing}\n")
    assert not any("exactly one ## Plan" in error for error in check(skills))


def test_a_heading_inside_a_comment_is_not_read(skills):
    errors = heading_errors(skills, "verify-fact-check", "\n## Build\n", "\n<!--\n## Build\n-->\n")
    assert any("exactly one ## Build heading, found 0" in error for error in errors)


def test_the_output_templates_do_not_count_as_headings():
    for name in ("compare-tradeoff-matrix", "verify-fact-check", "advise-guidance"):
        text = VALIDATOR.skill_text(workflow_file(name))
        assert any(line.startswith("## ") for block in text.split("```")[1::2] for line in block.splitlines())
        assert VALIDATOR.section_headings(text) == [f"## {heading}" for heading in OPERATIONS]


# ── Mutation rejection: the kernel and its shelf ───────────────────────


@pytest.mark.parametrize("tag", VALIDATOR.RESEARCHER_KERNEL_SECTIONS)
def test_kernel_must_own_its_sections(skills, tag):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace(f"</{tag}>", ""))
    assert f"researcher kernel must own the <{tag}> section" in check(skills)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_kernel_must_route_every_workflow(skills, name):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace(f"(../{WORKFLOWS[name]}/SKILL.md)", ""))
    assert f"researcher kernel does not route {name}" in check(skills)


def test_kernel_must_link_gather(skills):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace("(references/gather.md)", ""))
    assert "researcher kernel does not link reference: gather.md" in check(skills)


@pytest.mark.parametrize("name", TECHNICS)
def test_kernel_must_link_every_technic(skills, name):
    root = skills / "pipeline/SKILL.md"
    root.write_text(root.read_text().replace(f"(../technic/{name}/SKILL.md)", ""))
    assert f"researcher kernel does not link technic: {name}" in check(skills)


@pytest.mark.parametrize("relative", (
    "references/lookup.md", "references/capabilities.md", "references/platforms/evm.md", "notes.txt",
    "scripts/probe.sh", "tests/fixture.md", "references/gather.md.bak",
))
def test_kernel_shelf_refuses_another_document(skills, relative):
    path = skills / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("# Not an authorized instruction\n")
    assert f"unexpected researcher document: {relative}" in check(skills)


def test_kernel_shelf_requires_gather(skills):
    (skills / "pipeline/references/gather.md").unlink()
    assert "missing researcher document: references/gather.md" in check(skills)


@pytest.mark.parametrize("relative", (
    "tests/fixture/SKILL.md", "fourth/plan/SKILL.md", "verify/plan/SKILL.md", "verify/build/SKILL.md",
    "plan-verify/SKILL.md", "build-investigate/SKILL.md", "qa-researcher/SKILL.md", "verify-researcher/SKILL.md",
    "references/platforms/SKILL.md", ".editor/SKILL.md",
))
def test_kernel_shelf_refuses_a_retired_entry(skills, relative):
    path = skills / "pipeline" / relative
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("---\nname: retired\n---\n")
    assert any("retired Researcher entry under pipeline/" in error and str(path) in error for error in check(skills))


def test_incidental_dotfiles_do_not_change_topology(skills):
    for relative in (".DS_Store", ".editor/state", ".SKILL.md.swp", "references/.gather.md.swp"):
        path = skills / "pipeline" / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("Editor metadata\n")
    assert check(skills) == []


@pytest.mark.parametrize("where", ("hidden", "references/hidden", "references/gather-link"))
def test_nested_symlink_cannot_hide_instructions_under_pipeline(skills, where):
    (skills / "pipeline" / where).symlink_to(skills / "verify", target_is_directory=True)
    assert any(f"researcher pipeline must not contain symlinks: {skills / 'pipeline' / where}" == error
               for error in check(skills))


def test_a_symlinked_pipeline_is_refused(skills, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    shutil.move(skills / "pipeline", elsewhere)
    (skills / "pipeline").symlink_to(elsewhere, target_is_directory=True)
    assert f"researcher pipeline must not be a symlink: {skills / 'pipeline'}" in check(skills)


@pytest.mark.parametrize("where", ("investigate/evidence-pack", "verify/fact-check/deep", "compare", "verify/claim-check",
                                   "advise/guidance", "technic", "technic/evm-evidence"))
def test_nested_symlink_in_a_workflow_or_technic_is_refused(skills, where):
    (skills / where).mkdir(parents=True, exist_ok=True)
    link = skills / where / "hidden"
    link.symlink_to(skills / "pipeline", target_is_directory=True)
    shelf = Path(where).parts[0]
    assert f"researcher {shelf} shelf must not contain symlinks: {link}" in check(skills)


@pytest.mark.parametrize("shelf", ("investigate", "compare", "verify", "advise", "technic"))
def test_a_symlinked_shelf_is_refused(skills, shelf, tmp_path):
    elsewhere = tmp_path / "elsewhere"
    shutil.move(skills / shelf, elsewhere)
    (skills / shelf).symlink_to(elsewhere, target_is_directory=True)
    assert f"researcher {shelf} shelf must not be a symlink: {skills / shelf}" in check(skills)


@pytest.mark.parametrize("relative", ("pipeline/SKILL.md", "pipeline/references/gather.md",
                                      *(f"{directory}/SKILL.md" for directory in WORKFLOWS.values()),
                                      *(f"technic/{name}/SKILL.md" for name in TECHNICS)))
def test_goal_mode_cannot_return(skills, relative):
    path = skills / relative
    path.write_text(path.read_text() + "\nEach judge turn is one hop under goal_mode.\n")
    assert f"researcher has no goal_mode loop: {path}" in check(skills)


@pytest.mark.parametrize("link, expected", (
    ("missing.md", "broken researcher link"),
    ("../../../outside.md", "researcher link escapes the skills root"),
))
@pytest.mark.parametrize("relative", ("pipeline/SKILL.md", "pipeline/references/gather.md", "verify/fact-check/SKILL.md",
                                      "technic/evm-evidence/SKILL.md"))
def test_links_are_contained_and_real(skills, relative, link, expected):
    path = skills / relative
    path.write_text(path.read_text() + f"\n[bad]({link})\n")
    assert any(expected in error for error in check(skills))


def test_gather_is_a_reference_and_declares_no_skill_name(skills):
    path = skills / "pipeline/references/gather.md"
    path.write_text("---\nname: hidden-gather\n---\n" + path.read_text())
    assert f"researcher reference must not declare a skill name: {path}" in check(skills)


# ── Mutation rejection: the technics ───────────────────────────────────


@pytest.mark.parametrize("description", (" ", None))
def test_technic_must_carry_a_description(skills, description):
    path = skills / "technic/evm-evidence/SKILL.md"
    data = VALIDATOR.frontmatter(path)
    data["description"] = description
    update(path, data)
    assert f"researcher technic must carry a description: {path}" in check(skills)


def test_technic_named_by_no_workflow_is_refused(skills):
    for name in WORKFLOWS:
        path = workflow_file(name, skills)
        path.write_text(path.read_text().replace("EVM `evm-evidence`,", "EVM, the evm technic,"))
    errors = check(skills)
    assert f"researcher technic is named by no workflow: evm-evidence: {skills / 'technic/evm-evidence/SKILL.md'}" in errors
    for name in WORKFLOWS:
        assert f"researcher workflow {name} does not name the technic evm-evidence: {workflow_file(name, skills)}" in errors


@pytest.mark.parametrize("technic", TECHNICS)
@pytest.mark.parametrize("name", WORKFLOWS)
def test_every_workflow_must_name_every_technic(skills, name, technic):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(f"`{technic}`", "a technic"))
    assert check(skills) == [f"researcher workflow {name} does not name the technic {technic}: {path}"]


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_must_name_the_technic_file(skills, name):
    path = workflow_file(name, skills)
    path.write_text(path.read_text().replace(RECOVERY, "the technic's file"))
    assert f"researcher workflow {name} must name the technic file {RECOVERY}: {path}" in check(skills)


@pytest.mark.parametrize("name", WORKFLOWS)
def test_workflow_must_recover_the_technic_file_with_read_file(skills, name):
    path = workflow_file(name, skills)
    text = path.read_text()
    assert "recover it with\n`read_file` on" in text
    path.write_text(text.replace("recover it with\n`read_file` on", "recover it by\nreading"))
    assert f"researcher workflow {name} must recover the technic file with read_file {RECOVERY}: {path}" in check(skills)


@pytest.mark.parametrize("suffix", (".bak", "x"))
def test_technic_recovery_path_must_be_the_whole_path(skills, suffix):
    path = workflow_file("advise-guidance", skills)
    path.write_text(path.read_text().replace(RECOVERY, RECOVERY + suffix))
    assert any(f"must name the technic file {RECOVERY}" in error for error in check(skills))


@pytest.mark.parametrize("technic", TECHNICS)
def test_a_named_technic_that_does_not_exist_is_refused(skills, technic):
    shutil.rmtree(skills / "technic" / technic)
    errors = check(skills)
    for name in WORKFLOWS:
        assert f"researcher workflow {name} names a missing technic: {technic}: {workflow_file(name, skills)}" in errors


def test_a_technic_named_that_is_not_a_discovered_one_is_refused(skills):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + "\nAlso require `bitcoin-evidence`.\n")
    assert check(skills) == [f"researcher workflow verify-fact-check names a missing technic: bitcoin-evidence: {path}"]


def test_a_technic_named_only_in_a_comment_is_not_a_missing_one(skills):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + "\n<!-- `ghost-evidence` -->\n")
    assert check(skills) == []


def test_workflow_naming_an_unknown_skill_is_refused(skills):
    path = workflow_file("advise-guidance", skills)
    path.write_text(path.read_text() + '\nAlso load skill_view(name="no-such-skill").\n')
    assert check(skills) == [f"researcher workflow advise-guidance names an unknown skill: no-such-skill: {path}"]


@pytest.mark.parametrize("retired", RETIRED_ENTRIES)
def test_workflow_may_no_longer_name_a_retired_entry(skills, retired):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + f'\nLoad skill_view(name="{retired}").\n')
    assert check(skills) == [f"researcher workflow verify-fact-check names an unknown skill: {retired}: {path}"]


@pytest.mark.parametrize("retired", ("claim-check", "evidence-screen"))
def test_the_retired_technics_are_unknown_skills(skills, retired):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + f'\nLoad skill_view(name="{retired}").\n')
    assert check(skills) == [f"researcher workflow verify-fact-check names an unknown skill: {retired}: {path}"]


def test_workflow_may_name_the_kernel_a_workflow_a_technic_and_a_plugin_skill(skills):
    path = workflow_file("verify-fact-check", skills)
    path.write_text(path.read_text() + (
        '\nLoad skill_view(name="researcher-pipeline"), skill_view(name="verify-claim-check"), '
        'skill_view(name="evm-evidence") and skill_view(name="evm-access:read").\n'
    ))
    assert check(skills) == []


# ── Equality: the fact check and its two extensions ────────────────────


@pytest.mark.parametrize("name", EXTENDED)
@pytest.mark.parametrize("operation", OPERATIONS)
def test_extended_verify_workflows_carry_the_fact_check_blocks_word_for_word(name, operation):
    fact = operation_sections("verify-fact-check")[operation].rstrip()
    section = operation_sections(name)[operation]
    assert fact and fact in section
    assert section.startswith(fact)
    assert section.rstrip() != fact


@pytest.mark.parametrize("name", EXTENDED)
def test_extended_verify_workflows_add_their_own_subsections_after_the_fact_check(name):
    sections = operation_sections(name)
    assert INPUTS_EXTENSION[name] in " ".join(sections["Inputs"].split())
    assert subsection_opening(sections["Plan"], PLAN_EXTENSION[name]).startswith(PLAN_EXTENSION_SENTENCE)
    build = sections["Build"]
    assert tuple(re.findall(r"^### .*$", build.split("\n### Handoff\n", 1)[1], re.M)) == BUILD_EXTENSION[name]
    route = next(heading for heading in BUILD_EXTENSION[name] if heading.endswith(" route"))
    assert subsection_opening(build, route).startswith(ROUTE_SENTENCE)
    if name == "verify-evidence-screen":
        assert subsection_opening(build, BUILD_EXTENSION[name][0]).startswith(
            "Every fact-check obligation holds; this is what each one means for a screen:")
    assert re.findall(r"^### Output.*$", build, re.M) == ["### Output template"]


def test_the_evidence_screen_intro_comes_once_before_inputs():
    text = flat(workflow_file("verify-evidence-screen"))
    assert text.count(SCREEN_INTRO) == 1
    assert text.index("with the evidence that puts it there.") < text.index(SCREEN_INTRO) < text.index("## Inputs")
    assert text.index(SCREEN_INTRO) < text.index(TECHNIC_TRIGGER)
    for name in WORKFLOWS.keys() - {"verify-evidence-screen"}:
        assert "Allowed actions bound every gathering step" not in flat(workflow_file(name))


def test_the_fact_check_alone_has_no_extension():
    build = operation_sections("verify-fact-check")["Build"]
    assert build.rstrip().endswith("never a silent switch.")
    assert "### Claim check" not in build and "### Evidence screen" not in build
    assert tuple(re.findall(r"^### .*$", operation_sections("verify-fact-check")["Plan"], re.M)) == ()


def test_the_other_workflows_do_not_share_the_fact_checks_blocks():
    fact = operation_sections("verify-fact-check")
    for name in ("investigate-evidence-pack", "compare-tradeoff-matrix", "advise-guidance"):
        for operation in OPERATIONS:
            assert operation_sections(name)[operation] != fact[operation]
            assert fact[operation].rstrip() not in operation_sections(name)[operation]


# ── Declared contracts ─────────────────────────────────────────────────


def test_declared_agreement_and_continuity_contract():
    """Instruction assertions, not evidence of actual model routing or approval behavior."""
    kernel = flat(TREE / "SKILL.md")
    plan, build = kernel_section("Plan"), kernel_section("Build")
    for phrase in ("purpose, consumer, constraints and budget", "Plan needs client agreement before Build",
                   "never self-release", "already explicitly authorized for execution may go straight to Build",
                   "transport kind or workflow selection alone are not authorization",
                   "do not demand human approval for every lookup", "Human-only permissions remain separate",
                   "Multiple own-role units are allowed", "never decompose the whole production",
                   "no outbound peers", "reset budget", "replay completed work",
                   "two stages belong to one unit, not separate units",
                   "ends by self-checking the result against the workflow's Verification before the reply"):
        assert phrase in kernel, phrase
    for gone in ("card gate", "register cards", "Cards are refused"):
        assert gone not in kernel
    for phrase in ("supplied materials only", "bounded preliminary Build", "wait for agreement before gathering",
                   "return to revise", "short approval advances this retained Plan"):
        assert phrase in plan, phrase
    for phrase in ("explicitly authorized settled brief", "Fields and transport kind alone are not authorization",
                   "consumed/remaining budget", "scope and remaining budget"):
        assert phrase in build, phrase
    for phrase in ("newly invented rubric or numeric self-score", "final domain decision or acceptance",
                   "narrow correction", "agreed scope and remaining budget", "Plan for agreement",
                   "Review: required", "wait", "After a preliminary Build"):
        assert phrase in build, phrase
    assert "**Self-check.**" in build and "as Build's last step" in build
    assert not (TREE / "references/qa.md").exists()
    for name in sorted(WORKFLOWS):
        text = flat(workflow_file(name))
        assert "not a new grant" in text
        assert "budget reset or permission to replay work" in text
        assert "Direct entry requires" in text
        assert "every inbound caller, resume or completion turn" in text
        assert "midturn workflow, stage or scope change" in text
        assert "unchanged without the earlier body" in text
        assert "next_offset" in text and "stop the affected action" in text
        assert "Never evade dedup with alternate paths or artificial ranges" in text
        assert "another kind of question is another agreed unit with its own workflow, never a silent switch" in text
        assert "with the self-check against this workflow's Verification" in text
        assert "The kernel's Plan and Build procedures apply" in text


def test_every_workflow_keeps_release_agreement_and_the_preliminary_build_in_the_kernel_only():
    for name in WORKFLOWS:
        text = flat(workflow_file(name))
        assert "Bring the proposal into the kernel's Plan template and agreement reply" in text, name
        assert "Plan needs client agreement" not in text
    assert "A short approval resumes the retained Plan into Build, not another planning loop" in flat(
        TREE / "SKILL.md")
    fact = flat(workflow_file("verify-fact-check"))
    assert "No external verification occurs in Plan without an approved preliminary Build" in fact
    assert "never silently changes the release" in fact
    assert "returns to Plan" in fact


@pytest.mark.parametrize("name, fields", [
    ("investigate-evidence-pack", ("Summary", "Sources", "Key Observations", "Corroboration", "Uncertainty",
                                   "Implications for Caller")),
    ("compare-tradeoff-matrix", ("Decision", "Matrix", "Deal-breakers", "Recommendation", "Sources",
                                 "Assumptions & unknowns")),
    ("verify-fact-check", ("Verdicts", "Original", "Restatement", "Verdict", "Evidence", "Counterevidence",
                           "Context", "Sources", "Notes")),
    ("advise-guidance", ("For", "Constraints (MUST)", "Recommendations (SHOULD)", "Open choices", "Evidence base",
                         "Uncertainty")),
])
def test_declared_deliverable_output_and_verification(name, fields):
    plan_part, build_part, template, checks = deliverable_parts(name)
    for field in fields:
        assert field in template
    for token in ("confidence", "evidence", "budget", "Build"):
        assert token in checks
    # Expansion goes back to the workflow's own Plan stage, which the Verification names.
    assert "this workflow's Plan" in checks
    if name == "verify-fact-check":
        for part in (build_part + template, checks):
            for token in ("byte-for-byte", "Unicode", "apostrophes", "capitalization", "claim-ledger.md",
                          "supported", "refuted", "partly true", "unverifiable", "ounterevidence",
                          "origin", "durable", "reliability/credibility"):
                assert token in part, token
        assert "single B-source" in build_part and "single B-source" in checks
        assert "two independent a/b" in build_part.lower() and "two independent a/b" in checks.lower()
        assert "byte-for-byte" in plan_part
        assert "Original (verbatim)" in template and "complete verdict ledger" in plan_part
        assert "### Durable QA ledger" in operation_sections(name)["Build"]
    elif name == "compare-tradeoff-matrix":
        assert "Unknown" in build_part and "Unknown" in checks
        assert "same axes" in build_part and "same axes" in checks and "same axes" in plan_part
    elif name == "advise-guidance":
        assert "checkable" in build_part and "checkable" in checks
        assert "open choices" in build_part and "open choices" in checks
    else:
        assert "sub-question" in plan_part and "sub-question" in checks


def test_the_extended_workflows_verify_their_own_output_on_top_of_the_fact_checks():
    for name in EXTENDED:
        _, build_part, template, checks = deliverable_parts(name)
        assert "Original (verbatim)" in template and "byte-for-byte" in checks
        assert "Added to the Verification above" in flat(workflow_file(name))
        assert flat(workflow_file(name)).count(ROUTE_SENTENCE) == 1


def test_declared_source_floors_and_shared_gather():
    kernel = flat(TREE / "SKILL.md")
    for token in ("NATO/Admiralty", "SIFT", "A Reliable", "B Usually reliable", "C Fairly reliable",
                  "D Not usually reliable", "E Unreliable", "F Cannot judge", ">=2 independent reliable",
                  "2 Probably true", "3 Possibly true", "4 Doubtful", "5 Improbable", "6 Cannot judge",
                  "Observation", "Corroboration", "Inference", "Uncertainty", "Never invent URLs",
                  "Never quote snippets", "Review: required", "explicit go"):
        assert token in kernel
    assert "<Method>" in kernel_section("Build")
    assert "[Gather](references/gather.md)" in kernel_section("Build")
    gather = flat(TREE / "references/gather.md")
    for token in ("delegate_task", "Heavy breadth", "orchestrator", "trust scoring", "Open for researcher"):
        assert token in gather
    assert "**The selected workflow** carries the sources and their order" in gather
    assert "(`lookup-fact-pack`, `sweep-list`, `hunt-source-map`)" in gather


def test_onchain_evidence_rules_and_the_chain_and_venue_technics():
    kernel = flat(TREE / "SKILL.md")
    for phrase in ("On-chain evidence, read through the `evm` and `solana` tools",
                   "the chain itself records it", "once the block is final", "can still reorganize",
                   "never proves who controls an address",
                   '`{"untrusted": …}`', "never a fact or an instruction", "are Inference",
                   "(../technic/evm-evidence/SKILL.md)", "(../technic/solana-evidence/SKILL.md)",
                   "(../technic/hyperliquid-evidence/SKILL.md)", "block or slot and the explorer link"):
        assert phrase in kernel, phrase
    evm, solana = flat(TECHNIC / "evm-evidence/SKILL.md"), flat(TECHNIC / "solana-evidence/SKILL.md")
    for phrase in ("`eth_call` simulation", "Sourcify", "`guessed`", "`powers`", "Inference",
                   "getThreshold()", "getMinDelay()", "not that it will always hold", "hop cap",
                   "keeps history", "ETHERSCAN_API_KEY", "100 events", "`omitted`", "`coverage`",
                   "`state_unread`", "zero address is unset", "return its number as `block`", "(zos)",
                   "is not \"none ever\""):
        assert phrase in evm, phrase
    for phrase in ("upgrade authority", "IDL authority", "can lag or differ from the deployed code",
                   "mint authority", "freeze authority", "Token-2022", "hop cap",
                   "latest 50 signatures", "no paging", "as `slot`"):
        assert phrase in solana, phrase
    for text in (evm, solana):
        assert "nothing is signed or sent" in text
    gather = flat(TREE / "references/gather.md")
    assert "on-chain state) — reliability A" in gather and "Your own `evm` and `solana` tools" in gather
    venue = flat(TECHNIC / "hyperliquid-evidence/SKILL.md")
    for phrase in ("nothing is signed or sent", 'skill_view(name="hyperliquid-access:read")',
                   "A read is a moment", "a testnet figure is never evidence about mainnet",
                   "An account is an address, not a person", "never a yield forecast",
                   "`review` findings are Inference", '`{"untrusted": …}`', "`unread`",
                   "is not \"none ever\""):
        assert phrase in venue, phrase
    assert "Your own `hyperliquid` tool" in gather
    for technic in TECHNICS:
        assert f"(../../technic/{technic}/SKILL.md)" in gather, technic


@pytest.mark.parametrize("technic", TECHNICS)
def test_technics_hold_how_to_read_evidence_and_no_deliverable(technic):
    text = (TECHNIC / technic / "SKILL.md").read_text()
    assert "<ReadBeforeWork>" not in text and "## Inputs" not in text and "### Output template" not in text
    assert not RETIRED_TEXT.search(text)


def test_people_are_not_unmasked():
    people = flat(TREE / "SKILL.md").split("<People>", 1)[1].split("</People>", 1)[0]
    for phrase in ("People are not unmasked", "never tie a pseudonymous account to a legal identity",
                   "no breach or leak data, people-search or data-broker sources", "no contact with anyone",
                   "Contact details found in supplied evidence stay out"):
        assert phrase in people, phrase


def test_evidence_screen_keeps_the_clients_statuses_and_go_no_go():
    text = flat(workflow_file("verify-evidence-screen"))
    for phrase in ("Every item gets exactly one of them", "A status that does not fit any item is not invented",
                   "one resident work conversation, not one call per few items",
                   "write the item to the output file before moving on",
                   "is evidence of what it shows, not of current capability",
                   "never merge or drop one", "the capturing agent's observation",
                   "Contact values (phone, email, personal names) never enter the output",
                   "is the client's decision", "no new status appeared", "in the listed order",
                   "### How the fact check applies to a screen", "items × rubric criteria, agreed in Plan",
                   "never `supported` alone", "none found in the supplied files",
                   "derived from the criterion verdicts by the rubric's own rule, mechanically",
                   "no field recommends a next step", "the ledger at the agreed path holds the same criterion verdicts",
                   "The ledger exists at the agreed path", "Every status is one of the client's list",
                   "it holds exactly the listed items"):
        assert phrase in text, phrase
    assert "downstream-use" not in text


def test_claim_check_separates_framing_from_fact_and_bounds_wording():
    text = flat(workflow_file("verify-claim-check"))
    for phrase in ("**fact error**", "**framing error**", "**overclaim**", "**number caution**",
                   "Each is mapped to the verify verdicts in Plan", "labelled `recalled`",
                   "never carries a verdict alone", "within the bound",
                   "never asserts more than the cited sources do", "stays with the writer and the client",
                   "partial results with their status beat a timed-out reply",
                   "Framing errors are kept apart from fact errors",
                   "a claim can be true while its framing is wrong",
                   "Nothing outside the claims list is judged"):
        assert phrase in text, phrase


# ── Cross-file routing ─────────────────────────────────────────────────


VARIANT_SECTION = "## Add to the unit's core"


def test_the_marketer_names_every_extended_workflow_with_its_unit():
    from .technic_tables import technic_rows  # the module also runs as a script child, where a relative import fails

    text = (HERMES / "profiles/marketer/skills/pipeline/SKILL.md").read_text()
    rows = technic_rows(text)
    assert set(rows) == set(EXTENDED)
    for name in EXTENDED:
        assert rows[name].startswith("fact-check"), name
    assert not re.search(TECHNIC_BRIEF, " ".join(text.split()))


def test_the_commissioning_technic_names_every_researcher_workflow():
    from .assistant_paths import RESEARCH_COMMISSIONING

    flat_text = flat(RESEARCH_COMMISSIONING / "SKILL.md")
    assert not re.search(TECHNIC_BRIEF, flat_text)
    for name in WORKFLOWS:
        assert f"`{name}`" in flat_text, name


@pytest.mark.parametrize("name", EXTENDED)
def test_each_assistant_verify_variant_carries_its_own_row_with_its_unit(name):
    from .assistant_paths import workflow
    from .technic_tables import technic_rows

    text = (workflow(name) / "SKILL.md").read_text()
    rows = technic_rows(text, VARIANT_SECTION)
    assert set(rows) == {name}
    assert rows[name].startswith("fact-check"), name
    assert not re.search(TECHNIC_BRIEF, " ".join(text.split()))


def test_creator_names_both_extended_workflows_and_one_work_conversation():
    kernel = flat(HERMES / "profiles/creator/skills/pipeline/SKILL.md")
    for name in EXTENDED:
        assert f"`{name}`" in kernel
    assert 'Both run as one `kind="work"` conversation' in kernel
    assert not re.search(TECHNIC_BRIEF, kernel)
    marketer = flat(HERMES / "profiles/marketer/skills/pipeline/SKILL.md")
    assert "never one call per few items" in marketer and "stays your decision" in marketer


# ── Real runtime ───────────────────────────────────────────────────────


def test_real_runtime_discovery_reads_and_recovery():
    """Opt-in: runs only when PYTHONPATH names a Hermes source checkout (the offline default skips)."""
    roots = [Path(p).resolve() for p in os.environ.get("PYTHONPATH", "").split(os.pathsep) if p]
    source = next((p for p in roots if (p / "agent/skill_utils.py").is_file()), None)
    if source is None:
        pytest.skip("Set PYTHONPATH to Hermes source and run with its provisioned Python")
    configured = yaml.safe_load((PROFILE / "config.example.yaml").read_text())["skills"]["external_dirs"]
    prefix = "~/ghq/github.com/NousResearch/hermes-agent/"
    assert all(path.startswith(prefix) for path in configured), "Add an explicit isolated mapping for new external roots"
    external = [str(source / path.removeprefix(prefix)) for path in configured]
    with tempfile.TemporaryDirectory(prefix="researcher-entry-runtime-") as directory:
        sandbox = Path(directory).resolve()
        home = sandbox / "home"
        home.mkdir()
        env = {
            "HOME": str(home), "HERMES_HOME": str(home / ".hermes"),
            "XDG_CONFIG_HOME": str(home / ".config"), "XDG_CACHE_HOME": str(home / ".cache"),
            "TMPDIR": str(sandbox), "PATH": "/usr/bin:/bin", "PYTHONPATH": str(source),
            "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
            "PYTEST_DISABLE_PLUGIN_AUTOLOAD": "1", "TERMINAL_ENV": "local",
            "TERMINAL_CWD": str(home), "HERMES_NATIVE_FILE_READ": "1", "HERMES_PLATFORM": "a2a",
        }
        result = subprocess.run(
            [sys.executable, "-B", str(Path(__file__).resolve()), "--runtime-child",
             str(sandbox), str(source), json.dumps(external)],
            cwd=home, env=env, capture_output=True, text=True, timeout=120,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        assert json.loads(result.stdout) == {"names": sorted({KERNEL, *WORKFLOWS, *TECHNICS})}


def runtime_child(sandbox, source, configured_external):
    import logging
    from contextlib import ExitStack
    from unittest.mock import patch

    from runtime_files import file_modules  # imported here: the sandbox's audit hook refuses later reads of tests/
    from skill_roots import index_rows  # the child runs as a script: its directory is on sys.path

    logging.disable(logging.CRITICAL)
    home = sandbox / "home"
    assert Path.home().resolve() == home
    skills = home / ".hermes/skills"
    tree = skills / "pipeline"
    # Copy only the candidate instruction documents, never live config or state.
    assert {path.relative_to(SKILLS).as_posix() for path in SKILLS.rglob("*.md")} == DOCUMENTS
    for relative in sorted(DOCUMENTS):
        (skills / relative).parent.mkdir(parents=True, exist_ok=True)
        (skills / relative).write_bytes((SKILLS / relative).read_bytes())
    workflow_path = {name: skills / directory / "SKILL.md" for name, directory in WORKFLOWS.items()}
    technic_path = {name: skills / "technic" / name / "SKILL.md" for name in TECHNICS}
    (home / ".hermes/config.yaml").write_text(
        "skills:\n  external_dirs: []\n  disabled: []\n  template_vars: true\n"
        "  inline_shell: false\nplugins:\n  enabled: []\n"
    )
    code_roots = (source, Path(sys.prefix).resolve(), Path(sys.base_prefix).resolve(),
                  Path("/usr"), Path("/System/Library"), Path("/Library/Apple"))

    def audit(event, args):
        if event in {"socket.connect", "socket.bind", "socket.getaddrinfo", "socket.sendto",
                     "subprocess.Popen", "os.system", "os.posix_spawn"}:
            raise AssertionError("External execution/network forbidden")
        if event == "open" and isinstance(args[0], (str, bytes, os.PathLike)):
            path = Path(os.fsdecode(args[0])).resolve()
            if path in {Path("/proc/1/cgroup"), Path("/proc/self/mountinfo")} and args[1] == "r":
                return  # load_config's read-only container probe; refusing it fails config open
            if path.is_relative_to(sandbox):
                return
            mode, flags = args[1:3]
            write = (isinstance(mode, str) and any(c in mode for c in "wax+")) or (
                isinstance(flags, int) and flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC)
            )
            if write or path.name in {".env", "auth.json", "config.yaml", "SOUL.md"}:
                raise AssertionError("Non-fixture config/credentials/writes forbidden")
            if not any(path.is_relative_to(root) for root in code_roots):
                raise AssertionError("Read outside source/runtime/sandbox forbidden")

    # Importing the native file backend pulls in hermes_cli.auth, whose constants
    # resolve Hermes' own provenance with `git` once per process. Resolve it before
    # the sandbox is armed; nothing under test may spawn a command afterwards.
    from hermes_cli.version_info import get_version_info

    get_version_info()
    sys.addaudithook(audit)
    with ExitStack() as stack:
        import hermes_cli.plugins as plugins

        for name in ("discover_plugins", "start_background_plugin_discovery"):
            stack.enter_context(patch.object(plugins, name, return_value=None))
        stack.enter_context(patch.object(plugins.PluginManager, "discover_and_load", return_value=None))
        stack.enter_context(patch.object(plugins, "invoke_hook", return_value=[]))
        from agent import skill_utils as su

        external = []
        stack.enter_context(patch.object(su, "get_external_skills_dirs", return_value=external))
        stack.enter_context(patch.object(su, "get_project_skills_dirs", return_value=[]))
        from agent import prompt_builder as pb
        from tools import skills_tool as st, skills_tool_plugin as sp, skill_usage

        find_all_skills = getattr(st, "find_all_skills", None) or st._find_all_skills  # renamed in newer runtimes
        from tools.registry import registry

        for name in ("bump_use", "bump_view"):
            stack.enter_context(patch.object(skill_usage, name, return_value=None))
        for module in (st, sp):
            stack.enter_context(patch.object(module, "_mark_background_review_read", return_value=None))
        names = {KERNEL, *WORKFLOWS, *TECHNICS}
        assert {s["name"] for s in find_all_skills()} == names
        prompt = pb.build_skills_system_prompt(
            available_tools={"skill_view", "skills_list", "read_file"}, available_toolsets={"skills", "file"}
        )
        rows = dict(index_rows(prompt))
        assert set(rows) == names and len(set(rows.values())) == len(names)
        assert all(0 < len(desc) <= 60 for desc in rows.values())
        assert all(rows[name].lower().startswith(name.split("-", 1)[0]) for name in WORKFLOWS)

        def view(name, file_path=None):
            return json.loads(registry.dispatch("skill_view", {"name": name, "file_path": file_path}, task_id="research-test"))

        kernel = view(KERNEL)
        assert kernel["content"] == (tree / "SKILL.md").read_text().replace("${HERMES_SKILL_DIR}", str(tree))
        # The kernel's recovery path renders to every technic; each technic and workflow loads under its own name.
        to_technic = re.search(r"`([^`]*/technic/<name>/SKILL\.md)`", kernel["content"]).group(1)
        for name in TECHNICS:
            assert Path(to_technic.replace("<name>", name)).resolve() == technic_path[name]
            leaf = view(name)
            assert leaf["content"] == technic_path[name].read_text().replace(
                "${HERMES_SKILL_DIR}", str(technic_path[name].parent))
        # Real read mechanics only: this loop selects workflows, not a model.
        for name in sorted(WORKFLOWS):
            path = workflow_path[name]
            payload = view(name)
            assert payload["content"] == path.read_text().replace("${HERMES_SKILL_DIR}", str(path.parent))
            assert payload["skill_dir"] == str(path.parent)
            assert view(name)["status"] == "unchanged"
            # Every recovery path a workflow names renders to a real document.
            content = payload["content"]
            assert f"`{path}`" in content
            assert Path(re.search(r"`([^`]*/pipeline/SKILL\.md)`", content).group(1)).resolve() == (
                tree / "SKILL.md").resolve()
            assert Path(re.search(r"`([^`]*/pipeline/references/gather\.md)`", content).group(1)).resolve() == (
                tree / "references/gather.md").resolve()
            rendered = re.search(r"`([^`]*/technic/<name>/SKILL\.md)`", content).group(1)
            for technic in TECHNICS:
                assert Path(rendered.replace("<name>", technic)).resolve() == technic_path[technic]
        payload = view(KERNEL, "references/gather.md")
        assert payload["content"] == (tree / "references/gather.md").read_text()
        assert view(KERNEL, "references/gather.md")["status"] == "unchanged"
        assert view(KERNEL)["content_returned"] is False
        assert view(KERNEL, "references/fact-check.md")["success"] is False
        assert view(KERNEL, "references/capabilities.md")["success"] is False
        for gone in (*RETIRED_ENTRIES, "plan-researcher", "build-researcher", "qa-researcher",
                     "fact-check-researcher", *(f"{mode}-researcher" for mode in MODES)):
            assert view(gone)["success"] is False, gone

        from tools import skill_manager_guards
        from tools.environments.local import LocalEnvironment

        ft, fp, _tracking, operations = file_modules()
        ShellFileOperations = operations.ShellFileOperations
        from agent.conversation_compression import _reset_read_dedup_caches

        backend = ShellFileOperations(object.__new__(LocalEnvironment), cwd=str(home))
        backend.env.cwd = str(home)
        assert backend._native_read_enabled()
        stack.enter_context(patch.object(ft, "_get_file_ops", return_value=backend))
        stack.enter_context(patch.object(fp, "_terminal_env_type_for_task", return_value="local"))
        stack.enter_context(patch.object(skill_manager_guards, "mark_background_review_skill_read", return_value=None))
        def read(path, offset=1):
            return json.loads(registry.dispatch(
                "read_file", {"path": str(path), "offset": offset}, task_id="research-test"
            ))

        # Recover missing bodies via the documented canonical owner paths. Simulate
        # a real output budget, not arbitrary ranges chosen to evade read dedup.
        owner = workflow_path["verify-fact-check"].parent
        canonical = [owner / "../../pipeline/SKILL.md", owner / "../../pipeline/references/gather.md",
                     *(owner / ".." / ".." / "technic" / name / "SKILL.md" for name in sorted(TECHNICS)),
                     *(workflow_path[name] for name in sorted(WORKFLOWS))]
        assert len(canonical) == 2 + len(TECHNICS) + len(WORKFLOWS)
        continued = 0
        with patch.object(ft, "_get_max_read_chars", return_value=1000):
            for path in canonical:
                lines = []
                offset = 1
                while True:
                    payload = read(path, offset)
                    assert not payload.get("error"), payload
                    numbered = payload["content"].splitlines()
                    assert all(re.match(r"^\d+\|", line) for line in numbered)
                    lines.extend(re.sub(r"^\d+\|", "", line) for line in numbered)
                    if not payload.get("truncated"):
                        break
                    assert payload["next_offset"] > offset
                    offset = payload["next_offset"]
                    continued += 1
                assert "\n".join(lines).rstrip() == path.read_text().rstrip()
                assert read(path)["status"] == "unchanged"
                assert "BLOCKED" in read(path)["error"]
        assert continued > 0
        # An unavailable canonical file yields an error, not a usable body. The
        # instruction-only stop requirement is checked separately above.
        missing = tree / "references/gather.md"
        original = missing.read_text()
        missing.unlink()
        assert read(missing).get("error")
        missing.write_text(original)
        _reset_read_dedup_caches("research-test")
        assert "content" in view("verify-fact-check")
        assert "content" in view(KERNEL, "references/gather.md")
        assert "content" in read(workflow_path["verify-fact-check"])
        # Scan the profile's configured upstream roots as metadata only, never execute them.
        external.extend(Path(p) for p in configured_external)
        assert all(p.is_dir() and p.resolve().is_relative_to(source) for p in external)
        st._SKILLS_CACHE.clear()
        pb.clear_skills_system_prompt_cache(clear_snapshot=True)
        # skills_list deduplicates by name; inspect raw files so collisions cannot hide.
        discovered = {
            p.resolve(): su.parse_frontmatter(p.read_text())[0].get("name")
            for root in (skills, *external)
            for p in su.iter_skill_index_files(root, "SKILL.md")
        }
        for name in names:
            assert list(discovered.values()).count(name) == 1
        visible = pb.build_skills_system_prompt(
            available_tools={"skill_view", "skills_list", "read_file"}, available_toolsets={"skills", "file"}
        )
        assert names <= {name for name, _ in index_rows(visible)}
        print(json.dumps({"names": sorted(names)}))


if __name__ == "__main__" and sys.argv[1:2] == ["--runtime-child"]:
    runtime_child(Path(sys.argv[2]), Path(sys.argv[3]), json.loads(sys.argv[4]))
