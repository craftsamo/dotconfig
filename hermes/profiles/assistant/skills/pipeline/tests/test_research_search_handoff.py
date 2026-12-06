"""Declared caller/specialist contracts, not simulated runtime authorization."""

from pathlib import Path
import re
import unittest

import hermes_yaml as yaml

from _entries import ENTRIES
from _pair import PUBLIC_ROOT, private_config


ROOT = Path(__file__).resolve().parents[1]
UNITS = {
    "research": ("evidence-pack", "tradeoff-matrix", "fact-check", "guidance"),
    "search": ("lookup", "sweep", "hunt"),
}
# The caller's deliverable names and the specialist mode that serves each.
MODES = {
    "research": {"evidence-pack": "investigate", "tradeoff-matrix": "compare",
                 "fact-check": "verify", "guidance": "advise"},
    "search": {"lookup": "lookup", "sweep": "sweep", "hunt": "hunt"},
}
STAGES = ("plan", "build")
RETIRED_SEARCH_CARDS = ("survey-enumeration", "exhaustive-hunt")


def public_pipeline(domain):
    role = domain + "er"
    path = PUBLIC_ROOT / "hermes/profiles" / role / "skills" / "pipeline"
    if not (path / "SKILL.md").is_file():
        raise FileNotFoundError(path)
    return path


