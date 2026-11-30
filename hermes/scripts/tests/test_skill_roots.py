"""``skill_roots.index_rows`` reads skill rows at both depths of the rendered skills index."""

from __future__ import annotations

from .skill_roots import index_rows

INDEX = """\
## Skills
  pipeline-kernel: Kernel of one profile.
  - lone-skill: A one-skill category prints as a top-level row.
  research:
    - first-skill: First of several.
    - second-skill: Second: with a colon.
  hidden [names only]: alpha, beta
"""


def test_index_rows_reads_both_depths_and_skips_headers() -> None:
    assert index_rows(INDEX) == [
        ("lone-skill", "A one-skill category prints as a top-level row."),
        ("first-skill", "First of several."),
        ("second-skill", "Second: with a colon."),
    ]
