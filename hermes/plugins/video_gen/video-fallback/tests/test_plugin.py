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
IN_PROGRESS = (
    'xAI submit failed (429): {"code":"resource-exhausted","error":"Too many video generations in progress for this '
    'team\'s remaining balance. Wait for one to finish, or add funds, then try again."}')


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


@pytest.fixture
def pauses(monkeypatch):
    """The seconds that were waited, none of them for real."""
    waited = []
    monkeypatch.setattr(MODULE.time, "sleep", waited.append)
    return waited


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


def test_a_spent_allowance_is_an_error_at_once_and_no_paid_clip(members, saved, paid_by, pauses):
    members["xai"].result = {"success": False, "error": "spending limit"}
    result = chain("vid-xai").generate("a wolf runs")
    assert not result["success"] and "xai: spending limit" in result["error"]
    assert members["fal"].calls == [] == saved == pauses


def refuse(member, times):
    """The member answers as xAI does while the clip before still counts, and after ``times`` calls as it did."""
    made, generate = dict(member.result), member.generate

    def answer(prompt, **kwargs):
        member.result = made if len(member.calls) >= times else {"success": False, "error": IN_PROGRESS}
        return generate(prompt, **kwargs)

    member.generate = answer


def test_a_clip_refused_because_of_the_one_before_is_asked_for_again(members, saved, paid_by, pauses):
    refuse(members["xai"], 2)
    assert chain("vid-xai").generate("a wolf runs", duration=6)["success"]
    assert [call["duration"] for call in members["xai"].calls] == [6, 6, 6]
    assert pauses == list(MODULE._PAUSES_SECONDS[:2]) and saved == [ADDRESS]


def test_a_clip_that_stays_refused_ends_in_the_providers_own_words(members, saved, paid_by, pauses):
    refuse(members["xai"], 99)
    result = chain("vid-xai").generate("a wolf runs")
    assert not result["success"] and "Wait for one to finish" in result["error"]
    assert pauses == list(MODULE._PAUSES_SECONDS) and len(members["xai"].calls) == len(pauses) + 1


def test_a_chain_with_another_member_does_not_wait(members, saved, paid_by, pauses):
    refuse(members["xai"], 99)
    assert chain("vid-xai-fal").generate("a wolf runs")["provider"] == "fal"
    assert pauses == [] and len(members["xai"].calls) == 1


def test_a_clip_the_person_declined_is_not_made_by_another_member(members, saved, paid_by):
    members["fal"].result = {"success": False, "error": "The user declined.", "error_type": "user_declined",
                             "declined": True}
    assert chain("vid-fal-xai").generate("a wolf runs") == members["fal"].result
    assert members["xai"].calls == [] == saved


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
