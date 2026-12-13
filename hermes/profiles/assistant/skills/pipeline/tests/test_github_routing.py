"""GitHub work reaches the github-tools tools and skills from every entry that meets it: Chat for the
user's direct requests, engineering for a job's pull requests, CI and merges."""

from pathlib import Path
import re
import unittest

from _entries import (
    ENTRIES, KERNEL, WORKFLOW_DIRS, engineering_reference as reference, engineering_section as section, entry,
    entry_docs, kernel_docs, technic, workflow,
)
from _pair import PUBLIC_ROOT, private_config


TECHNIC = PUBLIC_ROOT / "hermes/profiles/assistant/skills/technic/github"
ACCOUNTS = PUBLIC_ROOT / "hermes/profiles/assistant/skills/technic/account-operations/SKILL.md"
MERGE = 'skill_view(name="github", file_path="references/merge.md")'
# The retired plugin's change-list tool, its grant tool and its skill prefix, and any sentence that ties a
# GitHub write to a standing grant, spelled in pieces so this file is not itself a hit for them.
RETIRED = ("github_" + "change", "github_" + "man" + "date", "github-" + "access" + ":")
GRANT = "man" + "date"
STANDING_GRANT = rf"github[^.]{{0,80}}{GRANT}|{GRANT}[^.]{{0,80}}github"


def flat(path: Path) -> str:
    return " ".join(path.read_text().split())


def pipeline_docs() -> list[Path]:
    """The kernel's, every entry's, every engineering workflow's and the commissioning technic's Markdown,
    after proving each SKILL.md is among them."""
    engineering = [name for name, rel in WORKFLOW_DIRS.items() if rel.startswith("engineering/")]
    docs = [*kernel_docs(), *entry_docs(), *(path for name in engineering for path in workflow(name).rglob("*.md")),
            *technic("engineering-commissioning").rglob("*.md")]
    skills = {path for path in docs if path.name == "SKILL.md"}
    assert skills == {KERNEL / "SKILL.md", *(entry(name) / "SKILL.md" for name in ENTRIES),
                      *(workflow(name) / "SKILL.md" for name in engineering),
                      technic("engineering-commissioning") / "SKILL.md"}, skills
    return docs


class GithubRouting(unittest.TestCase):
    def test_chat_routes_github_requests_to_the_skills(self):
        kernel = flat(KERNEL / "SKILL.md")
        self.assertNotIn("references/github.md", kernel)
        self.assertIn("**Code.** Investigating why code fails", kernel)
        accounts = flat(ACCOUNTS)
        self.assertIn('skill_view(name="github")', accounts)
        self.assertIn('skill_view(name="github-tracking")', accounts)
        conventions = flat(TECHNIC / "SKILL.md")
        for name in ("pull-requests", "repos", "releases", "actions"):
            self.assertIn(f'skill_view(name="github-tools:{name}")', conventions)
        tracking = flat(TECHNIC.parent / "github-tracking/SKILL.md")
        for name in ("issues", "projects"):
            self.assertIn(f'skill_view(name="github-tools:{name}")', tracking)
        self.assertIn("the card is the user's go, so do not ask first",
                      flat(TECHNIC / "references/pull-requests.md"))

    def test_chat_leaves_the_conventions_to_the_technic(self):
        accounts = flat(ACCOUNTS)
        self.assertIn('Before any change there, load `skill_view(name="github")`', accounts)
        pull_requests = flat(TECHNIC / "references/pull-requests.md")
        repository = flat(TECHNIC / "references/repository.md")
        for rule in ("Approving or requesting changes", "An upload cannot be deleted",
                     "a `session` answer never covers it"):
            self.assertIn(rule, pull_requests)
        for rule in ("secrets", "cancelling a run", "Never offer `session` for one",
                     "Propose it only for a failure that looks transient"):
            self.assertIn(rule, repository)
        for op in ("`github_run_rerun`", "`github_workflow_run`"):
            self.assertIn(op, repository)
            self.assertNotIn(op, accounts)
        for restated in ("Never yours", "Never offer", "An upload", "cancelling"):
            self.assertNotIn(restated, accounts)

    def test_engineering_reads_ci_and_merges_through_the_tools(self):
        self.assertIn("`github_pr_read` `view`", section("qa"))
        acceptance = reference("acceptance.md")
        self.assertIn("`github_pr_read` `view`", acceptance.split("Only when the user separately asks")[0])
        self.assertIn("`github_pr_merge`", acceptance)
        self.assertIn(MERGE, acceptance)
        ops = reference("github-ops.md")
        for name in ("`github_pr_create`", "`github_run_rerun`", "`github_release_publish`",
                     "`github_workflow_run`", 'skill_view(name="github-tools:repos")',
                     'skill_view(name="github", file_path="references/pull-requests.md")',
                     'skill_view(name="github", file_path="references/repository.md")', MERGE,
                     'skill_view(name="github", file_path="references/history-repair.md")'):
            self.assertIn(name, ops)
        self.assertIn("A build's PRs and the native stack | You, through `github_pr_create` and "
                      "`github_stack_link`", ops)

    def test_git_reads_keep_their_terminal_route(self):
        kernel = flat(KERNEL / "SKILL.md")
        self.assertNotIn("references/git.md", kernel)
        self.assertIn("Commits, rebases and pushes on a target repository are engineering too (the "
                      "`change-repository` workflow), even when no file needs editing", kernel)
        accounts = flat(ACCOUNTS)
        for name in ("`git fetch`", "`git pull --ff-only`", "`git clone`", "Never `gh api`",
                     "`opencode_worktree_enter`", "`opencode_worktree_leave`"):
            self.assertIn(name, accounts)

    def test_every_technic_reference_the_pipeline_names_exists(self):
        named = set()
        for path in pipeline_docs():
            named.update(re.findall(r'skill_view\(name="github", file_path="([^"]+)"\)', flat(path)))
        self.assertIn("references/merge.md", named)
        for file_path in sorted(named):
            self.assertTrue((TECHNIC / file_path).is_file(), file_path)

    def test_no_entry_names_the_retired_plugin_or_its_standing_grants(self):
        for path in sorted([*pipeline_docs(), *TECHNIC.parent.rglob("*.md")]):
            text = flat(path)
            with self.subTest(path.name):
                for word in RETIRED:
                    self.assertNotIn(word, text)
                self.assertIsNone(re.search(STANDING_GRANT, text, re.IGNORECASE))

    def test_the_operating_contract_names_the_tools_for_every_github_write(self):
        prompt = flat(PUBLIC_ROOT / "hermes/profiles/assistant/config.example.yaml")
        self.assertIn("pull request changes, merges, releases and CI re-runs are yours", prompt)
        self.assertIn("never a gh write in the terminal", prompt)
        ops = reference("github-ops.md")
        self.assertIn("every `github_*` request of a run is reject-only and denied by its rules", ops)
        kernel = flat(KERNEL / "SKILL.md")
        self.assertIn("a branch a build run made gets its PR in Execute, from what the run reported", kernel)

    def test_the_private_contract_says_the_same(self):
        prompt = flat(private_config())  # skipped without the paired private checkout
        self.assertIn("pull request changes, merges, releases and CI re-runs are yours", prompt)
        self.assertIn("never a gh write in the terminal", prompt)


if __name__ == "__main__":
    unittest.main()
