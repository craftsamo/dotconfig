#!/usr/bin/env -S uv run --script
# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "ctranslate2==4.9.5",
#   "huggingface-hub==0.36.2",
#   "numpy==2.5.5",
#   "torch==2.16.0",
#   "transformers==4.57.6",
# ]
# ///
"""Puts the two recognition models of the sandboxed shell's ``transcribe`` where it reads them.

A maintainer's step, once a machine: ``hermes/engines/speech-to-text/install.py``. It fetches each model at its pinned
revision through Hugging Face's own cache and checks its weights, and leaves what is in place alone:

    ~/.hermes/local/speech-to-text/words/   what was said, with the time of each word
    ~/.hermes/local/speech-to-text/kana/    how it sounded, in katakana, brought into the form ``transcribe`` runs

``HERMES_LOCAL`` moves the root, as it does for every engine.
"""

from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import shutil
import tempfile
from typing import NamedTuple

from ctranslate2.converters import TransformersConverter
from huggingface_hub import snapshot_download

ROOT = Path(os.environ.get("HERMES_LOCAL") or Path.home() / ".hermes" / "local") / "speech-to-text"
MARKER = "installed.json"
CHUNK = 8 * 1024 * 1024


class Model(NamedTuple):
    folder: str
    repo: str
    revision: str
    weights: str
    sha256: str
    files: tuple[str, ...]  # what is taken over as it is
    converted: bool

    @property
    def identity(self) -> dict:
        return {"repo": self.repo, "revision": self.revision, "sha256": self.sha256}


# Both are under the MIT license.
MODELS = (
    Model("words", "mobiuslabsgmbh/faster-whisper-large-v3-turbo", "0a363e9161cbc7ed1431c9597a8ceaf0c4f78fcf",
          "model.bin", "e76620f83d5f5b69efd3d87e3dc180c1bd21df9fbebacfd4335e5e1efcc018da",
          ("config.json", "preprocessor_config.json", "tokenizer.json", "vocabulary.json"), converted=False),
    Model("kana", "sbintuitions/kana-whisper", "88ecb3d79c5846cb4fcf76f4107b84c8fa2acd82",
          "model.safetensors", "1f1c5037afee72e7d6d632a8de5fa623b6c749b2a5c8bdd8ca8edb6ee3c76857",
          ("preprocessor_config.json", "tokenizer.json"), converted=True),
)


def digest(path: Path) -> str:
    total = hashlib.sha256()
    with path.open("rb") as file:
        while chunk := file.read(CHUNK):
            total.update(chunk)
    return total.hexdigest()


def installed(folder: Path, model: Model) -> bool:
    try:
        return json.loads((folder / MARKER).read_text()) == model.identity
    except (OSError, ValueError):
        return False


def install(model: Model) -> str:
    folder = ROOT / model.folder
    if installed(folder, model):
        return "in place"
    source = Path(snapshot_download(model.repo, revision=model.revision))
    if digest(source / model.weights) != model.sha256:
        raise SystemExit(f"{model.repo}: {model.weights} is not the pinned file; nothing was installed")
    with tempfile.TemporaryDirectory(prefix=f".{model.folder}-", dir=ROOT) as work:
        made = Path(work) / model.folder
        if model.converted:
            TransformersConverter(str(source), copy_files=list(model.files), load_as_float16=True).convert(
                str(made), quantization="int8_float32")
        else:
            made.mkdir()
            for name in (model.weights, *model.files):
                shutil.copyfile(source / name, made / name)
        (made / MARKER).write_text(json.dumps(model.identity, indent=2) + "\n")
        if folder.exists():
            shutil.rmtree(folder)
        made.rename(folder)
    return "installed"


def main() -> None:
    ROOT.mkdir(parents=True, exist_ok=True)
    for model in MODELS:
        print(f"{model.folder}: {install(model)} ({model.repo} at {model.revision[:12]})")


if __name__ == "__main__":
    main()
