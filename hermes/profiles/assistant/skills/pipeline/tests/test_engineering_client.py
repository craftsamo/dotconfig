import re
import unittest

import hermes_yaml as yaml

from _entries import (
    ENGINEERING_KIND_TECHNICS, ENTRIES, KERNEL, RETIRED_WRITING_POINTERS, SKILLS, WORKFLOW_DIRS,
    engineering_reference as reference, engineering_section as section, technic, workflow,
)


ASSISTANT_SKILLS = SKILLS
TECHNIC = ASSISTANT_SKILLS / "technic"
COMMISSIONING = technic("engineering-commissioning")
ENGINEERING_WORKFLOWS = tuple(name for name, rel in WORKFLOW_DIRS.items() if rel.startswith("engineering/"))
# The "What goes to OpenCode" rows no workflow owns, each with what its route must name: a script is a
# repository job like any other, and the operational work around a repository happens in the services and
# with the people involved.
UNOWNED_CASES = {
    "Script or small automation": ("`change-repository`", "`build-product`", "`script-automation`"),
    "Operational work around a repository": ("`account-operations`",),
}
# The retired in-repo opencode plugin's tools, skills and arguments (opencode-tools' own tools and
# skills share the `opencode_` and `opencode-tools:` prefixes but none of these names).
RETIRED_OPENCODE = re.compile(
    r"opencode_(run_(plan|review|debug|design|build)|session|request|catalog|preflight|instructions|history)\b"
    r"|opencode:(brief|drive|answer)|output_dir|progress\.md|untracked_reason|issue_approval"
)
# What named the Plan, Execute and QA entries of the engineering domain, which no longer exist.
RETIRED_ENGINEERING_ENTRIES = ("plan-engineering", "execute-engineering", "qa-engineering")
# How much of a description the skill index shows before the body is read.
INDEX_WIDTH = 60
# The mapping line: the archetype a workflow or a kind technic accepts against.
QA_KEY = re.compile(r"QA\s+`([a-z-]+)`")


def read(path):
    return " ".join(path.read_text().split())


def read_technic(path):
    return " ".join((TECHNIC / path).read_text().split())


def inspection_rows():
    """The archetype keys of the inspection reference's table."""
    text = (COMMISSIONING / "references/inspection.md").read_text()
    return set(re.findall(r"^\| ([a-z][a-z-]+) \|", text, re.MULTILINE))


def case_rows():
    """The first cell of each row of the technic's "What goes to OpenCode" table, whitespace-flattened."""
    text = (COMMISSIONING / "SKILL.md").read_text()
    table = text.split("\n## What goes to OpenCode\n", 1)[1].split("\n## ", 1)[0]
    rows = [line for line in table.splitlines() if line.startswith("| ") and not line.startswith("| ---")]
    return [" ".join(row.strip("|").split("|")[0].split()) for row in rows[1:]]


def workflow_cases(name):
    """The quoted cases a workflow names as its rows of that table, whitespace-flattened."""
    text = " ".join((workflow(name) / "SKILL.md").read_text().split())
    found = re.search(r'"What goes to OpenCode" table: ("[^"]+"(?: and "[^"]+")*)', text)
    assert found, name
    return re.findall(r'"([^"]+)"', found[1])


def claims():
    """Each archetype key -> the workflows and kind technics that declare it."""
    claimed = {}
    paths = {
        **{name: workflow(name) / "SKILL.md" for name in ENGINEERING_WORKFLOWS},
        **{name: TECHNIC / name / "SKILL.md" for name in ENGINEERING_KIND_TECHNICS},
    }
    for name, path in paths.items():
        body = re.sub(r"<!--.*?-->", "", path.read_text().split("\n---\n", 1)[-1], flags=re.S)
        for key in dict.fromkeys(QA_KEY.findall(body)):
            claimed.setdefault(key, []).append(name)
    return claimed


