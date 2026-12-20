"""owner: the profile a single-writer plugin serves, from ``settings.owner``, `assistant` when absent."""

import importlib.util
import logging
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("owner_under_test", Path(__file__).resolve().parent.parent / "owner.py")
owner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(owner)


class Ctx:
    """A plugin context: ``settings`` is what ``plugins.entries.<id>.settings`` holds."""

    def __init__(self, profile="assistant", settings=None, plugin_id="group/name"):
        self.profile_name, self.plugin_id, self.settings = profile, plugin_id, settings or {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)


@pytest.fixture(autouse=True)
def fresh_warnings():
    owner._warned.clear()


def test_an_absent_setting_is_the_assistant():
    assert owner.resolve(Ctx()) == "assistant"
    assert owner.is_owner(Ctx("assistant")) and not owner.is_owner(Ctx("writer"))


def test_a_context_without_get_config_counts_as_absent():
    ctx = SimpleNamespace(profile_name="assistant")
    assert owner.resolve(ctx) == "assistant" and owner.is_owner(ctx)
    assert not owner.is_owner(SimpleNamespace(profile_name="writer"))


def test_the_default_is_the_callers_to_change():
    assert owner.resolve(Ctx(), default="example") == "example"
    assert owner.is_owner(Ctx("example"), default="example") and not owner.is_owner(Ctx("assistant"), default="example")


@pytest.mark.parametrize("value", ["writer", "engineer", "owner-x", "a", "x_1", "0abc", "a" * 64])
def test_a_profile_id_names_the_owner(value):
    ctx = Ctx(value, {"owner": value})
    assert owner.resolve(ctx) == value and owner.is_owner(ctx)
    assert not owner.is_owner(Ctx("assistant", {"owner": value}))


@pytest.mark.parametrize("value", ["", " ", "Writer", "-writer", "_writer", "writer ", " writer", "wri ter", "writer\n",
                                   "a/b", "../assistant", "a" * 65, 7, True, ["assistant"], {"id": "assistant"}, 0.5])
def test_anything_else_is_nobody(value, caplog):
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        assert owner.resolve(Ctx(settings={"owner": value})) is None
    assert not owner.is_owner(Ctx("assistant", {"owner": value}))
    assert not owner.is_owner(Ctx("writer", {"owner": value}))
    assert "settings.owner" in caplog.text


def test_a_profile_without_a_name_is_never_the_owner():
    assert not owner.is_owner(Ctx(None, {"owner": ""}))
    assert not owner.is_owner(Ctx(None, {"owner": 5}))


def test_a_read_that_fails_is_nobody(caplog):
    ctx = Ctx()

    def boom(key, default=None):
        raise RuntimeError("config unreadable")

    ctx.get_config = boom
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        assert owner.resolve(ctx) is None and not owner.is_owner(ctx)
    assert "could not be read" in caplog.text


def test_the_warning_comes_once_per_plugin_and_reason(caplog):
    bad = {"owner": ""}
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        for _ in range(3):
            owner.resolve(Ctx(settings=bad))
        assert len(caplog.records) == 1
        owner.resolve(Ctx(settings=bad, plugin_id="group/other"))
        assert len(caplog.records) == 2
        owner.resolve(Ctx(settings={"owner": 5}))
        assert len(caplog.records) == 3


TABLE = {"assistant": "owner row", "marketer": "reads", "writer": "checks"}


def test_the_owner_row_follows_the_owner_and_the_table_is_never_changed():
    before = dict(TABLE)
    assert owner.rows(Ctx(), TABLE) == TABLE
    assert owner.rows(Ctx(settings={"owner": "engineer"}), TABLE) == {
        "marketer": "reads", "writer": "checks", "engineer": "owner row"}
    assert TABLE == before


def test_the_owner_row_replaces_a_row_the_owner_already_had():
    assert owner.rows(Ctx(settings={"owner": "writer"}), TABLE) == {"marketer": "reads", "writer": "owner row"}


@pytest.mark.parametrize("value", ["", "Not An Id", 3])
def test_an_invalid_owner_leaves_no_owner_row(value):
    assert owner.rows(Ctx(settings={"owner": value}), TABLE) == {"marketer": "reads", "writer": "checks"}


def test_a_table_without_the_default_row_comes_back_as_it_is():
    assert owner.rows(Ctx(settings={"owner": "engineer"}), {"marketer": "reads"}) == {"marketer": "reads"}


def test_two_profiles_read_their_own_setting():
    first, second = Ctx("writer", {"owner": "writer"}), Ctx("assistant", {"owner": "engineer"})
    assert owner.is_owner(first) and not owner.is_owner(second)
    assert owner.resolve(first) == "writer" and owner.resolve(second) == "engineer"
