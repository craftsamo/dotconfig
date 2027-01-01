"""owner: the profile a single-writer plugin serves, from ``settings.owner``; nobody when it names none."""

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

    def __init__(self, profile="writer", settings=None, plugin_id="group/name"):
        self.profile_name, self.plugin_id, self.settings = profile, plugin_id, settings or {}

    def get_config(self, key, default=None):
        return self.settings.get(key, default)


@pytest.fixture(autouse=True)
def fresh_warnings():
    owner._warned.clear()


def test_an_absent_setting_is_nobody(caplog):
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        assert owner.resolve(Ctx()) is None and not owner.is_owner(Ctx())
    assert "settings.owner is not set" in caplog.text
    assert len(caplog.records) == 1


def test_a_context_without_get_config_counts_as_absent(caplog):
    ctx = SimpleNamespace(profile_name="writer")
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        assert owner.resolve(ctx) is None and not owner.is_owner(ctx)
    assert "settings.owner is not set" in caplog.text


@pytest.mark.parametrize("value", ["writer", "engineer", "default", "owner-x", "a", "x_1", "0abc", "a" * 64])
def test_a_profile_id_names_the_owner(value):
    ctx = Ctx(value, {"owner": value})
    assert owner.resolve(ctx) == value and owner.is_owner(ctx)
    assert not owner.is_owner(Ctx("other", {"owner": value}))


@pytest.mark.parametrize("value", ["", " ", "Writer", "-writer", "_writer", "writer ", " writer", "wri ter", "writer\n",
                                   "a/b", "../writer", "a" * 65, 7, True, ["writer"], {"id": "writer"}, 0.5])
def test_anything_else_is_nobody(value, caplog):
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        assert owner.resolve(Ctx(settings={"owner": value})) is None
    assert not owner.is_owner(Ctx("writer", {"owner": value}))
    assert not owner.is_owner(Ctx("engineer", {"owner": value}))
    assert "settings.owner" in caplog.text


def test_a_profile_without_a_name_is_never_the_owner():
    assert not owner.is_owner(Ctx(None))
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


def test_the_warning_comes_once_per_plugin_profile_and_reason(caplog):
    bad = {"owner": ""}
    with caplog.at_level(logging.WARNING, logger=owner.logger.name):
        for _ in range(3):
            owner.resolve(Ctx(settings=bad))
        assert len(caplog.records) == 1
        owner.resolve(Ctx(settings=bad, plugin_id="group/other"))
        assert len(caplog.records) == 2
        owner.resolve(Ctx(settings={"owner": 5}))
        assert len(caplog.records) == 3
        owner.resolve(Ctx())
        owner.resolve(Ctx())
        assert len(caplog.records) == 4
        owner.resolve(Ctx("engineer"))
        assert len(caplog.records) == 5
        assert "in engineer: settings.owner is not set" in caplog.records[-1].getMessage()


READERS = {"marketer": "reads", "writer": "checks"}


def test_the_owners_row_is_added_to_a_copy_of_the_readers():
    before = dict(READERS)
    rows = owner.rows(Ctx(settings={"owner": "engineer"}), READERS, "owner row")
    assert rows == {"marketer": "reads", "writer": "checks", "engineer": "owner row"}
    assert READERS == before


def test_the_owners_row_replaces_a_row_the_owner_had_as_a_reader():
    assert owner.rows(Ctx(settings={"owner": "writer"}), READERS, "owner row") == {
        "marketer": "reads", "writer": "owner row"}


@pytest.mark.parametrize("settings", [{}, {"owner": ""}, {"owner": "Not An Id"}, {"owner": 3}])
def test_without_an_owner_the_rows_are_the_readers_alone(settings):
    rows = owner.rows(Ctx(settings=settings), READERS, "owner row")
    assert rows == READERS and rows is not READERS


def test_two_profiles_read_their_own_setting():
    first, second = Ctx("writer", {"owner": "writer"}), Ctx("marketer", {"owner": "engineer"})
    assert owner.is_owner(first) and not owner.is_owner(second)
    assert owner.resolve(first) == "writer" and owner.resolve(second) == "engineer"