def text(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def kernel_stage(domain, tag):
    """The flattened <Plan> or <Build> section of the specialist's kernel."""
    raw = (public_pipeline(domain) / "SKILL.md").read_text(encoding="utf-8")
    match = re.search(rf"<{tag}>(.*?)</{tag}>", raw, re.S)
    assert match, (domain, tag)
    return " ".join(match.group(1).split())


class ResearchSearchHandoffTest(unittest.TestCase):
    def test_specialist_pipelines_come_from_this_checkout(self):
        for domain in UNITS:
            self.assertTrue(public_pipeline(domain).is_relative_to(PUBLIC_ROOT))

    def test_seven_caller_contracts_match_all_public_modes(self):
        self.assertEqual(sum(map(len, UNITS.values())), 7)
        for domain, units in UNITS.items():
            role = domain + "er"
            public = public_pipeline(domain)
            for phase in ("plan", "qa"):
                caller = ROOT / domain / phase
                self.assertEqual({p.stem for p in (caller / "references").glob("*.md")}, set(units))
                for unit in units:
                    with self.subTest(domain=domain, phase=phase, unit=unit):
                        self.assertIn(f"references/{unit}.md", text(caller / "SKILL.md"))
                        contract = text(caller / "references" / f"{unit}.md")
                        if phase == "plan":
                            self.assertIn(f"QA `{unit}`", contract)
                            self.assertIn("not required inputs for a purpose-first Plan", contract)
                        else:
                            self.assertIn(f"QA contract — {unit}", contract)
                            self.assertIn("agreed proposal or explicitly released settled brief", contract)
            self.assertEqual(set(MODES[domain]), set(units))
            for unit in units:
                mode = MODES[domain][unit]
                self.assertFalse((public / f"{mode}-{role}").exists())
                self.assertFalse((public / mode / "SKILL.md").exists())
                for stage, other in (("plan", "build"), ("build", "plan")):
                    name = f"{stage}-{mode}"
                    raw = (public / mode / stage / "SKILL.md").read_text(encoding="utf-8")
                    self.assertEqual(yaml.safe_load(raw.split("---\n", 2)[1])["name"], name)
                    self.assertFalse((public / mode / stage / "references").exists())
                    self.assertIn(f"(../{other}/SKILL.md)", raw)
                    self.assertIn(f"({mode}/{stage}/SKILL.md)", text(public / "SKILL.md"))
            for stage in STAGES:
                self.assertTrue(kernel_stage(domain, stage.capitalize()))
                self.assertFalse((public / f"{stage}-{role}").exists())
                self.assertFalse((public / "references" / f"{stage}.md").exists())

    def test_purpose_first_agreement_and_explicit_direct_build_both_survive(self):
        for domain in UNITS:
            caller = text(ROOT / domain / "plan" / "SKILL.md")
            public = kernel_stage(domain, "Plan")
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
        for domain in UNITS:
            caller = text(ROOT / domain / "plan" / "SKILL.md")
            public = kernel_stage(domain, "Plan")
            for token in ("no unapproved external search", "bounded preliminary Build",
                          "scope, output, budget and stop condition", "separate agreement",
                          "Preliminary agreement never releases main work", "conversation_id",
                          "specialist_call", "specialist_session"):
                self.assertIn(token, caller)
            self.assertIn("bounded preliminary Build", public)
            self.assertRegex(public, r"(?:agree the main work|Do not silently release the main work)")

    def test_search_is_resident_only_on_both_sides(self):
        raw = (ROOT / "search/execute/SKILL.md").read_text(encoding="utf-8")
        caller = " ".join(raw.split())
        public = text(public_pipeline("search") / "SKILL.md")
        self.assertIn("No detailed prebuilt spec is required to start Plan", caller)
        self.assertIn("is one conversation", caller)
        for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
            self.assertNotIn(gone, caller)
            self.assertNotIn(gone, public)
        for path in (ROOT / "search").rglob("*.md"):
            for gone in (*RETIRED_SEARCH_CARDS, "goal_mode", "goal_max_turns"):
                self.assertNotIn(gone, path.read_text(encoding="utf-8"), path.name)
        for marker in ("STATE:", "DECISION(Q<n>):", "AUTHORITY+:", "SCHEDULED: until=",
                       "kanban_complete"):
            self.assertNotIn(marker, public)

    def test_research_supports_direct_and_consuming_primary_with_authorized_one_shot_and_resident_work(self):
        caller = text(ROOT / "research/execute/SKILL.md")
        public = text(public_pipeline("research") / "SKILL.md")
        for token in ("creator", "marketer", "primary", "spec-gap", "granularity"):
            self.assertIn(token, caller)
            self.assertIn(token, public)
        self.assertIn("call researcher directly for standalone research", caller)
        self.assertIn("bounded authorized researcher inquiry may be one-shot", caller)
        self.assertIn('`kind="inquiry"` alone is not authorization', caller)
        self.assertIn('resident `kind="work"`', caller)
        for phase in ("plan", "execute"):
            contract = text(ROOT / "research" / phase / "SKILL.md")
            self.assertIn("When calling directly, Assistant owns and continues the Researcher work handle and `conversation_id`", contract)
            self.assertIn("Assistant uses only its own PRIMARY work handle", contract)
            self.assertNotIn("Use the existing work handle", contract)
            self.assertNotIn("work handle: `specialist_call` messages retain", contract)
            self.assertIn("heavy breadth", contract)
            self.assertIn("bounded preliminary depth discovery", contract.lower())
        self.assertIn("When routing through a primary, require the primary to return the agreed research proposal/scope alongside conclusions", caller)
        self.assertIn("questions, done criteria, source policy, budget and approved changes", caller)
        self.assertIn("Missing baseline means unverified", caller)
        self.assertIn("spec-gap through the primary before acceptance", caller)
        config = text(private_config())
        calls = config.split("### Specialist calls", 1)[1].split("Execution claims", 1)[0]
        self.assertIn("research/search planning dialogue before release", calls)
        self.assertIn("Planning dialogue is allowed without an execution release; execution requires released scope", calls)
        self.assertIn("that discipline permits purpose-first planning dialogue, not just released units", calls)

    def test_self_check_never_replaces_requester_acceptance(self):
        for domain in UNITS:
            caller = text(ROOT / domain / "qa" / "SKILL.md")
            public = kernel_stage(domain, "Build")
            self.assertIn("agreed proposal or explicitly released settled brief", caller)
            self.assertIn("self-check, not an external pass", caller)
            self.assertIn("scoring, criteria or correction limit", caller)
            self.assertIn("self-check", public)
            self.assertIn("acceptance", public)
            self.assertIn("remaining budget", public)
            self.assertIn("Plan", public)
            self.assertNotIn(public, caller)
            for path in (ROOT / domain / "qa" / "references").glob("*.md"):
                entry = public_pipeline(domain) / MODES[domain][path.stem] / "build/SKILL.md"
                verification = entry.read_text(encoding="utf-8")
                verification = verification.split("\n## Verification", 1)[1].split("\n## Handoff", 1)[0]
                self.assertNotIn(" ".join(verification.split()), text(path))
        research = text(ROOT / "research/qa/SKILL.md")
        self.assertIn("require the primary-relayed agreed research proposal/scope", research)
        self.assertIn("questions, done criteria, source policy, budget and approved changes", research)
        self.assertIn("explicitly authorized original settled brief only while unchanged", research)
        self.assertIn("Missing relayed baseline or authorized original settled brief means unverified", research)
        self.assertIn("request the missing baseline as a spec-gap through the primary", research)
        self.assertIn("No acceptance from purpose alone, conclusions alone or specialist self-QA", research)
        self.assertIn("Assistant must not reconstruct it from the original purpose", research)

    def test_assistant_menu_does_not_import_specialist_mode_entries(self):
        phases = {f"{mode}-{domain}er" for domain in UNITS for mode in MODES[domain].values()}
        phases |= {f"{stage}-{mode}" for domain in UNITS for mode in MODES[domain].values()
                   for stage in STAGES}
        phases |= {f"{phase}-{domain}er" for domain in UNITS for phase in STAGES}
        entries = [*ROOT.glob("*/SKILL.md"), *ROOT.glob("*/*/SKILL.md")]
        self.assertEqual(len(entries), len(ENTRIES))
        declared = {re.search(r"^name:\s*(\S+)", p.read_text(encoding="utf-8"), re.M).group(1)
                    for p in entries}
        self.assertEqual(len(declared), len(ENTRIES))
        self.assertTrue(phases.isdisjoint(declared))
        for path in [ROOT / "SKILL.md", *ROOT.glob("references/*/index.md")]:
            self.assertFalse(phases.intersection(re.findall(r'skill_view\(name="([^"]+)"', text(path))))
            self.assertNotIn("skills.external_dirs", text(path))

    def test_caller_resource_paths_resolve_from_the_actual_owning_entry(self):
        for domain in UNITS:
            for phase in ("plan", "execute", "qa"):
                entry = ROOT / domain / phase
                for path in entry.rglob("*.md"):
                    raw = path.read_text(encoding="utf-8")
                    for target in re.findall(r"`([^`\n]+\.md)`", raw):
                        if "<" in target or "/" not in target:
                            continue
                        if target.startswith("${HERMES_SKILL_DIR}/"):
                            resolved = entry / target.removeprefix("${HERMES_SKILL_DIR}/")
                        else:
                            resolved = path.parent / target
                        self.assertTrue(resolved.is_file(), (path, target))


if __name__ == "__main__":
    unittest.main()
