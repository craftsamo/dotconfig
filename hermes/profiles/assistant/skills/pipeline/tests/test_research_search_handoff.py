"""Declared caller/specialist contracts, not simulated runtime authorization."""

import re
import unittest

import hermes_yaml as yaml

from _entries import ENTRIES, KERNEL, entry, entry_docs
from _pair import PUBLIC_ROOT, private_config


# One caller domain whose entries serve both specialist profiles, by phase.
CALLER = {"plan": entry("plan-research"), "execute": entry("execute-research")}
UNITS = {
    "researcher": ("evidence-pack", "tradeoff-matrix", "fact-check", "guidance"),
    "searcher": ("lookup", "sweep", "hunt"),
}
# The caller's deliverable names and the specialist mode that serves each.
MODES = {
    "researcher": {"evidence-pack": "investigate", "tradeoff-matrix": "compare",
                   "fact-check": "verify", "guidance": "advise"},
    "searcher": {"lookup": "lookup", "sweep": "sweep", "hunt": "hunt"},
}
STAGES = ("plan", "build")
RETIRED_SEARCH_CARDS = ("survey-enumeration", "exhaustive-hunt")
# Searcher serves each unit through workflows at <method>/<deliverable> beside its pipeline/
# (the kernel), named <method>-<deliverable>; Researcher through a Plan and a Build entry per mode.
SEARCHER_WORKFLOWS = {
    "lookup": ("lookup/answer", "lookup/fact-pack"),
    "sweep": ("sweep/list",),
    "hunt": ("hunt/source-map",),
}


def public_pipeline(role):
    path = PUBLIC_ROOT / "hermes/profiles" / role / "skills" / "pipeline"
    if not (path / "SKILL.md").is_file():
        raise FileNotFoundError(path)
    return path


def serving_skills(role, unit):
    """``(name, SKILL.md)`` of each skill of the specialist that serves ``unit``."""
    public = public_pipeline(role)
    mode = MODES[role][unit]
    if role == "searcher":
        return [(directory.replace("/", "-", 1), public.parent / directory / "SKILL.md")
                for directory in SEARCHER_WORKFLOWS[unit]]
    return [(f"{stage}-{mode}", public / mode / stage / "SKILL.md") for stage in STAGES]


def verification_blocks(role, unit):
    """Each serving skill's own Verification section, up to its Handoff."""
    heading, end = ("\n### Verification", "\n### Handoff") if role == "searcher" else ("\n## Verification", "\n## Handoff")
    return [path.read_text(encoding="utf-8").split(heading, 1)[1].split(end, 1)[0]
            for name, path in serving_skills(role, unit) if name.startswith("build-") or role == "searcher"]


