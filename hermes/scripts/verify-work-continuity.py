#!/usr/bin/env python3
"""Continuity verification across the public/private/runtime hermes-agent
triad: checks candidate pairing, then runs the original validator, then
scoped public/private/runtime test suites in order, failing fast on the
first problem. Every stage is a read-only check or an existing
validator/test invocation; this script never installs, links, restarts,
cleans up, or downloads anything.
"""

from __future__ import annotations

import argparse
import os
import subprocess
from pathlib import Path

PUBLIC_ROOT = Path(__file__).resolve().parents[2]
HERMES_ROOT = PUBLIC_ROOT / "hermes"
# The fixed path the real config.yaml files name in skills.external_dirs; the
# overlay is a sibling ghq checkout of the public repo, never a link in HOME.
LIVE_PRIVATE_ROOT = Path("ghq/github.com/craftsamo/private-dotconfig")
STAGE_TIMEOUT = 600

PUBLIC_PYTEST_FILES = (
    "hermes/scripts/tests/test_card.py",
    "hermes/scripts/tests/test_card_authored.py",
    "hermes/plugins/orchestration/specialist-call/tests/test_plugin.py",
    "hermes/scripts/tests/test_hands_routing_continuity.py",
    "hermes/scripts/tests/test_creator_references.py",
    "hermes/scripts/tests/test_hands_instruction_context.py",
    "hermes/scripts/tests/test_creator_entry_contract.py",
    "hermes/scripts/tests/test_creator_entry_runtime.py",
    "hermes/scripts/tests/test_assistant_entry_runtime.py",
    "hermes/scripts/tests/test_ad_routing.py",
    "hermes/scripts/tests/test_creative_client_references.py",
    "hermes/scripts/tests/test_visual_design_contract.py",
    "hermes/scripts/tests/test_three_graphics.py",
    "hermes/scripts/tests/test_three_graphics_native.py",
    "hermes/scripts/tests/test_marketer_pipeline.py",
    "hermes/scripts/tests/test_marketer_entry_runtime.py",
    "hermes/scripts/tests/test_marketer_browser_lease.py",
    "hermes/scripts/tests/test_writer_workflows.py",
    "hermes/scripts/tests/test_writer_cleanup.py",
    "hermes/scripts/tests/test_writer_entry_runtime.py",
    "hermes/scripts/tests/test_writer_post.py",
    "hermes/scripts/tests/test_writer_article.py",
    "hermes/scripts/tests/test_writer_document.py",
    "hermes/scripts/tests/test_writer_message.py",
    "hermes/scripts/tests/test_writer_script.py",
    "hermes/scripts/tests/test_searcher_pipeline.py",
    "hermes/scripts/tests/test_searcher_entry_runtime.py",
    "hermes/scripts/tests/test_searcher_reliability.py",
    "hermes/scripts/tests/test_validate_profile_skills.py",
    "hermes/scripts/tests/test_team_ownership.py",
    # The memory kept in Git must reach every agent, and fit in its prompt.
    "hermes/scripts/tests/test_team_memory.py",
    # The files an agent learns into, their limits and the writes that wait must keep the runtime's form, or a review
    # and the alert miss them.
    "hermes/scripts/tests/test_learned_memory.py",
    "hermes/scripts/tests/test_memory_review.py",
    "hermes/scripts/tests/test_pending_writes.py",
    "hermes/scripts/tests/test_team_skills.py",
    "hermes/scripts/tests/test_team_state.py",
    "hermes/scripts/tests/test_team_state_apply.py",
    # The installed team's kernels, skills and configurations.
    "hermes/scripts/tests/test_team_profile_meta.py",
    "hermes/scripts/tests/test_team_assistant.py",
    "hermes/scripts/tests/test_team_engineer.py",
    "hermes/scripts/tests/test_team_writer.py",
    "hermes/scripts/tests/test_team_marketer.py",
    "hermes/scripts/tests/test_team_researcher.py",
    "hermes/scripts/tests/test_team_searcher.py",
    "hermes/scripts/tests/test_team_creator.py",
    # The form of every persona and contract, the overlay's real ones included. A contract also copies nothing of the
    # runtime's own guidance, which a re-pin rewrites.
    "hermes/scripts/tests/test_personas.py",
    "hermes/scripts/tests/test_contracts.py",
    # The limits of the agents that ask nobody, in the overlay's configuration that runs.
    "hermes/scripts/tests/test_core_agents.py",
    # The runtime's `clarify` must still take a question as the kernels are told to ask one: it drops an argument it
    # does not know without a word.
    "hermes/scripts/tests/test_question_cards.py",
    "hermes/scripts/tests/test_work_continuity.py",
    # The cron-sync marker must survive the runtime's own update path (an upstream that dropped
    # unknown job fields would silently orphan every tracked job), and every tracked manifest
    # must still load on this runtime.
    "hermes/scripts/tests/test_cron_sync.py",
    "hermes/scripts/tests/test_cron_manifests.py",
    # Every derived webhook record must still pass the runtime's own route checks.
    "hermes/scripts/tests/test_webhook_sync.py",
    "hermes/scripts/tests/test_webhook_manifests.py",
    "hermes/scripts/tests/test_resident_turn.py",
    "hermes/scripts/tests/test_researcher_entries.py",
    "hermes/scripts/tests/test_audio_creator_routing.py",
    "hermes/plugins/image_gen/image-fallback/tests/test_plugin.py",
    "hermes/plugins/video_gen/video-fallback/tests/test_plugin.py",
    # Every runtime signal human_gate.automatic_turn reads to tell a person's turn from an automatic one must
    # still exist, or the gate refuses every write (it fails closed) or stops recognizing a door.
    "hermes/plugins/_shared/tests/test_turn_signals.py",
    # The runtime's gate must still honour a kept answer in a card's run, under the key the save refuses by, or a card
    # saves what nobody allowed, or nothing at all.
    "hermes/plugins/_shared/tests/test_card_saves.py",
    # The runtime must return a plugin's block before it looks a kept approval up, and mark the turns it starts by
    # itself as the guard reads them, or an approval kept for the OpenCode tools lets a turn nobody started write.
    "hermes/plugins/guards/opencode-tools-guard/tests/test_wakes_runtime.py",
    # The runtime must resolve a file tool's path and read a patch's headers as the guards on the file tools do, or
    # they judge another file than the one it writes, and must apply a hook's change to a call another hook blocks, or
    # the notes of a folder a blocked call named reach its result.
    "hermes/plugins/_shared/tests/test_file_targets.py",
    "hermes/plugins/guards/file-scope/tests/test_plugin.py",
    # The tools that act on the machine must keep the names by which the guard refuses them where nobody watches.
    "hermes/plugins/guards/person-turns/tests/test_plugin.py",
    # The runtime must still take the section that shows the memory kept in Git, or it is left out without a word.
    "hermes/plugins/context/tracked-memory/tests/test_plugin.py",
    "hermes/plugins/context/tracked-memory/tests/test_runtime.py",
    # The runtime must still read a target and name a teammate's turn as the guard on `message_agent` does, or a call
    # it refuses goes out, or a question that follows an answer is refused.
    "hermes/plugins/orchestration/teamwork/tests/test_plugin.py",
    "hermes/plugins/orchestration/teamwork/tests/test_runtime.py",
    # The board must keep the tools and a card's fields as the guard on cards knows them, and mark the turn a card's
    # report starts, or a card is refused that should be made, or made with what the guard never read.
    "hermes/plugins/guards/kanban-cards/tests/test_plugin.py",
    "hermes/plugins/guards/kanban-cards/tests/test_runtime.py",
    # The runtime must keep sending an agent's file tools, local pictures and recordings through the shell's sandbox, or
    # an agent that makes files reads, writes and sends the whole disk.
    "hermes/plugins/terminal/job-shell/tests/test_plugin.py",
    "hermes/plugins/terminal/job-shell/tests/test_runtime.py",
    # The same for the shell of the agent that changes code. The runtime must also carry what the shell settles about a
    # command into its start, and a call's id from the card into the tool, or a command runs with another's network and
    # a delivery without the card it needs.
    "hermes/plugins/terminal/repo-shell/tests/test_shell.py",
    "hermes/plugins/terminal/repo-shell/tests/test_tools.py",
    # The module that prepares a text for speech must keep its place, or a chosen voice refuses every text.
    "hermes/plugins/tts/character-voice/tests/test_plugin.py",
)

