#!/usr/bin/env python3
"""Serve registered Qwen3-TTS cloned voices over a loopback HTTP API."""

from __future__ import annotations

import argparse
import gc
import hashlib
import io
import json
import logging
import math
import os
import re
import tempfile
import threading
import time
import wave
from collections import OrderedDict
from collections.abc import Callable
from dataclasses import dataclass
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlparse

logger = logging.getLogger("qwen3-tts-server")

_MAX_REQUEST_BYTES = 1_000_000
_MAX_TEXT_CHARS = 10_000
_SHA256_PATTERN = re.compile(r"[0-9a-f]{64}")
_REVISION_PATTERN = re.compile(r"[0-9a-f]{40}")
_VOICE_ID_PATTERN = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,63}")

_DTYPE_NAMES = ("bfloat16", "float16", "float32")
_DEFAULT_IDLE_UNLOAD_SECONDS = 600.0
_IDLE_WATCH_MIN_INTERVAL_SECONDS = 1.0
_IDLE_WATCH_MAX_INTERVAL_SECONDS = 30.0

_CHUNK_MAX_CHARS = 200
_CHUNK_GAP_SECONDS = 0.15
_SENTENCE_PATTERN = re.compile(r"[^。！？!?]+(?:[。！？!?]+[」』）】]*)?")
_CLAUSE_PATTERN = re.compile(r"[^、]+(?:、)?")


def normalize_text(text: str) -> str:
    """Collapse whitespace runs (incl. newlines) into single spaces."""
    return re.sub(r"\s+", " ", text).strip()


def apply_lexicon(text: str, lexicon: dict[str, str]) -> str:
    """Replace surface forms with pronunciation readings, longest match first."""
    for surface in sorted(lexicon, key=len, reverse=True):
        text = text.replace(surface, lexicon[surface])
    return text


# --- Japanese number expansion -------------------------------------------
# Arabic numerals are BPE noise to the TTS model: readings such as 9時
# (くじ) or 18時 (じゅうはちじ) come out wrong or with runaway pitch.
# Expanding digits (plus dates, times, and common counters) into kana
# makes the reading deterministic. Applied only to Japanese voices.

_DIGIT_KANA = {
    0: "ゼロ", 1: "いち", 2: "に", 3: "さん", 4: "よん",
    5: "ご", 6: "ろく", 7: "なな", 8: "はち", 9: "きゅう",
}


def _kana_group(value: int) -> str:
    """Kana for 1..9999 with euphonic changes (さんびゃく, はっせん...)."""
    parts: list[str] = []
    thousands, rest = divmod(value, 1000)
    hundreds, rest = divmod(rest, 100)
    tens, ones = divmod(rest, 10)
    if thousands:
        parts.append(
            {1: "せん", 3: "さんぜん", 8: "はっせん"}.get(
                thousands, _DIGIT_KANA[thousands] + "せん"
            )
        )
    if hundreds:
        parts.append(
            {1: "ひゃく", 3: "さんびゃく", 6: "ろっぴゃく", 8: "はっぴゃく"}.get(
                hundreds, _DIGIT_KANA[hundreds] + "ひゃく"
            )
        )
    if tens:
        parts.append("じゅう" if tens == 1 else _DIGIT_KANA[tens] + "じゅう")
    if ones:
        parts.append(_DIGIT_KANA[ones])
    return "".join(parts)


def number_to_kana(value: int) -> str:
    if value == 0:
        return "ゼロ"
    parts: list[str] = []
    oku, rest = divmod(value, 10**8)
    man, small = divmod(rest, 10**4)
    if oku:
        parts.append(("いち" if oku == 1 else _kana_group(oku)) + "おく")
    if man:
        parts.append(("いち" if man == 1 else _kana_group(man)) + "まん")
    if small:
        parts.append(_kana_group(small))
    return "".join(parts)


# counter -> (default reading, {final-component overrides})
# Override keys 1..9 fuse with the final digit; key 10 replaces a trailing
# じゅう (20, 30, ... follow the same fused form).
_COUNTER_READINGS: dict[str, tuple[str, dict[int, str]]] = {
    "分": ("ふん", {1: "いっぷん", 3: "さんぷん", 4: "よんぷん", 6: "ろっぷん",
                    8: "はっぷん", 10: "じゅっぷん"}),
    "秒": ("びょう", {}),
    "時": ("じ", {4: "よじ", 7: "しちじ", 9: "くじ"}),
    "時間": ("じかん", {4: "よじかん", 9: "くじかん"}),
    "円": ("えん", {4: "よえん"}),
    "年": ("ねん", {4: "よねん"}),
    "月": ("がつ", {4: "しがつ", 7: "しちがつ", 9: "くがつ"}),
    "人": ("にん", {4: "よにん"}),
    "件": ("けん", {1: "いっけん", 6: "ろっけん", 8: "はっけん", 10: "じゅっけん"}),
    "個": ("こ", {1: "いっこ", 6: "ろっこ", 8: "はっこ", 10: "じゅっこ"}),
    "本": ("ほん", {1: "いっぽん", 3: "さんぼん", 6: "ろっぽん", 8: "はっぽん",
                    10: "じゅっぽん"}),
    "回": ("かい", {1: "いっかい", 6: "ろっかい", 8: "はっかい", 10: "じゅっかい"}),
    "歳": ("さい", {1: "いっさい", 8: "はっさい", 10: "じゅっさい"}),
    "枚": ("まい", {}),
    "台": ("だい", {}),
    "度": ("ど", {}),
    "割": ("わり", {}),
    "週間": ("しゅうかん", {1: "いっしゅうかん", 8: "はっしゅうかん",
                          10: "じゅっしゅうかん"}),
    "日間": ("にちかん", {1: "いちにちかん"}),
    "パーセント": ("パーセント", {}),
}

_DAY_KANA = {
    1: "ついたち", 2: "ふつか", 3: "みっか", 4: "よっか", 5: "いつか",
    6: "むいか", 7: "なのか", 8: "ようか", 9: "ここのか", 10: "とおか",
    14: "じゅうよっか", 20: "はつか", 24: "にじゅうよっか",
}

