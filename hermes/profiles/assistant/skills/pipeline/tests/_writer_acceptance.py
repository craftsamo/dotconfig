"""Resolve the acceptance contract of Writer's requester for the Assistant tests.

The contract lives on the Assistant's technic shelf, at
`technic/writer-commissioning/references/acceptance/`, and the Assistant reads
it with `skill_view(name="writer-commissioning", file_path="references/acceptance/<stem>.md")`.
Tests read the SAME files, so the rubric and its tests never drift.
"""

from _entries import technic

# The path the technic hands to `skill_view`, relative to the technic itself.
ACCEPTANCE_REL = "references/acceptance"
# The contract files: the gate, then one contract per family.
ACCEPTANCE_STEMS = ("index", "prose", "script")


def acceptance_dir():
    root = technic("writer-commissioning") / ACCEPTANCE_REL
    if not root.is_dir():
        raise FileNotFoundError("Writer acceptance contract not found at {}".format(root))
    return root


def acceptance_text(name):
    """Whitespace-collapsed text of an acceptance file, matching this
    directory's own `text()` helper convention."""
    return " ".join((acceptance_dir() / name).read_text().split())


def acceptance_raw(name):
    """Raw text, for callers that split on headings themselves."""
    return (acceptance_dir() / name).read_text()