# Local patches carried on the runtime's `local` branch, plus the upstream contracts they lean on.
RUNTIME_PYTEST_FILES = (
    "tests/gateway/test_completion_delivery.py",
    "tests/gateway/test_multiplex_profile_authz.py",
    "tests/gateway/test_multiplex_toolsets_profile_isolation.py",
    "tests/tools/test_browser_real_profile_binary.py",
    "tests/tools/test_browser_real_profile_session_scope.py",
    "tests/tools/test_browser_real_profile_cookie_merge.py",
    "tests/tools/test_browser_real_profile_user_agent.py",
    "tests/tools/test_browser_real_profile_session_restore.py",
    "tests/tools/test_browser_real_profile_stall.py",
    "tests/tools/test_browser_use_task_daemons.py",
    "tests/agent/test_anthropic_thinking_disable.py",
    "tests/agent/test_plan_window_scope_any_provider.py",
    "tests/gateway/test_dm_topics.py",
    "tests/gateway/test_auto_voice_reply_format.py",
    "tests/pm/test_runtime_journal_safety.py",
    # The gateway's client wire contract resident-turn.py speaks (prompt.submit / receipt / interrupt).
    "tests/gateway/test_canonical_wire_contract.py",
    "tests/gateway/test_session_authority_cancel_settlement.py",
    "tests/hermes_cli/test_gateway_agent.py",
    # The room an approval reason takes beside a short command, which plugins/_shared/card.py fits.
    "tests/gateway/test_telegram_approval_buttons.py",
    "tests/gateway/test_discord_exec_approval_content.py",
)

