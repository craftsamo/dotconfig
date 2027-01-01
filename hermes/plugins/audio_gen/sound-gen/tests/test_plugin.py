"""sound_generate makes its takes with the local engine alone and saves them as new files in job folders. The engine is
a stand-in; nothing is generated."""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path

import pytest

PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("hermes_sound_gen_test", PLUGIN)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)
ENGINE = MODULE.engine


class Engine:
    """Writes a take that holds its own seed, and keeps what it was asked."""

    def __init__(self):
        self.asked, self.waits, self.kept_out, self.pauses, self.fails_at = [], [], [], [], None

    def render_sound(self, payload, out, wait=0, without=None):
        if len(self.asked) == self.fails_at:
            raise ENGINE.RenderError("generation exceeded 180s timeout")
        self.asked.append(payload)
        self.waits.append(wait)
        self.kept_out.append(without)
        out.mkdir()
        (out / "raw.wav").write_bytes(f"take {payload['seed']}".encode())
        return {"raw": str(out / "raw.wav")}


@pytest.fixture
def engine(monkeypatch):
    engine = Engine()
    monkeypatch.setattr(ENGINE, "render_sound", engine.render_sound)
    monkeypatch.setattr(MODULE.time, "sleep", engine.pauses.append)
    return engine


@pytest.fixture
def job(tmp_path, monkeypatch):
    root = tmp_path.resolve() / "Workspaces"
    layout = tmp_path / "layout.json"
    layout.write_text(json.dumps({**MODULE.job_file.workspace_layout.DEFAULT, "root": str(root),
                                  "areas": [{"name": "Projects"}]}))
    monkeypatch.setenv("DESK_TOOLS_LAYOUT_FILE", str(layout))
    monkeypatch.delenv("WORKSPACES_ROOT", raising=False)
    job = root / ".agent" / "20261228-song"
    job.mkdir(parents=True)
    return job


def generate(path, **args) -> dict:
    return json.loads(MODULE.sound_generate({"prompt": "soft rain", "seconds": 5, "path": str(path), **args}))


def names(folder: Path) -> list[str]:
    return sorted(path.name for path in folder.iterdir())


def test_a_take_is_saved_with_its_seed_and_can_be_made_again(engine, job):
    first = generate(job / "rain.wav")
    (made,) = first["files"]
    assert first == {"files": [{"path": str(job / "rain.wav"), "seed": made["seed"]}], "seconds": 5}
    assert (job / "rain.wav").read_bytes() == f"take {made['seed']}".encode()
    generate(job / "again.wav", seed=made["seed"])
    assert engine.asked[0] == engine.asked[1] == {"text": "soft rain", "duration_seconds": 5, "seed": made["seed"]}


def test_several_takes_differ_and_wait_for_the_engine(engine, job):
    made = generate(job / "rain.wav", takes=3, seed=ENGINE.MAX_SEED)["files"]
    assert [Path(file["path"]).name for file in made] == ["rain-1.wav", "rain-2.wav", "rain-3.wav"] == names(job)
    assert [file["seed"] for file in made] == [ENGINE.MAX_SEED, 0, 1]
    assert engine.waits == [MODULE.WAIT_SECONDS] * 3
    assert engine.pauses == [MODULE.PAUSE_SECONDS] * 2 and MODULE.PAUSE_SECONDS > ENGINE.LOCK_POLL_SECONDS


def test_every_take_keeps_out_what_must_not_be_heard(engine, job):
    generate(job / "rain.wav", takes=2, without="thunder, birds")
    generate(job / "storm.wav")
    assert engine.kept_out == ["thunder, birds", "thunder, birds", None]


@pytest.mark.parametrize("path, message", (
    ("{job}/rain.mp3", "path must end in .wav"),
    ("{job}/../../rain.wav", "saved only in a job folder"),
    ("rain.wav", "absolute path"),
    ("{job}/there.wav", "exists already and is not overwritten"),
), ids=("another-type", "outside", "relative", "taken"))
def test_a_place_that_will_not_do_is_refused_before_anything_is_made(engine, job, path, message):
    (job / "there.wav").write_bytes(b"first")
    assert message in generate(path.format(job=job))["error"]
    assert engine.asked == [] and (job / "there.wav").read_bytes() == b"first"


def test_one_taken_place_stops_all_takes(engine, job):
    (job / "rain-2.wav").write_bytes(b"first")
    assert "rain-2.wav exists already" in generate(job / "rain.wav", takes=2)["error"]
    assert engine.asked == []


@pytest.mark.parametrize("takes", (0, MODULE.MOST_TAKES + 1, True, "2"))
def test_the_number_of_takes_is_held(engine, job, takes):
    assert "takes must be a whole number" in generate(job / "rain.wav", takes=takes)["error"]


def test_what_was_made_before_a_failure_is_handed_over(engine, job):
    engine.fails_at = 1
    result = generate(job / "rain.wav", takes=3)
    assert [Path(file["path"]).name for file in result["files"]] == ["rain-1.wav"] == names(job)
    assert "exceeded 180s timeout" in result["error"]


@pytest.mark.parametrize("args, message", (
    ({"seconds": 381}, "seconds must be finite in [0.5, 380.0]"),
    ({"seconds": "long"}, "seconds must be a finite number"),
    ({"prompt": ""}, "prompt must be 1..1000 characters"),
    ({"prompt": None}, "prompt must be a string"),
    ({"seed": -1}, "seed must be in"),
    ({"seed": "7"}, "seed must be an integer"),
    ({"without": ""}, "without must be 1..1000 characters"),
))
def test_the_engines_own_bounds_are_told_in_the_words_of_the_tool(job, args, message):
    assert message in generate(job / "rain.wav", **args)["error"]
    assert names(job) == []


@pytest.mark.parametrize("args", (None, [], {}, {"path": 1}))
def test_the_handler_never_raises(args):
    assert json.loads(MODULE.sound_generate(args))["error"].startswith("sound_generate: ")


def test_there_is_one_tool_and_no_engine_to_choose():
    registered = []

    class Context:
        def register_tool(self, **tool):
            registered.append(tool)

    MODULE.register(Context())
    (tool,) = registered
    assert (tool["name"], tool["toolset"]) == ("sound_generate", "sound_gen")
    assert set(tool["schema"]["parameters"]["properties"]) == {"prompt", "without", "seconds", "path", "takes", "seed"}
    assert tool["emoji"]
