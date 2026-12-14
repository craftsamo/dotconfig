"""Offline mechanical text contracts, not model selection or policy enforcement.

Public candidate only. Configs are parsed with safe YAML, never Hermes' mutating
config loader; assertions/serialization use only the approved safe projection.
Existing role, engine, transport and approval suites own their broader contracts.
"""

from pathlib import Path
import re

import pytest
import hermes_yaml as yaml


ROOT = Path(__file__).resolve().parents[2]
CREATOR = ROOT / "profiles/creator"
SKILLS = CREATOR / "skills"
# Creator's workflows by the hands profile that serves each subject, one `advise-<subject>` each.
HANDS_SUBJECTS = {
    "image-creator": ("card", "icon", "emoji", "mascot", "reimagine", "kit", "diagram", "pixel-art", "illustration"),
    "video-creator": ("clip", "music-video", "ad", "tour", "explainer-video", "promotion", "master", "story",
                      "pixel-animation"),
    "audio-creator": ("speech", "sfx", "music", "mix"),
}
SUBJECT_HANDS = {subject: hands for hands, subjects in HANDS_SUBJECTS.items() for subject in subjects}
WORKFLOWS = {f"advise-{subject}": subject for subject in SUBJECT_HANDS}
RETIRED_ENTRIES = ("propose-creator", "revise-creator")
RETIRED_PHASES = ("plan-creator", "build-creator", "qa-creator")
KERNEL_BLOCKS = ("Goal", "Client", "Workflows", "Propose", "Revise", "Capabilities", "Knowledge", "Boundaries",
                 "Delivery")
PROCEDURE_SECTIONS = ("## What arrives", "## Work", "## Reply")
WORKFLOW_SECTIONS = ("## Leaves", "## Range", "## Where directions go", "## Boundaries", "## Examples")
KERNEL_LINK_LINE = ("Read the [kernel](../../pipeline/SKILL.md) first. The leaf's form is authoritative; "
                    "this says what it can express.")
OPENER = "The kernel's `<Propose>` or `<Revise>` procedure applies; this workflow holds what this subject adds."
# What every workflow's <ReadBeforeWork> must say: the kernel and the workflow in current context, and the
# canonical path each is recovered from.
READ_PHRASES = (
    'skill_view(name="creator-pipeline")',
    "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md",
    "the full `creator-pipeline` kernel",
    "as Creator",
    "on each inbound turn or completion",
    "before a change of procedure, subject or scope",
    "current context",
    "reuse full-body instructions only while present in the current context",
    "never a past load, preload or summary",
    "including direct entry, load the kernel if its full body is missing",
    "The kernel's `<Propose>` or `<Revise>` procedure is the procedure this workflow specializes",
    "Loading instructions does not restart the job or grant anything",
    "If skill_view returns unchanged while the earlier body is unavailable",
    "read_file on `${HERMES_SKILL_DIR}/../../pipeline/SKILL.md` for the kernel",
    "`${HERMES_SKILL_DIR}/SKILL.md` for this workflow",
    "Follow next_offset until the required body is complete",
    "Do not evade dedup with alternate paths or artificial ranges",
    "If the body remains missing, stop the affected action and report it",
)


def text(path):
    return path.read_text(encoding="utf-8")


def compact(value):
    return " ".join(value.split())


def block(value, tag):
    matches = re.findall(rf"<{tag}>\s*(.*?)\s*</{tag}>", value, re.DOTALL)
    assert len(matches) == 1, f"Expected one {tag} contract"
    return compact(matches[0])


def kernel_block(tag, flat=True):
    """The kernel's ``<tag>`` block: its tags sit on lines of their own, as the table also names them inline."""
    matches = re.findall(rf"^<{tag}>$(.*?)^</{tag}>$", kernel(), re.DOTALL | re.MULTILINE)
    assert len(matches) == 1, f"Expected one {tag} block"
    return compact(matches[0]) if flat else matches[0].strip()


def frontmatter(path):
    raw = text(path)
    return yaml.safe_load(raw[4:raw.index("\n---\n", 4)])


def kernel():
    return text(SKILLS / "pipeline/SKILL.md")


def workflow_path(name):
    return SKILLS / "advise" / WORKFLOWS[name] / "SKILL.md"


def creator_config():
    return yaml.safe_load(text(CREATOR / "config.example.yaml"))