ASSISTANT_PIPELINE = "hermes/profiles/assistant/skills/pipeline"
ASSISTANT_TESTS = f"{ASSISTANT_PIPELINE}/tests"


class ContinuityError(RuntimeError):
    """A descriptive, non-recoverable pre-flight failure."""


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ContinuityError(message)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--runtime", required=True, type=Path, help="existing trusted hermes-agent checkout")
    parser.add_argument("--private", required=True, type=Path, help="paired private overlay root")
    return parser.parse_args(argv)


def check_runtime(runtime: Path) -> Path:
    """Returns the runtime's PM test interpreter (pytest + its dependency set); fails
    descriptively if absent. PM owns the interpreter, so it is asked, never guessed."""
    resolver = PUBLIC_ROOT / "bin" / "hermes-python"
    env = {**os.environ, "HERMES_AGENT_DIR": str(runtime)}
    result = subprocess.run(
        [str(resolver), "--test", "-c", "import sys; print(sys.executable)"],
        env=env, capture_output=True, text=True, timeout=STAGE_TIMEOUT,
    )
    require(result.returncode == 0, f"--runtime has no test interpreter ({resolver} --test): {result.stderr.strip()}")
    python = Path(result.stdout.strip().splitlines()[-1])
    require(python.is_file(), f"--runtime python not found: {python}")
    return python


def check_candidate_pairing(private: Path) -> None:
    """The old tree's assistant-pipeline, whose tests still run, must be this
    checkout's own tracked directory, never a leftover link into an overlay, AND
    the live overlay checkout (Path.home()/LIVE_PRIVATE_ROOT) must resolve to
    the passed --private root, which owns every agent's real configuration --
    never soften the validator's own checks, just refuse an unpaired
    candidate."""
    private = private.resolve()
    pipeline = HERMES_ROOT / "profiles/assistant/skills/pipeline"
    require(not pipeline.is_symlink(), f"{pipeline} must be a tracked directory, not a link")
    require(pipeline.is_dir(), f"missing assistant pipeline directory: {pipeline}")
    require(private.is_dir(), f"missing --private checkout: {private}")
    home_private = (Path.home() / LIVE_PRIVATE_ROOT).resolve()
    require(
        home_private == private,
        f"Path.home()/{LIVE_PRIVATE_ROOT} resolves to {home_private}, not the passed --private "
        f"{private}; unpaired candidate",
    )


