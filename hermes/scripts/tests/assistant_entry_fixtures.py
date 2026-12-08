"""Synthetic post-migration trees. Paths here are the actual on-disk layout."""

import hermes_yaml as yaml


PHASES = {"plan": "plan", "execute": "execute", "qa": "quality-assurance"}


def entry_text(name, routes=()):
    phase = "chat" if name == "chat-assistant" else PHASES[name.split("-", 1)[0]]
    domain = "" if phase == "chat" else " " + name.rsplit("-", 1)[1]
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
    up = "../" if phase == "chat" else "../../"
    body += f"${{HERMES_SKILL_DIR}}/{up}SKILL.md"
    body += "\n</ReadBeforeWork>\n" + "\n".join(routes) + "\n"
    return "---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body


def build_assistant_tree(write, validator):
    write("SKILL.md", "---\nname: assistant-pipeline\nmetadata:\n  hermes:\n"
          "    category: orchestration\n---\n# Kernel\n"
          "Layout: `references/workspace-layout.md`.\n"
          "<Plan>\nPlan together.\n</Plan>\n"
          "<Execute>\nResident sessions follow `references/execute/resident-sessions.md`. "
          "Lookups follow `references/execute/lookups.md`.\n</Execute>\n"
          "<QualityAssurance>\nVerify first.\n</QualityAssurance>\n")
    write("references/workspace-layout.md", "# Layout\n")
    write("references/execute/resident-sessions.md", "# Common\n")
    write("references/execute/lookups.md", "# Lookups\n")
    for phase in PHASES.values():
        names = sorted(
            name for name, (mode, _) in validator.ASSISTANT_ENTRIES.items() if mode == phase
        )
        for name in names:
            cap = validator.ASSISTANT_ENTRIES[name][1]
            entry = validator.assistant_entry_rel(name).as_posix()
            routes = []
            contract_mode, contracts = validator.REQUIRED_QA_CONTRACTS.get(cap, (None, set()))
            if phase == contract_mode:
                for filename in contracts:
                    write(f"{entry}/references/{filename}", "# Contract\n")
                routes = [f"references/{filename}" for filename in sorted(contracts)]
            write(f"{entry}/SKILL.md", entry_text(name, routes))
    chat_files = ("workspace-ops.md",)
    write("chat/SKILL.md", entry_text(
        "chat-assistant", [f"references/{filename}" for filename in chat_files]
    ))
    for filename in chat_files:
        write(f"chat/references/{filename}", "# Chat\n")
