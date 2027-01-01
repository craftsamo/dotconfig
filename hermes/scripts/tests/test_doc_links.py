"""Every relative link of the repository's Markdown leads somewhere.

A page that is removed, moved or given other headings leaves the links of the other pages behind, and nothing else
tells of it. Each tracked Markdown file of the whole repository is read, not those of ``hermes/`` alone: the file or
folder a link names must be tracked and there, and what follows a ``#`` must be a heading of that page, by the anchor
GitHub gives it.

Left out are addresses with a scheme or a host, what stands in code, links written in HTML, and a destination that
only shows how a link is written (``[…](URL)``, ``[…](docs/<name>.md)``). What follows the ``#`` of a file that is no
Markdown is not looked at.
"""

from __future__ import annotations

import posixpath
import re
import subprocess
import unicodedata
from collections.abc import Iterator
from pathlib import Path, PurePosixPath
from urllib.parse import unquote, urlsplit

import pytest
from markdown_it import MarkdownIt

ROOT = Path(__file__).resolve().parents[3]
MARKDOWN = ".md"
FRONTMATTER = re.compile(r"\A---\n.*?^---$", re.MULTILINE | re.DOTALL)
PLACEHOLDER = re.compile(r"[<>{}$*…]|^(\w+_)?url$", re.IGNORECASE)

PARSER = MarkdownIt("commonmark").enable("table")
PARSER.normalizeLink = lambda url: url  # a link is reported as it is written


def tracked_files(root: Path) -> list[str]:
    """The files Git tracks, less those removed from the disk alone."""
    out = subprocess.run(["git", "ls-files", "-z"], cwd=root, capture_output=True, check=True, encoding="utf-8").stdout
    return [name for name in out.split("\0") if name and (root / name).exists()]


def parse(text: str) -> list:
    """The tokens of a page; its frontmatter is blanked, which keeps the numbers of the lines."""
    return PARSER.parse(FRONTMATTER.sub(lambda match: "\n" * match[0].count("\n"), text))


def in_an_anchor(char: str) -> bool:
    """Whether GitHub keeps the character: letters with their marks, digits, ``_``, ``-`` and the space."""
    category = unicodedata.category(char)
    return char in " -" or category[0] in "LM" or category in ("Nd", "Pc")


def anchors(tokens: list) -> set[str]:
    """The anchor GitHub gives each heading: a repeated one is numbered from its second on."""
    found: set[str] = set()
    for opening, inline in zip(tokens, tokens[1:]):
        if opening.type != "heading_open":
            continue
        text = "".join(child.content for child in inline.children if child.type in ("text", "code_inline"))
        anchor = base = "".join(filter(in_an_anchor, text.lower())).replace(" ", "-")
        number = 0
        while anchor in found:
            number += 1
            anchor = f"{base}-{number}"
        found.add(anchor)
    return found


def links(tokens: list) -> Iterator[tuple[int, str]]:
    """The line and the destination of every link and picture."""
    line = 0
    for token in tokens:
        if token.map:
            line = token.map[0] + 1
        below = 0
        for child in token.children or []:
            if child.type in ("softbreak", "hardbreak"):
                below += 1
            destination = child.attrs.get("href", child.attrs.get("src"))
            if destination is not None:
                yield line + below, destination


def broken_links(root: Path, files: list[str]) -> list[str]:
    """One line for each link that leads nowhere: the page, the line, the link and why."""
    pages = {name: parse((root / name).read_text(encoding="utf-8")) for name in files if name.endswith(MARKDOWN)}
    headings = {name: anchors(tokens) for name, tokens in pages.items()}
    folders = {str(folder) for name in files for folder in PurePosixPath(name).parents}
    known = folders.union(files)
    broken = []
    for page, tokens in pages.items():
        for line, link in links(tokens):
            url = urlsplit(link)
            if url.scheme or url.netloc or PLACEHOLDER.search(link):
                continue
            path, anchor = unquote(url.path), unquote(url.fragment)
            target = posixpath.normpath(posixpath.join(posixpath.dirname(page), path)) if path else page
            if target not in known:
                broken.append(f"{page}:{line}: ({link}): there is no tracked file or folder {target}")
            elif anchor and target in folders:
                broken.append(f"{page}:{line}: ({link}): {target} is a folder, which has no heading #{anchor}")
            elif anchor and target in headings and anchor not in headings[target]:
                broken.append(f"{page}:{line}: ({link}): {target} has no heading #{anchor}")
    return broken


