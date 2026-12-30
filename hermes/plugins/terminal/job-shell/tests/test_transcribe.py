"""transcribe: what it writes down of a recording and saves, with a recognizer of the test's own in place of the models."""

import hashlib
from importlib.machinery import SourceFileLoader
import importlib.util
import json
from pathlib import Path
import shutil
import sys
from types import SimpleNamespace
import wave

import pytest

np = pytest.importorskip("numpy")

ROOT = Path(__file__).resolve().parents[1]
loader = SourceFileLoader("job_shell_transcribe", str(ROOT / "bin" / "transcribe"))
transcribe = importlib.util.module_from_spec(importlib.util.spec_from_loader(loader.name, loader))
loader.exec_module(transcribe)

RATE = transcribe.HEARD_RATE
needs_ffmpeg = pytest.mark.skipif(shutil.which("ffmpeg") is None, reason="needs ffmpeg")


def word(text, start, end):
    return SimpleNamespace(word=text, start=start, end=end)


def segment(text, start=0.0, end=0.0, words=None):
    return SimpleNamespace(text=text, start=start, end=end, words=words)


class Recognizer:
    """Gives the segments it was made with, and keeps what it was asked."""

    def __init__(self, segments, language="ja"):
        self.segments, self.language, self.asked = segments, language, []

    def transcribe(self, audio, **options):
        self.asked.append((len(audio), options))
        return iter(self.segments), SimpleNamespace(language=self.language)


@pytest.fixture
def recording(tmp_path):
    """Two seconds of quiet, in two channels at a rate of their own."""
    path = tmp_path / "take.wav"
    with wave.open(str(path), "wb") as file:
        file.setparams((2, 2, 44100, 0, "NONE", ""))
        file.writeframes(b"\0\0\0\0" * 88200)
    return path


@pytest.fixture
def run(monkeypatch, capsys):
    """Runs the command with ``segments`` as what is recognized; ``parts`` are the stretches where a voice is found."""
    def command_run(*args, segments=(), parts=(), length=2.0):
        recognizer = Recognizer(segments)
        used = []
        vad = SimpleNamespace(VadOptions=lambda **options: options, get_speech_timestamps=lambda audio, options: [
            {"start": int(start * RATE), "end": int(end * RATE)} for start, end in parts])
        monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(vad=vad))
        monkeypatch.setitem(sys.modules, "faster_whisper.vad", vad)
        monkeypatch.setattr(transcribe, "heard", lambda path: np.zeros(int(length * RATE), dtype="float32"))
        monkeypatch.setattr(transcribe, "recognizer", lambda name: used.append(name) or recognizer)
        monkeypatch.setattr(sys, "argv", ["transcribe", *map(str, args)])
        transcribe.main()
        printed = capsys.readouterr()
        return SimpleNamespace(out=printed.out.splitlines(), err=printed.err, used=used, asked=recognizer.asked)
    return command_run


def test_each_stretch_of_speech_is_a_line_with_its_time(run, recording):
    done = run(recording, segments=[segment(" one ", 0.1, 0.9), segment("  ", 1.0, 1.1), segment("two", 1.234, 1.9)])
    assert done.out == ["0.10-0.90 one", "1.23-1.90 two"]
    assert done.used == [transcribe.WORDS]


def test_a_named_language_is_not_guessed(run, recording):
    assert run(recording, "--language", "en").asked[0][1]["language"] == "en"
    assert run(recording).asked[0][1]["language"] is None


def test_kana_joins_what_follows_closely_and_cuts_what_grows_too_long(run, recording):
    done = run("--kana", recording, segments=[segment("カナ")], length=40.0,
               parts=[(0.5, 6.0), (6.5, 14.0), (14.5, 20.0), (30.0, 31.0)])
    assert done.used == [transcribe.KANA]
    assert done.out == ["0.50-14.00 カナ", "14.50-20.00 カナ", "30.00-31.00 カナ"]
    assert [length / RATE for length, _ in done.asked] == [13.5, 5.5, 1.0]


