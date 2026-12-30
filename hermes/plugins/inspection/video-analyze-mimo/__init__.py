"""video-analyze-mimo — pin video analysis to config-driven backends.

The built-in ``video_analyze`` tool resolves through ``auxiliary.vision``. That
coupling is a problem here: pinning ``auxiliary.vision`` to a video-capable model
(needed because of a main model that can't take video)
*also* forces image input through the aux describer, disabling the main model's
native image vision.

This plugin overrides ``video_analyze`` (``override=True``, same name/toolset) so
video understanding goes **directly** to the listed provider+model backends, and
to no other — bypassing ``auxiliary.vision`` entirely. With that decoupling, ``auxiliary.vision`` can stay ``auto`` and images
route natively to whichever main model is active, while video
always lands on a video-capable backend. The video leaves the machine. A local one is
opened as the runtime opens a picture (``tools/image_source.py``): an agent whose shell
is a sandbox sends only what its commands may read.

Backends are config-driven via a top-level ``video_analyze:`` section in
``config.yaml`` (preserved across Hermes' config rewrites because ``_deep_merge``
keeps user-only keys and ``save_config`` writes the full dict), tried in order
(``plugins/_shared/media_backends.py``)::

    video_analyze:
      backends:
        - {provider: openrouter, model: google/gemini-3.8-flash}
        - {provider: openrouter, model: google/gemini-4-carbon}

The single form (``provider`` / ``model``) still works, and OpenRouter /
google/gemini-3.8-flash is the default when the section is absent. Credentials come
from the shared keys Hermes is given (``OPENROUTER_API_KEY``, see
``docs/ops/install.md`` "Secrets mechanics") or the backend's own login.
"""

from __future__ import annotations

import importlib.util
import json
import logging
import sys
import uuid
from pathlib import Path
from typing import Any, Dict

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

_DEFAULT_BACKEND = ("openrouter", "google/gemini-3.8-flash")
_INVALID_SOURCE = "Invalid video source. Provide an HTTP/HTTPS URL or a local file path."

# The question comes first: an answer that runs long is cut at its end, and the description is
# what can be spared.
_PROMPT = (
    "Watch the whole video. First answer the following question completely. Then briefly describe "
    "what happens in the video, including visual content, motion, audio cues, text overlays and "
    "scene transitions, with approximate timestamps.\n\nQuestion:\n{question}"
)


def _backends() -> list[tuple[str, str]]:
    """The ``video_analyze:`` backends of the active profile's config, in order."""
    return media_backends.configured_backends("video_analyze", _DEFAULT_BACKEND)


def _error(message: str, **extra: Any) -> str:
    return json.dumps({"success": False, "error": message, **extra}, indent=2, ensure_ascii=False)


async def _download(url: str) -> str:
    from hermes_constants import get_hermes_dir
    from tools.vision_tools import (
        _MAX_VIDEO_BASE64_BYTES,
        _download_media,
        _validate_image_url_async,
        _video_to_base64_data_url,
    )
    from tools.website_policy import check_website_access

    if not await _validate_image_url_async(url):
        raise ValueError(_INVALID_SOURCE)
    if blocked := check_website_access(url):
        raise ValueError(blocked["message"])
    path = get_hermes_dir("cache/video", "temp_video_files") / f"temp_video_{uuid.uuid4()}.mp4"
    try:
        await _download_media(url, path, 3, media_label="Video", accept="video/*,*/*;q=0.8",
                              max_bytes=_MAX_VIDEO_BASE64_BYTES, timeout=60.0, retry_all=True)
        return _video_to_base64_data_url(path)
    finally:
        path.unlink(missing_ok=True)


async def _read(source: str, task_id) -> str:
    """A local video, opened where the agent's own commands may open it."""
    from tools.image_source import ImageResolutionError, resolve_local_source_to_data_url
    try:
        return await resolve_local_source_to_data_url(source, task_id, permitted=("video",))
    except ImageResolutionError as exc:
        raise ValueError(f"The video was not sent: {source} is not a video file that this agent's commands may read, "
                         f"or is too large ({exc}).") from None


async def _data_url(source: str, task_id) -> str:
    """The video as it is sent; raises ``ValueError`` for one that cannot be."""
    from tools.vision_tools import _MAX_VIDEO_BASE64_BYTES
    if not source:
        raise ValueError(_INVALID_SOURCE)
    url = await (_download(source) if source.startswith(("http://", "https://")) else _read(source, task_id))
    if len(url) > _MAX_VIDEO_BASE64_BYTES:
        largest_mb = _MAX_VIDEO_BASE64_BYTES * 3 // 4 // 2**20  # base64 writes three bytes as four characters
        raise ValueError(f"The video was not sent: it is larger than the {largest_mb} MB a request takes. "
                         "Compress or trim it and retry.")
    return url


async def _video_analyze_mimo(args: Dict[str, Any], task_id: str | None = None, **_kw: Any) -> str:
    """Analyze a video on the first configured backend that answers."""
    source, question = (str(args.get(name) or "").strip() for name in ("video_url", "question"))
    try:
        try:
            data_url = await _data_url(source, task_id)
        except ValueError as exc:
            return _error(str(exc))
        messages = [{"role": "user", "content": [
            {"type": "text", "text": _PROMPT.format(question=question)},
            {"type": "video_url", "video_url": {"url": data_url}},
        ]}]
        result = await media_backends.analyze(_backends(), messages,
                                              max_tokens=media_backends.configured_max_tokens("video_analyze"))
        reply = {"success": True, "analysis": result["analysis"],
                 "provider": result["provider"], "model": result["model"]}
        if result.get("truncated"):
            reply["truncated"] = True
            reply["note"] = media_backends.TRUNCATED_NOTE
        if result["failed"]:
            reply["failed_backends"] = result["failed"]
        return json.dumps(reply, indent=2, ensure_ascii=False)
    except media_backends.AllBackendsFailed as exc:
        logger.error("video-analyze-mimo: every backend failed: %s", exc)
        return _error("No backend could analyze the video; nothing is known about its content.",
                      failed_backends=exc.failures)
    except Exception as exc:  # noqa: BLE001 — surface as a tool result, never raise
        logger.error("video-analyze-mimo failed: %s", exc, exc_info=True)
        return _error(f"Error analyzing video: {exc}")


def register(ctx) -> None:
    """Override the built-in video_analyze with the config-driven backend."""
    from tools.vision_tools import VIDEO_ANALYZE_SCHEMA

    ctx.register_tool(
        name="video_analyze",
        toolset="video",
        schema=VIDEO_ANALYZE_SCHEMA,
        handler=_video_analyze_mimo,
        is_async=True,
        requires_env=["OPENROUTER_API_KEY"],
        emoji="\U0001f3ac",
        override=True,
    )
    tool_preview.fixed("video_analyze", "analyze video")