_PEOPLE_KANA = {1: "ひとり", 2: "ふたり"}


def _counted_kana(value: int, counter: str) -> str:
    """Kana reading for <number><counter> with euphonic fusion."""
    if counter == "日":
        if value in _DAY_KANA:
            return _DAY_KANA[value]
        base, overrides = "にち", {1: "いちにち"}
    elif counter == "人" and value in _PEOPLE_KANA:
        return _PEOPLE_KANA[value]
    elif counter == "歳" and value == 20:
        return "はたち"
    elif counter in _COUNTER_READINGS:
        base, overrides = _COUNTER_READINGS[counter]
    else:
        return number_to_kana(value) + counter

    kana = number_to_kana(value)
    if value % 10 == 0 and value % 100 != 0 and 10 in overrides:
        return kana[: -len("じゅう")] + overrides[10]
    last = value % 10
    if last in overrides:
        digit_kana = _DIGIT_KANA[last]
        return kana[: -len(digit_kana)] + overrides[last]
    return kana + base


def _counted_kana_text(number: str, counter: str) -> str:
    """Kana reading for a possibly-decimal <number><counter>."""
    if "." in number:
        integer, fraction = number.split(".", 1)
        if counter in _COUNTER_READINGS:
            base = _COUNTER_READINGS[counter][0]
        else:
            base = {"日": "にち"}.get(counter, counter)
        return (
            number_to_kana(int(integer))
            + "てん"
            + "".join(_DIGIT_KANA[int(digit)] for digit in fraction)
            + base
        )
    return _counted_kana(int(number), counter)


_FULLWIDTH_DIGITS = str.maketrans("０１２３４５６７８９．", "0123456789.")
_COMMA_NUMBER = re.compile(r"(?<=\d),(?=\d{3}(?!\d))")
_PERCENT = re.compile(r"(?<=\d)[%％]")
_DATE = re.compile(r"(\d{1,4})年(\d{1,2})月(\d{1,2})日")
_TIME = re.compile(r"(\d{1,2})時(?:(\d{1,2})分)?(?:(\d{1,2})秒)?")
_COUNTER_ALT = (
    "|".join(
        sorted(
            (key for key in _COUNTER_READINGS if key != "パーセント"),
            key=len,
            reverse=True,
        )
    )
    + "|日|パーセント"
)
_COUNTED = re.compile(rf"(\d+(?:\.\d+)?)({_COUNTER_ALT})")
_DECIMAL = re.compile(r"(?<![A-Za-z0-9._#-])(\d+)\.(\d+)(?![A-Za-z0-9._%％-])")
_BARE_NUMBER = re.compile(r"(?<![A-Za-z0-9._#-])(\d{1,6})(?![A-Za-z0-9._%％-])")


def expand_japanese_numbers(text: str) -> str:
    """Expand Arabic numerals into deterministic kana readings.

    Handles dates, times, counters with euphonic fusion, decimals,
    percent signs, and bare integers. Digits embedded in ASCII contexts
    (v2.0, PR#123) are left untouched.
    """
    text = text.translate(_FULLWIDTH_DIGITS)
    text = _COMMA_NUMBER.sub("", text)
    text = _PERCENT.sub("パーセント", text)
    text = _DATE.sub(
        lambda m: _counted_kana(int(m.group(1)), "年")
        + _counted_kana(int(m.group(2)), "月")
        + _counted_kana(int(m.group(3)), "日"),
        text,
    )
    text = _TIME.sub(
        lambda m: _counted_kana(int(m.group(1)), "時")
        + (_counted_kana(int(m.group(2)), "分") if m.group(2) else "")
        + (_counted_kana(int(m.group(3)), "秒") if m.group(3) else ""),
        text,
    )
    text = _COUNTED.sub(lambda m: _counted_kana_text(m.group(1), m.group(2)), text)
    text = _DECIMAL.sub(
        lambda m: number_to_kana(int(m.group(1)))
        + "てん"
        + "".join(_DIGIT_KANA[int(digit)] for digit in m.group(2)),
        text,
    )
    text = _BARE_NUMBER.sub(lambda m: number_to_kana(int(m.group(1))), text)
    return text


def _split_long_sentence(sentence: str, max_chars: int) -> list[str]:
    pieces: list[str] = []
    for clause in _CLAUSE_PATTERN.findall(sentence):
        while len(clause) > max_chars:
            pieces.append(clause[:max_chars])
            clause = clause[max_chars:]
        if clause:
            pieces.append(clause)
    return pieces or [sentence]


def split_text_into_chunks(text: str, max_chars: int = _CHUNK_MAX_CHARS) -> list[str]:
    """Split text into sentence-aligned chunks no longer than max_chars.

    Sentences are kept whole (with their terminators) and packed greedily;
    an overlong sentence falls back to clause boundaries, then hard slices.
    """
    if max_chars < 1:
        raise ValueError("max_chars must be positive")
    chunks: list[str] = []
    current = ""
    for sentence in _SENTENCE_PATTERN.findall(text):
        pieces = (
            [sentence]
            if len(sentence) <= max_chars
            else _split_long_sentence(sentence, max_chars)
        )
        for piece in pieces:
            if not current:
                current = piece
            elif len(current) + len(piece) <= max_chars:
                current += piece
            else:
                chunks.append(current)
                current = piece
    if current:
        chunks.append(current)
    return [chunk for chunk in (c.strip() for c in chunks) if chunk] or [text]


# generation.<key> -> (accepts_float, minimum_exclusive, maximum_inclusive)
_SAMPLING_FIELDS: dict[str, tuple[bool, float, float]] = {
    "temperature": (True, 0.0, 2.0),
    "subtalker_temperature": (True, 0.0, 2.0),
    "top_p": (True, 0.0, 1.0),
    "top_k": (False, 0.0, 1024.0),
    "repetition_penalty": (True, 0.0, 10.0),
}


