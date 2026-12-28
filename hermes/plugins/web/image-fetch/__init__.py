"""image-fetch — the image_fetch tool: save a picture or a font from the web into a job folder.

It is for an agent whose shell reaches no network (``terminal/job-shell``) and that still needs a logo, a photo or a
web font for what it makes. The address is all that leaves the machine, and only a public one is reached. What comes in
is kept only where its own first bytes show a picture or a font, whatever the server or the name says it is, and only
as a new file in a job folder (``plugins/_shared/workspace_layout.py``).
"""

from __future__ import annotations

import codecs
import fcntl
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time
from urllib.parse import urlsplit


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


SHARED = Path(__file__).resolve().parents[2] / "_shared"
workspace_layout = _load("hermes_workspace_layout", SHARED / "workspace_layout.py")
tool_preview = _load("hermes_tool_preview", SHARED / "tool_preview.py")

TOOL = "image_fetch"
SCHEMES = ("http", "https")
TIMEOUT_SECONDS = 30.0  # for each step of a transfer, which a slow server can string together
LONGEST_SECONDS = 120.0
LARGEST_BYTES = 25 * 1024 * 1024
HEAD_BYTES = 4096  # how far into a body its type is looked for

SIGNATURES = (
    (b"\x89PNG\r\n\x1a\n", "png"), (b"\xff\xd8\xff", "jpg"), (b"GIF87a", "gif"), (b"GIF89a", "gif"),
    (b"\x00\x00\x01\x00", "ico"), (b"wOFF", "woff"), (b"wOF2", "woff2"), (b"\x00\x01\x00\x00", "ttf"),
    (b"OTTO", "otf"), (b"ttcf", "ttc"),
)
AVIF_BRANDS = {b"avif", b"avis"}
HEIC_BRANDS = {b"heic", b"heix", b"hevc", b"mif1", b"msf1"}
# The atomic groups keep a body of many comments from being matched in every possible way.
SVG_START = re.compile(
    r"(?>\s*<\?xml\s.*?\?>)?"
    r"(?>\s*(?:<!--.*?-->|<!DOCTYPE(?:[^>\[]|\[[^\]]*\])*+>))*+"
    r"\s*<svg[\s/>]", re.DOTALL)
HTML_TAG = re.compile(rb"<(?:!doctype\s+html|html|head|body)[\s/>]", re.IGNORECASE)
# The suffixes a type is also spelled with, where ``.<type>`` is not the only one.
SPELLINGS = {"jpg": (".jpg", ".jpeg")}

DESCRIPTION = (
    "Save a picture or a font from the web into a job folder: a logo, a photo, an icon's SVG, a web font. Give the "
    "address of the file itself, not of the page that shows it. Returns the saved file's path, its type and its size "
    f"in bytes. A page, a script, an archive and a file over {LARGEST_BYTES // (1024 * 1024)} MiB are refused, and an "
    "existing file is never overwritten.")
PARAMETERS = {
    "type": "object",
    "properties": {
        "url": {"type": "string", "description": "The file's http or https address"},
        "path": {"type": "string", "description": "Absolute path of the new file, in a job folder; its suffix follows "
                                                  "the type of what arrives"},
    },
    "required": ["url", "path"],
    "additionalProperties": False,
}


class Refused(Exception):
    """Why nothing was saved, as the sentence the model is told."""


def _safe(url: str) -> bool:
    from utils.url_safety import is_safe_url
    return is_safe_url(url)


def _client():
    from utils.url_safety import create_ssrf_safe_client
    return create_ssrf_safe_client(public_only=True, timeout=TIMEOUT_SECONDS, follow_redirects=True)


def _target(path) -> Path:
    expanded = os.path.expanduser(path) if isinstance(path, str) else ""
    if not os.path.isabs(expanded):
        raise Refused("path must be the absolute path of the new file.")
    layout = workspace_layout.load()
    resolved = Path(expanded).resolve()
    if not layout.in_job_folder(resolved):
        raise Refused(f"files are saved only in a job folder, {layout.root}/{workspace_layout.JOB_DIR}/"
                      f"<YYYYMMDD>-<job>/, and {path} is outside one.")
    # The outermost job directory: what holds it is the root or a Group, and neither is made here.
    holder = [parent for parent in resolved.parents if parent.name.casefold() == workspace_layout.JOB_DIR][-1].parent
    if not holder.is_dir():
        raise Refused(f"there is no folder {holder}: check the name.")
    return resolved