def hands_leaf_names():
    return {
        f"{path.parent.name}-{path.parent.parent.name}"
        for hands in HANDS_SUBJECTS
        for path in (ROOT / f"profiles/{hands}/skills/pipeline").glob("*/*/SKILL.md")
    }


# ── The registry on disk ────────────────────────────────────────────────


def test_creator_tree_holds_the_kernel_and_one_workflow_per_hands_subject():
    assert len(WORKFLOWS) == 22
    found = sorted(path.relative_to(SKILLS).as_posix() for path in SKILLS.rglob("SKILL.md"))
    assert found == sorted(["pipeline/SKILL.md", *(f"advise/{subject}/SKILL.md" for subject in WORKFLOWS.values())])
    pipeline = SKILLS / "pipeline"
    assert [path.name for path in pipeline.iterdir() if not path.name.startswith(".")] == ["SKILL.md"]
    assert not (pipeline / "references").exists()
    for entry in ("propose", "revise", *(name.split("-", 1)[0] for name in RETIRED_PHASES)):
        assert not (pipeline / entry).exists(), entry
    # Creator has no technic: new creative capability is a hands leaf.
    assert not any(path.is_file() and path.name != ".gitkeep" for path in (SKILLS / "technic").rglob("*"))


def test_creator_workflows_cover_the_hands_subjects_on_disk():
    for hands, subjects in HANDS_SUBJECTS.items():
        on_disk = {path.parent.parent.name for path in (ROOT / f"profiles/{hands}/skills/pipeline").glob("*/*/SKILL.md")}
        assert on_disk == set(subjects), hands


# ── The kernel ──────────────────────────────────────────────────────────


def test_creator_kernel_is_version_eleven_and_keeps_its_sections_in_order():
    data = frontmatter(SKILLS / "pipeline/SKILL.md")
    assert data["name"] == "creator-pipeline"
    assert str(data["version"]).startswith("11.")
    opened = re.findall(r"^<([A-Za-z]+)>$", kernel(), re.MULTILINE)
    closed = re.findall(r"^</([A-Za-z]+)>$", kernel(), re.MULTILINE)
    assert opened == closed == list(KERNEL_BLOCKS)


def test_creator_kernel_table_links_each_hands_profiles_own_subjects():
    rows = [
        line.strip().strip("|").strip().split(" | ", 1)
        for line in kernel().splitlines()
        if re.match(r"\| (?:image|video|audio)-creator \|", line)
    ]
    assert [hands for hands, _ in rows] == list(HANDS_SUBJECTS)
    for hands, cell in rows:
        links = re.findall(r"\[(advise-[a-z-]+)\]\((\.\./advise/[a-z-]+/SKILL\.md)\)", cell)
        expected = [(f"advise-{subject}", f"../advise/{subject}/SKILL.md") for subject in HANDS_SUBJECTS[hands]]
        assert links == expected, hands
        # Nothing but those links and their separators sits in the cell.
        assert re.sub(r"\[[^\]]+\]\([^)]+\)|, ", "", cell) == "", hands
    linked = re.findall(r"\(\.\./advise/([a-z-]+)/SKILL\.md\)", kernel())
    assert sorted(linked) == sorted(WORKFLOWS.values())


def test_creator_kernel_selects_procedure_and_workflow_and_recovers_both_canonically():
    workflows = kernel_block("Workflows")
    assert "| Propose | `<Propose>` below |" in workflows and "| Revise | `<Revise>` below |" in workflows
    for required in (
        "Select the procedure and the workflow of each subject the request concerns on each inbound turn or "
        "completion and before a change of procedure, subject or scope",
        "The selected workflows, with this kernel's procedure, are the complete procedure",
        "Direct entry requires this full kernel too",
        "Reuse full-body instructions only while present in current context, not a past load or summary",
        "follow `next_offset` until complete",
        "stop the affected action and say which instructions are missing",
        "Never evade dedup with alternate paths or artificial ranges",
    ):
        assert required in workflows, required