def parse_sampling(generation: Any) -> tuple[tuple[str, float | int], ...]:
    """Validate optional sampling overrides in the manifest generation block.

    Returns kwargs (sorted by key) forwarded to generate_voice_clone().
    Unknown keys are rejected so typos cannot silently fall back to model
    defaults.
    """
    if not isinstance(generation, dict):
        return ()
    unknown = sorted(set(generation) - set(_SAMPLING_FIELDS) - {"seed"})
    if unknown:
        raise ValueError(
            "voice manifest generation has unknown keys: " + ", ".join(unknown)
        )
    sampling: list[tuple[str, float | int]] = []
    for key in sorted(_SAMPLING_FIELDS):
        if key not in generation:
            continue
        accepts_float, minimum, maximum = _SAMPLING_FIELDS[key]
        value = generation[key]
        allowed_types = (int, float) if accepts_float else (int,)
        if isinstance(value, bool) or not isinstance(value, allowed_types):
            kind = "a number" if accepts_float else "an integer"
            raise ValueError(f"voice manifest generation.{key} must be {kind}")
        number = float(value)
        if not (minimum < number <= maximum):
            raise ValueError(
                f"voice manifest generation.{key} must be in ({minimum}, {maximum}]"
            )
        sampling.append((key, value if accepts_float else int(value)))
    return tuple(sampling)


def parse_lexicon(payload: Any) -> dict[str, str]:
    if not isinstance(payload, dict):
        raise ValueError("pronunciation lexicon must be a JSON object")
    lexicon: dict[str, str] = {}
    for surface, reading in payload.items():
        if not isinstance(surface, str) or not surface:
            raise ValueError("pronunciation lexicon keys must be non-empty strings")
        if not isinstance(reading, str) or not reading.strip():
            raise ValueError(
                "pronunciation lexicon values must be non-empty strings"
            )
        lexicon[surface] = reading
    return lexicon


@dataclass(frozen=True)
class VoiceManifest:
    manifest_sha256: str
    voice_id: str
    display_name: str
    language: str
    locale: str
    model_name: str
    model_revision: str
    reference_audio: Path
    reference_audio_sha256: str
    reference_text_file: Path
    reference_text_sha256: str
    seed: int
    sampling: tuple[tuple[str, float | int], ...] = ()
    lexicon_file: Path | None = None
    lexicon_sha256: str | None = None


@dataclass(frozen=True)
class VoiceCatalog:
    catalog_sha256: str
    default_voice_id: str
    voices: dict[str, VoiceManifest]
    manifest_paths: dict[str, Path]


def load_voice_manifest(path: Path) -> VoiceManifest:
    manifest_path = path.expanduser().resolve()
    try:
        manifest_bytes = manifest_path.read_bytes()
        payload = json.loads(manifest_bytes.decode("utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read voice manifest {manifest_path}: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ValueError("voice manifest schema_version must be 1")

    def require_string(mapping: Any, key: str, section: str) -> str:
        value = mapping.get(key) if isinstance(mapping, dict) else None
        if not isinstance(value, str) or not value.strip():
            raise ValueError(f"voice manifest {section}.{key} must be a string")
        return value.strip()

    voice_id = require_string(payload, "id", "root")
    if not _VOICE_ID_PATTERN.fullmatch(voice_id):
        raise ValueError(
            "voice manifest id must contain only letters, numbers, dot, underscore, "
            "or hyphen"
        )
    display_name = require_string(payload, "display_name", "root")
    language = payload.get("language")
    language_name = require_string(language, "name", "language")
    locale = require_string(language, "locale", "language")
    model = payload.get("model")
    reference = payload.get("reference")
    generation = payload.get("generation")
    model_name = require_string(model, "name", "model")
    model_revision = require_string(model, "revision", "model")
    if not model_name.endswith("-Base"):
        raise ValueError("voice manifest model.name must select a Qwen3-TTS Base model")
    if not _REVISION_PATTERN.fullmatch(model_revision):
        raise ValueError("voice manifest model.revision must be a 40-character commit")

    def resolve_reference(entry: Any, key: str) -> Path:
        value = require_string(entry, "path", f"reference.{key}")
        candidate = Path(value).expanduser()
        if not candidate.is_absolute():
            candidate = manifest_path.parent / candidate
        resolved = candidate.resolve()
        if not resolved.is_file():
            raise ValueError(f"voice reference not found: {resolved}")
        return resolved

    def validate_digest(entry: Any, key: str, source: Path) -> str:
        expected = require_string(entry, "sha256", f"reference.{key}").lower()
        if not _SHA256_PATTERN.fullmatch(expected):
            raise ValueError(f"voice manifest reference.{key}.sha256 is invalid")
        digest = hashlib.sha256()
        with source.open("rb") as handle:
            for chunk in iter(lambda: handle.read(1024 * 1024), b""):
                digest.update(chunk)
        if digest.hexdigest() != expected:
            raise ValueError(f"voice reference digest mismatch: {source}")
        return expected

    audio_entry = reference.get("audio") if isinstance(reference, dict) else None
    text_entry = reference.get("text") if isinstance(reference, dict) else None
    reference_audio = resolve_reference(audio_entry, "audio")
    reference_text_file = resolve_reference(text_entry, "text")
    reference_audio_sha256 = validate_digest(audio_entry, "audio", reference_audio)
    reference_text_sha256 = validate_digest(
        text_entry, "text", reference_text_file
    )

    if require_string(audio_entry, "format", "reference.audio").lower() != "wav":
        raise ValueError("voice manifest reference.audio.format must be wav")
    try:
        with wave.open(str(reference_audio), "rb") as audio:
            actual_audio = {
                "sample_rate": audio.getframerate(),
                "channels": audio.getnchannels(),
                "sample_width_bits": audio.getsampwidth() * 8,
                "frames": audio.getnframes(),
            }
    except (EOFError, OSError, wave.Error) as exc:
        raise ValueError(f"voice reference is not a readable PCM WAV: {exc}") from exc
    for key, actual in actual_audio.items():
        expected = audio_entry.get(key) if isinstance(audio_entry, dict) else None
        if isinstance(expected, bool) or not isinstance(expected, int):
            raise ValueError(f"voice manifest reference.audio.{key} must be an integer")
        if expected != actual:
            raise ValueError(
                f"voice reference {key} mismatch: expected {expected}, got {actual}"
            )

    try:
        reference_text = reference_text_file.read_text(encoding="utf-8").strip()
    except UnicodeDecodeError as exc:
        raise ValueError("voice reference text must be UTF-8") from exc
    if not reference_text:
        raise ValueError("voice reference text is empty")

    seed = generation.get("seed") if isinstance(generation, dict) else None
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("voice manifest generation.seed must be an integer")
    sampling = parse_sampling(generation)

    lexicon_file: Path | None = None
    lexicon_sha256: str | None = None
    pronunciation = payload.get("pronunciation")
    if pronunciation is not None:
        if not isinstance(pronunciation, dict):
            raise ValueError("voice manifest pronunciation must be an object")
        lexicon_entry = pronunciation.get("lexicon")
        if lexicon_entry is not None:
            lexicon_value = require_string(
                lexicon_entry, "path", "pronunciation.lexicon"
            )
            lexicon_candidate = Path(lexicon_value).expanduser()
            if not lexicon_candidate.is_absolute():
                lexicon_candidate = manifest_path.parent / lexicon_candidate
            lexicon_file = lexicon_candidate.resolve()
            if not lexicon_file.is_file():
                raise ValueError(f"pronunciation lexicon not found: {lexicon_file}")
            expected_lexicon = require_string(
                lexicon_entry, "sha256", "pronunciation.lexicon"
            ).lower()
            if not _SHA256_PATTERN.fullmatch(expected_lexicon):
                raise ValueError(
                    "voice manifest pronunciation.lexicon.sha256 is invalid"
                )
            lexicon_bytes = lexicon_file.read_bytes()
            if hashlib.sha256(lexicon_bytes).hexdigest() != expected_lexicon:
                raise ValueError(
                    f"pronunciation lexicon digest mismatch: {lexicon_file}"
                )
            lexicon_sha256 = expected_lexicon
            try:
                parse_lexicon(json.loads(lexicon_bytes.decode("utf-8")))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    "pronunciation lexicon must be UTF-8 JSON"
                ) from exc

    return VoiceManifest(
        manifest_sha256=hashlib.sha256(manifest_bytes).hexdigest(),
        voice_id=voice_id,
        display_name=display_name,
        language=language_name,
        locale=locale,
        model_name=model_name,
        model_revision=model_revision,
        reference_audio=reference_audio,
        reference_audio_sha256=reference_audio_sha256,
        reference_text_file=reference_text_file,
        reference_text_sha256=reference_text_sha256,
        seed=seed,
        sampling=sampling,
        lexicon_file=lexicon_file,
        lexicon_sha256=lexicon_sha256,
    )


def _resolve_catalog_manifest(catalog_path: Path, value: Any, voice_id: str) -> Path:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"voice catalog voices.{voice_id} must be a path string")
    candidate = Path(value).expanduser()
    if not candidate.is_absolute():
        candidate = catalog_path.parent / candidate
    resolved = candidate.resolve()
    if not resolved.is_file():
        raise ValueError(f"voice catalog manifest not found for {voice_id}")
    return resolved