def _download(url) -> tuple[bytes, str]:
    """The body at ``url`` and the address it came from in the end."""
    if not isinstance(url, str) or urlsplit(url).scheme.lower() not in SCHEMES:
        raise Refused("url must be the http or https address of the file.")
    if not _safe(url):
        raise Refused("the address is not fetched: it is not a public web address.")
    body, begun = bytearray(), time.monotonic()
    try:
        with _client() as client, client.stream("GET", url) as response:
            response.raise_for_status()
            for chunk in response.iter_bytes():
                body += chunk
                if len(body) > LARGEST_BYTES:
                    raise Refused(f"the file is larger than the limit of {LARGEST_BYTES} bytes.")
                if time.monotonic() - begun > LONGEST_SECONDS:
                    raise Refused(f"the server took longer than {LONGEST_SECONDS:.0f} seconds.")
            return bytes(body), str(response.url)
    except Refused:
        raise
    except Exception as exc:  # noqa: BLE001 - whatever the client raises becomes one sentence
        status = getattr(getattr(exc, "response", None), "status_code", None)
        reason = f"the server answered HTTP {status}" if status else type(exc).__name__
        raise Refused(f"the address could not be fetched: {reason}.") from None


def _iso_type(body: bytes) -> str | None:
    """The type of an ISO media file, by the major and compatible brands of its ``ftyp`` box."""
    if body[4:8] != b"ftyp":
        return None
    end = min(int.from_bytes(body[:4], "big"), len(body), HEAD_BYTES)
    brands = {body[8:12], *(body[start:start + 4] for start in range(16, end, 4))}
    # AVIF first: its files often list the general ``mif1`` brand too.
    if brands & AVIF_BRANDS:
        return "avif"
    return "heic" if brands & HEIC_BRANDS else None


def _is_svg(body: bytes) -> bool:
    decoder = codecs.getincrementaldecoder("utf-8-sig")()
    try:
        # Not final where the head cuts a longer body, which may split a character.
        head = decoder.decode(body[:HEAD_BYTES], final=len(body) <= HEAD_BYTES)
    except UnicodeDecodeError:
        return False
    return bool(SVG_START.match(head))


def _type(body: bytes) -> str:
    for signature, name in SIGNATURES:
        if body.startswith(signature):
            return name
    if body[:4] == b"RIFF" and body[8:12] == b"WEBP":
        return "webp"
    if name := _iso_type(body):
        return name
    if _is_svg(body):
        return "svg"
    if HTML_TAG.search(body[:HEAD_BYTES]):
        raise Refused("the address is a page, not a file: give the address of the picture or font itself.")
    raise Refused("what the address holds is neither a picture nor a font.")


def _real_path(folder: int) -> Path:
    """Where an opened folder lies."""
    return Path(os.fsdecode(fcntl.fcntl(folder, fcntl.F_GETPATH, bytes(1024)).rstrip(b"\0")))


def _save(target: Path, body: bytes) -> None:
    """Writes the new file into the folder it opened: the agent's shell runs beside this and can put a link in the place
    of a folder that was judged a moment ago."""
    target.parent.mkdir(parents=True, exist_ok=True)
    folder = os.open(target.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        if not workspace_layout.load().in_job_folder(_real_path(folder) / target.name):
            raise Refused(f"{target.parent} leads out of the job folder.")
        try:
            file = os.open(target.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o644, dir_fd=folder)
        except FileExistsError:
            raise Refused(f"{target} exists already and is not overwritten: give another name.") from None
        try:
            with open(file, "wb") as opened:
                opened.write(body)
        except BaseException:
            os.unlink(target.name, dir_fd=folder)
            raise
    finally:
        os.close(folder)


def _fetch(args) -> dict:
    target = _target(args.get("path"))
    body, url = _download(args.get("url"))
    name = _type(body)
    if target.suffix.lower() not in SPELLINGS.get(name, (f".{name}",)):
        target = target.with_suffix(f".{name}")
    _save(target, body)
    return {"path": str(target), "type": name, "bytes": len(body), "url": url}


def image_fetch(args, **kwargs) -> str:
    try:
        result = _fetch(args)
    except Refused as exc:
        result = {"error": f"{TOOL}: {exc}"}
    except Exception as exc:  # noqa: BLE001 - surface any failure as a tool error
        result = {"error": f"{TOOL}: {type(exc).__name__}: {exc}"}
    return json.dumps(result, ensure_ascii=False)


def register(ctx):
    schema = {"name": TOOL, "description": DESCRIPTION, "parameters": PARAMETERS}
    ctx.register_tool(name=TOOL, toolset=TOOL, handler=image_fetch, description=DESCRIPTION, schema=schema,
                      emoji="🖼️")
    tool_preview.install(TOOL, lambda args: None)
