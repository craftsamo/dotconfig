"""What must not leave with a branch: a credential in an added line or in the words beside it, or a file that holds the
ones of this machine.

Only credentials with a shape of their own are looked for, as gitleaks does by its default rules. A value that merely
looks random is not: a hash in a test is one as well, and nobody would be there to say so.
"""

from __future__ import annotations

from collections.abc import Iterable, Iterator
import re

SHAPES = {
    "AWS access key": r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b(?<!EXAMPLE)",
    "GitHub token": r"\b(?:gh[opusr]_[A-Za-z0-9]{36}|github_pat_[A-Za-z0-9_]{82})\b",
    "GitLab token": r"\bglpat-[A-Za-z0-9_-]{20}(?![A-Za-z0-9_-])",
    "Slack token": r"\bxox[baprs]-[A-Za-z0-9-]{10,}",
    "Slack webhook": r"\bhttps://hooks\.slack\.com/services/T[A-Za-z0-9_]+/B[A-Za-z0-9_]+/[A-Za-z0-9]{20,}",
    "Google API key": r"\bAIza[0-9A-Za-z_-]{35}(?![0-9A-Za-z_-])",
    "OpenAI key": r"\bsk-(?:(?:proj|svcacct|admin)-[A-Za-z0-9_-]{40,}|[A-Za-z0-9]{20}T3BlbkFJ[A-Za-z0-9]{20})",
    "Anthropic key": r"\bsk-ant-(?:api|admin)\d{2}-[A-Za-z0-9_-]{80,}",
    "Stripe secret key": r"\b[sr]k_(?:live|test)_[A-Za-z0-9]{24,}\b",
    "npm token": r"\bnpm_[A-Za-z0-9]{36}\b",
    "PyPI token": r"\bpypi-AgEIcHlwaS5vcmc[A-Za-z0-9_-]{50,}",
    "private key": r"-----BEGIN [A-Z ]*PRIVATE KEY-----",
}
_SHAPES = {name: re.compile(shape) for name, shape in SHAPES.items()}
# A template of such a file, or one for tests, is meant to be shared.
SECRET_FILE = re.compile(r"(?:^|/)(?:\.env|\.env(?:\.[^/]+)?\.local|\.dev\.vars|\.netrc|\.pypirc)$")
_HUNK = re.compile(r"@@+ .*?\+(\d+)(?:,\d+)? @@+")


def _added_lines(patches: Iterable[str]) -> Iterator[tuple[str, int, str]]:
    """The file, the number and the text of every added line in what ``git log --patch --unified=0`` says."""
    file, number, in_hunk = "", 0, False
    for line in patches:
        if line.startswith("diff "):
            in_hunk = False
        elif not in_hunk and line.startswith("+++ "):
            file = line[4:].removeprefix("b/").rstrip("\t")
        elif hunk := _HUNK.match(line):
            number, in_hunk = int(hunk[1]), True
        elif in_hunk and line.startswith("+"):
            yield file, number, line[1:]
            number += 1


def kinds(text: str) -> list[str]:
    """The kinds of credential that ``text`` holds, never a value."""
    return [kind for kind, shape in _SHAPES.items() if shape.search(text)]


def found(patches: Iterable[str]) -> list[str]:
    """Each credential in the added lines, by its place and kind."""
    return list(dict.fromkeys(f"{file}:{number} ({kind})" for file, number, text in _added_lines(patches)
                              for kind in kinds(text)))


def secret_files(names: Iterable[str]) -> list[str]:
    return [name for name in names if SECRET_FILE.search(name)]