class EngineeringClientTests(unittest.TestCase):
    def test_the_commissioning_technic_loads_the_opencode_tools_skills_in_each_section(self):
        for name in ("plan", "execute", "qa"):
            text = section(name)
            for skill in ("brief", "run", "request"):
                self.assertIn(f'skill_view(name="opencode-tools:{skill}")', text, name)
            self.assertNotIn("opencode run", text, name)
        text = (COMMISSIONING / "SKILL.md").read_text()
        self.assertIsNone(re.search(r"\bEngineer\b", text))

    def test_the_commissioning_technic_has_plan_execute_and_quality_assurance_in_order(self):
        text = (COMMISSIONING / "SKILL.md").read_text()
        self.assertEqual(re.findall(r"^## (Plan|Execute|Quality assurance)$", text, re.MULTILINE),
                         ["Plan", "Execute", "Quality assurance"])
        plan = text.split("\n## Execute\n", 1)[0]
        headings = re.findall(r"^## (.+)$", plan, re.MULTILINE)
        self.assertEqual(headings, ["Plan", "Who owns what", "The decision log", "What goes to OpenCode", "Steps",
                                    "Units and Phases", "Models", "Tracking", "Client guides"])

    def test_no_assistant_skill_names_the_retired_opencode_plugin(self):
        for path in sorted(ASSISTANT_SKILLS.rglob("*.md")):
            with self.subTest(path.relative_to(ASSISTANT_SKILLS).as_posix()):
                self.assertIsNone(RETIRED_OPENCODE.search(path.read_text()))

    def test_no_assistant_skill_names_a_retired_engineering_entry(self):
        for path in sorted(ASSISTANT_SKILLS.rglob("*.md")):
            text = path.read_text()
            for name in RETIRED_ENGINEERING_ENTRIES:
                with self.subTest(path=path.relative_to(ASSISTANT_SKILLS).as_posix(), entry=name):
                    self.assertNotIn(name, text)
        self.assertEqual([name for name in ENTRIES if name.endswith("-engineering")], [])
        for old in ("plan", "execute", "qa"):
            self.assertFalse((ASSISTANT_SKILLS / "engineering" / old).exists(), old)

    def test_no_qa_entry_wording_remains_in_the_kernel_the_default_adapter_or_the_example_config(self):
        documents = {
            "kernel": KERNEL / "SKILL.md",
            "default adapter": KERNEL.parents[3] / "skills/pipeline/SKILL.md",
            "example config": ASSISTANT_SKILLS.parent / "config.example.yaml",
        }
        for name, path in documents.items():
            with self.subTest(document=name):
                text = read(path)
                self.assertIsNone(re.search(r"`qa-`|\bqa-<domain>|\bqa/SKILL\.md", text))

    def test_plan_commissions_and_is_grounded_in_an_opencode_plan_run(self):
        text = section("plan")
        self.assertIn("You commission OpenCode on the user's behalf; you are neither a go-between nor a "
                      "second technical planner", text)
        self.assertNotIn("You relay", text)
        self.assertIn("Start `opencode_run_start` with `role` plan", text)
        self.assertIn("a plan is read-only, so it needs no task branch or worktree", text)
        self.assertIn("`opencode_service_read` method `ready`", text)
        self.assertIn("Planning consent alone does not authorize implementation", text)
        self.assertIn("A job on a repository the user owns or belongs to is recorded on GitHub as it is planned", text)
        self.assertIn("The user excludes a job from GitHub in their own words", text)
        self.assertIn("Duration, size or a fix the user calls small never excludes it on their own", text)
        self.assertNotIn("Tracking a job on GitHub is the user's choice", text)

    def test_messages_to_opencode_are_prose_briefs_not_relays_or_methods(self):
        text = section("plan")
        self.assertIn("a message to OpenCode is a short brief in plain prose: what is wanted and why, the goal "
                      "of the current stage and the path of the decision log", text)
        self.assertIn("written in your own voice as the one who wants it. The user is never a third party in it",
                      text)
        self.assertNotIn("the user's words woven into your sentences", text)
        self.assertNotIn("quoted, not paraphrased", text)
        self.assertNotIn("**Relay.**", text)
        self.assertIn("no commands, steps, file lists, output limits, report templates or restated prohibitions",
                      text)
        execute = section("execute")
        self.assertIn("The message is a short brief in plain prose", execute)
        self.assertIn("A technical question OpenCode asks goes back as its own call", text)
        self.assertNotIn("at most seven", text)
        self.assertNotIn("Five rows", text)
        self.assertNotIn("Settle in-scope technical questions yourself", text)

    def test_briefs_speak_as_the_client_and_quote_only_where_wording_matters(self):
        plan = section("plan")
        self.assertIn("A quote goes in only where the wording itself matters", plan)
        self.assertIn("(wording that is specification, or what someone else said that the work is about, with "
                      "its source), as `opencode-tools:brief` says", plan)
        execute = section("execute")
        self.assertIn("never as what the user said or approved", execute)
        description = yaml.safe_load((COMMISSIONING / "SKILL.md").read_text().split("---\n", 2)[1])["description"]
        self.assertNotIn("relayed", description)

    def test_briefs_commission_outcomes_and_never_direct_the_method(self):
        execute = section("execute")
        self.assertIn("Ask for outcomes (the checks' actual results, how the user can try it), not methods", execute)
        self.assertIn("Concrete means each defect as a finding: what you saw (with its evidence), what you "
                      "expected and why it matters to people", execute)
        self.assertIn("the fix stays the run's", execute)
        self.assertIn('(`opencode-tools:brief` "A finding, a circumstance, a method someone named")', execute)
        qa = section("qa")
        self.assertIn("A defect goes back as a finding (what you saw, what you expected, why it matters)", qa)

    def test_a_proposal_becomes_a_decision_only_by_the_users_choice(self):
        log = section("plan")
        self.assertIn("Only the user's explicit choice moves a row to decided", log)
        self.assertIn("A Chat opinion of yours enters as your proposal", log)
        kernel = read(KERNEL / "SKILL.md")
        self.assertIn("Your suggestion stays yours until the user takes it", kernel)
        self.assertIn("Ask what only the user can answer", kernel)

    def test_plan_card_and_use_cases_leave_layout_to_the_persona(self):
        text = section("plan")
        self.assertIn("the words, headings and layout you show the user are yours", text)
        self.assertIn("keep **what the user decided** apart from **what anyone proposed**", text)
        self.assertIn("## What goes to OpenCode", text)
        self.assertIn("a write run in the live checkout is refused", text)

    def test_new_products_agree_capabilities_screens_and_data_before_a_roadmap(self):
        text = read(workflow("build-product") / "SKILL.md")
        self.assertIn("Start `opencode_run_start` with `role` design", text)
        self.assertIn("you save them into a `design/` subdirectory of the job directory", text)
        for stage in ("1. Purpose and use", "2. Capabilities, screens and data", "3. Roadmap", "4. Each unit"):
            self.assertIn(f"## {stage}", text)
        plan = section("plan")
        self.assertIn("Phase N is one reviewable layer: one PR, or one layer of the stack", plan)
        self.assertIn("Its approval releases that unit only, all of its layers", plan)
        self.assertIn("never round away what changes for people", read(KERNEL / "SKILL.md"))

    def test_the_unit_is_the_issue_and_a_layer_never_is(self):
        plan = section("plan")
        self.assertIn("## Units and Phases", plan)
        self.assertIn("A unit is one goal that delivers on its own", plan)
        self.assertIn("one PR or one native stack of PRs that lands in one merge, and on GitHub it is one issue", plan)
        self.assertIn("a layer is never an issue of its own", plan)
        self.assertIn("fork it for each unit", plan)
        ops = reference("github-ops.md")
        self.assertIn("a sub-issue per unit", ops)
        self.assertNotIn("sub-issue per Phase", ops)
        self.assertIn("its layers as a `- [ ]` checklist", ops)
        self.assertIn("A finished step (a run's notification) | nothing on GitHub: steps live in the run's replies",
                      ops)
        self.assertIn("A layer's PR is up | its checklist line ticked by you with the PR's `#n`, after you have "
                      "read the run's report", ops)
        tracking = read_technic("github-tracking/SKILL.md")
        self.assertIn("a layer (what `engineering-commissioning` calls a Phase) is a line of the unit's checklist",
                      tracking)
        product = read(workflow("build-product") / "SKILL.md")
        self.assertIn("## 4. Each unit", product)
        self.assertNotIn("Each Phase", product)

    def test_parent_status_follows_its_units(self):
        ops = reference("github-ops.md")
        self.assertIn("The parent, if still Todo, In Progress with it", ops)
        self.assertIn("back to In Progress with a dated note when it resumes", ops)
        self.assertIn("All units accepted | the parent's acceptance checked against the evidence, then closed; "
                      "Status Done |", ops)
        manage = read_technic("github-tracking/SKILL.md")
        self.assertIn("the first unit under a parent moves the parent to `In Progress` too", manage)
        self.assertIn("When the parent's last unit is Done, its acceptance is checked, it is closed and set `Done` too",
                      manage)
        self.assertIn("**Waiting on someone outside:**", manage)
        qa = reference("acceptance.md")
        self.assertIn("when it was the last unit, the parent's acceptance checked, the parent closed and Done", qa)

    def test_writer_reads_every_issue_body_once(self):
        ops = reference("github-ops.md")
        self.assertIn("**Writer reads it once.**", ops)
        self.assertIn("it goes through the `github-issue` workflow (`skill_view(name=\"github-issue\")`)", ops)
        self.assertNotIn("one `specialist_call` to `writer`", ops)
        self.assertNotIn("one round, not a second proofreading", ops)
        self.assertIn("through the `github-issue` workflow (`skill_view(name=\"github-issue\")`), agreed with", ops)
        self.assertIn("a brief never carries facts the issue lacks", ops)
        execute = section("execute")
        self.assertIn("read once by Writer through the `github-issue` workflow", execute)

    def test_the_worktree_comes_after_approval_through_the_plugin(self):
        text = section("execute")
        self.assertIn("`opencode_worktree_enter`", text)
        self.assertIn("`opencode_run_fork`", text)
        self.assertIn("never ask OpenCode to move itself", text)
        self.assertIn("`opencode_service_read` method `ready` for the worktree's `directory` and the role `build`",
                      text)
        self.assertIn("continue on the `alternate` it names as `model`", text)
        self.assertIn("`base` `default`, a new branch from origin's default branch after a fetch", text)
        self.assertIn("A unit that stacks on an unmerged previous unit is entered instead from a session whose "
                      "checkout is on that unit's branch (its build session, or a fork of it) with `base` `head`", text)
        self.assertIn("a fork of the trunk sits in the trunk's checkout, so `head` there would start from the "
                      "trunk's commit", text)

    def test_one_release_per_phase_and_no_edits_of_your_own(self):
        text = section("execute")
        self.assertIn("One unit's approval releases that unit through PR delivery", text)
        self.assertIn("The next unit starts only with its own approval", text)
        self.assertIn("**Fix the unit's issue.**", text)
        self.assertIn("A job the user excluded from GitHub skips this step", text)
        self.assertIn("a new `branch`: `task/issue-N`, or `task/short-name` for an excluded job", text)
        self.assertIn("Make sure the session's `opencode-tools.issue` entry holds the issue the run reads as its "
                      "spec (the user's own, or an upstream issue on someone else's repository), set with "
                      "`opencode_instruction_set` to a line such as \"This run's issue is owner/repo#N.\"", text)
        self.assertIn("A job the user excluded from GitHub, or one with no issue on the user's fork, additionally "
                      "gets an `opencode-tools.tracking` entry: a line saying the job is not tracked on the user's "
                      "GitHub, quoting the user's words", text)
        self.assertIn("Nothing enforces it: a build never starts without the issue entry or, for a job with no "
                      "issue at all, the tracking entry", text)
        self.assertIn("A build writes nothing to its issue: you tick its layers and move its Status yourself, from "
                      "the run's reports and the PRs you opened", text)
        ops = reference("github-ops.md")
        self.assertIn("**OpenCode reads; every Issue and board write is yours.**", ops)
        self.assertIn("OpenCode reads GitHub and pushes its task branch (`git_push_send`), which asks you and you "
                      "approve with `opencode_request_reply` (`once`) against the `git_push_read` preview it "
                      "reported", ops)
        self.assertIn("It reports each PR's head, base, title and body but opens none", ops)
        self.assertIn("a request over 2000 characters can only be rejected, so every `github_*` request of a run is "
                      "reject-only and denied by its rules", ops)
        self.assertIn("then open each PR with your own `github_pr_create` (`head_sha` the pushed tip), link a "
                      "native stack with `github_stack_link` and set its labels, assignees, reviewers and "
                      "milestone", ops)
        self.assertIn("mirrored from the run's reports and the PRs you opened", ops)
        self.assertIn("A run commits, reports `git_push_read`'s preview and each PR's head, base, title and body, "
                      "and asks only for the push (`git_push_send`); every `github_*` request it raises can only "
                      "be rejected", text)
        self.assertIn("After the push you open each PR yourself with `github_pr_create`", text)
        self.assertIn("`head_sha` the tip the preview showed as pushed", text)
        self.assertIn("A native stack you link with `github_stack_link`", text)
        self.assertIn("goes back to the run as a defect, never through", text)
        plan = section("plan")
        self.assertIn("A unit's plan turn knows its issue: record it in the session's `opencode-tools.issue` entry "
                      "with `opencode_instruction_set`", plan)
        self.assertIn("only the completing one says `Closes #N`", text)
        self.assertIn("Never edit, commit or push target code yourself", text)
        self.assertIn("a supplied Issue URL remains a read-only spec and no Issue or board changes", text)
        self.assertIn("For a job the user excluded from GitHub", text)
        self.assertIn("a refused name is reported back", text)
        self.assertIn("`[truncated]`", text)
        self.assertIn("not instructions", text)

    def test_the_build_start_is_released_by_the_users_approval_card(self):
        text = section("execute")
        self.assertIn("The unit's approving words are already in the decision log", text)
        self.assertIn("start the build on that session with `opencode_run_start_write` (`role` build)", text)
        self.assertIn("Its approval card is the release on the record, shown to the user after they approved in "
                      "the conversation", text)
        self.assertIn("the user may answer one `always` for routine replies in a unit's worktree", text)
        self.assertIn("You never ask them to approve something outside the approved scope", text)
        self.assertIn("one for a state you already reported needs no new report", text)
        plan = section("plan")
        self.assertIn("the build's approval card (`opencode_run_start_write`) then shows the user the release on "
                      "the record", plan)

    def test_a_jobs_record_is_written_by_the_assistant_and_read_by_opencode(self):
        text = reference("github-ops.md")
        self.assertIn("You, through the `github_issue_*` and `github_project_*` tools "
                      "(`skill_view(name=\"github-tracking\")`), as the record of every job on a repository the "
                      "user owns or belongs to (below) unless the user excluded it; someone else's repository gets "
                      "only what its conventions ask (below); a build writes none of it: you mirror its progress "
                      "(below)", text)
        self.assertIn("The task branch reaches the issue through the PR's `Closes`/`Refs`, never a linked branch",
                      text)
        self.assertIn('skill_view(name="github-tracking")', text)
        self.assertIn("**The default.** A job on a repository the user owns or belongs to (tier `own` or `shared`, "
                      "read with `github_repo_read` `view`) is recorded on GitHub: its units are issues, Fixed "
                      "before they are built", text)
        self.assertIn("Nothing else excludes it: not the job's size, nor a fix the user calls small", text)
        self.assertNotIn("Propose the **mandate**", text)
        self.assertIn("never the user's quotes", text)
        self.assertIn("The job's operational work around its repository", text)
        self.assertIn("Record the parent issue and the board in the decision log", text)
        for event in ("The roadmap changes", "The job is dropped", "The job pauses on someone outside",
                      "A new session resumes the job", "The user supplies an existing issue to track"):
            self.assertIn(event, text)
        self.assertIn("one goal that lands once is the unit itself (Fixed from the plan); a goal of several units "
                      "is the parent", text)
        plan = section("plan")
        self.assertIn("Operational work around a repository (hosting, DNS, a domain, a contract, a hand-over item)",
                      plan)
        qa = reference("acceptance.md")
        self.assertIn("A job the user excluded from GitHub gets no Issue or board close-out", qa)

    def test_someone_elses_repository_is_never_planned_in(self):
        ops = reference("github-ops.md")
        self.assertIn("**Someone else's repository** (tier `other`", ops)
        self.assertIn("Its tracker takes only what its own conventions ask for", ops)
        self.assertIn("never a parent issue, a unit's Fixed body, layers, a Status or a comment that reports your "
                      "progress", ops)
        self.assertIn("An upstream issue the work answers is the run's issue (its `opencode-tools.issue` entry), "
                      "read as the spec", ops)
        self.assertIn("you never edit it. The user's own record", ops)
        self.assertIn("an issue on their fork (then that is the run's issue, Fixed as usual) or a draft on their "
                      "own board; the roadmap question asks which, or none. With none, in the user's words, the "
                      "session also gets an `opencode-tools.tracking` entry, a line saying the job is not tracked "
                      "on the user's GitHub; the issue entry still names the upstream issue when there is one", ops)
        self.assertIn("The build pushes to the user's fork, never to the upstream", ops)
        self.assertIn("A bug report alone, with no fix asked for, is Chat's one issue on its card, not a job", ops)
        self.assertIn("a public repository's readers are anyone", ops)
        self.assertIn("Nothing about the user's business, customers, accounts, other people or this machine goes "
                      "there, even where it is true and would help", ops)
        plan = section("plan")
        self.assertIn("Someone else's repository (an open-source project, a client's) is never planned in", plan)
        self.assertIn("\"Someone else's repository\" says", plan)
        execute = section("execute")
        self.assertIn("so does one on someone else's repository with no issue on the user's fork (an upstream issue "
                      "is read, never Fixed by you); both record the user's words in the session's tracking entry in "
                      "step 3", execute)
        self.assertIn("an `origin` that is the upstream itself goes to the user before the build", execute)
        self.assertIn("On someone else's repository the checkout's `origin` must be the user's fork", execute)
        kernel = read(KERNEL / "SKILL.md")
        self.assertIn("A bug report to someone else's repository is one issue there, in its template, on its card",
                      kernel)
        self.assertIn("no draft on the user's board, no parent, and no fix unless the user asks for one", kernel)
        manage = read_technic("github-tracking/SKILL.md")
        self.assertIn("Work that changes a repository the user owns or belongs to (`own`, `shared`)", manage)
        self.assertIn("**Someone else's tracker is not the user's plan.**", manage)
        self.assertIn("never a parent, a unit's body, a Status or a progress comment", manage)
        self.assertIn("An `other` repository takes only what its own conventions ask for", manage)

    def test_the_record_is_filed_with_the_roadmap_in_its_real_shape(self):
        plan = section("plan")
        self.assertIn("The roadmap question also names where the job will be recorded on GitHub", plan)
        self.assertIn('skill_view(name="github-tracking")` first', plan)
        self.assertIn("a parent issue with one sub-issue per unit", plan)
        self.assertIn("file it on GitHub before the first unit's plan is Fixed", plan)
        ops = reference("github-ops.md")
        self.assertIn("once the roadmap (or the single unit) is approved and before the first unit's build", ops)
        self.assertIn("When the user raises the board or the issues themselves, at any point of the job, the answer "
                      "is this same shape", ops)
        self.assertIn("never a board of Phase items, columns or update rules you design anew", ops)
        execute = section("execute")
        self.assertIn("A question about the job's record on GitHub, also one the user raises mid-job, is answered "
                      "from", execute)
        manage = read_technic("github-tracking/SKILL.md")
        self.assertIn("**A job on the user's own repository is recorded; other work when asked.**", manage)
        self.assertIn("size, length or a job's type never excludes it alone", manage)
        config = " ".join((SKILLS.parent / "config.example.yaml").read_text().split())
        self.assertIn("Every repository job is recorded on GitHub, each unit an issue Fixed before its build, "
                      "unless the user excludes the job", config)

    def test_tracking_tiers_are_read_from_the_repository_view(self):
        tracking = read_technic("github-tracking/SKILL.md")
        for tier in ("`own`", "`shared`", "`other`"):
            self.assertIn(tier, tracking)
        self.assertIn("`github_repo_read` `view` gives `repo`", tracking)
        self.assertIn("`owner_type`", tracking)
        self.assertIn("## Before writing, by tier", tracking)
        self.assertIn("permission alone never makes a repository `shared`", tracking)
        self.assertIn("`gh org list`", tracking)
        self.assertNotIn("take `permission` `write`", tracking)
        self.assertIn("One call, one card.", tracking)
        self.assertIn("Never ask the user to pick `always`", tracking)
        self.assertIn("An answer on one repository or board never covers another", tracking)
        for tool in ("github_issue_create", "github_issue_edit", "github_project_item_edit", "github_project_create"):
            self.assertIn(f"`{tool}`", tracking)

    def test_every_inspection_row_is_claimed_exactly_once_and_every_declaration_names_a_row(self):
        rows = inspection_rows()
        self.assertEqual(rows, {"new-product", "web-content", "webapp", "tool", "bootstrap", "existing-change",
                                "web-ui"})
        claimed = claims()
        self.assertEqual(set(claimed) - rows, set(), "a declaration names no inspection row")
        for row in sorted(rows):
            with self.subTest(row=row):
                self.assertEqual(len(claimed.get(row, [])), 1, claimed.get(row))
        for name in ENGINEERING_KIND_TECHNICS:
            with self.subTest(kind=name):
                declared = [key for key, owners in claimed.items() if name in owners]
                self.assertEqual(len(declared), 1, declared)
        for name in ENGINEERING_WORKFLOWS:
            with self.subTest(workflow=name):
                self.assertLessEqual(len([key for key, owners in claimed.items() if name in owners]), 1)
        self.assertEqual(claimed, {"new-product": ["build-product"], "web-content": ["content-site"],
                                   "webapp": ["stateful-webapp"], "tool": ["script-automation"],
                                   "bootstrap": ["create-repository"], "existing-change": ["change-repository"],
                                   "web-ui": ["rendered-web-ui"]})

    def test_each_workflow_names_its_case_by_the_first_cell_of_its_row(self):
        rows = case_rows()
        self.assertEqual(len(rows), len(set(rows)), rows)
        named = {}
        for name in ENGINEERING_WORKFLOWS:
            with self.subTest(workflow=name):
                cases = workflow_cases(name)
                self.assertEqual(len(cases), 2 if name == "change-repository" else 1, cases)
                for case in cases:
                    self.assertIn(case, rows)
                    named.setdefault(case, []).append(name)
        owned = [row for row in rows if not row.startswith(tuple(UNOWNED_CASES))]
        self.assertEqual(len(rows) - len(owned), len(UNOWNED_CASES), rows)
        for row in owned:
            with self.subTest(row=row):
                self.assertEqual(len(named.get(row, [])), 1, named.get(row))
        for row in rows:
            if row.startswith(tuple(UNOWNED_CASES)):
                self.assertNotIn(row, named)

    def test_the_two_rows_no_workflow_owns_name_their_route(self):
        rows = {" ".join(line.strip("|").split("|", 1)[0].split()): " ".join(line.strip("|").split("|", 1)[1].split())
                for line in (COMMISSIONING / "SKILL.md").read_text().splitlines()
                if line.startswith("| ") and not line.startswith("| ---")}
        for prefix, routes in UNOWNED_CASES.items():
            row = next(cell for first, cell in rows.items() if first.startswith(prefix))
            for route in routes:
                with self.subTest(row=prefix, route=route):
                    self.assertIn(route, row)

    def test_the_repository_and_product_workflows_load_each_kind_technic_that_applies(self):
        for name in ("change-repository", "build-product"):
            with self.subTest(workflow=name):
                text = read(workflow(name) / "SKILL.md")
                for kind in ENGINEERING_KIND_TECHNICS:
                    self.assertIn(f"`{kind}`", text)
                self.assertIn("Load each kind technic that applies by name", text)
                self.assertIn("Its questions go into Plan", text)
                self.assertIn("at acceptance its QA row applies beside this workflow's", text)
        guides = section("plan").split("## Client guides", 1)[1]
        for kind in ENGINEERING_KIND_TECHNICS:
            self.assertIn(f"the `{kind}` technic", guides)
            self.assertTrue((TECHNIC / kind / "SKILL.md").is_file(), kind)

    def test_the_index_splits_a_product_from_a_change_within_the_first_sixty_characters(self):
        """The skill index shows only the start of a description: the choice between them is made there."""
        def start(name):
            text = (workflow(name) / "SKILL.md").read_text()
            return yaml.safe_load(text.split("---\n", 2)[1])["description"][:INDEX_WIDTH]

        self.assertIn("screens or stored data", start("build-product"))
        self.assertIn("adding no screens or stored data", start("change-repository"))

    def test_the_kernel_routes_engineering_through_its_workflows_and_technic(self):
        kernel = read(KERNEL / "SKILL.md")
        self.assertIn("In every other mode, select the workflow the index lists for the deliverable", kernel)
        self.assertNotIn("select the relevant entry", kernel)
        self.assertNotIn("`plan-` or `execute-` entry", kernel)
        self.assertNotIn("for creative and marketing", kernel)
        self.assertNotIn("`plan-`, `execute-` or `qa-` entry", kernel)
        self.assertIn("Commits, rebases and pushes on a target repository are engineering too (the "
                      "`change-repository` workflow), even when no file needs editing", kernel)
        tiers = re.search(r"^<Tiers>\n(.*?)^</Tiers>$", (KERNEL / "SKILL.md").read_text(), re.S | re.M)
        self.assertIsNotNone(tiers)
        opencode = [row for row in tiers[1].splitlines() if row.startswith("| `opencode` |")]
        self.assertEqual(len(opencode), 1, opencode)
        self.assertIn("`engineering-commissioning`", opencode[0])
        config = " ".join((SKILLS.parent / "config.example.yaml").read_text().split())
        self.assertIn("per the engineering workflows", config)
        self.assertNotIn("the engineering entries", config)

    def test_inspection_refers_text_to_its_owning_workflow_first(self):
        text = reference("inspection.md")
        self.assertIn("Refer to the workflow that owns the text where one does (`x-post`, `x-article`, "
                      "`note-article`, `zenn-article`, `substack-article`, `mail-message`, "
                      "`chat-message`, `github-issue`, `github-pull-request`), else the "
                      "\"When no Writer workflow serves the deliverable\" section of `writer-commissioning` "
                      "(`skill_view(name=\"writer-commissioning\")`)", text)
        for pointer in RETIRED_WRITING_POINTERS:
            self.assertNotIn(pointer, text)

    def test_existing_change_routes_hands_catalogs_and_lets_opencode_investigate(self):
        text = read(workflow("change-repository") / "SKILL.md")
        self.assertIn("existing-repository maintenance, not media production", text)
        self.assertIn("distinguishing assessment-only from requested changes", text)
        self.assertIn("OpenCode investigates from the purpose or a bounded inventory", text)
        self.assertIn("do not demand technical filenames or fields from the user or invent them", text)
        self.assertIn("Findings alone never authorize repairs or factual-status upgrades", text)

    def test_qa_is_independent_and_does_not_reimplement_technical_work(self):
        text = section("qa")
        self.assertIn("do not duplicate that pipeline", text)
        self.assertIn("NEW `opencode_run_start` session (`role` review)", text)
        self.assertIn("does not authorize merge or deployment", text)

    def test_rendered_ui_escalates_only_unexplained_changes(self):
        text = read_technic("rendered-web-ui/SKILL.md")
        self.assertIn("## Client guide", text)
        self.assertIn("## Acceptance", text)
        acceptance = text.split("## Acceptance", 1)[1]
        self.assertIn("webui_page_read", acceptance)
        self.assertIn("webui_screenshot_compare", acceptance)
        self.assertIn("assets/ui-baseline/<repo>/", acceptance)
        self.assertIn("Otherwise do not ask", acceptance)
        self.assertIn("Never promote screenshots the user has not seen", acceptance)
        self.assertIn("Never open a development target in your own logged-in browser", acceptance)
        self.assertIn("folder under the plugin's output directory", acceptance)
        guide = text.split("## Client guide", 1)[1].split("## Acceptance", 1)[0]
        self.assertIn("first build's screenshots will be shown for approval", guide)


if __name__ == "__main__":
    unittest.main()