def test_every_relative_link_leads_to_a_file_and_a_heading() -> None:
    files = tracked_files(ROOT)
    assert "README.md" in files
    broken = broken_links(ROOT, files)
    if broken:
        pytest.fail(f"{len(broken)} broken link(s):\n" + "\n".join(broken), pytrace=False)


@pytest.fixture
def check(tmp_path: Path):
    """What is found broken in ``docs/page.md`` of the given text, beside a guide and a script."""
    others = {
        "docs/guide.md": "---\nname: guide\n---\n\n# Set up: `a_b` & *more*\n\n## 使い方、その 1\n\n"
                         "## Same\n\n## Same\n\n```sh\n# No heading\n```\n",
        "docs/with space.md": "# Space\n",
        "bin/run.sh": "",
    }

    def run(text: str) -> list[str]:
        for name, content in {**others, "docs/page.md": text}.items():
            (tmp_path / name).parent.mkdir(exist_ok=True)
            (tmp_path / name).write_text(content, encoding="utf-8")
        return broken_links(tmp_path, [*others, "docs/page.md"])

    return run


@pytest.mark.parametrize("link", [
    "guide.md", "./guide.md", "../docs/guide.md", "../bin/run.sh", "../bin/", "../bin", "..", "with%20space.md",
    "<with space.md>", "guide.md#set-up-a_b--more", "guide.md#使い方その-1", "guide.md#same", "guide.md#same-1",
    "#here", '#here "title"', "../bin/run.sh#L3",
])
def test_a_link_that_leads_somewhere_passes(check, link: str) -> None:
    assert check(f"# Here\n\n[a]({link}) ![b]({link})\n") == []


@pytest.mark.parametrize("text", [
    "`[a](gone.md)`", "```md\n[a](gone.md)\n```", "    [a](gone.md)", "<!-- [a](gone.md) -->",
    "[a](https://example.com/gone.md#gone)", "[a](//example.com/gone.md)", "[a](mailto:a@example.com)",
    "[a](note-block:1)", "[a](URL)", "[a](ALERT_URL)", "[a](url)", "[a](…)",
    "[a](docs/<name>.md)", "[a](docs/{name}.md)",
])
def test_an_example_and_an_address_outside_are_left_out(check, text: str) -> None:
    assert check(text) == []


@pytest.mark.parametrize(("link", "why"), [
    ("gone.md", "there is no tracked file or folder docs/gone.md"),
    ("Guide.md", "there is no tracked file or folder docs/Guide.md"),
    ("gone/", "there is no tracked file or folder docs/gone"),
    ("../../outside.md", "there is no tracked file or folder ../outside.md"),
    ("guide.md#gone", "docs/guide.md has no heading #gone"),
    ("guide.md#same-2", "docs/guide.md has no heading #same-2"),
    ("guide.md#no-heading", "docs/guide.md has no heading #no-heading"),
    ("guide.md#name-guide", "docs/guide.md has no heading #name-guide"),
    ("#gone", "docs/page.md has no heading #gone"),
    ("../bin/#gone", "bin is a folder, which has no heading #gone"),
])
def test_a_link_that_leads_nowhere_is_named_with_its_page_line_and_reason(check, link: str, why: str) -> None:
    assert check(f"# Here\n\nText\n[a]({link})\n") == [f"docs/page.md:4: ({link}): {why}"]


def test_links_in_tables_lists_and_by_reference_are_read(check) -> None:
    text = "| a |\n| - |\n| [a](one.md) |\n\n- b\n  - [b](two.md)\n\n[c][ref]\n\n[ref]: three.md\n"
    assert [line.split(")")[0] for line in check(text)] == [
        "docs/page.md:3: (one.md", "docs/page.md:6: (two.md", "docs/page.md:8: (three.md",
    ]
