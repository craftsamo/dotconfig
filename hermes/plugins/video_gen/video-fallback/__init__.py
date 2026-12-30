"""Video-generation fallback-chain provider plugin.

Registers one or more *virtual* video-gen backends, each of which wraps an
ordered list of real, already-registered providers (``xai``, ``fal``). On each
call it tries them in order and returns the first success, falling through on
unavailability, exception, or an error response (e.g. a rate-limit / quota hit
or a missing subscription tier). This gives ``video_generate`` resilience the
core tool does not provide natively (the active provider is a single value with
no built-in failover).

All chains are always registered ("prepare both patterns"); pick one per
profile via ``video_gen.provider`` in that profile's ``config.yaml``:

    video_gen:
      provider: vid-xai-fal      # or vid-fal-xai, vid-xai
    plugins:
      enabled:
        - video-fallback

``vid-xai`` holds the subscription alone: a clip it does not give is an error and
never a paid generation. xAI bills a clip where it has an API key and no login of the
subscription, so the chain passes over it then. It is made for an agent whose shell
reaches no network: xAI answers with an address that goes out of use, and the clip is
saved into the agent's home, where its commands can read it.

The real backends (``xai``/``fal``) are bundled and auto-load for every profile,
so the registry lookups below resolve at call time regardless of
``plugins.enabled``. Credentials are inherited per profile (where the profile
has an xAI Grok OAuth login — the xAI subscription — through the default
profile's auth.json, or ``XAI_API_KEY``; ``FAL_KEY``, where set, among the
shared keys Hermes is given, see ``docs/ops/install.md`` "Secrets mechanics"),
so no per-profile secret setup is needed.

This mirrors the image-gen fallback plugin (``plugins/image_gen/image-fallback``)
so the two surfaces stay learnable together.
"""

from __future__ import annotations

import logging
import time
from typing import Any, Dict, Iterable, List, Optional

from agent import video_gen_registry
from agent.video_gen_provider import (
    DEFAULT_ASPECT_RATIO,
    DEFAULT_RESOLUTION,
    VideoGenProvider,
    error_response,
    save_url_video,
)

logger = logging.getLogger(__name__)


# Ordered fallback chains. Keys are the values you put in video_gen.provider.
#   vid-xai-fal : Grok Imagine first (xAI subscription OAuth), FAL.ai as the safety net.
#   vid-fal-xai : FAL.ai first (FAL_KEY), Grok Imagine as the fallback.
#   vid-xai     : Grok Imagine out of the subscription, and nothing else.
_CHAINS: Dict[str, List[str]] = {
    "vid-xai-fal": ["xai", "fal"],
    "vid-fal-xai": ["fal", "xai"],
    "vid-xai": ["xai"],
}

# The chains of subscriptions alone, whose clips are saved.
_UNPAID = frozenset({"vid-xai"})

# xAI goes on counting a clip as in progress after it has handed it over, for half a minute to two minutes. Where little
# is left of the allowance it refuses the next one in that time, so the second of two asked for in a row would fail.
_STILL_IN_PROGRESS = "generations in progress"
_PAUSES_SECONDS = (15,) * 10


def _bills_a_clip(member_name: str) -> bool:
    """Whether the member would charge for this call: xAI does on an API key, which it falls back to without a login."""
    if member_name != "xai":
        return False
    try:
        from hermes_cli.auth_xai import resolve_xai_http_credentials
        return resolve_xai_http_credentials().get("provider") != "xai-oauth"
    except Exception as exc:  # noqa: BLE001 - what cannot be told is taken as billed
        logger.warning("video-fallback: could not tell how xai is paid: %s", exc)
        return True


def _generated(provider: VideoGenProvider, pauses: Iterable[int], prompt: str, **asked: Any) -> Any:
    """The provider's answer, asked for again after each pause while it refuses because of the clip before."""
    result = provider.generate(prompt, **asked)
    for pause in pauses:
        if not (isinstance(result, dict) and _STILL_IN_PROGRESS in str(result.get("error"))):
            break
        logger.info("video-fallback: the clip before still counts as in progress; asking again in %d s", pause)
        time.sleep(pause)
        result = provider.generate(prompt, **asked)
    return result


def _saved(result: Dict[str, Any], member_name: str) -> Dict[str, Any]:
    """The result with its clip as a file of the agent's home, or with why the clip is still at its address."""
    try:
        return {**result, "video": str(save_url_video(str(result.get("video") or ""), prefix=member_name))}
    except Exception as exc:  # noqa: BLE001 - the clip exists and must not be lost with its address
        logger.warning("video-fallback: the clip of %s was not saved: %s", member_name, exc)
        note = f"The clip was made but not saved ({exc}). Its address goes out of use soon: save it now."
        return {**result, "note": note}