def test_creator_kernel_writes_its_recovery_paths_from_its_own_directory():
    """Hermes expands the placeholder from the skill being read, so the kernel names paths as the kernel sees them."""
    body = compact(kernel())
    assert ("(`${HERMES_SKILL_DIR}/SKILL.md` for this kernel and, from this kernel, "
            "`${HERMES_SKILL_DIR}/../advise/<subject>/SKILL.md` for a workflow)") in kernel_block("Workflows")
    assert re.findall(r"`(\$\{HERMES_SKILL_DIR\}/[^`]*)`", body) == [
        "${HERMES_SKILL_DIR}/SKILL.md", "${HERMES_SKILL_DIR}/../advise/<subject>/SKILL.md",
    ]
    # The path from a workflow to the kernel belongs to a workflow's own text.
    assert "${HERMES_SKILL_DIR}/../../pipeline/SKILL.md" not in kernel()


@pytest.mark.parametrize("tag", ["Propose", "Revise"])
def test_creator_procedures_keep_their_sections_in_order(tag):
    body = kernel_block(tag, flat=False)
    headings = [line for line in body.splitlines() if line.startswith("## ")]
    assert headings == list(PROCEDURE_SECTIONS)
    assert not re.search(r"^# ", body, re.MULTILINE)


# ── Every workflow ──────────────────────────────────────────────────────


@pytest.mark.parametrize("name", WORKFLOWS)
def test_creator_workflow_contract_offline_mechanical(name):
    subject = WORKFLOWS[name]
    hands = SUBJECT_HANDS[subject]
    path = workflow_path(name)
    document = text(path)
    context = block(document, "ReadBeforeWork")
    for required in READ_PHRASES:
        assert required in context, required
    heading = f"# {hands}: {subject}"
    assert document.count(f"\n{heading}\n") == 1
    assert document.index("</ReadBeforeWork>") < document.index(heading)
    body = compact(document)
    assert OPENER in body
    assert KERNEL_LINK_LINE in document
    sections = [line.rstrip() for line in document.splitlines() if line.startswith("## ")]
    assert sections == list(WORKFLOW_SECTIONS)
    data = frontmatter(path)
    assert data["name"] == name
    assert data["description"].startswith(f"Advise {subject}:")
    assert data["metadata"]["hermes"]["category"] == "creative"
    assert isinstance(data["version"], str) and data["version"].strip()
    # A workflow serves both procedures and holds nothing beside its SKILL.md.
    assert [child.name for child in path.parent.iterdir() if not child.name.startswith(".")] == ["SKILL.md"]
    assert "propose-creator" not in document and "revise-creator" not in document


@pytest.mark.parametrize("name", WORKFLOWS)
def test_creator_workflow_names_only_leaves_of_its_own_subject(name):
    subject = WORKFLOWS[name]
    leaves = re.findall(r"^- `([a-z-]+)` — ", block_between(text(workflow_path(name)), "## Leaves", "## Range"),
                        re.MULTILINE)
    assert leaves, name
    for leaf in leaves:
        assert leaf.endswith(f"-{subject}"), (name, leaf)
        assert leaf in hands_leaf_names(), (name, leaf)


def block_between(document, start, end):
    return document.split(start, 1)[1].split(end, 1)[0]


# ── The index ───────────────────────────────────────────────────────────


def test_creator_skill_index_rows_are_distinct_in_their_first_sixty_characters():
    descriptions = {"creator-pipeline": frontmatter(SKILLS / "pipeline/SKILL.md")["description"]}
    descriptions.update({name: frontmatter(workflow_path(name))["description"] for name in WORKFLOWS})
    assert len(descriptions) == 23
    firsts = {name: compact(description)[:60] for name, description in descriptions.items()}
    assert len(set(firsts.values())) == len(firsts), firsts
    for name, subject in WORKFLOWS.items():
        assert firsts[name].startswith(f"Advise {subject}:"), name


def test_no_creator_workflow_is_named_like_a_hands_leaf():
    leaves = hands_leaf_names()
    assert len(leaves) > len(WORKFLOWS)
    assert leaves.isdisjoint({"creator-pipeline", *WORKFLOWS})


# ── Retired names ───────────────────────────────────────────────────────


def test_retired_creator_entries_appear_nowhere_in_the_profile():
    scanned = 0
    for path in sorted(CREATOR.rglob("*")):
        if not path.is_file() or path.name == ".DS_Store":
            continue
        try:
            body = text(path)
        except UnicodeDecodeError:
            continue
        scanned += 1
        for retired in RETIRED_ENTRIES:
            assert retired not in body, (path, retired)
    assert scanned > len(WORKFLOWS)