def load_voice_catalog(path: Path) -> VoiceCatalog:
    catalog_path = path.expanduser().resolve()
    try:
        payload = json.loads(catalog_path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise ValueError(f"cannot read voice catalog {catalog_path}: {exc}") from exc
    if not isinstance(payload, dict) or payload.get("schema_version") != 1:
        raise ValueError("voice catalog schema_version must be 1")
    default_voice_id = payload.get("default_voice")
    if not isinstance(default_voice_id, str) or not _VOICE_ID_PATTERN.fullmatch(
        default_voice_id
    ):
        raise ValueError("voice catalog default_voice is invalid")
    entries = payload.get("voices")
    if not isinstance(entries, dict) or not entries:
        raise ValueError("voice catalog voices must be a non-empty object")

    voices: dict[str, VoiceManifest] = {}
    manifest_paths: dict[str, Path] = {}
    for voice_id, manifest_value in sorted(entries.items()):
        if not isinstance(voice_id, str) or not _VOICE_ID_PATTERN.fullmatch(voice_id):
            raise ValueError("voice catalog contains an invalid voice id")
        manifest_path = _resolve_catalog_manifest(
            catalog_path, manifest_value, voice_id
        )
        manifest = load_voice_manifest(manifest_path)
        if manifest.voice_id != voice_id:
            raise ValueError(
                f"voice catalog key {voice_id!r} does not match manifest id "
                f"{manifest.voice_id!r}"
            )
        voices[voice_id] = manifest
        manifest_paths[voice_id] = manifest_path

    if default_voice_id not in voices:
        raise ValueError("voice catalog default_voice is not registered")
    model_identities = {
        (manifest.model_name, manifest.model_revision) for manifest in voices.values()
    }
    if len(model_identities) != 1:
        raise ValueError("all registered voices must use the same model and revision")

    identity = {
        "schema_version": 1,
        "default_voice": default_voice_id,
        "voices": {
            voice_id: voices[voice_id].manifest_sha256 for voice_id in sorted(voices)
        },
    }
    identity_bytes = json.dumps(
        identity, ensure_ascii=True, separators=(",", ":"), sort_keys=True
    ).encode("utf-8")
    return VoiceCatalog(
        catalog_sha256=hashlib.sha256(identity_bytes).hexdigest(),
        default_voice_id=default_voice_id,
        voices=voices,
        manifest_paths=manifest_paths,
    )


def write_voice_catalog(
    output_path: Path,
    *,
    base_catalog_path: Path | None = None,
    register_manifest_path: Path | None = None,
    set_default: bool = False,
    unregister_voice_id: str | None = None,
) -> VoiceCatalog:
    manifest_paths: dict[str, Path] = {}
    default_voice_id: str | None = None
    if base_catalog_path is not None:
        base = load_voice_catalog(base_catalog_path)
        manifest_paths.update(base.manifest_paths)
        default_voice_id = base.default_voice_id

    if register_manifest_path is not None:
        manifest_path = register_manifest_path.expanduser().resolve()
        manifest = load_voice_manifest(manifest_path)
        manifest_paths[manifest.voice_id] = manifest_path
        if default_voice_id is None or set_default:
            default_voice_id = manifest.voice_id

    if unregister_voice_id is not None:
        if unregister_voice_id == default_voice_id:
            raise ValueError("cannot unregister the default voice")
        if unregister_voice_id not in manifest_paths:
            raise ValueError(f"voice is not registered: {unregister_voice_id}")
        del manifest_paths[unregister_voice_id]

    if not manifest_paths or default_voice_id is None:
        raise ValueError("voice catalog must retain at least one default voice")

    # A manifest inside the catalog's directory is named relative to it, so
    # the runtime root can move (HERMES_LOCAL) and the catalog stays valid;
    # the launcher stages the catalog beside its final path. One kept
    # elsewhere is named absolutely.
    catalog_dir = output_path.expanduser().resolve().parent

    def spell(path: Path) -> str:
        try:
            return str(path.relative_to(catalog_dir))
        except ValueError:
            return str(path)

    payload = {
        "schema_version": 1,
        "default_voice": default_voice_id,
        "voices": {
            voice_id: spell(manifest_paths[voice_id])
            for voice_id in sorted(manifest_paths)
        },
    }
    output_path.parent.mkdir(parents=True, exist_ok=True)
    output_path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n",
        encoding="utf-8",
    )
    return load_voice_catalog(output_path)


