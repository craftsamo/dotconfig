"""Declared caller/specialist contracts, not simulated runtime authorization."""

import re
import unittest

import hermes_yaml as yaml

from _entries import ENTRIES, ENTRY_ROOT, KERNEL, WORKFLOW_DIRS, entry_docs, technic, workflow
from _pair import PUBLIC_ROOT, private_config


# The caller side: one technic holds what every research job shares and the acceptance contracts
# (one per unit), and the workflows under research/ add each deliverable's own decisions.
COMMISSIONING = technic("research-commissioning")
COMMISSIONING_SKILL = COMMISSIONING / "SKILL.md"
ACCEPTANCE = COMMISSIONING / "references" / "acceptance"
UNITS = {
    "researcher": ("evidence-pack", "tradeoff-matrix", "fact-check", "guidance"),
    "searcher": ("lookup", "sweep", "hunt"),
}
# The caller's deliverable names and the workflows of the specialist that serve each. A specialist
# serves a unit through workflows at <mode>/<deliverable> beside its pipeline/ (the kernel), named
# <mode>-<deliverable>; the fact-check unit has three Researcher workflows. The Assistant's research
# workflows carry the same names, at research/<mode>/<deliverable>.
WORKFLOWS = {
    "researcher": {"evidence-pack": ("investigate-evidence-pack",),
                   "tradeoff-matrix": ("compare-tradeoff-matrix",),
                   "fact-check": ("verify-fact-check", "verify-claim-check", "verify-evidence-screen"),
                   "guidance": ("advise-guidance",)},
    "searcher": {"lookup": ("lookup-answer", "lookup-fact-pack"), "sweep": ("sweep-list",),
                 "hunt": ("hunt-source-map",)},
}
# The workflows that share one unit's guide: the text after the intro paragraph up to the variant's own
# "Add to the unit's core" table is word for word the same.
SHARED_GUIDES = {"fact-check": WORKFLOWS["researcher"]["fact-check"], "lookup": WORKFLOWS["searcher"]["lookup"]}
VARIANT_SECTION = "\n## Add to the unit's core"
RESEARCH_DOMAIN = "research"
# The only skills an Assistant research workflow loads: the kernel and the commissioning technic.
LOADED_BY_WORKFLOW = {"assistant-pipeline", "research-commissioning"}
STAGES = ("plan", "build")
RETIRED_SEARCH_CARDS = ("survey-enumeration", "exhaustive-hunt")


def public_pipeline(role):
    path = PUBLIC_ROOT / "hermes/profiles" / role / "skills" / "pipeline"
    if not (path / "SKILL.md").is_file():
        raise FileNotFoundError(path)
    return path


def workflow_dir(name):
    """Where a workflow lives beside the kernel: ``<mode>-<deliverable>`` at ``<mode>/<deliverable>``."""
    return name.replace("-", "/", 1)


def serving_skills(role, unit):
    """``(name, SKILL.md)`` of each workflow of the specialist that serves ``unit``."""
    public = public_pipeline(role)
    return [(name, public.parent / workflow_dir(name) / "SKILL.md") for name in WORKFLOWS[role][unit]]


def caller_skills(role, unit):
    """``(name, SKILL.md)`` of each Assistant workflow that commissions ``unit`` from the specialist."""
    return [(name, workflow(name) / "SKILL.md") for name in WORKFLOWS[role][unit]]


def research_workflows():
    """The names of the Assistant's workflows under research/."""
    return {name for name, rel in WORKFLOW_DIRS.items() if rel.split("/")[0] == RESEARCH_DOMAIN}


def serving_modes(role):
    """The modes (the first part of a workflow name) the specialist's workflows sit under."""
    return {name.split("-", 1)[0] for names in WORKFLOWS[role].values() for name in names}


def verification_blocks(role, unit):
    """Each serving workflow's own Verification section, up to its Handoff."""
    return [path.read_text(encoding="utf-8").split("\n### Verification", 1)[1].split("\n### Handoff", 1)[0]
            for _, path in serving_skills(role, unit)]


