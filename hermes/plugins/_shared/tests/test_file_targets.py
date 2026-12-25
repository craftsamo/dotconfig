"""file_targets: a call names the files the runtime's file tools will act on, resolved as they resolve them."""

import importlib
import importlib.util
import itertools
from pathlib import Path, PurePosixPath
import sys
import time
from types import ModuleType

import pytest

spec = importlib.util.spec_from_file_location("file_targets_under_test",
                                              Path(__file__).resolve().parent.parent / "file_targets.py")
ft = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ft)

RUNTIME = "terminal_backends.workspace_paths"


def runtime(name):
    """A runtime module by the name the guards rely on: skipped without a runtime, a failure where only it is gone."""
    pytest.importorskip("hermes_constants", reason="needs the Hermes runtime")
    return importlib.import_module(name)


@pytest.fixture
def task_in():
    """Registers a task whose directory is the one given, and returns its id."""
    terminal = runtime("tools.terminal_tool")
    registered = []

    def register(directory):
        directory.mkdir(parents=True, exist_ok=True)
        registered.append(f"file-targets-task-{len(registered)}")
        terminal.register_task_env_overrides(registered[-1], {"cwd": str(directory)})
        return registered[-1]

    yield register
    for task_id in registered:
        terminal.clear_task_env_overrides(task_id)


HEADER_BODIES = [
    ("*** Update File: a.md\n@@\n-x\n+y\n", ["a.md"]),
    ("*** Add File: b/c.md\n+x\n", ["b/c.md"]),
    ("*** Delete File: /tmp/d.md\n", ["/tmp/d.md"]),
    ("*** Move File: from.md -> to/there.md\n", ["from.md", "to/there.md"]),
    ("***Update File:e.md\n@@\n-x\n+y\n", ["e.md"]),
    ("***Move   File:f.md->g.md\n", ["f.md", "g.md"]),
    ("*** Begin Patch\r\n*** Update File: h i.md  \r\n@@\r\n-x\r\n+y\r\n*** End Patch\r\n", ["h i.md"]),
    ("*** Begin Patch\n*** Add File: j.md\n+*** Delete File: mentioned.md\n+x\n*** Update File: k.md\n@@\n"
     " *** Add File: context.md\n-*** Move File: l -> m\n+y\n*** End Patch\n", ["j.md", "k.md"]),
]


def texts(tool_name, args):
    return [target.text for target in ft.targets(tool_name, args)]


@pytest.mark.parametrize("body,paths", HEADER_BODIES)
def test_every_header_form_names_its_paths_and_content_lines_do_not(body, paths):
    assert texts("patch", {"patch": body}) == paths


@pytest.mark.parametrize("body,paths", HEADER_BODIES)
def test_the_runtime_parser_reads_the_same_paths(body, paths):
    operations, error = runtime("tools.builtin.files.v4a").parse_v4a_patch(body)
    assert error is None
    assert [path for op in operations for path in (op.file_path, op.new_path) if path] == paths


@pytest.mark.parametrize("header", (
    "Move File: a ->\nb",
    "Move File: a\n-> b",
    "Move File: a -> \r\n\n b",
    "Move File:\na -> b",
    "Move File: a -> b -> c",
    "Move File: -> b",
    "Move File: a",
    "Delete File:\na",
    "Update File:  \n*** Delete File: a",
    "Move File:" + " " * 50000 + "a",
    "Move File: a" + " " * 50000 + "b",
))
def test_a_header_that_does_not_show_its_files_on_its_line_is_unclear(header):
    started = time.perf_counter()
    with pytest.raises(ft.UnclearHeader, match="whole on its own line"):
        ft.targets("patch", {"patch": f"*** Begin Patch\n*** {header}\n*** End Patch\n"})
    assert time.perf_counter() - started < 1


def test_an_arrow_is_part_of_a_name_everywhere_but_in_a_move(tmp_path, task_in):
    task_id = task_in(tmp_path.resolve() / "d->e")
    for operation in ("Update", "Add", "Delete"):
        body = f"*** {operation} File: a->b.md\n"
        assert ft.targets("patch", {"patch": body}, task_id) == [("a->b.md", tmp_path.resolve() / "d->e/a->b.md")]
    with pytest.raises(ft.UnclearHeader):
        ft.targets("patch", {"patch": "*** Move File: a.md -> b.md\n"}, task_id)


FRAGMENTS = (
    "*** Move File:", "*** Move File: /in/a", "*** Move File: /in/a ->", "*** Move File: rel ->",
    "*** Move File: /in/a -> /in/b", "Move File: rel -> /out", "/in/a -> /in/b", "-> /out", "->", "/out", "rel",
    "*** Delete File:", "*** Delete File: /in/a", "*** Add File: rel", "*** Update File:", "*** Move", "File: /out ->",
    "***", "+x",
)


def test_the_runtime_acts_on_no_file_that_was_not_named(tmp_path, task_in):
    """Every short body of header pieces, through the runtime's own rewrite and parser."""
    tool, v4a = runtime("tools.builtin.files.tool"), runtime("tools.builtin.files.v4a")
    task_id = task_in(tmp_path)
    acted = 0
    for count in (1, 2, 3):
        for lines in itertools.product(FRAGMENTS, repeat=count):
            body = "\n".join(lines)
            try:
                named = {str(target.path) for target in ft.targets("patch", {"patch": body}, task_id)}
            except ft.UnclearHeader:
                continue
            paths, _, entry_paths = tool._collect_v4a_header_paths(body)
            resolved = {path: tool._resolve_or_none(path, task_id) for path in paths}
            entries = {path: tool._resolve_or_none(path, task_id, entry=True) for path in entry_paths}
            rewritten = tool._rewrite_v4a_patch_paths_for_host(body, resolved, entries, None, task_id)
            for operation in v4a.parse_v4a_patch(rewritten)[0]:
                assert {path for path in (operation.file_path, operation.new_path) if path} <= named, body
                acted += 1
    assert acted  # the pieces do make patches the runtime applies