class ChainProvider(VideoGenProvider):
    """A virtual backend that dispatches to an ordered list of real backends."""

    def __init__(self, name: str, chain: List[str]) -> None:
        self._name = name
        self._chain = list(chain)

    @property
    def name(self) -> str:
        return self._name

    @property
    def display_name(self) -> str:
        return " \u2192 ".join(self._chain) + " (fallback)"

    def _members(self):
        """Yield (name, provider) for each resolvable, non-self chain member."""
        for member_name in self._chain:
            if member_name == self._name:
                # Guard against a chain that references itself -> infinite loop.
                logger.warning("video-fallback chain %r references itself; skipping", self._name)
                continue
            provider = video_gen_registry.get_provider(member_name)
            if provider is None:
                logger.debug("video-fallback: chain member %r not registered", member_name)
                continue
            yield member_name, provider

    @staticmethod
    def _is_available_safe(provider: VideoGenProvider) -> bool:
        try:
            return bool(provider.is_available())
        except Exception as exc:  # noqa: BLE001
            logger.debug("video-fallback: %s.is_available() raised %s", provider, exc)
            return False

    def _first_available(self) -> Optional[VideoGenProvider]:
        for _, provider in self._members():
            if self._is_available_safe(provider):
                return provider
        return None

    def is_available(self) -> bool:
        return any(self._is_available_safe(p) for _, p in self._members())

    def list_models(self) -> List[Dict[str, Any]]:
        # Surface the first resolvable member's catalog for the `hermes tools` picker.
        for _, provider in self._members():
            try:
                models = provider.list_models()
            except Exception:  # noqa: BLE001
                continue
            if models:
                return models
        return []

    def default_model(self) -> Optional[str]:
        for _, provider in self._members():
            try:
                model = provider.default_model()
            except Exception:  # noqa: BLE001
                continue
            if model:
                return model
        return None

    def capabilities(self) -> Dict[str, Any]:
        # The video_generate tool rebuilds its description from the active
        # provider's capabilities at session start, so reflect the real backend
        # (modalities, aspect ratios, durations, audio) instead of the text-only
        # ABC default. Prefer the first *available* member; fall back to the
        # first resolvable one, then to the base default.
        provider = self._first_available()
        if provider is not None:
            try:
                return provider.capabilities()
            except Exception:  # noqa: BLE001
                pass
        for _, provider in self._members():
            try:
                return provider.capabilities()
            except Exception:  # noqa: BLE001
                continue
        return super().capabilities()

    def get_setup_schema(self) -> Dict[str, Any]:
        return {
            "name": self.display_name,
            "badge": "paid",
            "tag": "tries each backend in order; falls through on error/limit/tier",
            "env_vars": [],
        }

    def generate(
        self,
        prompt: str,
        *,
        model: Optional[str] = None,
        image_url: Optional[str] = None,
        reference_image_urls: Optional[List[str]] = None,
        duration: Optional[int] = None,
        aspect_ratio: str = DEFAULT_ASPECT_RATIO,
        resolution: str = DEFAULT_RESOLUTION,
        negative_prompt: Optional[str] = None,
        audio: Optional[bool] = None,
        seed: Optional[int] = None,
        **kwargs: Any,
    ) -> Dict[str, Any]:
        errors: List[str] = []

        for member_name, provider in self._members():
            if not self._is_available_safe(provider):
                errors.append(f"{member_name}: unavailable (no credentials)")
                continue
            if self._name in _UNPAID and _bills_a_clip(member_name):
                errors.append(f"{member_name}: skipped (no subscription login, and an API key would bill the clip)")
                continue
            try:
                result = _generated(
                    provider,
                    _PAUSES_SECONDS if self._name in _UNPAID else (),  # another chain goes on to its next member
                    prompt,
                    model=model,
                    image_url=image_url,
                    reference_image_urls=reference_image_urls,
                    duration=duration,
                    aspect_ratio=aspect_ratio,
                    resolution=resolution,
                    negative_prompt=negative_prompt,
                    audio=audio,
                    seed=seed,
                    **kwargs,
                )
            except Exception as exc:  # noqa: BLE001 — never raise out of generate
                logger.warning("video-fallback: %s raised %s", member_name, exc, exc_info=True)
                errors.append(f"{member_name}: {exc}")
                continue
            if isinstance(result, dict) and result.get("declined"):
                return result  # the person said no to the clip, not to this backend: no other one makes it
            if isinstance(result, dict) and not result.get("success"):
                errors.append(f"{member_name}: {result.get('error')}")
                continue
            return _saved(result, member_name) if self._name in _UNPAID else result

        return error_response(
            error="All chained video backends failed: " + " | ".join(errors)
            if errors
            else "No video backends are registered for this chain",
            error_type="all_backends_failed",
            provider=self._name,
            prompt=prompt,
            aspect_ratio=aspect_ratio,
        )


def register(ctx) -> None:
    """Plugin entry point — register every configured fallback chain."""
    for name, chain in _CHAINS.items():
        ctx.register_video_gen_provider(ChainProvider(name, chain))
