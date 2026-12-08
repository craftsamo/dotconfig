"""Synthetic post-migration trees, laid out below the validator's ``ASSISTANT_SKILLS``.

Every kernel and entry path comes from the validator's tables, so a move of
either changes those tables, not these fixtures.
"""

from pathlib import PurePosixPath

import hermes_yaml as yaml


PHASES = {"plan": "plan", "execute": "execute", "qa": "quality-assurance"}


def kernel_rel(validator, rel=""):
    """A path inside the kernel, relative to the skills root (the kernel's directory when ``rel`` is empty)."""
    return str(PurePosixPath(validator.ASSISTANT_KERNEL_DIR, rel))


def entry_rel(validator, name, rel=""):
    """A path inside an entry, relative to the skills root (the entry's directory when ``rel`` is empty)."""
    return str(PurePosixPath(validator.assistant_entry_rel(name).as_posix(), rel))


def entry_text(name, validator, routes=()):
    phase = PHASES[name.split("-", 1)[0]]
    domain = " " + name.rsplit("-", 1)[1]
    data = {
        "name": name,
        "description": phase.replace("-", " ").title() + domain + " entry.",
        "version": "1.0.0",
        "metadata": {"hermes": {"category": "pipeline"}},
    }
    body = '<ReadBeforeWork>\nskill_view(name="assistant-pipeline")\n'
    body += (
        "Read the full body of each dependency before work. Reuse only the full body\n"
        "already in this context, not a past summary. If unchanged and the earlier\n"
        "full body is missing, use read_file on the canonical paths below;\n"
        "stop if unavailable.\n"
    )
    body += validator.assistant_kernel_fallback(name)
    body += "\n</ReadBeforeWork>\n" + "\n".join(routes) + "\n"
    return "---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body


def build_assistant_tree(write, validator):
    write(kernel_rel(validator, "SKILL.md"),
          "---\nname: assistant-pipeline\nmetadata:\n  hermes:\n"
          "    category: orchestration\n---\n# Kernel\n"
          "Layout: `references/workspace-layout.md`.\n"
          "<Chat>\nAnswer inline.\n</Chat>\n"
          "<Plan>\nPlan together.\n</Plan>\n"
          "<Execute>\nResident sessions follow `references/execute/resident-sessions.md`. "
          "Lookups follow `references/execute/lookups.md`.\n</Execute>\n"
          "<QualityAssurance>\nVerify first.\n</QualityAssurance>\n")
    write(kernel_rel(validator, "references/workspace-layout.md"), "# Layout\n")
    write(kernel_rel(validator, "references/execute/resident-sessions.md"), "# Common\n")
    write(kernel_rel(validator, "references/execute/lookups.md"), "# Lookups\n")
    for phase in PHASES.values():
        names = sorted(
            name for name, (mode, _) in validator.ASSISTANT_ENTRIES.items() if mode == phase
        )
        for name in names:
            cap = validator.ASSISTANT_ENTRIES[name][1]
            routes = []
            contract_mode, contracts = validator.REQUIRED_QA_CONTRACTS.get(cap, (None, set()))
            if phase == contract_mode:
                for filename in contracts:
                    write(entry_rel(validator, name, f"references/{filename}"), "# Contract\n")
                routes = [f"references/{filename}" for filename in sorted(contracts)]
            write(entry_rel(validator, name, "SKILL.md"), entry_text(name, validator, routes))