def check_files_exist(root: Path, relative_paths: tuple[str, ...]) -> None:
    for rel in relative_paths:
        require((root / rel).is_file(), f"declared test file missing under {root}: {rel}")


def build_env(runtime: Path, python: Path) -> dict[str, str]:
    env = {k: v for k, v in os.environ.items() if k not in ("CARD_SMOKE_DIR", "CARD_AUTHORED_SMOKE_DIR")}
    env.update(
        PYTHONPATH=str(runtime),
        PYTHONDONTWRITEBYTECODE="1",
        UV_PYTHON=str(python),
        UV_OFFLINE="1",
        HERMES_PUBLIC_ROOT=str(PUBLIC_ROOT),
    )
    return env


def build_plan(runtime: Path, private: Path, python: Path) -> list[dict]:
    """Pure: the ordered stage list, no side effects. Each stage is
    {name, argv, cwd, env}. Testable directly; never invoked at import."""
    env = build_env(runtime, python)
    env["HERMES_PRIVATE_ROOT"] = str(private)
    return [
        dict(
            name="validate-profile-skills --all --strict-git",
            argv=[str(python), str(HERMES_ROOT / "scripts/validate-profile-skills.py"), "--all", "--strict-git"],
            cwd=HERMES_ROOT, env=env,
        ),
        # Read-only: the live profiles' jobs.json must already match their cron.d/ links (a
        # pending change there means an install.sh run is owed before the cutover).
        dict(
            name="cron-sync --check",
            argv=[str(python), str(HERMES_ROOT / "scripts/cron-sync.py"), "--check"],
            cwd=HERMES_ROOT, env=env,
        ),
        dict(
            name="webhook-sync --check",
            argv=[str(python), str(HERMES_ROOT / "scripts/webhook-sync.py"), "--check"],
            cwd=HERMES_ROOT, env=env,
        ),
        dict(
            name="public pytest",
            argv=[str(python), "-m", "pytest", *PUBLIC_PYTEST_FILES, "-q", "--import-mode=importlib", "-p", "no:cacheprovider"],
            cwd=PUBLIC_ROOT, env=env,
        ),
        dict(
            name="assistant unittest",
            argv=[str(python), "-m", "unittest", "discover", "-s", str(PUBLIC_ROOT / ASSISTANT_TESTS)],
            cwd=PUBLIC_ROOT, env=env,
        ),
        dict(
            name="runtime pytest",
            argv=[str(python), "-m", "pytest", *RUNTIME_PYTEST_FILES, "-q", "--import-mode=importlib", "-p", "no:cacheprovider"],
            cwd=runtime, env=env,
        ),
    ]


def run_plan(plan: list[dict]) -> None:
    for stage in plan:
        print(f"== {stage['name']} ==", flush=True)
        subprocess.run(stage["argv"], cwd=stage["cwd"], env=stage["env"], check=True, timeout=STAGE_TIMEOUT)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    args.runtime, args.private = args.runtime.resolve(), args.private.resolve()
    python = check_runtime(args.runtime)
    check_files_exist(PUBLIC_ROOT, PUBLIC_PYTEST_FILES)
    check_files_exist(args.runtime, RUNTIME_PYTEST_FILES)
    check_candidate_pairing(args.private)
    require(any((PUBLIC_ROOT / ASSISTANT_TESTS).glob("test_*.py")), "Assistant pipeline tests are missing")
    plan = build_plan(args.runtime, args.private, python)
    run_plan(plan)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