def text(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def after_title(path):
    return path.read_text(encoding="utf-8").split("\n# ", 1)[1].split("\n\n", 2)


def intro(path):
    """The workflow's intro paragraph, whitespace-collapsed: the first paragraph after its title."""
    return " ".join(after_title(path)[1].split())


def guide(path):
    """The text after the intro paragraph, up to the variant's own "Add to the unit's core" (or the end)."""
    return after_title(path)[2].split(VARIANT_SECTION, 1)[0].strip()


def kernel_stage(role, tag):
    """The flattened <Plan> or <Build> section of the specialist's kernel."""
    raw = (public_pipeline(role) / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(rf"<{tag}>(.*?)</{tag}>", raw, re.S)
    assert match, (role, tag)
    return " ".join(match.group(1).split())


def caller_docs():
    """Every Markdown file the caller side holds: the technic, its contracts and the research workflows."""
    return sorted([*COMMISSIONING.rglob("*.md"),
                   *(path for name in research_workflows() for path in workflow(name).rglob("*.md"))])


class ResearchSearchHandoffTest(unittest.TestCase):
    def test_specialist_pipelines_come_from_this_checkout(self):
        for role in UNITS:
            self.assertTrue(public_pipeline(role).is_relative_to(PUBLIC_ROOT))

    def test_seven_caller_contracts_match_all_public_modes(self):
        self.assertEqual(sum(map(len, UNITS.values())), 7)
        every_unit = {unit for units in UNITS.values() for unit in units}
        self.assertNotIn("qa-research", ENTRIES)
        self.assertEqual({p.stem for p in ACCEPTANCE.glob("*.md")}, every_unit)
        technic_text = text(COMMISSIONING_SKILL)
        for role, units in UNITS.items():
            public = public_pipeline(role)
            for unit in units:
                with self.subTest(role=role, unit=unit):
                    self.assertIn(f"references/acceptance/{unit}.md", technic_text)
                    contract = text(ACCEPTANCE / f"{unit}.md")
                    self.assertIn(f"QA contract — {unit}", contract)
                    self.assertIn("agreed proposal or explicitly released settled brief", contract)
                    for name, path in caller_skills(role, unit):
                        flat = text(path)
                        self.assertIn(f"{role.capitalize()} unit `{unit}` · QA `{unit}`", flat, name)
                        self.assertEqual(set(re.findall(r"QA `([a-z-]+)`", flat)), {unit}, name)
                        self.assertIn("not required inputs for a purpose-first Plan", flat, name)
            self.assertEqual(set(WORKFLOWS[role]), set(units))
            for mode in serving_modes(role):
                self.assertFalse((public / f"{mode}-{role}").exists())
                self.assertFalse((public / mode).exists())
            for unit in units:
                self.assertTrue(serving_skills(role, unit))
                for name, path in serving_skills(role, unit):
                    raw = path.read_text(encoding="utf-8")
                    self.assertEqual(yaml.safe_load(raw.split("---\n", 2)[1])["name"], name)
                    self.assertFalse((path.parent / "references").exists())
                    self.assertIn(f"(../{path.parent.parent.name}/{path.parent.name}/SKILL.md)",
                                  text(public / "SKILL.md"))
                    for heading in ("## Inputs", "## Plan", "## Build"):
                        self.assertIn(f"\n{heading}\n", raw)
            for stage in STAGES:
                self.assertTrue(kernel_stage(role, stage.capitalize()))
                self.assertFalse((public / f"{stage}-{role}").exists())
                self.assertFalse((public / "references" / f"{stage}.md").exists())

    def test_each_unit_kind_names_its_specialist(self):
        # One technic serves both specialists, so the pairing lives in its units table and in each
        # workflow's intro, not in the tree.
        rows = [line for line in COMMISSIONING_SKILL.read_text(encoding="utf-8").splitlines()
                if line.startswith("|")]
        for role, units in UNITS.items():
            specialist = role.capitalize()
            for unit in units:
                with self.subTest(role=role, unit=unit):
                    unit_rows = [row for row in rows if row.startswith(f"| **{unit.capitalize()} unit** |")]
                    self.assertEqual(len(unit_rows), 1)
                    self.assertTrue(unit_rows[0].startswith(f"| **{unit.capitalize()} unit** | {specialist} |"))
                    for name, path in caller_skills(role, unit):
                        self.assertIn(f"{specialist} serves it through its `{name}` workflow, which the brief "
                                      f"names when the purpose fixes it: {specialist} unit `{unit}` · QA `{unit}`",
                                      intro(path), name)

    def test_each_workflow_requires_the_commissioning_technic_from_its_canonical_path(self):
        self.assertEqual(research_workflows(), {name for roles in WORKFLOWS.values()
                                                for names in roles.values() for name in names})
        for role, units in UNITS.items():
            for unit in units:
                for name, path in caller_skills(role, unit):
                    with self.subTest(workflow=name):
                        self.assertTrue((public_pipeline(role).parent / workflow_dir(name) / "SKILL.md").is_file())
                        self.assertIn("requires the `research-commissioning` technic: load "
                                      '`skill_view(name="research-commissioning")` unless its full body is in '
                                      "the current context (its file is "
                                      "`${HERMES_SKILL_DIR}/../../../technic/research-commissioning/SKILL.md`)",
                                      intro(path))
                        self.assertEqual((workflow(name) / "../../../technic/research-commissioning/SKILL.md")
                                         .resolve(), COMMISSIONING_SKILL.resolve())

    def test_variants_of_a_unit_share_its_guide_word_for_word(self):
        for unit, names in SHARED_GUIDES.items():
            guides = {name: guide(workflow(name) / "SKILL.md") for name in names}
            for name, shared in guides.items():
                with self.subTest(unit=unit, workflow=name):
                    self.assertIn("## Agree before Build", shared)
                    self.assertIn("## Red flags", shared)
                    self.assertEqual(shared, guides[names[0]])

    def test_purpose_first_agreement_and_explicit_direct_build_both_survive(self):
        for role in UNITS:
            caller = text(COMMISSIONING_SKILL)
            public = kernel_stage(role, "Plan")
            for token in ("purpose", "consumer", "constraints", "budget", "durable path",
                          "Client", "agreement", "Build"):
                self.assertIn(token, caller)
                self.assertIn(token.lower(), public.lower())
            self.assertIn("same-role", caller)
            self.assertRegex(public.lower(), r"(?:same-role|never plan production work or assign other roles)")
            self.assertIn("without a prebuilt detailed spec", caller)
            self.assertIn("You may still author the full specification", caller)
            self.assertIn("without unnecessary reapproval", caller)
            self.assertIn("transport kind alone are not authorization", caller)
            self.assertIn("explicitly authorized settled", public)
            self.assertIn("human-only or out-of-scope", caller)
            self.assertIn("cross-role dependencies", caller)

    def test_preliminary_build_has_separate_main_agreement_and_existing_handle(self):
        for role in UNITS:
            caller = text(COMMISSIONING_SKILL)
            public = kernel_stage(role, "Plan")
            for token in ("no unapproved external search", "bounded preliminary Build",
                          "scope, output, budget and stop condition", "separate agreement",
                          "Preliminary agreement never releases main work", "conversation_id",
                          "specialist_call", "specialist_session"):
                self.assertIn(token, caller)
            self.assertIn("bounded preliminary Build", public)
            self.assertRegex(public, r"(?:agree the main work|Do not silently release the main work)")

    def test_searcher_is_resident_only_on_both_sides(self):
        caller = text(COMMISSIONING_SKILL)
        public = text(public_pipeline("searcher") / "SKILL.md")
        self.assertIn("Every Searcher unit is a resident session, never an A2A inquiry", caller)
        self.assertIn("No detailed prebuilt spec is required to start Plan", caller)
        self.assertIn("is one conversation", caller)
        for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
            self.assertNotIn(gone, caller)
            self.assertNotIn(gone, public)
        docs = caller_docs()
        self.assertIn(COMMISSIONING_SKILL, docs)
        for path in docs:
            for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
                self.assertNotIn(gone, path.read_text(encoding="utf-8"), path.name)
        for marker in ("STATE:", "DECISION(Q<n>):", "AUTHORITY+:", "SCHEDULED: until=",
                       "kanban_complete"):
            self.assertNotIn(marker, public)

    def test_research_supports_direct_and_consuming_primary_with_authorized_one_shot_and_resident_work(self):
        caller = text(COMMISSIONING_SKILL)
        public = text(public_pipeline("researcher") / "SKILL.md")
        for token in ("creator", "marketer", "primary", "spec-gap", "granularity"):
            self.assertIn(token, caller)
            self.assertIn(token, public)
        self.assertIn("call researcher directly for standalone research", caller)
        self.assertIn("bounded authorized researcher inquiry may be one-shot", caller)
        self.assertIn('`kind="inquiry"` alone is not authorization', caller)
        self.assertIn('resident `kind="work"`', caller)
        self.assertIn("When calling directly, Assistant owns and continues the Researcher work handle and `conversation_id`", caller)
        self.assertIn("Assistant uses only its own PRIMARY work handle", caller)
        self.assertNotIn("Use the existing work handle", caller)
        self.assertNotIn("work handle: `specialist_call` messages retain", caller)
        self.assertIn("heavy breadth", caller)
        self.assertIn("bounded preliminary depth discovery", caller.lower())
        self.assertIn("When routing through a primary, require the primary to return the agreed research proposal/scope alongside conclusions", caller)
        self.assertIn("questions, done criteria, source policy, budget and approved changes", caller)
        self.assertIn('"Acceptance" below says what a missing one means', caller)
        config = text(private_config())
        calls = config.split("### Specialist calls", 1)[1].split("Execution claims", 1)[0]
        self.assertIn("research/search planning dialogue before release", calls)
        self.assertIn("Planning dialogue is allowed without an execution release; execution requires released scope", calls)
        self.assertIn("that discipline permits purpose-first planning dialogue, not just released units", calls)

    def test_self_check_never_replaces_requester_acceptance(self):
        for role, units in UNITS.items():
            caller = text(COMMISSIONING_SKILL)
            public = kernel_stage(role, "Build")
            self.assertIn("agreed proposal or explicitly released settled brief", caller)
            self.assertIn("self-check, not an external pass", caller)
            self.assertIn("scoring, criteria or correction limit", caller)
            self.assertIn("self-check", public)
            self.assertIn("acceptance", public)
            self.assertIn("remaining budget", public)
            self.assertIn("Plan", public)
            self.assertNotIn(public, caller)
            for unit in units:
                path = ACCEPTANCE / f"{unit}.md"
                for verification in verification_blocks(role, unit):
                    self.assertNotIn(" ".join(verification.split()), text(path))
        research = text(COMMISSIONING_SKILL)
        self.assertIn("the baseline is the agreed research proposal/scope the primary relayed", research)
        self.assertIn("questions, done criteria, source policy, budget and approved changes", research)
        self.assertIn("explicitly authorized original settled brief only while unchanged", research)
        self.assertIn("Missing relayed baseline or authorized original settled brief means unverified", research)
        self.assertIn("request the missing baseline as a spec-gap through the primary (or directly from "
                      "Researcher) before acceptance", research)
        self.assertIn("No acceptance from purpose alone, conclusions alone or specialist self-QA", research)
        self.assertIn("Assistant must not reconstruct it from the original purpose", research)

    def test_research_accepts_in_execute(self):
        self.assertNotIn("qa-research", ENTRIES)
        technic_text = text(COMMISSIONING_SKILL)
        acceptance = technic_text.split("## Acceptance", 1)[1].split("## Long retrievals", 1)[0]
        for phrase in ("agreed proposal or explicitly released settled brief",
                       "No acceptance from purpose alone, conclusions alone or specialist self-QA",
                       "A missing coverage statement means not gateable",
                       "a citation the researcher never retrieved fails the unit",
                       "pattern-filled URL fails the unit",
                       *(f"references/acceptance/{unit}.md" for units in UNITS.values() for unit in units)):
            self.assertIn(phrase, acceptance)

    def test_acceptance_loads_the_contract_of_the_units_kind_before_the_table(self):
        technic_text = text(COMMISSIONING_SKILL)
        acceptance = technic_text.split("## Acceptance", 1)[1].split("## Long retrievals", 1)[0]
        before_table = acceptance.split("| Unit | Contract |", 1)[0]
        self.assertIn("Each workflow names its unit's QA contract; the validator enforces the mapping.",
                      before_table)
        self.assertIn('skill_view(name="research-commissioning", file_path="references/acceptance/<unit>.md")',
                      before_table)
        self.assertIn("loading it unless its full body is already in the current context", before_table)

    def test_assistant_menu_does_not_import_specialist_mode_entries(self):
        specialist_workflows = {name for role, units in UNITS.items() for unit in units
                                for name, _ in serving_skills(role, unit)}
        phases = {f"{mode}-{role}" for role in UNITS for mode in serving_modes(role)}
        phases |= {f"{phase}-{role}" for role in UNITS for phase in STAGES}
        # The Assistant's research workflows carry the specialists' workflow names, as the writing
        # workflows carry Writer's, and each resolves to the Assistant's own research/<mode>/<deliverable>/.
        self.assertEqual(len(specialist_workflows), 10)
        self.assertEqual(research_workflows(), specialist_workflows)
        for name in specialist_workflows:
            with self.subTest(workflow=name):
                self.assertEqual(workflow(name), ENTRY_ROOT / RESEARCH_DOMAIN / workflow_dir(name))
                self.assertTrue((workflow(name) / "SKILL.md").is_file())
                loaded = set(re.findall(r'skill_view\(name="([^"]+)"',
                                        (workflow(name) / "SKILL.md").read_text(encoding="utf-8")))
                self.assertTrue(loaded <= LOADED_BY_WORKFLOW, loaded)
        entries = [path for path in entry_docs() if path.name == "SKILL.md"]
        self.assertEqual(len(entries), len(ENTRIES))
        declared = {re.search(r"^name:\s*(\S+)", p.read_text(encoding="utf-8"), re.M).group(1)
                    for p in entries}
        self.assertEqual(len(declared), len(ENTRIES))
        self.assertTrue(phases.isdisjoint(declared | set(WORKFLOW_DIRS)))
        self.assertTrue(declared.isdisjoint(specialist_workflows))
        kernel = text(KERNEL / "SKILL.md")
        viewed = set(re.findall(r'skill_view\(name="([^"]+)"', kernel))
        self.assertFalse(viewed & {*phases, *(f"{role}-pipeline" for role in UNITS)})
        self.assertNotIn("skills.external_dirs", kernel)

    def test_caller_resource_paths_resolve_from_the_actual_owning_skill(self):
        owners = {COMMISSIONING: COMMISSIONING_SKILL,
                  **{workflow(name): workflow(name) / "SKILL.md" for name in research_workflows()}}
        docs = caller_docs()
        for owner, skill in owners.items():
            self.assertIn(skill, docs)
            for path in (doc for doc in docs if doc.is_relative_to(owner)):
                raw = path.read_text(encoding="utf-8")
                for target in re.findall(r"`([^`\n]+\.md)`", raw):
                    if "<" in target or "/" not in target:
                        continue
                    if target.startswith("${HERMES_SKILL_DIR}/"):
                        resolved = owner / target.removeprefix("${HERMES_SKILL_DIR}/")
                    else:
                        resolved = path.parent / target
                    self.assertTrue(resolved.is_file(), (path, target))


if __name__ == "__main__":
    unittest.main()
