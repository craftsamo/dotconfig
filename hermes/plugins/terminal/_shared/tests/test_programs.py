"""The programs a sandboxed shell puts on its PATH, apart from the shell."""

import os
from pathlib import Path
import re
import subprocess
import sys

import pytest

BIN = Path(__file__).resolve().parents[1] / "bin"


def make(folder, *words, cwd=None):
    return subprocess.run([str(BIN / "mktemp"), *words], env={"PATH": "/usr/bin:/bin", "TMPDIR": f"{folder}/"},
                          cwd=cwd or folder, capture_output=True, text=True)


@pytest.mark.skipif(sys.platform != "darwin", reason="stands for the mktemp of macOS")
@pytest.mark.parametrize("words, name, is_folder", (
    ((), r"tmp\.\w{10}", False), (("-d",), r"tmp\.\w{10}", True), (("--directory",), r"tmp\.\w{10}", True),
    (("-d", "-t", "job"), r"job\.\w{10}", True), (("-qdt", "job"), r"job\.\w{10}", True),
    (("-t", "a b"), r"a b\.\w{10}", False),
))
def test_mktemp_without_a_template_makes_its_file_in_tmpdir(tmp_path, words, name, is_folder):
    done = make(tmp_path, *words)
    made = Path(done.stdout.rstrip("\n"))
    assert done.returncode == 0 and made.parent == tmp_path and re.fullmatch(name, made.name), done
    assert made.is_dir() == is_folder


@pytest.mark.skipif(sys.platform != "darwin", reason="stands for the mktemp of macOS")
def test_mktemp_leaves_every_other_use_to_the_systems_own(tmp_path):
    (tmp_path / "work").mkdir()
    named = make(tmp_path, "-d", "job.XXXX", cwd=tmp_path / "work").stdout.strip()
    assert (tmp_path / "work" / named).is_dir()
    there = make(tmp_path, "-p", str(tmp_path / "work")).stdout.strip()
    assert Path(there).parent == tmp_path / "work"
    unmade = Path(make(tmp_path, "--dry-run").stdout.strip())
    assert unmade.parent == tmp_path and not os.path.lexists(unmade)
    assert make(tmp_path, "-z").returncode != 0