def test_a_header_outside_the_begin_and_end_markers_is_still_named():
    body = "*** Delete File: before\n*** Begin Patch\n*** End Patch\n*** Delete File: after\n"
    assert texts("patch", {"patch": body}) == ["before", "after"]


def test_path_comes_before_the_headers_of_the_body():
    assert texts("patch", {"path": "a", "patch": "*** Delete File: b\n"}) == ["a", "b"]
    assert texts("write_file", {"path": "a", "patch": "*** Delete File: b\n"}) == ["a"]


def test_a_call_without_a_path_or_of_another_tool_names_nothing():
    for tool, args in (("write_file", {}), ("write_file", {"path": ""}), ("write_file", {"path": 3}),
                       ("patch", {"patch": ["*** Delete File: a"]}), ("skill_manage", {"path": "a"}),
                       ("terminal", {"path": "a", "patch": "*** Delete File: b\n"}), (None, {"path": "a"}),
                       ("write_file", None), ("patch", "*** Delete File: a")):
        assert ft.targets(tool, args) == [], (tool, args)


def test_a_relative_path_is_anchored_where_the_runtime_anchors_it_for_the_task(tmp_path, task_in):
    runtime(RUNTIME)
    work = tmp_path.resolve() / "work"
    found = ft.targets("patch", {"path": "sub/x.md", "patch": "*** Delete File: y.md\n"}, task_in(work))
    assert found == [ft.Target("sub/x.md", work / "sub/x.md"), ft.Target("y.md", work / "y.md")]


@pytest.mark.parametrize("runtime_importable", (True, False))
def test_a_write_follows_a_final_link_and_a_delete_or_move_keeps_it(tmp_path, monkeypatch, runtime_importable):
    if not runtime_importable:
        monkeypatch.setitem(sys.modules, RUNTIME, None)
    real = tmp_path.resolve() / "real"
    real.mkdir()
    (tmp_path / "dir").symlink_to(real, target_is_directory=True)
    (real / "link").symlink_to(tmp_path.resolve() / "pointee")
    link = str(tmp_path / "dir/link")
    followed, kept = tmp_path.resolve() / "pointee", real / "link"
    for tool, args, path in (
            ("write_file", {"path": link}, followed),
            ("patch", {"patch": f"*** Update File: {link}\n"}, followed),
            ("patch", {"patch": f"*** Add File: {link}\n"}, followed),
            ("patch", {"patch": f"*** Delete File: {link}\n"}, kept),
            ("patch", {"patch": f"*** Delete File: {link}/\n"}, kept)):
        assert [target.path for target in ft.targets(tool, args)] == [path], args
    moved = ft.targets("patch", {"patch": f"*** Move File: {link} -> {link}\n"})
    assert [target.path for target in moved] == [kept, kept]


def test_a_path_of_another_namespace_is_not_looked_up_on_this_host(tmp_path, monkeypatch):
    (tmp_path / "link").symlink_to(tmp_path / "elsewhere")
    stand_in = ModuleType(RUNTIME)
    stand_in._resolve_path_for_task = stand_in._resolve_entry_for_task = lambda text, task_id: PurePosixPath(text)
    monkeypatch.setitem(sys.modules, RUNTIME, stand_in)
    link = str(tmp_path / "link")
    found = ft.targets("patch", {"path": link, "patch": "*** Delete File: ~/x\n"})
    assert found == [(link, None), ("~/x", None)]


def test_without_the_runtime_a_tilde_is_still_expanded(tmp_path, monkeypatch):
    monkeypatch.setitem(sys.modules, RUNTIME, None)
    monkeypatch.setenv("HOME", str(tmp_path))
    assert [target.path for target in ft.targets("write_file", {"path": "~/x.md"})] == [tmp_path.resolve() / "x.md"]


@pytest.mark.parametrize("tool", sorted(ft.READ_TOOLS))
def test_a_read_names_its_one_path_with_links_followed(tmp_path, tool):
    base = tmp_path.resolve()
    (base / "link").symlink_to(base / "real")
    link = str(base / "link")
    assert ft.targets(tool, {"path": link, "patch": "*** Delete File: a\n"}) == [ft.Target(link, base / "real")]


def test_a_read_file_without_a_path_names_nothing_and_a_blank_one_the_tasks_directory():
    for args in ({}, {"path": None}, {"path": 3}):
        assert ft.targets("read_file", args) == [], args
    for blank in ("", "  ", "\n"):
        assert texts("read_file", {"path": blank}) == ["."], repr(blank)


def test_a_search_with_a_path_that_is_no_text_names_nothing():
    assert ft.targets("search_files", {"path": 3}) == []


@pytest.mark.parametrize("args", ({}, {"path": None}, {"path": ""}, {"path": "  "}, {"path": "sub"}))
def test_search_files_names_the_path_the_runtimes_handler_searches(monkeypatch, args):
    tool = runtime("tools.builtin.files.tool")
    searched = []
    monkeypatch.setattr(tool, "search_tool", lambda **kwargs: searched.append(kwargs["path"]) or "")
    tool._handle_search_files({"pattern": "x", **args})
    assert texts("search_files", args) == searched
