"""sound-gen — the sound_generate tool: music or a sound effect from words, saved as a new file in a job folder.

The local Stable Audio 3 model makes both (``scripts/stable_audio3.py``), so there is one tool for them, no plan to
agree and no number of attempts: a take costs nothing and is made in seconds. The model runs alone on this Mac, and a
call that finds it at work waits its turn. It has no other engine to go to, a paid one least of all.
"""

from __future__ import annotations

import importlib.util
import json
from pathlib import Path
import random
import sys
import tempfile
import time

HERMES = Path(__file__).resolve().parents[3]


def _load(name, path):
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, path)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    return sys.modules[name]


engine = _load("hermes_stable_audio3", HERMES / "scripts" / "stable_audio3.py")
job_file = _load("hermes_job_file", HERMES / "plugins" / "_shared" / "job_file.py")
tool_preview = _load("hermes_tool_preview", HERMES / "plugins" / "_shared" / "tool_preview.py")

TOOL = "sound_generate"
TOOLSET = "sound_gen"
SUFFIX = ".wav"
MOST_TAKES = 6
WAIT_SECONDS = 600  # for another take to end, inside the time the runtime gives one call
PAUSE_SECONDS = 2 * engine.LOCK_POLL_SECONDS  # between two takes, in which a call that waits gets its turn

DESCRIPTION = (
    "Make music or a sound effect from words, on this machine and free of charge: some seconds of work for a minute of "
    "sound. Saves stereo WAV files at 44.1 kHz into a job folder and never overwrites one. The model plays instruments "
    "and makes noises. It sings no words, and it keeps a tempo or a moment in time only roughly. For a question about "
    "rights: the model is Stable Audio 3 of Stability AI, and commercial use needs a registration there, which is free "
    "below a yearly revenue of 1 million US dollars.")
PARAMETERS = {
    "type": "object",
    "properties": {
        "prompt": {"type": "string", "description": (
            f"What is heard, in English, up to {engine.SOUND_MAX_TEXT_CHARS} characters. Music: the style, the "
            "instruments, the tempo in BPM, the mood, how it moves and how it ends, and 'instrumental'. An effect: what "
            "makes the sound and how, the place, and 'no music'")},
        "without": {"type": "string", "description": (
            "What must not happen in an ambience, in English, such as 'thunder, birds, voices' for rain: the model "
            "adds such events unasked. It takes no instrument out of a piece of music")},
        "seconds": {"type": "number", "minimum": engine.MIN_DURATION, "maximum": engine.SOUND_MAX_DURATION,
                    "description": "The length. The sound is shaped to it, so ask for the length that is needed"},
        "path": {"type": "string", "description": (
            f"Absolute path of the new {SUFFIX} file, in a job folder. Several takes get -1, -2 and so on before the "
            "suffix")},
        "takes": {"type": "integer", "minimum": 1, "maximum": MOST_TAKES,
                  "description": "How many different ones to make of the same words (default 1)"},
        "seed": {"type": "integer", "minimum": 0, "maximum": engine.MAX_SEED,
                 "description": "Only to make a take again: the seed that came back with it, with all else but the path "
                                "the same"},
    },
    "required": ["prompt", "seconds", "path"],
    "additionalProperties": False,
}


def _files(path, takes: int) -> list[Path]:
    """Where each take goes: every place is free before the first one is made."""
    file = job_file.target(path)
    if file.suffix.lower() != SUFFIX:
        raise job_file.Refused(f"path must end in {SUFFIX}: the model writes nothing else. Convert the file afterwards.")
    files = [file] if takes == 1 else [file.with_stem(f"{file.stem}-{number}") for number in range(1, takes + 1)]
    for each in files:
        job_file.is_free(each)
    return files


def _generate(args) -> dict:
    takes = args.get("takes", 1)
    if type(takes) is not int or not 1 <= takes <= MOST_TAKES:
        raise job_file.Refused(f"takes must be a whole number from 1 to {MOST_TAKES}.")
    files = _files(args.get("path"), takes)
    seed = args.get("seed")
    if seed is None:
        seed = random.randrange(engine.MAX_SEED + 1)
    made: list[dict] = []
    for number, file in enumerate(files):
        if number:
            time.sleep(PAUSE_SECONDS)
        payload = {"text": args.get("prompt"), "duration_seconds": args.get("seconds"),
                   "seed": (seed + number) % (engine.MAX_SEED + 1) if number else seed}
        try:
            with tempfile.TemporaryDirectory(prefix="sound-gen-") as work:
                take = engine.render_sound(payload, Path(work).resolve() / "take", wait=WAIT_SECONDS,
                                           without=args.get("without"))
                job_file.save(file, Path(take["raw"]).read_bytes())
        except Exception as exc:  # noqa: BLE001 - what is made already is handed over with the reason
            return {"files": made, "error": _reason(exc)}
        made.append({"path": str(file), "seed": payload["seed"]})
    return {"files": made, "seconds": args["seconds"]}


def _reason(exc: Exception) -> str:
    """The failure as the model is told it, in the names of the tool's own arguments."""
    if not isinstance(exc, (job_file.Refused, engine.RenderError, ValueError)):
        return f"{TOOL}: {type(exc).__name__}: {exc}"
    return f"{TOOL}: {exc}".replace("duration_seconds must", "seconds must").replace("text must", "prompt must")


def sound_generate(args, **kwargs) -> str:
    try:
        result = _generate(args)
    except Exception as exc:  # noqa: BLE001 - surface any failure as a tool error
        result = {"error": _reason(exc)}
    return json.dumps(result, ensure_ascii=False)


def register(ctx):
    schema = {"name": TOOL, "description": DESCRIPTION, "parameters": PARAMETERS}
    ctx.register_tool(name=TOOL, toolset=TOOLSET, handler=sound_generate, description=DESCRIPTION, schema=schema,
                      emoji="🎵")
    tool_preview.fixed(TOOL, "make sound")
