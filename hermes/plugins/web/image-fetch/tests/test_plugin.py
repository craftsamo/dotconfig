"""image_fetch saves only pictures and fonts, only from public addresses and only into job folders. The client is a
stand-in over a mock transport; no network."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import sys
import types

import httpx
import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("hermes_image_fetch", PLUGIN)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

# The autouse fixture patches these seams; the seam test calls the originals.
CLIENT = MODULE._client
SAFE = MODULE._safe

URL = "https://example.org/file"
PNG = b"\x89PNG\r\n\x1a\n" + b"\x00" * 8
JPG = b"\xff\xd8\xff\xe0" + b"\x00" * 8


def ftyp(major: bytes, *compatible: bytes) -> bytes:
    box = b"ftyp" + major + b"\x00" * 4 + b"".join(compatible)
    return (len(box) + 4).to_bytes(4, "big") + box


class Web:
    """What the address answers, and the requests made of it."""

    def __init__(self):
        self.answer = lambda request: httpx.Response(200, content=PNG)
        self.requests = []

    def serves(self, content, status=200):
        self.answer = lambda request: httpx.Response(status, content=content)

    def client(self):
        def handle(request):
            self.requests.append(str(request.url))
            return self.answer(request)
        return httpx.Client(transport=httpx.MockTransport(handle), follow_redirects=True)


@pytest.fixture
def web(monkeypatch):
    web = Web()
    monkeypatch.setattr(MODULE, "_client", web.client)
    monkeypatch.setattr(MODULE, "_safe", lambda url: True)
    return web


@pytest.fixture(autouse=True)
def root(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "Workspaces"
    layout = tmp_path / "layout.json"
    layout.write_text(json.dumps({"root": str(root), "areas": [
        {"name": "Projects", "role": "projects", "sensitive": False},
        {"name": "Personal", "role": "personal", "sensitive": True}]}))
    monkeypatch.setenv("WORKSPACES_LAYOUT", str(layout))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    root.mkdir()
    return root


@pytest.fixture
def job(root):
    job = root / ".agent" / "20261228-logo"
    job.mkdir(parents=True)
    return job


def fetch(path, url=URL) -> dict:
    return json.loads(MODULE.image_fetch({"url": url, "path": str(path)}))


def files(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.rglob("*") if path.is_file())


@pytest.mark.parametrize(("body", "name"), [
    (PNG, "png"),
    (JPG, "jpg"),
    (b"GIF87a\x01\x00", "gif"),
    (b"GIF89a\x01\x00", "gif"),
    (b"RIFF\x10\x00\x00\x00WEBPVP8 ", "webp"),
    (ftyp(b"avif"), "avif"),
    (ftyp(b"avis"), "avif"),
    (ftyp(b"mif1", b"miaf", b"avif"), "avif"),
    (ftyp(b"heic"), "heic"),
    (ftyp(b"heix"), "heic"),
    (ftyp(b"hevc"), "heic"),
    (ftyp(b"mif1"), "heic"),
    (ftyp(b"msf1"), "heic"),
    (b"\x00\x00\x01\x00\x01\x00", "ico"),
    (b"<svg xmlns='http://www.w3.org/2000/svg'/>", "svg"),
    (b"\xef\xbb\xbf<?xml version='1.0'?>\n<!-- a -->\n<!DOCTYPE svg [<!ENTITY a 'b'>]>\n<!-- b -->\n<svg>", "svg"),
    (b"<svg>" + b"a" * 4090 + "é".encode() * 20 + b"</svg>", "svg"),
    (b"wOFF\x00\x01", "woff"),
    (b"wOF2\x00\x01", "woff2"),
    (b"\x00\x01\x00\x00\x00\x10", "ttf"),
    (b"OTTO\x00\x10", "otf"),
    (b"ttcf\x00\x01", "ttc"),
])
def test_saves_each_type_under_its_own_suffix(web, job, body, name):
    web.serves(body)
    result = fetch(job / "file.bin")
    assert result == {"path": str(job / f"file.{name}"), "type": name, "bytes": len(body), "url": URL}
    assert (job / f"file.{name}").read_bytes() == body


@pytest.mark.parametrize(("body", "given", "saved"), [
    (PNG, "logo.png", "logo.png"),
    (PNG, "logo.PNG", "logo.PNG"),
    (PNG, "logo.jpg", "logo.png"),
    (PNG, "logo", "logo.png"),
    (JPG, "photo.jpeg", "photo.jpeg"),
    (JPG, "photo.jpg", "photo.jpg"),
])
def test_suffix_follows_the_type(web, job, body, given, saved):
    web.serves(body)
    assert fetch(job / given)["path"] == str(job / saved)
    assert files(job) == [saved]


def test_reports_the_address_after_redirects(web, job):
    final = "https://cdn.example.org/logo.png"
    web.answer = lambda request: (httpx.Response(200, content=PNG) if str(request.url) == final
                                  else httpx.Response(302, headers={"location": final}))
    assert fetch(job / "logo.png")["url"] == final
    assert web.requests == [URL, final]


@pytest.mark.parametrize("body", [
    b"<!DOCTYPE html><html><body></body></html>",
    b"\n<HTML lang='en'><head></head>",
    b"<?xml version='1.0'?><!DOCTYPE html PUBLIC 'x' 'y'><html>",
])
def test_refuses_a_page_and_asks_for_the_file(web, job, body):
    web.serves(body)
    error = fetch(job / "logo.png")["error"]
    assert "is a page" in error and "picture or font itself" in error
    assert files(job) == []


@pytest.mark.parametrize("body", [
    b"",
    b"PK\x03\x04",
    b"#!/bin/sh\necho",
    b"<?php echo 1; ?><svg>",
    b"<svgfoo>",
    b"<svg>\xff\xfe",
    b"<?xml version='1.0'?><feed/>",
    b"<!---->" * 580 + b"<p>",
    ftyp(b"isom", b"mp42"),
])
def test_refuses_an_unknown_type(web, job, body):
    web.serves(body)
    assert "neither a picture nor a font" in fetch(job / "file.png")["error"]
    assert files(job) == []


def test_refuses_more_than_the_limit(web, job, monkeypatch):
    monkeypatch.setattr(MODULE, "LARGEST_BYTES", len(PNG))
    assert fetch(job / "exact.png")["bytes"] == len(PNG)
    web.serves(PNG + b"\x00")
    assert "larger than the limit" in fetch(job / "over.png")["error"]
    assert files(job) == ["exact.png"]


def test_names_the_http_status(web, job):
    web.serves(b"gone", status=404)
    assert "HTTP 404" in fetch(job / "logo.png")["error"]
    assert files(job) == []


def test_reports_a_network_error_in_one_sentence(web, job):
    def fail(request):
        raise httpx.ConnectError("boom\nwith a long story", request=request)
    web.answer = fail
    assert fetch(job / "logo.png")["error"] == "image_fetch: the address could not be fetched: ConnectError."


def test_refuses_an_unsafe_address_before_a_request(web, job, monkeypatch):
    monkeypatch.setattr(MODULE, "_safe", lambda url: False)
    assert "not a public web address" in fetch(job / "logo.png")["error"]
    assert web.requests == []


@pytest.mark.parametrize("url", ["file:///etc/passwd", "ftp://example.org/a.png", "data:image/png;base64,AA", "", None])
def test_refuses_another_scheme_before_a_request(web, job, url):
    assert "http or https" in fetch(job / "logo.png", url)["error"]
    assert web.requests == []


@pytest.mark.parametrize("path", [
    "x.png",
    ".agent/x.png",
    ".agent/20261228-logo",
    "Projects/Group/x.png",
    "Personal/Group/.agent/20261228-logo/x.png",
    ".agent/20261228-logo/../../x.png",
    "../x.png",
])
def test_refuses_a_path_outside_a_job_folder_before_a_request(web, root, path):
    error = fetch(f"{root}/{path}")["error"]
    assert "only in a job folder" in error and f"{root}/.agent/<YYYYMMDD>-<job>/" in error
    assert web.requests == []


def test_refuses_a_link_that_leads_outside(web, job, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (job / "out").symlink_to(outside)
    assert "only in a job folder" in fetch(job / "out" / "x.png")["error"]
    assert web.requests == [] and files(outside) == []


def test_does_not_follow_a_folder_that_became_a_link_during_the_transfer(web, job, tmp_path):
    outside = tmp_path / "outside"
    outside.mkdir()
    (job / "in").mkdir()

    def swap(request):
        (job / "in").rmdir()
        (job / "in").symlink_to(outside)
        return httpx.Response(200, content=PNG)

    web.answer = swap
    assert "leads out of the job folder" in fetch(job / "in" / "x.png")["error"]
    assert files(outside) == []


def test_does_not_write_through_a_link_at_the_corrected_name(web, job, tmp_path):
    (job / "logo.png").symlink_to(tmp_path / "outside.png")
    assert "give another name" in fetch(job / "logo.jpg")["error"]
    assert not (tmp_path / "outside.png").exists()


@pytest.mark.parametrize("path", ["relative/x.png", "", "~nobody-such-user/x.png"])
def test_refuses_a_path_that_is_not_absolute(web, path):
    assert "absolute path" in fetch(path)["error"]
    assert web.requests == []


def test_expands_the_home_folder(web, job, tmp_path, monkeypatch):
    monkeypatch.setenv("HOME", str(tmp_path))
    assert fetch("~/Workspaces/.agent/20261228-logo/x.png")["path"] == str(job / "x.png")


def test_saves_in_a_group_job_folder(web, root):
    group = root / "Projects" / "Group"
    path = group / ".agent" / "20261228-logo" / "x.png"
    assert str(group) in fetch(path)["error"]  # a Group is never made here: the name may be a slip
    assert web.requests == [] and not group.exists()
    group.mkdir(parents=True)
    assert fetch(path)["path"] == str(path)


def test_a_transfer_that_takes_too_long_is_given_up(web, job, monkeypatch):
    clock = iter((0.0, MODULE.LONGEST_SECONDS + 1))
    monkeypatch.setattr(MODULE.time, "monotonic", lambda: next(clock))
    assert "took longer than 120 seconds" in fetch(job / "logo.png")["error"]
    assert files(job) == []


def test_never_overwrites(web, job):
    (job / "logo.png").write_bytes(b"first")
    assert "give another name" in fetch(job / "logo.jpg")["error"]
    assert (job / "logo.png").read_bytes() == b"first"


def test_makes_missing_folders(web, job):
    path = job / "assets" / "fonts" / "x.png"
    assert fetch(path)["path"] == str(path)
    assert path.read_bytes() == PNG


def test_leaves_no_partial_file(web, job, monkeypatch):
    class Full:
        def __init__(self, file):
            self.file = file

        def __enter__(self):
            return self

        def __exit__(self, *exc):
            self.file.close()

        def write(self, body):
            self.file.write(body[:4])
            raise OSError("No space left on device")

    monkeypatch.setattr(MODULE.job_file, "open", lambda path, mode: Full(open(path, mode)), raising=False)
    assert "No space left" in fetch(job / "logo.png")["error"]
    assert files(job) == []


@pytest.mark.parametrize("args", [None, [], {}, {"url": 1, "path": 2}, {"url": "http://[", "path": "/\0"}])
def test_handler_never_raises(web, args):
    assert json.loads(MODULE.image_fetch(args))["error"].startswith("image_fetch: ")


def test_handler_reports_an_unreadable_layout(web, job, tmp_path):
    (tmp_path / "layout.json").write_text("{")
    assert "LayoutError" in fetch(job / "logo.png")["error"]
    assert web.requests == []


def test_uses_the_runtime_url_safety(monkeypatch):
    seen = {}
    safety = types.ModuleType("utils.url_safety")
    safety.is_safe_url = lambda url: seen.setdefault("url", url) is None
    safety.create_ssrf_safe_client = lambda **kwargs: kwargs
    package = types.ModuleType("utils")
    package.url_safety = safety
    monkeypatch.setitem(sys.modules, "utils", package)
    monkeypatch.setitem(sys.modules, "utils.url_safety", safety)
    assert SAFE(URL) is False and seen == {"url": URL}
    assert CLIENT() == {"public_only": True, "timeout": 30.0, "follow_redirects": True}


def test_registers_the_tool(monkeypatch):
    tools, previews = [], {}
    monkeypatch.setattr(MODULE.tool_preview, "install", lambda tool, build: previews.setdefault(tool, build))
    MODULE.register(types.SimpleNamespace(register_tool=lambda **kwargs: tools.append(kwargs)))
    [tool] = tools
    assert (tool["name"], tool["toolset"], tool["emoji"]) == ("image_fetch", "image_fetch", "🖼️")
    assert tool["handler"] is MODULE.image_fetch
    parameters = tool["schema"]["parameters"]
    assert tool["schema"]["name"] == "image_fetch"
    assert sorted(parameters["properties"]) == ["path", "url"] == sorted(parameters["required"])
    assert parameters["additionalProperties"] is False
    assert previews["image_fetch"]({"url": URL, "path": "/x"}) is None
