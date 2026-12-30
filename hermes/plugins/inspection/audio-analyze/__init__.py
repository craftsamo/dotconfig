"""audio-analyze — whole-recording audio analysis on config-driven backends.

``audio_analyze`` sends one recording, whole, to an audio-capable model and returns its answer:
what is said (and by how many voices), tone, music and other sounds, with no local transcription
or splitting first. The recording leaves the machine. A local one is opened as the runtime opens a
picture (``tools/image_source.py``): an agent whose shell is a sandbox sends only what its commands
may read.

Backends come from a top-level ``audio_analyze:`` section of ``config.yaml``, tried in order
(``plugins/_shared/media_backends.py``)::

    audio_analyze:
      backends:
        - {provider: openrouter, model: google/gemini-4-hydrogen}

OpenRouter's Gemini 4 Hydrogen is the default when the section is absent.
"""

from __future__ import annotations

import base64
import importlib.util
import json
import logging
import sys
import uuid
from pathlib import Path
from typing import Any, Dict
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


def _shared(name, filename):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, Path(__file__).resolve().parents[2] / "_shared" / filename)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


tool_preview = _shared("hermes_tool_preview", "tool_preview.py")
media_backends = _shared("hermes_media_backends", "media_backends.py")

_DEFAULT_BACKEND = ("openrouter", "google/gemini-4-hydrogen")
# The recording rides inline in one request, base64 (a third larger), and Gemini takes about
# 20 MB per request: 14 MiB stays under it with the prompt; a longer recording is trimmed or
# re-encoded first.
MAX_AUDIO_BYTES = 14 * 1024 * 1024
# input_audio formats every backend here takes; an .opus file is Ogg Opus. WebM and other
# containers are re-encoded first.
FORMATS = {".wav": "wav", ".mp3": "mp3", ".m4a": "m4a", ".aac": "aac", ".ogg": "ogg", ".oga": "ogg",
           ".opus": "ogg", ".flac": "flac"}

# The question comes first: an answer that runs long is cut at its end, and the description is
# what can be spared.
_PROMPT = (
    "Listen to the whole recording. First answer the following question completely. Then briefly "
    "describe what is said (who speaks and how many voices, in the language spoken), the tone, and "
    "any music or other sounds, with approximate timestamps.\n\nQuestion:\n{question}"
)

AUDIO_ANALYZE_SCHEMA = {
    "name": "audio_analyze",
    "description": (
        "Have one audio recording, whole, heard by an external model and return its answer: speech "
        "(with speakers and timestamps), tone, music and other sounds. The recording leaves this "
        "machine: send one that the user gave only when the request asks for it to be heard. Accepts "
        "a local file path or an http(s) URL of wav, mp3, m4a, aac, ogg, opus or flac, up to 14 MB; "
        "trim or re-encode a longer recording (or another format, such as webm) first."
    ),
    "parameters": {
        "type": "object",
        "properties": {
            "audio_url": {"type": "string", "description": "Local file path, file:// URL or http(s) URL of the recording."},
            "question": {"type": "string", "description": "What to find out about the recording."},
        },
        "required": ["audio_url", "question"],
    },
}


def _backends() -> list[tuple[str, str]]:
    """The ``audio_analyze:`` backends of the active profile's config, in order."""
    return media_backends.configured_backends("audio_analyze", _DEFAULT_BACKEND)


def _error(message: str, **extra: Any) -> str:
    return json.dumps({"success": False, "error": message, **extra}, indent=2, ensure_ascii=False)


def _format(name: str) -> str:
    """What a file of this name holds, by its suffix; raises ``ValueError`` where no backend takes it."""
    suffix = Path(name).suffix.lower()
    if suffix not in FORMATS:
        raise ValueError(f"Unsupported audio format: '{suffix or 'none'}'. Use one of {', '.join(FORMATS)}; convert or "
                         "download the recording first.")
    return FORMATS[suffix]