@pytest.mark.parametrize("args", ((), ("--kana",)), ids=("words", "kana"))
def test_a_recording_without_speech_says_so(run, recording, args):
    done = run(*args, recording)
    assert done.out == [] and "no speech was heard" in done.err


def test_several_files_are_told_apart(run, recording):
    done = run("--kana", recording, recording, segments=[segment("カナ")], parts=[(0.5, 1.5)])
    assert done.out == [f"== {recording}", "0.50-1.50 カナ"] * 2


def test_what_is_saved_is_one_file(run, recording, tmp_path, capsys):
    with pytest.raises(SystemExit):
        run("--out", tmp_path / "both", recording, recording)
    assert "--out takes one file" in capsys.readouterr().err


def test_nothing_is_saved_where_no_speech_was_heard(run, recording, tmp_path):
    run("--out", tmp_path / "none", recording)
    assert not list(tmp_path.glob("none*"))


@needs_ffmpeg
def test_the_subtitles_and_the_words_are_saved_beside_each_other(run, recording, tmp_path):
    stem = tmp_path / "take"
    done = run("--out", stem, recording, segments=[
        segment("こんにちは", 0.0, 1.2, [word("こん", 0.0, 0.5), word("にちは", 0.5, 1.2)]),
        segment("では", 1.1, 3.5, [word("では", 1.1, 3.5), word(" ", 3.5, 3.6)])])
    assert done.out[-2:] == [f"{stem}.srt", f"{stem}.words.json"]
    assert (tmp_path / "take.srt").read_text() == ("1\n00:00:00,000 --> 00:00:01,200\nこんにちは\n\n"
                                                   "2\n00:00:01,200 --> 00:00:02,000\nでは\n")
    record = json.loads((tmp_path / "take.words.json").read_text())
    assert (record["file"], record["duration"], record["language"]) == ("take.wav", 2.0, "ja")
    assert record["words"] == [{"word": "こん", "start": 0.0, "end": 0.5}, {"word": "にちは", "start": 0.5, "end": 1.2},
                               {"word": "では", "start": 1.2, "end": 2.0}]
    assert record["captions"][1] == {"text": "では", "start": 1.2, "end": 2.0}
    assert record["pcm_sha256"] == hashlib.sha256(b"\0\0" * 96000).hexdigest()


def test_a_missing_file_is_named(monkeypatch, tmp_path):
    monkeypatch.setattr(sys, "argv", ["transcribe", str(tmp_path / "none.wav")])
    with pytest.raises(SystemExit, match="there is no file .*none.wav"):
        transcribe.main()


def test_a_recording_that_is_closed_is_not_taken_for_a_broken_one(monkeypatch, recording):
    def decode_audio(path, sampling_rate):
        raise PermissionError(path)

    monkeypatch.setitem(sys.modules, "faster_whisper", SimpleNamespace(decode_audio=decode_audio))
    with pytest.raises(SystemExit, match="take.wav is there, but it is closed to this shell"):
        transcribe.heard(recording)


@pytest.mark.parametrize("models", ("", "elsewhere"), ids=("unnamed", "empty"))
def test_a_missing_model_names_its_installer(monkeypatch, tmp_path, models):
    monkeypatch.setattr(transcribe, "MODELS", models and str(tmp_path / models))
    with pytest.raises(SystemExit, match="'kana' is not installed on this machine .*speech-to-text/install.py"):
        transcribe.recognizer("kana")


@pytest.mark.parametrize("items, ordered", (
    ([(0, 1), (0.5, 2)], [(0, 1), (1, 2)]),
    ([(0, 3), (1, 2)], [(0, 3)]),
    ([(4, 9)], [(4, 5)]),
    ([(6, 7)], []),
), ids=("overlap", "inside", "past-the-end", "after-the-end"))
def test_times_come_in_order_and_end_with_the_recording(items, ordered):
    found = transcribe.in_order([{"start": start, "end": end} for start, end in items], 5)
    assert [(item["start"], item["end"]) for item in found] == ordered