def resolve_model_snapshot(model_name: str, revision: str) -> Path:
    from huggingface_hub import snapshot_download

    return Path(snapshot_download(repo_id=model_name, revision=revision)).resolve()


class QwenSynthesizer:
    """Share one on-demand Base model across a bounded cache of voice prompts.

    Not thread-safe on its own: the server serializes load, unload and
    synthesize with its synthesis lock.
    """

    def __init__(
        self,
        *,
        catalog: VoiceCatalog,
        release_id: str,
        device: str,
        dtype_name: str,
        prompt_cache_size: int,
    ) -> None:
        if dtype_name not in _DTYPE_NAMES:
            raise ValueError(f"dtype must be one of: {', '.join(_DTYPE_NAMES)}")
        if prompt_cache_size < 1:
            raise ValueError("prompt cache size must be positive")
        default_voice = catalog.voices[catalog.default_voice_id]
        self.model_name = default_voice.model_name
        self.model_revision = default_voice.model_revision
        self.release_id = release_id
        self.catalog_sha256 = catalog.catalog_sha256
        self.default_voice_id = catalog.default_voice_id
        self.voices = catalog.voices
        self._device = device
        self._dtype_name = dtype_name
        self._model: Any = None
        self._torch: Any = None
        self._prompt_cache_size = prompt_cache_size
        self._voice_prompts: OrderedDict[str, Any] = OrderedDict()
        self._reference_snapshots: dict[str, tuple[Path, str]] = {}
        self._lexicons: dict[str, dict[str, str]] = {}
        self._reference_snapshot_dir = tempfile.TemporaryDirectory(
            prefix="qwen3_tts_refs_"
        )

    @property
    def loaded(self) -> bool:
        return self._model is not None

    def load(self) -> None:
        """Load the model onto the device; a no-op while it is loaded."""
        if self.loaded:
            return
        import torch

        # Kept before the model exists so release_unused_memory() can reach the
        # device cache after a load that fails half-way.
        self._torch = torch
        from qwen_tts import Qwen3TTSModel

        dtype = {
            "bfloat16": torch.bfloat16,
            "float16": torch.float16,
            "float32": torch.float32,
        }[self._dtype_name]
        logger.info(
            "loading %s at %s on %s (%s)",
            self.model_name,
            self.model_revision,
            self._device,
            self._dtype_name,
        )
        model_snapshot = resolve_model_snapshot(
            self.model_name, self.model_revision
        )
        model = Qwen3TTSModel.from_pretrained(
            str(model_snapshot),
            device_map=self._device,
            dtype=dtype,
            attn_implementation=None,
        )
        supported_languages = model.get_supported_languages() or []
        supported = {str(language).casefold() for language in supported_languages}
        unsupported = sorted(
            manifest.language
            for manifest in self.voices.values()
            if supported and manifest.language.casefold() not in supported
        )
        if unsupported:
            model = None
            self._release_device_memory(torch)
            raise ValueError(
                f"catalog contains unsupported model languages: {', '.join(unsupported)}"
            )
        self._model = model
        logger.info("model ready with %d registered voices", len(self.voices))

    def unload(self) -> None:
        """Release the model and the prompts it built; a no-op when not loaded.

        The approved reference snapshots and lexicons stay, so a later load
        keeps serving the bytes that were validated at first use.
        """
        if not self.loaded:
            return
        self._model = None
        self._voice_prompts.clear()
        self._release_device_memory(self._torch)
        logger.info("model unloaded")

    def release_unused_memory(self) -> None:
        """Return cached device memory after a failed load.

        A no-op while the model is loaded or before torch was imported. Call it
        once the failed load's exception has been dropped: a traceback keeps
        the frames, and the tensors they hold, alive.
        """
        if self.loaded or self._torch is None:
            return
        self._release_device_memory(self._torch)

    def _release_device_memory(self, torch: Any) -> None:
        gc.collect()
        if self._device.startswith("mps"):
            empty_cache = getattr(getattr(torch, "mps", None), "empty_cache", None)
        elif self._device.startswith("cuda"):
            empty_cache = getattr(getattr(torch, "cuda", None), "empty_cache", None)
        else:
            empty_cache = None
        if empty_cache is not None:
            empty_cache()

    def list_voices(self) -> list[dict[str, str]]:
        return [
            {
                "id": manifest.voice_id,
                "display": manifest.display_name,
                "language": manifest.locale,
            }
            for manifest in self.voices.values()
        ]

    def _voice_prompt(self, voice_id: str) -> Any:
        if voice_id in self._voice_prompts:
            prompt = self._voice_prompts.pop(voice_id)
            self._voice_prompts[voice_id] = prompt
            return prompt
        reference_audio, reference_text = self._snapshot_reference(voice_id)
        logger.info("building voice prompt for %s", voice_id)
        prompt = self._model.create_voice_clone_prompt(
            ref_audio=str(reference_audio),
            ref_text=reference_text,
            x_vector_only_mode=False,
        )
        self._voice_prompts[voice_id] = prompt
        while len(self._voice_prompts) > self._prompt_cache_size:
            evicted_voice, _ = self._voice_prompts.popitem(last=False)
            logger.info("evicted voice prompt for %s", evicted_voice)
        return prompt

    def _snapshot_reference(self, voice_id: str) -> tuple[Path, str]:
        if voice_id in self._reference_snapshots:
            return self._reference_snapshots[voice_id]
        manifest = self.voices[voice_id]
        try:
            audio_bytes = manifest.reference_audio.read_bytes()
            text_bytes = manifest.reference_text_file.read_bytes()
        except OSError as exc:
            raise ValueError("registered voice reference cannot be read") from exc
        if hashlib.sha256(audio_bytes).hexdigest() != manifest.reference_audio_sha256:
            raise ValueError("registered voice audio digest mismatch")
        if hashlib.sha256(text_bytes).hexdigest() != manifest.reference_text_sha256:
            raise ValueError("registered voice text digest mismatch")
        try:
            reference_text = text_bytes.decode("utf-8").strip()
        except UnicodeDecodeError as exc:
            raise ValueError("registered voice reference text must be UTF-8") from exc
        if not reference_text:
            raise ValueError("registered voice reference text is empty")
        snapshot_path = (
            Path(self._reference_snapshot_dir.name) / f"{voice_id}.wav"
        )
        snapshot_path.write_bytes(audio_bytes)
        snapshot = (snapshot_path, reference_text)
        self._reference_snapshots[voice_id] = snapshot
        return snapshot

    def _lexicon(self, voice_id: str) -> dict[str, str]:
        if voice_id in self._lexicons:
            return self._lexicons[voice_id]
        manifest = self.voices[voice_id]
        if manifest.lexicon_file is None:
            lexicon: dict[str, str] = {}
        else:
            try:
                lexicon_bytes = manifest.lexicon_file.read_bytes()
            except OSError as exc:
                raise ValueError("registered voice lexicon cannot be read") from exc
            if hashlib.sha256(lexicon_bytes).hexdigest() != manifest.lexicon_sha256:
                raise ValueError("registered voice lexicon digest mismatch")
            try:
                lexicon = parse_lexicon(json.loads(lexicon_bytes.decode("utf-8")))
            except (UnicodeDecodeError, json.JSONDecodeError) as exc:
                raise ValueError(
                    "registered voice lexicon must be UTF-8 JSON"
                ) from exc
        self._lexicons[voice_id] = lexicon
        return lexicon

    def preprocess(self, text: str, voice_id: str) -> list[str]:
        """Normalize, apply the voice lexicon, and chunk into sentences."""
        processed = apply_lexicon(normalize_text(text), self._lexicon(voice_id))
        if self.voices[voice_id].language.casefold() == "japanese":
            processed = expand_japanese_numbers(processed)
        return split_text_into_chunks(processed)

    def _generate_segments(
        self, chunks: list[str], voice_id: str
    ) -> tuple[list[Any], int]:
        manifest = self.voices[voice_id]
        prompt = self._voice_prompt(voice_id)
        segments: list[Any] = []
        sample_rate = 0
        sampling = dict(manifest.sampling)
        for chunk in chunks:
            self._torch.manual_seed(manifest.seed)
            wavs, sample_rate = self._model.generate_voice_clone(
                text=chunk,
                language=manifest.language,
                voice_clone_prompt=prompt,
                **sampling,
            )
            segments.append(wavs[0])
        return segments, sample_rate

    def synthesize(self, text: str, voice_id: str) -> bytes:
        import numpy as np
        import soundfile as sf

        chunks = self.preprocess(text, voice_id)
        self.load()
        if len(chunks) > 1:
            logger.info("synthesizing %d chunks for %s", len(chunks), voice_id)
        segments, sample_rate = self._generate_segments(chunks, voice_id)

        arrays = [np.asarray(segment) for segment in segments]
        if len(arrays) == 1:
            audio = arrays[0]
        else:
            gap = np.zeros(
                int(sample_rate * _CHUNK_GAP_SECONDS), dtype=arrays[0].dtype
            )
            joined: list[Any] = []
            for index, array in enumerate(arrays):
                if index:
                    joined.append(gap)
                joined.append(array)
            audio = np.concatenate(joined)

        output = io.BytesIO()
        sf.write(output, audio, sample_rate, format="WAV", subtype="PCM_16")
        return output.getvalue()

    def close(self) -> None:
        self._reference_snapshot_dir.cleanup()