def text(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def kernel_stage(role, tag):
    """The flattened <Plan> or <Build> section of the specialist's kernel."""
    raw = (public_pipeline(role) / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(rf"<{tag}>(.*?)</{tag}>", raw, re.S)
    assert match, (role, tag)
    return " ".join(match.group(1).split())


class ResearchSearchHandoffTest(unittest.TestCase):
    def test_specialist_pipelines_come_from_this_checkout(self):
        for role in UNITS:
            self.assertTrue(public_pipeline(role).is_relative_to(PUBLIC_ROOT))

    def test_seven_caller_contracts_match_all_public_modes(self):
        self.assertEqual(sum(map(len, UNITS.values())), 7)
        every_unit = {unit for units in UNITS.values() for unit in units}
        self.assertNotIn("qa-research", ENTRIES)
        for phase in ("plan", "execute"):
            self.assertEqual(
                {p.stem for p in (CALLER[phase] / "references").glob("*.md")}, every_unit)
        for role, units in UNITS.items():
            public = public_pipeline(role)
            for phase in ("plan", "execute"):
                caller = CALLER[phase]
                for unit in units:
                    with self.subTest(role=role, phase=phase, unit=unit):
                        self.assertIn(f"references/{unit}.md", text(caller / "SKILL.md"))
                        contract = text(caller / "references" / f"{unit}.md")
                        if phase == "plan":
                            self.assertIn(f"QA `{unit}`", contract)
                            self.assertIn("not required inputs for a purpose-first Plan", contract)
                        else:
                            self.assertIn(f"QA contract — {unit}", contract)
                            self.assertIn("agreed proposal or explicitly released settled brief", contract)
            self.assertEqual(set(MODES[role]), set(units))
            for unit in units:
                mode = MODES[role][unit]
                self.assertFalse((public / f"{mode}-{role}").exists())
                self.assertFalse((public / mode / "SKILL.md").exists())
                if role == "searcher":
                    self.assertFalse((public / mode).exists())
                    for name, path in serving_skills(role, unit):
                        raw = path.read_text(encoding="utf-8")
                        self.assertEqual(yaml.safe_load(raw.split("---\n", 2)[1])["name"], name)
                        self.assertFalse((path.parent / "references").exists())
                        self.assertIn(f"(../{path.parent.parent.name}/{path.parent.name}/SKILL.md)",
                                      text(public / "SKILL.md"))
                        for heading in ("## Inputs", "## Plan", "## Build"):
                            self.assertIn(f"\n{heading}\n", raw)
                    continue
                for stage, other in (("plan", "build"), ("build", "plan")):
                    name = f"{stage}-{mode}"
                    raw = (public / mode / stage / "SKILL.md").read_text(encoding="utf-8")
                    self.assertEqual(yaml.safe_load(raw.split("---\n", 2)[1])["name"], name)
                    self.assertFalse((public / mode / stage / "references").exists())
                    self.assertIn(f"(../{other}/SKILL.md)", raw)
                    self.assertIn(f"({mode}/{stage}/SKILL.md)", text(public / "SKILL.md"))
            for stage in STAGES:
                self.assertTrue(kernel_stage(role, stage.capitalize()))
                self.assertFalse((public / f"{stage}-{role}").exists())
                self.assertFalse((public / "references" / f"{stage}.md").exists())

    def test_each_unit_kind_names_its_specialist(self):
        # One domain serves both specialists, so the pairing lives in the Plan tables, not in the tree.
        rows = [line for line in (CALLER["plan"] / "SKILL.md").read_text(encoding="utf-8").splitlines()
                if line.startswith("|")]
        for role, units in UNITS.items():
            specialist = role.capitalize()
            for unit in units:
                with self.subTest(role=role, unit=unit):
                    unit_rows = [row for row in rows if row.startswith(f"| **{unit.capitalize()} unit** |")]
                    self.assertEqual(len(unit_rows), 1)
                    self.assertTrue(unit_rows[0].startswith(f"| **{unit.capitalize()} unit** | {specialist} |"))
                    leaf_rows = [row for row in rows if row.endswith(f"| `references/{unit}.md` |")]
                    self.assertEqual(len(leaf_rows), 1)
                    self.assertTrue(leaf_rows[0].startswith(f"| {specialist} |"))

    def test_purpose_first_agreement_and_explicit_direct_build_both_survive(self):
        for role in UNITS:
            caller = text(CALLER["plan"] / "SKILL.md")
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
            caller = text(CALLER["plan"] / "SKILL.md")
            public = kernel_stage(role, "Plan")
            for token in ("no unapproved external search", "bounded preliminary Build",
                          "scope, output, budget and stop condition", "separate agreement",
                          "Preliminary agreement never releases main work", "conversation_id",
                          "specialist_call", "specialist_session"):
                self.assertIn(token, caller)
            self.assertIn("bounded preliminary Build", public)
            self.assertRegex(public, r"(?:agree the main work|Do not silently release the main work)")

    def test_searcher_is_resident_only_on_both_sides(self):
        raw = (CALLER["execute"] / "SKILL.md").read_text(encoding="utf-8")
        caller = " ".join(raw.split())
        public = text(public_pipeline("searcher") / "SKILL.md")
        self.assertIn("Every Searcher unit is a resident session, never an A2A inquiry", caller)
        self.assertIn("Every Searcher unit is a resident session", text(CALLER["plan"] / "SKILL.md"))
        self.assertIn("No detailed prebuilt spec is required to start Plan", caller)
        self.assertIn("is one conversation", caller)
        for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
            self.assertNotIn(gone, caller)
            self.assertNotIn(gone, public)
        docs = entry_docs(("plan-research", "execute-research"))
        for phase in CALLER.values():
            self.assertIn(phase / "SKILL.md", docs)
        for path in docs:
            for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
                self.assertNotIn(gone, path.read_text(encoding="utf-8"), path.name)
        for marker in ("STATE:", "DECISION(Q<n>):", "AUTHORITY+:", "SCHEDULED: until=",
                       "kanban_complete"):
            self.assertNotIn(marker, public)

    def test_research_supports_direct_and_consuming_primary_with_authorized_one_shot_and_resident_work(self):
        caller = text(CALLER["execute"] / "SKILL.md")
        public = text(public_pipeline("researcher") / "SKILL.md")
        for token in ("creator", "marketer", "primary", "spec-gap", "granularity"):
            self.assertIn(token, caller)
            self.assertIn(token, public)
        self.assertIn("call researcher directly for standalone research", caller)
        self.assertIn("bounded authorized researcher inquiry may be one-shot", caller)
        self.assertIn('`kind="inquiry"` alone is not authorization', caller)
        self.assertIn('resident `kind="work"`', caller)
        for phase in ("plan", "execute"):
            contract = text(CALLER[phase] / "SKILL.md")
            self.assertIn("When calling directly, Assistant owns and continues the Researcher work handle and `conversation_id`", contract)
            self.assertIn("Assistant uses only its own PRIMARY work handle", contract)
            self.assertNotIn("Use the existing work handle", contract)
            self.assertNotIn("work handle: `specialist_call` messages retain", contract)
            self.assertIn("heavy breadth", contract)
            self.assertIn("bounded preliminary depth discovery", contract.lower())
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
            caller = text(CALLER["execute"] / "SKILL.md")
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
                path = CALLER["execute"] / "references" / f"{unit}.md"
                for verification in verification_blocks(role, unit):
                    self.assertNotIn(" ".join(verification.split()), text(path))
        research = text(CALLER["execute"] / "SKILL.md")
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
        execute = text(CALLER["execute"] / "SKILL.md")
        acceptance = execute.split("## Acceptance", 1)[1].split("## Long retrievals", 1)[0]
        for phrase in ("agreed proposal or explicitly released settled brief",
                       "No acceptance from purpose alone, conclusions alone or specialist self-QA",
                       "A missing coverage statement means not gateable",
                       "a citation the researcher never retrieved fails the unit",
                       "pattern-filled URL fails the unit",
                       *(f"references/{unit}.md" for units in UNITS.values() for unit in units)):
            self.assertIn(phrase, acceptance)

    def test_assistant_menu_does_not_import_specialist_mode_entries(self):
        phases = {f"{mode}-{role}" for role in UNITS for mode in MODES[role].values()}
        phases |= {name for role, units in UNITS.items() for unit in units
                   for name, _ in serving_skills(role, unit)}
        phases |= {f"{phase}-{role}" for role in UNITS for phase in STAGES}
        entries = [path for path in entry_docs() if path.name == "SKILL.md"]
        self.assertEqual(len(entries), len(ENTRIES))
        declared = {re.search(r"^name:\s*(\S+)", p.read_text(encoding="utf-8"), re.M).group(1)
                    for p in entries}
        self.assertEqual(len(declared), len(ENTRIES))
        self.assertTrue(phases.isdisjoint(declared))
        kernel = text(KERNEL / "SKILL.md")
        self.assertFalse(phases.intersection(re.findall(r'skill_view\(name="([^"]+)"', kernel)))
        self.assertNotIn("skills.external_dirs", kernel)

    def test_caller_resource_paths_resolve_from_the_actual_owning_entry(self):
        for name in ("plan-research", "execute-research"):
            owner = entry(name)
            docs = entry_docs([name])
            self.assertIn(owner / "SKILL.md", docs)
            for path in docs:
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