async def _read(source: str, task_id) -> bytes:
    """A local recording, opened where the agent's own commands may open it."""
    from tools.image_source import ImageResolutionError, ResolveContext, resolve_image_source
    try:
        # "video" too: a recording cut out of a video keeps its container's brand.
        found = await resolve_image_source(source, ResolveContext(task_id=task_id), permitted=("audio", "video"))
    except ImageResolutionError as exc:
        # The runtime's own words speak of pictures, and of base64 where a sandbox refused the file.
        raise ValueError(f"The recording was not sent: {source} is not a sound file that this agent's commands may read "
                         f"({exc}).") from None
    return found.data


async def _download(url: str) -> bytes:
    from hermes_constants import get_hermes_dir
    from tools.vision_tools import _download_media, _validate_image_url_async
    from tools.website_policy import check_website_access

    if not await _validate_image_url_async(url):
        raise ValueError("Invalid audio source. Provide an HTTP/HTTPS URL or a local file path.")
    if blocked := check_website_access(url):
        raise ValueError(blocked["message"])
    path = get_hermes_dir("cache/audio", "temp_audio_files") / f"temp_audio_{uuid.uuid4()}{Path(urlparse(url).path).suffix}"
    try:
        await _download_media(url, path, 3, media_label="Audio", accept="audio/*,*/*;q=0.8",
                              max_bytes=MAX_AUDIO_BYTES, timeout=60.0, retry_all=True)
        return path.read_bytes()
    finally:
        path.unlink(missing_ok=True)


async def _recording(source: str, task_id) -> tuple[bytes, str]:
    """The recording and its format; raises ``ValueError`` for one that cannot be sent."""
    if not source:
        raise ValueError("Invalid audio source. Provide an HTTP/HTTPS URL or a local file path.")
    remote = source.startswith(("http://", "https://"))
    kind = _format(urlparse(source).path if remote else source)
    data = await (_download(source) if remote else _read(source, task_id))
    if len(data) > MAX_AUDIO_BYTES:
        raise ValueError(f"Recording too large ({len(data) // (1024 * 1024)} MB; max 14 MB). Trim or re-encode it first.")
    return data, kind


async def _audio_analyze(args: Dict[str, Any], task_id: str | None = None, **_kw: Any) -> str:
    """Analyze one recording on the first configured backend that answers."""
    source = str(args.get("audio_url") or "").strip()
    question = str(args.get("question") or "").strip()
    if not question:
        return _error("Say what to find out about the recording (question).")
    try:
        try:
            data, kind = await _recording(source, task_id)
        except ValueError as exc:
            return _error(str(exc))
        messages = [{"role": "user", "content": [
            {"type": "text", "text": _PROMPT.format(question=question)},
            {"type": "input_audio", "input_audio": {"data": base64.b64encode(data).decode("ascii"), "format": kind}},
        ]}]
        result = await media_backends.analyze(_backends(), messages,
                                              max_tokens=media_backends.configured_max_tokens("audio_analyze"))
        reply = {"success": True, "analysis": result["analysis"],
                 "provider": result["provider"], "model": result["model"]}
        if result.get("truncated"):
            reply["truncated"] = True
            reply["note"] = media_backends.TRUNCATED_NOTE
        if result["failed"]:
            reply["failed_backends"] = result["failed"]
        return json.dumps(reply, indent=2, ensure_ascii=False)
    except media_backends.AllBackendsFailed as exc:
        logger.error("audio-analyze: every backend failed: %s", exc)
        return _error("No backend could analyze the recording; nothing is known about its content.",
                      failed_backends=exc.failures)
    except Exception as exc:  # noqa: BLE001 - surface as a tool result, never raise
        logger.error("audio-analyze failed: %s", exc, exc_info=True)
        return _error(f"Error analyzing audio: {exc}")


def register(ctx) -> None:
    ctx.register_tool(
        name="audio_analyze",
        toolset="audio_analyze",
        schema=AUDIO_ANALYZE_SCHEMA,
        handler=_audio_analyze,
        is_async=True,
        emoji="\U0001f3a7",
    )
    tool_preview.fixed("audio_analyze", "analyze audio")