def test_retired_phase_entries_and_references_stay_gone():
    for path in SKILLS.rglob("*.md"):
        body = text(path)
        for entry in RETIRED_PHASES:
            assert f"({entry}/" not in body, path
            assert f'skill_view(name="{entry}")' not in body, path
        assert not re.search(r"references/(?:plan|build|quality-assurance|legacy)/", body), path
        assert not re.search(r"references/(?:image|video|audio)-creator/", body), path


# ── Behavior the moved text keeps ───────────────────────────────────────


def test_creator_is_a_read_only_advisor_offline_mechanical():
    body = compact(kernel())
    propose = kernel_block("Propose")
    revise = kernel_block("Revise")
    assert "Creator is an advisor" in body
    assert "The Assistant is the only client" in body
    assert "never its `<Procedure>`" in body
    assert "No production: no generation, TTS, hands calls, `clarify`" in body
    assert "No storyboard, timeline, frame specification, layout or pixel size" in body
    assert "no score, verdict, ranking or unrequested critique" in body
    assert "A recommendation never approves a proposal, preview or spend" in body
    assert "`no leaf fits`" in body
    assert "`skill / intent / deliver / budget / form`" in body
    # observed / suggested / decided stay apart
    assert "Keep observed evidence, the user's decisions, your suggestions and open questions apart" in propose
    assert "A research example is inspiration, never a production input" in propose
    assert "A direction is a suggestion; nothing is approved or released until the Assistant relays the user's choice" in propose
    assert "The feedback is the brief" in revise
    assert "No score, verdict, ranking or comparison with other work" in revise
    assert "needing a new approval" in revise


def test_creator_turn_selection_and_operating_contract():
    prompt = compact(creator_config()["agent"]["system_prompt"])
    for required in (
        "Operating contract - creator (v11: creative advisor)",
        "select the workflow of each subject the request concerns from the available skills (advise-<subject>)",
        "apply the creator-pipeline kernel's Propose or Revise procedure with it",
        "re-evaluate before a change of procedure, subject or scope within the turn",
        "Reuse the full creator-pipeline kernel and the selected workflows only while their bodies are in current context",
        "never from a past load, preload label or summary alone",
        "Direct entry requires the kernel too",
        "if still missing, stop the affected action",
        "Never evade dedup with alternate paths or artificial ranges",
        "you produce nothing and commission nothing",
        "Use specialist_call/specialist_session only for researcher and searcher",
    ):
        assert required in prompt, required
    for retired in (*RETIRED_ENTRIES, *RETIRED_PHASES, "select the workflow of each entry", "selected entry"):
        assert retired not in prompt, retired
    description = compact(yaml.safe_load(text(CREATOR / "profile.yaml"))["description"])
    for required in ("advise-<subject> workflow per hands subject", "the kernel's Propose procedure",
                     "the kernel's Revise procedure"):
        assert required in description, required
    for retired in RETIRED_ENTRIES:
        assert retired not in description


def test_creator_config_has_no_generation_or_hands_reach():
    config = creator_config()
    assert config["toolsets"] == [
        "file", "vision", "web", "skills", "memory", "specialist", "media_inspect",
    ]
    for toolsets in config["platform_toolsets"].values():
        assert "image_gen" not in toolsets and "tts" not in toolsets
        assert "terminal" not in toolsets
    # Researcher and Searcher only, never a hands target; Searcher has no A2A endpoint.
    assert config["specialist_call"]["resident_targets"] == ["researcher", "searcher"]
    assert set(config["a2a_agents"]) == {"researcher"}
    assert not config.get("platforms", {}).get("telegram")
    external = [str(p) for p in config["skills"]["external_dirs"]]
    for hands in HANDS_SUBJECTS:
        assert f"~/.hermes/profiles/{hands}/skills/pipeline" in external


def test_creator_names_motion_by_feel_and_tell():
    # Creator reaches the shared motion vocabulary through the whole ~/.agents/skills store.
    assert "~/.agents/skills" in [str(p) for p in creator_config()["skills"]["external_dirs"]]
    body = compact(kernel())
    assert 'skill_view(name="motion-vocabulary")' in body
    assert "the `references/video/` builds are the producer's" in body
    for tag in ("Propose", "Revise"):
        procedure = kernel_block(tag)
        assert "Feel column" in procedure and "tell" in procedure