class QwenHTTPServer(ThreadingHTTPServer):
    daemon_threads = True

    def __init__(
        self,
        address: tuple[str, int],
        synthesizer: Any,
        *,
        idle_unload_seconds: float = 0.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        super().__init__(address, QwenRequestHandler)
        self.synthesizer = synthesizer
        self.synthesis_lock = threading.Lock()
        self._lifecycle = threading.Condition()
        self._unloading = False
        self.idle_unload_seconds = idle_unload_seconds
        self._clock = clock
        self._last_used = clock()
        self._stop_idle_watch = threading.Event()

    def mark_used(self) -> None:
        self._last_used = self._clock()

    def _is_idle(self) -> bool:
        return (
            self.synthesizer.loaded
            and self._clock() - self._last_used >= self.idle_unload_seconds
        )

    def begin_synthesis(self) -> bool:
        """Take the synthesis lock without queueing behind another synthesis.

        Waits out an idle unload, which is not a synthesis, so a lone request
        is never refused as busy while the model is being released. The caller
        releases the lock when it returns True.
        """
        with self._lifecycle:
            while self._unloading:
                self._lifecycle.wait()
            return self.synthesis_lock.acquire(blocking=False)

    def unload_if_idle(self) -> bool:
        """Release the model once idle; skip while a synthesis or load runs."""
        with self._lifecycle:
            if self.idle_unload_seconds <= 0 or not self._is_idle():
                return False
            if not self.synthesis_lock.acquire(blocking=False):
                return False
            if not self._is_idle():
                self.synthesis_lock.release()
                return False
            self._unloading = True
        try:
            self.synthesizer.unload()
        except Exception:  # noqa: BLE001 - keep the watcher alive
            logger.exception("model unload failed")
            return False
        finally:
            with self._lifecycle:
                self._unloading = False
                self.synthesis_lock.release()
                self._lifecycle.notify_all()
        return True

    def start_idle_watch(self) -> threading.Thread | None:
        if self.idle_unload_seconds <= 0:
            return None
        interval = max(
            _IDLE_WATCH_MIN_INTERVAL_SECONDS,
            min(self.idle_unload_seconds, _IDLE_WATCH_MAX_INTERVAL_SECONDS),
        )

        def watch() -> None:
            while not self._stop_idle_watch.wait(interval):
                self.unload_if_idle()

        thread = threading.Thread(
            target=watch, name="qwen3-tts-idle-watch", daemon=True
        )
        thread.start()
        return thread

    def server_close(self) -> None:
        self._stop_idle_watch.set()
        super().server_close()


class QwenRequestHandler(BaseHTTPRequestHandler):
    server: QwenHTTPServer

    def log_message(self, format: str, *args: Any) -> None:
        logger.info("%s - %s", self.address_string(), format % args)

    def _send_json(self, status: int, payload: dict[str, Any]) -> None:
        data = json.dumps(payload).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _release_unused_memory(self) -> None:
        try:
            self.server.synthesizer.release_unused_memory()
        except Exception:  # noqa: BLE001 - never replace the synthesis error
            logger.exception("releasing device memory after a failed synthesis failed")

    def do_GET(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        parsed = urlparse(self.path)
        if parsed.path == "/health":
            query = parse_qs(parsed.query)
            expected_release = query.get("release_id", [None])[0]
            expected_catalog = query.get("catalog_sha256", [None])[0]
            if expected_release not in (None, self.server.synthesizer.release_id):
                self._send_json(409, {"error": "release id mismatch"})
                return
            if expected_catalog not in (
                None,
                self.server.synthesizer.catalog_sha256,
            ):
                self._send_json(409, {"error": "catalog digest mismatch"})
                return
            self._send_json(
                200,
                {
                    "status": "ok",
                    "model": self.server.synthesizer.model_name,
                    "revision": self.server.synthesizer.model_revision,
                    "release_id": self.server.synthesizer.release_id,
                    "catalog_sha256": self.server.synthesizer.catalog_sha256,
                    "default_voice": self.server.synthesizer.default_voice_id,
                    "voice_count": len(self.server.synthesizer.voices),
                    "loaded": bool(self.server.synthesizer.loaded),
                    "idle_unload_seconds": self.server.idle_unload_seconds,
                },
            )
            return
        if parsed.path == "/v1/audio/voices":
            self._send_json(
                200,
                {"voices": self.server.synthesizer.list_voices()},
            )
            return
        self._send_json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802 - BaseHTTPRequestHandler API
        if self.path != "/v1/audio/speech":
            self._send_json(404, {"error": "not found"})
            return

        try:
            length = int(self.headers.get("Content-Length", "0"))
        except ValueError:
            self._send_json(400, {"error": "invalid Content-Length"})
            return
        if length <= 0 or length > _MAX_REQUEST_BYTES:
            self._send_json(413, {"error": "request body is empty or too large"})
            return

        try:
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError):
            self._send_json(400, {"error": "request body must be UTF-8 JSON"})
            return

        text = payload.get("input") if isinstance(payload, dict) else None
        if not isinstance(text, str) or not text.strip():
            self._send_json(400, {"error": "input must be a non-empty string"})
            return
        text = text.strip()
        if len(text) > _MAX_TEXT_CHARS:
            self._send_json(413, {"error": "input is too long"})
            return
        requested_voice = payload.get("voice")
        if requested_voice is None:
            voice_id = self.server.synthesizer.default_voice_id
        elif not isinstance(requested_voice, str) or not _VOICE_ID_PATTERN.fullmatch(
            requested_voice
        ):
            self._send_json(400, {"error": "requested voice id is invalid"})
            return
        elif requested_voice not in self.server.synthesizer.voices:
            self._send_json(400, {"error": "requested voice is not registered"})
            return
        else:
            voice_id = requested_voice
        voice = self.server.synthesizer.voices[voice_id]
        requested_model = payload.get("model")
        if requested_model not in (None, self.server.synthesizer.model_name):
            self._send_json(400, {"error": "requested model is not loaded"})
            return
        language = payload.get("language", voice.language)
        if not isinstance(language, str) or not language.strip():
            language = voice.language
        if language != voice.language:
            self._send_json(400, {"error": "requested language does not match voice"})
            return

        if not self.server.begin_synthesis():
            self._send_json(503, {"error": "synthesizer is busy"})
            return
        failure: str | None = None
        try:
            audio = self.server.synthesizer.synthesize(text, voice_id)
        except Exception as exc:  # noqa: BLE001 - return a useful HTTP error
            logger.exception("synthesis failed")
            failure = f"synthesis failed: {exc}"
        finally:
            # Nothing is written to the client until the exception is gone: its
            # traceback keeps the failed load's tensors alive, and a client
            # that went away would raise here with that failure as its context.
            try:
                if failure is not None:
                    self._release_unused_memory()
            finally:
                self.server.mark_used()
                self.server.synthesis_lock.release()

        if failure is not None:
            self._send_json(500, {"error": failure})
            return
        self.send_response(200)
        self.send_header("Content-Type", "audio/wav")
        self.send_header("Content-Length", str(len(audio)))
        self.end_headers()
        self.wfile.write(audio)


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    check_manifest = commands.add_parser("check-manifest")
    check_manifest.add_argument("manifest", type=Path)

    check_catalog = commands.add_parser("check-catalog")
    check_catalog.add_argument("catalog", type=Path)
    check_catalog.add_argument("--digest", action="store_true")

    register = commands.add_parser("catalog-register")
    register.add_argument("--output", type=Path, required=True)
    register.add_argument("--catalog", type=Path)
    register.add_argument("--manifest", type=Path, required=True)
    register.add_argument("--default", action="store_true")

    unregister = commands.add_parser("catalog-unregister")
    unregister.add_argument("--output", type=Path, required=True)
    unregister.add_argument("--catalog", type=Path, required=True)
    unregister.add_argument("--voice", required=True)

    list_catalog = commands.add_parser("catalog-list")
    list_catalog.add_argument("catalog", type=Path)

    serve = commands.add_parser("serve")
    serve.add_argument("--host", default="127.0.0.1")
    serve.add_argument("--port", type=int, default=10102)
    serve.add_argument("--voice-catalog", type=Path, required=True)
    serve.add_argument("--release-id", required=True)
    serve.add_argument("--device", default="mps")
    serve.add_argument("--dtype", choices=_DTYPE_NAMES, default="bfloat16")
    serve.add_argument("--prompt-cache-size", type=int, default=8)
    serve.add_argument(
        "--idle-unload-seconds",
        type=float,
        default=_DEFAULT_IDLE_UNLOAD_SECONDS,
        help=(
            "seconds without a speech request before the model is released; "
            "0 keeps it once loaded"
        ),
    )

    check_model = commands.add_parser("check-model")
    check_model.add_argument("--voice-catalog", type=Path, required=True)
    check_model.add_argument("--device", default="mps")
    check_model.add_argument("--dtype", choices=_DTYPE_NAMES, default="bfloat16")
    return parser


def _configure_logging() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )


def _check_model(catalog: VoiceCatalog, device: str, dtype_name: str) -> None:
    """Prove the model loads for the catalog without binding a port."""
    synthesizer: QwenSynthesizer | None = None
    try:
        synthesizer = QwenSynthesizer(
            catalog=catalog,
            release_id="check-model",
            device=device,
            dtype_name=dtype_name,
            prompt_cache_size=1,
        )
        synthesizer.load()
        print(
            json.dumps(
                {
                    "status": "ok",
                    "model": synthesizer.model_name,
                    "revision": synthesizer.model_revision,
                    "voice_count": len(synthesizer.voices),
                }
            )
        )
    except Exception as exc:  # noqa: BLE001 - one failure line for the launcher
        raise SystemExit(f"model check failed: {exc}") from exc
    finally:
        if synthesizer is not None:
            synthesizer.close()


def main() -> None:
    args = build_parser().parse_args()
    try:
        if args.command == "check-manifest":
            manifest = load_voice_manifest(args.manifest)
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "voice": manifest.voice_id,
                        "model": manifest.model_name,
                        "revision": manifest.model_revision,
                    }
                )
            )
            return
        if args.command == "check-catalog":
            catalog = load_voice_catalog(args.catalog)
            if args.digest:
                print(catalog.catalog_sha256)
            else:
                print(
                    json.dumps(
                        {
                            "status": "ok",
                            "default_voice": catalog.default_voice_id,
                            "voice_count": len(catalog.voices),
                            "catalog_sha256": catalog.catalog_sha256,
                        }
                    )
                )
            return
        if args.command == "catalog-register":
            catalog = write_voice_catalog(
                args.output,
                base_catalog_path=args.catalog,
                register_manifest_path=args.manifest,
                set_default=args.default,
            )
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "default_voice": catalog.default_voice_id,
                        "voice_count": len(catalog.voices),
                        "catalog_sha256": catalog.catalog_sha256,
                    }
                )
            )
            return
        if args.command == "catalog-unregister":
            catalog = write_voice_catalog(
                args.output,
                base_catalog_path=args.catalog,
                unregister_voice_id=args.voice,
            )
            print(
                json.dumps(
                    {
                        "status": "ok",
                        "default_voice": catalog.default_voice_id,
                        "voice_count": len(catalog.voices),
                        "catalog_sha256": catalog.catalog_sha256,
                    }
                )
            )
            return
        if args.command == "catalog-list":
            catalog = load_voice_catalog(args.catalog)
            print(
                json.dumps(
                    {
                        "default_voice": catalog.default_voice_id,
                        "voices": [
                            {
                                "id": voice.voice_id,
                                "display": voice.display_name,
                                "language": voice.locale,
                                "default": voice.voice_id
                                == catalog.default_voice_id,
                            }
                            for voice in catalog.voices.values()
                        ],
                    },
                    ensure_ascii=False,
                    indent=2,
                )
            )
            return
        if args.command == "serve":
            if args.host not in {"127.0.0.1", "localhost", "::1"}:
                raise ValueError("refusing non-loopback bind")
            if not math.isfinite(args.idle_unload_seconds):
                raise ValueError("idle unload seconds must be a finite number")
            if args.idle_unload_seconds < 0:
                raise ValueError("idle unload seconds must not be negative")
        catalog = load_voice_catalog(args.voice_catalog)
    except ValueError as exc:
        raise SystemExit(str(exc)) from exc

    _configure_logging()
    if args.command == "check-model":
        _check_model(catalog, args.device, args.dtype)
        return
    synthesizer = QwenSynthesizer(
        catalog=catalog,
        release_id=args.release_id,
        device=args.device,
        dtype_name=args.dtype,
        prompt_cache_size=args.prompt_cache_size,
    )
    server = QwenHTTPServer(
        (args.host, args.port),
        synthesizer,
        idle_unload_seconds=args.idle_unload_seconds,
    )
    server.start_idle_watch()
    logger.info(
        "listening on http://%s:%d; the model loads on the first speech request",
        args.host,
        args.port,
    )
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()
        synthesizer.close()


if __name__ == "__main__":
    main()
