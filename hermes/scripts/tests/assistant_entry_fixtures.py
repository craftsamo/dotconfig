"""Synthetic post-migration trees, laid out below the validator's ``ASSISTANT_SKILLS``.

Every kernel and workflow path comes from the validator's tables, so a move of
either changes those tables, not these fixtures.
"""

from pathlib import PurePosixPath

import hermes_yaml as yaml


def kernel_rel(validator, rel=""):
    """A path inside the kernel, relative to the skills root (the kernel's directory when ``rel`` is empty)."""
    return str(PurePosixPath(validator.ASSISTANT_KERNEL_DIR, rel))


def workflow_rel(validator, name, rel=""):
    """A path inside a workflow, relative to the skills root (the workflow's directory when ``rel`` is empty)."""
    return str(PurePosixPath(validator.assistant_workflow_rel(name).as_posix(), rel))


def skill_text(name, validator, description, routes=(), extra=""):
    """A valid workflow SKILL.md: ``description`` and ``extra`` body text around the fixed read block."""
    data = {
        "name": name,
        "description": description,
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
    body += "\n</ReadBeforeWork>\n" + "\n".join(routes) + "\n" + extra
    return "---\n" + yaml.safe_dump(data, sort_keys=False) + "---\n" + body


def workflow_text(name, validator, routes=()):
    """A workflow SKILL.md whose description frontloads its ``<destination> <format>``; a writing one maps to ``prose``."""
    domain, *_, destination, output_format = validator.assistant_workflow_rel(name).parts
    qa = "QA `prose`\n" if domain == "writing" else ""
    return skill_text(
        name, validator, f"{destination.title()} {output_format} workflow.", routes, qa
    )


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
    for name in sorted(validator.ASSISTANT_WORKFLOW_DIRS):
        write(workflow_rel(validator, name, "SKILL.md"), workflow_text(name, validator))
    for technic, contracts in validator.REQUIRED_QA_CONTRACTS.items():
        for filename in sorted(contracts):
            write(f"{technic}/references/acceptance/{filename}", "# Contract\n")
