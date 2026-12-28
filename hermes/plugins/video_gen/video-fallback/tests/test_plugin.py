"""video-fallback: the order of its chains, and the one that holds a subscription alone and saves what it makes."""

from __future__ import annotations

import importlib.util
from pathlib import Path
from types import SimpleNamespace

import pytest

pytest.importorskip("agent.video_gen_provider", reason="needs the Hermes runtime")

PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("video_fallback", PLUGIN)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)

ADDRESS = "https://vidgen.example/clip.mp4"


class Member(MODULE.VideoGenProvider):
    """A chain member that keeps what it was asked for."""

    def __init__(self, name, result=None):
        self._name = name
        self.result = result or {"success": True, "video": ADDRESS, "provider": name}
        self.calls = []

    @property
    def name(self):
        return self._name

    def is_available(self):
        return True

    def generate(self, prompt, **kwargs):
        self.calls.append({"prompt": prompt, **kwargs})
        return dict(self.result)


@pytest.fixture
def members(monkeypatch):
    members = {name: Member(name) for name in ("xai", "fal")}
    monkeypatch.setattr(MODULE.video_gen_registry, "get_provider", members.get)
    return members


@pytest.fixture
def saved(monkeypatch, tmp_path):
    """The addresses that were saved, each as a file of the home."""
    addresses = []

    def save(url, *, prefix):
        addresses.append(url)
        return tmp_path / f"{prefix}.mp4"

    monkeypatch.setattr(MODULE, "save_url_video", save)
    return addresses


@pytest.fixture
def paid_by(monkeypatch):
    """Whose credentials xAI would take."""
    found = SimpleNamespace(provider="xai-oauth")

    def resolve():
        if found.provider is None:
            raise RuntimeError("no store")
        return {"provider": found.provider}

    monkeypatch.setattr("hermes_cli.auth_xai.resolve_xai_http_credentials", resolve)
    return found


def chain(name):
    return MODULE.ChainProvider(name, MODULE._CHAINS[name])


def test_every_chain_is_registered_in_its_order():
    chains = {}
    MODULE.register(SimpleNamespace(
        register_video_gen_provider=lambda provider: chains.setdefault(provider.name, provider._chain)))
    assert chains == {"vid-xai-fal": ["xai", "fal"], "vid-fal-xai": ["fal", "xai"], "vid-xai": ["xai"]}


def test_a_clip_of_the_subscription_is_saved_with_what_was_asked_for(members, saved, paid_by, tmp_path):
    result = chain("vid-xai").generate("a wolf runs", image_url="data:image/png;base64,AA", duration=6)
    assert result == {"success": True, "video": str(tmp_path / "xai.mp4"), "provider": "xai"}
    assert saved == [ADDRESS]
    [asked] = members["xai"].calls
    assert (asked["prompt"], asked["image_url"], asked["duration"]) == ("a wolf runs", "data:image/png;base64,AA", 6)


@pytest.mark.parametrize("provider", ("xai", None), ids=("api-key", "unknown"))
def test_the_subscriptions_chain_never_bills_a_clip(members, saved, paid_by, provider):
    paid_by.provider = provider
    result = chain("vid-xai").generate("a wolf runs")
    assert not result["success"] and "no subscription login" in result["error"]
    assert members["xai"].calls == members["fal"].calls == [] == saved


def test_a_spent_allowance_is_an_error_and_no_paid_clip(members, saved, paid_by):
    members["xai"].result = {"success": False, "error": "spending limit"}
    result = chain("vid-xai").generate("a wolf runs")
    assert not result["success"] and "xai: spending limit" in result["error"]
    assert members["fal"].calls == [] == saved


def test_a_clip_that_cannot_be_saved_keeps_its_address(members, paid_by, monkeypatch):
    def fail(url, *, prefix):
        raise OSError("disk full")

    monkeypatch.setattr(MODULE, "save_url_video", fail)
    result = chain("vid-xai").generate("a wolf runs")
    assert result["success"] and result["video"] == ADDRESS
    assert "not saved (disk full)" in result["note"]


def test_a_chain_that_ends_in_a_paid_service_takes_the_key_and_saves_nothing(members, saved, paid_by):
    paid_by.provider = "xai"
    assert chain("vid-xai-fal").generate("a wolf runs")["video"] == ADDRESS
    members["xai"].result = {"success": False, "error": "down"}
    assert chain("vid-xai-fal").generate("a wolf runs")["provider"] == "fal"
    assert saved == []
