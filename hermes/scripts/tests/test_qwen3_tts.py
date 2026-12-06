from __future__ import annotations

import hashlib
import importlib.util
import http.client
import io
import json
import logging
import os
import plistlib
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import types
import unittest
import urllib.request
import wave
import weakref
from pathlib import Path
from unittest import mock


HERMES_DIR = Path(__file__).resolve().parents[2]
SERVER_PATH = HERMES_DIR / "scripts" / "qwen3_tts_server.py"
READING_CHECK_PATH = HERMES_DIR / "scripts" / "qwen3_tts_reading_check.py"
PLUGIN_PATH = HERMES_DIR / "plugins" / "tts" / "qwen3-tts" / "__init__.py"
LAUNCHCTL_PATH = HERMES_DIR / "launchd" / "qwen3-tts-launchctl.sh"
PLIST_PATH = HERMES_DIR / "launchd" / "local.hermes.qwen3-tts.engine.plist.tmpl"
LEGACY_PLIST_NAME = "local.qwen3-tts.engine.plist"


def load_module(name: str, path: Path):
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise RuntimeError(f"cannot load {path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def write_voice_manifest(
    root: Path,
    voice_id: str = "lethe",
    *,
    model_name: str = "test-model-Base",
    model_revision: str = "a" * 40,
    lexicon: dict[str, str] | None = None,
    lexicon_sha256: str | None = None,
    generation: dict[str, object] | None = None,
) -> Path:
    manifest_dir = root / "data" / voice_id
    voice_dir = root / "assets" / voice_id / "voice"
    manifest_dir.mkdir(parents=True)
    voice_dir.mkdir(parents=True)
    audio = voice_dir / "reference.wav"
    transcript = voice_dir / "reference.txt"
    with wave.open(str(audio), "wb") as wav:
        wav.setnchannels(1)
        wav.setsampwidth(2)
        wav.setframerate(24000)
        wav.writeframes(b"\x00\x00" * 240)
    transcript.write_text("おかえりなさい。", encoding="utf-8")
    payload = {
        "schema_version": 1,
        "id": voice_id,
        "display_name": voice_id.title(),
        "language": {"name": "Japanese", "locale": "ja"},
        "model": {"name": model_name, "revision": model_revision},
        "reference": {
            "audio": {
                "path": f"../../assets/{voice_id}/voice/reference.wav",
                "sha256": sha256(audio),
                "format": "wav",
                "sample_rate": 24000,
                "channels": 1,
                "sample_width_bits": 16,
                "frames": 240,
            },
            "text": {
                "path": f"../../assets/{voice_id}/voice/reference.txt",
                "sha256": sha256(transcript),
            },
        },
        "generation": generation if generation is not None else {"seed": 17},
    }
    if lexicon is not None:
        lexicon_path = voice_dir / "lexicon.json"
        lexicon_path.write_text(
            json.dumps(lexicon, ensure_ascii=False), encoding="utf-8"
        )
        payload["pronunciation"] = {
            "lexicon": {
                "path": f"../../assets/{voice_id}/voice/lexicon.json",
                "sha256": lexicon_sha256 or sha256(lexicon_path),
            }
        }
    manifest_path = manifest_dir / "voice.json"
    manifest_path.write_text(json.dumps(payload), encoding="utf-8")
    return manifest_path


def write_voice_catalog(
    path: Path, manifests: list[Path], default_voice: str = "lethe"
) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(
        json.dumps(
            {
                "schema_version": 1,
                "default_voice": default_voice,
                "voices": {
                    json.loads(manifest.read_text(encoding="utf-8"))["id"]: str(
                        manifest
                    )
                    for manifest in manifests
                },
            }
        ),
        encoding="utf-8",
    )
    return path


class FakeSynthesizer:
    model_name = "test-model"
    model_revision = "test-revision"
    release_id = "test-release"
    catalog_sha256 = "a" * 64
    default_voice_id = "lethe"
    voices = {
        "lethe": types.SimpleNamespace(
            voice_id="lethe",
            display_name="Lethe",
            language="Japanese",
            locale="ja",
        ),
        "echo": types.SimpleNamespace(
            voice_id="echo",
            display_name="Echo",
            language="Japanese",
            locale="ja",
        ),
    }

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []
        self.loaded = False
        self.unload_calls = 0
        self.unload_error: Exception | None = None
        self.unloaded = threading.Event()
        self.release_calls = 0
        self.release_error: Exception | None = None

    def list_voices(self) -> list[dict[str, str]]:
        return [
            {
                "id": voice.voice_id,
                "display": voice.display_name,
                "language": voice.locale,
            }
            for voice in self.voices.values()
        ]

    def synthesize(self, text: str, voice_id: str) -> bytes:
        self.loaded = True
        self.calls.append((text, voice_id))
        return b"RIFF-test-wave"

    def unload(self) -> None:
        self.unload_calls += 1
        if self.unload_error is not None:
            raise self.unload_error
        self.loaded = False
        self.unloaded.set()

    def release_unused_memory(self) -> None:
        self.release_calls += 1
        if self.release_error is not None:
            raise self.release_error


class FailingSynthesizer(FakeSynthesizer):
    def synthesize(self, text: str, voice_id: str) -> bytes:
        raise RuntimeError("model exploded")


class FakeClock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


class BlockingSynthesizer(FakeSynthesizer):
    def __init__(self) -> None:
        super().__init__()
        self.started = threading.Event()
        self.release = threading.Event()

    def synthesize(self, text: str, language: str) -> bytes:
        self.started.set()
        if not self.release.wait(timeout=5):
            raise TimeoutError("test did not release synthesizer")
        return super().synthesize(text, language)


def wait_for_handler(test: unittest.TestCase, server) -> None:
    """Wait until the request handler is done with its bookkeeping.

    The handler releases the synthesis lock last, after mark_used() and the
    failure cleanup, while a client can read a 500 before any of that ran.
    """
    test.assertTrue(server.synthesis_lock.acquire(timeout=5))
    server.synthesis_lock.release()


class BlockingUnloadSynthesizer(FakeSynthesizer):
    def __init__(self) -> None:
        super().__init__()
        self.unload_started = threading.Event()
        self.release_unload = threading.Event()

    def unload(self) -> None:
        self.unload_started.set()
        if not self.release_unload.wait(timeout=5):
            raise TimeoutError("test did not release the unload")
        super().unload()


class TextPreprocessTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_preprocess_test", SERVER_PATH)

    def test_normalize_text_collapses_whitespace(self) -> None:
        self.assertEqual(
            self.module.normalize_text("  こんにちは。\n\nお元気？　そう。 "),
            "こんにちは。 お元気？ そう。",
        )

    def test_apply_lexicon_prefers_longest_surface(self) -> None:
        lexicon = {"高": "こう", "高性能": "こうせいのう"}

        self.assertEqual(
            self.module.apply_lexicon("高性能と高。", lexicon),
            "こうせいのうとこう。",
        )

    def test_short_text_stays_a_single_chunk(self) -> None:
        text = "本日は晴天です。気温は二十度まで上がります。"

        self.assertEqual(
            self.module.split_text_into_chunks(text), [text]
        )

    def test_chunks_split_on_sentence_boundaries(self) -> None:
        text = "一文目です。二文目はもう少し長いですね！三文目はどうでしょうか？"

        chunks = self.module.split_text_into_chunks(text, max_chars=16)

        self.assertEqual(
            chunks,
            ["一文目です。", "二文目はもう少し長いですね！", "三文目はどうでしょうか？"],
        )

    def test_terminator_keeps_closing_quote(self) -> None:
        text = "「もう帰るの？」と聞いた。彼は頷いた。"

        chunks = self.module.split_text_into_chunks(text, max_chars=12)

        self.assertEqual(chunks, ["「もう帰るの？」", "と聞いた。彼は頷いた。"])

    def test_overlong_sentence_splits_on_clause_boundaries(self) -> None:
        text = "資料は明日の会議までに、章ごとに分けて、提出してください"

        chunks = self.module.split_text_into_chunks(text, max_chars=20)

        self.assertEqual(
            chunks,
            ["資料は明日の会議までに、章ごとに分けて、", "提出してください"],
        )

    def test_unbreakable_run_is_hard_sliced(self) -> None:
        text = "あ" * 25

        chunks = self.module.split_text_into_chunks(text, max_chars=10)

        self.assertEqual(chunks, ["あ" * 10, "あ" * 10, "あ" * 5])

    def test_expand_numbers_fixes_time_readings(self) -> None:
        expand = self.module.expand_japanese_numbers
        self.assertEqual(expand("9時"), "くじ")
        self.assertEqual(expand("18時"), "じゅうはちじ")
        self.assertEqual(expand("4時と7時"), "よじとしちじ")
        self.assertEqual(expand("3時30分"), "さんじさんじゅっぷん")
        self.assertEqual(expand("12時45分30秒"), "じゅうにじよんじゅうごふんさんじゅうびょう")

    def test_expand_numbers_handles_counters_with_fusion(self) -> None:
        expand = self.module.expand_japanese_numbers
        self.assertEqual(expand("15分で始める"), "じゅうごふんで始める")
        self.assertEqual(expand("1本と8本"), "いっぽんとはっぽん")
        self.assertEqual(expand("3件と300円"), "さんけんとさんびゃくえん")
        self.assertEqual(expand("4人で1個ずつ"), "よにんでいっこずつ")

    def test_expand_numbers_handles_dates_money_percent(self) -> None:
        expand = self.module.expand_japanese_numbers
        self.assertEqual(
            expand("2026年8月11日"),
            "にせんにじゅうろくねんはちがつじゅういちにち",
        )
        self.assertEqual(
            expand("税込み1,890円"), "税込みせんはっぴゃくきゅうじゅうえん"
        )
        self.assertEqual(expand("75%です"), "ななじゅうごパーセントです")
        self.assertEqual(expand("あと5日"), "あといつか")

    def test_expand_numbers_handles_decimals_and_bare_numbers(self) -> None:
        expand = self.module.expand_japanese_numbers
        self.assertEqual(expand("7.5割"), "ななてんごわり")
        self.assertEqual(expand("答えは42"), "答えはよんじゅうに")
        self.assertEqual(expand("１５分"), "じゅうごふん")

    def test_expand_numbers_leaves_ascii_contexts_alone(self) -> None:
        expand = self.module.expand_japanese_numbers
        self.assertEqual(expand("v2.0 と PR#123"), "v2.0 と PR#123")
        self.assertEqual(expand("RFC1234 参照"), "RFC1234 参照")

    def test_parse_lexicon_rejects_non_string_values(self) -> None:
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            self.module.parse_lexicon({"語": 1})
        with self.assertRaisesRegex(ValueError, "non-empty strings"):
            self.module.parse_lexicon({"": "よみ"})
        with self.assertRaisesRegex(ValueError, "JSON object"):
            self.module.parse_lexicon(["語"])


class ReadingCheckTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_reading_check_test", READING_CHECK_PATH)

    def test_normalize_kana_folds_katakana_and_drops_noise(self) -> None:
        self.assertEqual(
            self.module.normalize_kana("シメキリ、です。12時ダヨー"),
            "しめきりですだよー",
        )

    def test_apply_lexicon_mirrors_server_substitution(self) -> None:
        lexicon = {"今週中": "こんしゅうじゅう", "中": "ちゅう"}

        self.assertEqual(
            self.module.apply_lexicon("今週中は家の中にいます", lexicon),
            "こんしゅうじゅうは家のちゅうにいます",
        )

    def test_split_sentences_handles_terminators_and_newlines(self) -> None:
        self.assertEqual(
            self.module.split_sentences("一文目です。二文目！\n三文目"),
            ["一文目です。", "二文目！", "三文目"],
        )

    def test_matching_reading_yields_no_suspects(self) -> None:
        tokens = [("締切", "しめきり"), ("です", "です")]

        suspects, ratio = self.module.find_suspects(tokens, "しめきりです")

        self.assertEqual(suspects, [])
        self.assertEqual(ratio, 1.0)

    def test_replaced_reading_is_reported_with_source_surface(self) -> None:
        tokens = [("締切", "しめきり"), ("は", "は"), ("金曜日", "きんようび")]

        suspects, ratio = self.module.find_suspects(tokens, "しめきつはきんようび")

        self.assertEqual(len(suspects), 1)
        self.assertEqual(suspects[0].surface, "締切")
        self.assertEqual(suspects[0].expected, "しめきり")
        self.assertEqual(suspects[0].heard, "しめきつ")
        self.assertLess(ratio, 1.0)

    def test_dropped_reading_is_reported_as_empty_heard_span(self) -> None:
        tokens = [("重複", "ちょうふく"), ("を", "を"), ("確認", "かくにん")]

        suspects, _ = self.module.find_suspects(tokens, "をかくにん")

        self.assertEqual(len(suspects), 1)
        self.assertEqual(suspects[0].surface, "重複")
        self.assertEqual(suspects[0].expected, "ちょうふく")

    def test_duplicate_findings_are_deduplicated(self) -> None:
        tokens = [
            ("締切", "しめきり"),
            ("と", "と"),
            ("締切", "しめきり"),
        ]

        suspects, _ = self.module.find_suspects(tokens, "しめきつとしめきつ")

        self.assertEqual(
            [(s.surface, s.heard) for s in suspects], [("締切", "しめきつ")]
        )


class ManifestTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_manifest_test", SERVER_PATH)

    def test_manifest_resolves_references_relative_to_its_source(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root)
            audio = root / "assets" / "lethe" / "voice" / "reference.wav"
            transcript = root / "assets" / "lethe" / "voice" / "reference.txt"

            manifest = self.module.load_voice_manifest(manifest_path)

            self.assertEqual(manifest.voice_id, "lethe")
            self.assertEqual(manifest.language, "Japanese")
            self.assertEqual(manifest.model_name, "test-model-Base")
            self.assertEqual(manifest.reference_audio, audio.resolve())
            self.assertEqual(manifest.reference_text_file, transcript.resolve())

    def test_manifest_rejects_unknown_schema(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = Path(directory) / "voice.json"
            manifest_path.write_text('{"schema_version": 2}', encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "schema_version"):
                self.module.load_voice_manifest(manifest_path)

    def test_manifest_loads_optional_lexicon(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root, lexicon={"重複": "ちょうふく"})

            manifest = self.module.load_voice_manifest(manifest_path)

            expected = root / "assets" / "lethe" / "voice" / "lexicon.json"
            self.assertEqual(manifest.lexicon_file, expected.resolve())
            self.assertEqual(manifest.lexicon_sha256, sha256(expected))

    def test_manifest_without_lexicon_has_none(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(Path(directory))

            manifest = self.module.load_voice_manifest(manifest_path)

            self.assertIsNone(manifest.lexicon_file)
            self.assertIsNone(manifest.lexicon_sha256)

    def test_manifest_rejects_lexicon_digest_mismatch(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(
                Path(directory),
                lexicon={"重複": "ちょうふく"},
                lexicon_sha256="0" * 64,
            )

            with self.assertRaisesRegex(ValueError, "lexicon digest mismatch"):
                self.module.load_voice_manifest(manifest_path)

    def test_manifest_rejects_invalid_lexicon_content(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root, lexicon={"重複": "ちょうふく"})
            lexicon_path = root / "assets" / "lethe" / "voice" / "lexicon.json"
            lexicon_path.write_text('{"語": 1}', encoding="utf-8")
            payload = json.loads(manifest_path.read_text(encoding="utf-8"))
            payload["pronunciation"]["lexicon"]["sha256"] = sha256(lexicon_path)
            manifest_path.write_text(json.dumps(payload), encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "non-empty strings"):
                self.module.load_voice_manifest(manifest_path)

    def test_manifest_without_sampling_defaults_to_empty(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(Path(directory))

            manifest = self.module.load_voice_manifest(manifest_path)

            self.assertEqual(manifest.sampling, ())

    def test_manifest_parses_sampling_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(
                Path(directory),
                generation={
                    "seed": 17,
                    "temperature": 0.75,
                    "subtalker_temperature": 0.75,
                    "top_k": 50,
                },
            )

            manifest = self.module.load_voice_manifest(manifest_path)

            self.assertEqual(
                manifest.sampling,
                (
                    ("subtalker_temperature", 0.75),
                    ("temperature", 0.75),
                    ("top_k", 50),
                ),
            )

    def test_manifest_rejects_out_of_range_temperature(self) -> None:
        for bad in (0, 0.0, 2.5, -1):
            with tempfile.TemporaryDirectory() as directory:
                manifest_path = write_voice_manifest(
                    Path(directory), generation={"seed": 17, "temperature": bad}
                )
                with self.assertRaisesRegex(ValueError, "generation.temperature"):
                    self.module.load_voice_manifest(manifest_path)

    def test_manifest_rejects_non_numeric_sampling_value(self) -> None:
        for bad in (True, "0.75", None):
            with tempfile.TemporaryDirectory() as directory:
                manifest_path = write_voice_manifest(
                    Path(directory), generation={"seed": 17, "temperature": bad}
                )
                with self.assertRaisesRegex(ValueError, "generation.temperature"):
                    self.module.load_voice_manifest(manifest_path)

    def test_manifest_rejects_non_integer_top_k(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(
                Path(directory), generation={"seed": 17, "top_k": 0.5}
            )
            with self.assertRaisesRegex(ValueError, "generation.top_k"):
                self.module.load_voice_manifest(manifest_path)

    def test_manifest_rejects_unknown_generation_key(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            manifest_path = write_voice_manifest(
                Path(directory), generation={"seed": 17, "temprature": 0.75}
            )
            with self.assertRaisesRegex(ValueError, "unknown keys: temprature"):
                self.module.load_voice_manifest(manifest_path)

    def test_manifest_rejects_modified_reference(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root)
            transcript = root / "assets" / "lethe" / "voice" / "reference.txt"
            transcript.write_text("変更された台本。", encoding="utf-8")

            with self.assertRaisesRegex(ValueError, "digest mismatch"):
                self.module.load_voice_manifest(manifest_path)

    def test_catalog_loads_multiple_voices_with_one_model(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            catalog_path = write_voice_catalog(
                root / "catalog.json", [lethe, echo], default_voice="lethe"
            )

            catalog = self.module.load_voice_catalog(catalog_path)

            self.assertEqual(catalog.default_voice_id, "lethe")
            self.assertEqual(list(catalog.voices), ["echo", "lethe"])
            self.assertEqual(len(catalog.catalog_sha256), 64)

    def test_catalog_rejects_mixed_models(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(
                root / "echo", "echo", model_revision="b" * 40
            )
            catalog_path = write_voice_catalog(root / "catalog.json", [lethe, echo])

            with self.assertRaisesRegex(ValueError, "same model and revision"):
                self.module.load_voice_catalog(catalog_path)

    def test_catalog_rejects_key_that_differs_from_manifest_id(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest = write_voice_manifest(root / "lethe", "lethe")
            catalog_path = root / "catalog.json"
            catalog_path.write_text(
                json.dumps(
                    {
                        "schema_version": 1,
                        "default_voice": "someone-else",
                        "voices": {"someone-else": str(manifest)},
                    }
                ),
                encoding="utf-8",
            )

            with self.assertRaisesRegex(ValueError, "does not match manifest id"):
                self.module.load_voice_catalog(catalog_path)

    def test_catalog_register_and_unregister_preserve_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            first_path = root / "first.json"
            second_path = root / "second.json"
            final_path = root / "final.json"

            self.module.write_voice_catalog(
                first_path, register_manifest_path=lethe, set_default=True
            )
            second = self.module.write_voice_catalog(
                second_path,
                base_catalog_path=first_path,
                register_manifest_path=echo,
            )
            final = self.module.write_voice_catalog(
                final_path,
                base_catalog_path=second_path,
                unregister_voice_id="echo",
            )

            self.assertEqual(second.default_voice_id, "lethe")
            self.assertEqual(set(second.voices), {"lethe", "echo"})
            self.assertEqual(set(final.voices), {"lethe"})

    def test_catalog_names_manifests_relative_to_its_own_directory(self) -> None:
        """So a runtime root holding both can move and the catalog stays valid;
        a manifest kept elsewhere keeps its absolute path."""
        with tempfile.TemporaryDirectory() as directory, tempfile.TemporaryDirectory() as elsewhere:
            root = Path(directory)
            inside = write_voice_manifest(root / "manifests" / "lethe-abc", "lethe")
            outside = write_voice_manifest(Path(elsewhere) / "echo", "echo")
            catalog_path = root / "catalog.json"
            self.module.write_voice_catalog(catalog_path, register_manifest_path=inside, set_default=True)
            self.module.write_voice_catalog(
                root / ".catalog.staged.json", base_catalog_path=catalog_path, register_manifest_path=outside
            )
            (root / ".catalog.staged.json").replace(catalog_path)
            raw = json.loads(catalog_path.read_text(encoding="utf-8"))["voices"]
            self.assertEqual(raw["lethe"], str(inside.relative_to(root)))
            self.assertTrue(Path(raw["echo"]).is_absolute())

            moved = root.parent / (root.name + "-moved")
            root.rename(moved)
            catalog = self.module.load_voice_catalog(moved / "catalog.json")
            self.assertEqual(catalog.manifest_paths["lethe"], (moved / inside.relative_to(root)).resolve())
            moved.rename(root)

    def test_catalog_cannot_unregister_default_voice(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            catalog_path = write_voice_catalog(root / "catalog.json", [lethe])

            with self.assertRaisesRegex(ValueError, "default voice"):
                self.module.write_voice_catalog(
                    root / "new.json",
                    base_catalog_path=catalog_path,
                    unregister_voice_id="lethe",
                )

    def test_model_snapshot_uses_exact_revision(self) -> None:
        huggingface_hub = types.ModuleType("huggingface_hub")
        snapshot_download = mock.Mock(return_value="/tmp/exact-snapshot")
        huggingface_hub.snapshot_download = snapshot_download

        with mock.patch.dict(sys.modules, {"huggingface_hub": huggingface_hub}):
            snapshot = self.module.resolve_model_snapshot(
                "Qwen/test-Base", "a" * 40
            )

        snapshot_download.assert_called_once_with(
            repo_id="Qwen/test-Base", revision="a" * 40
        )
        self.assertEqual(snapshot, Path("/tmp/exact-snapshot").resolve())


class SynthesizerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_synthesizer_test", SERVER_PATH)

    def build_synthesizer(
        self,
        catalog,
        prompt_cache_size: int = 1,
        *,
        device: str = "mps",
        load: bool = True,
    ):
        """Build a synthesizer whose torch and qwen_tts stubs stay importable.

        The model loads lazily, so the stubs must outlive construction; with
        ``load`` the model is loaded up front like the first request would.
        """
        fake_model = mock.Mock()
        fake_model.get_supported_languages.return_value = ["Japanese"]
        fake_model.create_voice_clone_prompt.side_effect = lambda **kwargs: kwargs[
            "ref_audio"
        ]
        model_class = mock.Mock()
        model_class.from_pretrained.return_value = fake_model
        torch = types.ModuleType("torch")
        torch.bfloat16 = object()
        torch.float16 = object()
        torch.float32 = object()
        torch.manual_seed = mock.Mock()
        torch.mps = types.SimpleNamespace(empty_cache=mock.Mock())
        torch.cuda = types.SimpleNamespace(empty_cache=mock.Mock())
        qwen_tts = types.ModuleType("qwen_tts")
        qwen_tts.Qwen3TTSModel = model_class
        self.torch_stub = torch

        for patcher in (
            mock.patch.dict(sys.modules, {"torch": torch, "qwen_tts": qwen_tts}),
            mock.patch.object(
                self.module,
                "resolve_model_snapshot",
                return_value=Path("/tmp/model"),
            ),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        synthesizer = self.module.QwenSynthesizer(
            catalog=catalog,
            release_id="release",
            device=device,
            dtype_name="bfloat16",
            prompt_cache_size=prompt_cache_size,
        )
        self.addCleanup(synthesizer.close)
        if load:
            synthesizer.load()
        return synthesizer, model_class, fake_model

    def load_single_voice_catalog(self, root: Path):
        manifest_path = write_voice_manifest(root / "lethe", "lethe")
        return self.module.load_voice_catalog(
            write_voice_catalog(root / "catalog.json", [manifest_path])
        )

    def stub_audio(self, fake_model):
        """Stub the audio libraries a single-chunk synthesize imports."""
        numpy = types.ModuleType("numpy")
        numpy.asarray = lambda segment: segment
        soundfile = types.ModuleType("soundfile")
        soundfile.write = lambda output, audio, rate, **_: output.write(b"RIFF")
        patcher = mock.patch.dict(
            sys.modules, {"numpy": numpy, "soundfile": soundfile}
        )
        patcher.start()
        self.addCleanup(patcher.stop)
        fake_model.generate_voice_clone.return_value = ([[0.0] * 4], 24000)

    def test_construction_loads_nothing(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))

            synthesizer, model_class, _ = self.build_synthesizer(
                catalog, load=False
            )

            model_class.from_pretrained.assert_not_called()
            self.assertFalse(synthesizer.loaded)
            self.assertEqual(synthesizer.list_voices()[0]["id"], "lethe")

    def test_construction_does_not_import_torch_or_qwen_tts(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))

            with mock.patch.dict(sys.modules, {"torch": None, "qwen_tts": None}):
                synthesizer = self.module.QwenSynthesizer(
                    catalog=catalog,
                    release_id="release",
                    device="mps",
                    dtype_name="bfloat16",
                    prompt_cache_size=1,
                )
            self.addCleanup(synthesizer.close)

            self.assertFalse(synthesizer.loaded)

    def test_construction_rejects_bad_dtype_and_cache_size(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            options = dict(
                catalog=catalog,
                release_id="release",
                device="mps",
                dtype_name="bfloat16",
                prompt_cache_size=1,
            )

            with self.assertRaisesRegex(ValueError, "dtype"):
                self.module.QwenSynthesizer(**{**options, "dtype_name": "int8"})
            with self.assertRaisesRegex(ValueError, "prompt cache size"):
                self.module.QwenSynthesizer(**{**options, "prompt_cache_size": 0})

    def test_first_synthesize_loads_once_and_later_ones_reuse_the_model(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, model_class, fake_model = self.build_synthesizer(
                catalog, load=False
            )
            self.stub_audio(fake_model)

            synthesizer.synthesize("一つ目。", "lethe")

            self.assertTrue(synthesizer.loaded)
            model_class.from_pretrained.assert_called_once()
            synthesizer.synthesize("二つ目。", "lethe")
            model_class.from_pretrained.assert_called_once()

    def test_load_is_idempotent(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, model_class, _ = self.build_synthesizer(catalog)

            synthesizer.load()

            model_class.from_pretrained.assert_called_once()

    def test_unload_drops_model_and_prompts_and_keeps_approved_references(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, model_class, fake_model = self.build_synthesizer(
                catalog, load=False
            )
            self.stub_audio(fake_model)
            synthesizer.synthesize("一つ目。", "lethe")
            self.assertEqual(list(synthesizer._voice_prompts), ["lethe"])

            synthesizer.unload()

            self.assertFalse(synthesizer.loaded)
            self.assertEqual(len(synthesizer._voice_prompts), 0)
            self.torch_stub.mps.empty_cache.assert_called_once_with()
            self.torch_stub.cuda.empty_cache.assert_not_called()

            catalog.voices["lethe"].reference_audio.write_bytes(b"mutated")
            synthesizer.synthesize("二つ目。", "lethe")

            self.assertTrue(synthesizer.loaded)
            self.assertEqual(model_class.from_pretrained.call_count, 2)
            self.assertEqual(fake_model.create_voice_clone_prompt.call_count, 2)

    def test_unload_releases_the_cuda_cache_for_a_cuda_device(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, _, _ = self.build_synthesizer(catalog, device="cuda:0")

            synthesizer.unload()

            self.torch_stub.cuda.empty_cache.assert_called_once_with()
            self.torch_stub.mps.empty_cache.assert_not_called()

    def test_unload_when_not_loaded_is_a_no_op(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, _, _ = self.build_synthesizer(catalog, load=False)

            synthesizer.unload()

            self.assertFalse(synthesizer.loaded)
            self.torch_stub.mps.empty_cache.assert_not_called()

    def test_language_check_failure_leaves_the_model_unloaded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, _, fake_model = self.build_synthesizer(
                catalog, load=False
            )
            fake_model.get_supported_languages.return_value = ["English"]

            with self.assertRaisesRegex(
                ValueError, "catalog contains unsupported model languages: Japanese"
            ):
                synthesizer.load()

            self.assertFalse(synthesizer.loaded)
            self.torch_stub.mps.empty_cache.assert_called_once_with()

    def test_failed_load_leaves_the_cache_to_release_unused_memory(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, model_class, _ = self.build_synthesizer(
                catalog, load=False
            )
            model_class.from_pretrained.side_effect = RuntimeError("out of memory")

            with self.assertRaisesRegex(RuntimeError, "out of memory"):
                synthesizer.load()

            self.assertFalse(synthesizer.loaded)
            self.torch_stub.mps.empty_cache.assert_not_called()

            synthesizer.release_unused_memory()

            self.torch_stub.mps.empty_cache.assert_called_once_with()

    def test_release_unused_memory_is_a_no_op_while_loaded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, _, _ = self.build_synthesizer(catalog)

            synthesizer.release_unused_memory()

            self.assertTrue(synthesizer.loaded)
            self.torch_stub.mps.empty_cache.assert_not_called()

    def test_release_unused_memory_is_a_no_op_before_torch_was_imported(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, _, _ = self.build_synthesizer(catalog, load=False)

            synthesizer.release_unused_memory()

            self.torch_stub.mps.empty_cache.assert_not_called()

    def test_failed_cold_load_releases_the_cache_after_the_request(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            catalog = self.load_single_voice_catalog(Path(directory))
            synthesizer, model_class, fake_model = self.build_synthesizer(
                catalog, load=False
            )
            self.stub_audio(fake_model)
            model_class.from_pretrained.side_effect = RuntimeError("out of memory")
            server = self.serve(synthesizer)

            with self.assertRaises(urllib.error.HTTPError) as raised:
                self.post_speech(server)
            self.assertEqual(raised.exception.code, 500)
            raised.exception.close()
            wait_for_handler(self, server)

            self.assertFalse(synthesizer.loaded)
            self.torch_stub.mps.empty_cache.assert_called_once_with()

    def serve(self, synthesizer, **options):
        server = self.module.QwenHTTPServer(("127.0.0.1", 0), synthesizer, **options)
        self.addCleanup(server.server_close)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join, 2)
        self.addCleanup(server.shutdown)
        return server

    def post_speech(self, server) -> bytes:
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/v1/audio/speech",
            data=json.dumps({"input": "hello"}).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request) as response:
            return response.read()

    def drop_server_log_records(self) -> None:
        """Keep the server's log records from outliving the request.

        A handler that retains records (pytest's capture does) keeps each
        record's traceback, and with it the frames of the failed load.
        """
        logger = self.module.logger
        sink = logging.NullHandler()
        patcher = mock.patch.object(logger, "propagate", False)
        patcher.start()
        logger.addHandler(sink)
        self.addCleanup(logger.removeHandler, sink)
        self.addCleanup(patcher.stop)

    def stub_failing_load(self, model_class) -> dict[str, object]:
        """Make from_pretrained allocate, then fail; the cache release notes
        whether that allocation was already freed when it ran."""
        seen: dict[str, object] = {"allocation": None, "freed_at_release": []}

        class Allocation:
            pass

        def failing_load(*args, **kwargs):
            allocation = Allocation()
            seen["allocation"] = weakref.ref(allocation)
            raise RuntimeError("out of memory")

        model_class.from_pretrained.side_effect = failing_load
        self.torch_stub.mps.empty_cache = lambda: seen["freed_at_release"].append(
            seen["allocation"]() is None
        )
        return seen

    def failing_load_server(self, **options):
        catalog = self.load_single_voice_catalog(
            Path(self.enterContext(tempfile.TemporaryDirectory()))
        )
        synthesizer, model_class, fake_model = self.build_synthesizer(
            catalog, load=False
        )
        self.stub_audio(fake_model)
        seen = self.stub_failing_load(model_class)
        self.drop_server_log_records()
        return synthesizer, self.serve(synthesizer, **options), seen

    def test_failed_load_is_freed_before_the_cache_is_released(self) -> None:
        _, server, seen = self.failing_load_server()

        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post_speech(server)
        raised.exception.close()
        wait_for_handler(self, server)

        self.assertEqual(seen["freed_at_release"], [True])

    def test_cache_is_released_after_the_load_failed_even_if_the_client_left(
        self,
    ) -> None:
        clock = FakeClock()
        synthesizer, server, seen = self.failing_load_server(clock=clock)
        clock.now = 50.0
        server.handle_error = lambda request, client_address: None

        with mock.patch.object(
            self.module.QwenRequestHandler,
            "_send_json",
            side_effect=BrokenPipeError("client went away"),
        ) as send_json:
            with self.assertRaises((OSError, http.client.HTTPException)):
                self.post_speech(server)
            wait_for_handler(self, server)

        send_json.assert_called_once_with(
            500, {"error": "synthesis failed: out of memory"}
        )
        self.assertEqual(seen["freed_at_release"], [True])
        self.assertEqual(server._last_used, 50.0)
        self.assertFalse(synthesizer.loaded)
        self.assertTrue(server.synthesis_lock.acquire(blocking=False))
        server.synthesis_lock.release()

    def test_lock_is_released_and_use_marked_when_the_audio_cannot_be_sent(
        self,
    ) -> None:
        clock = FakeClock()
        catalog = self.load_single_voice_catalog(
            Path(self.enterContext(tempfile.TemporaryDirectory()))
        )
        synthesizer, _, fake_model = self.build_synthesizer(catalog, load=False)
        self.stub_audio(fake_model)
        server = self.serve(synthesizer, clock=clock)
        clock.now = 50.0
        server.handle_error = lambda request, client_address: None

        with mock.patch.object(
            self.module.QwenRequestHandler,
            "send_response",
            side_effect=BrokenPipeError("client went away"),
        ):
            with self.assertRaises((OSError, http.client.HTTPException)):
                self.post_speech(server)
            wait_for_handler(self, server)

        self.assertTrue(synthesizer.loaded)
        self.assertEqual(server._last_used, 50.0)
        self.assertTrue(server.synthesis_lock.acquire(blocking=False))
        server.synthesis_lock.release()

    def test_model_is_shared_and_prompt_cache_is_bounded(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [lethe, echo])
            )
            synthesizer, model_class, fake_model = self.build_synthesizer(catalog)
            synthesizer._voice_prompt("lethe")
            synthesizer._voice_prompt("echo")
            synthesizer._voice_prompt("lethe")

            model_class.from_pretrained.assert_called_once()
            self.assertEqual(fake_model.create_voice_clone_prompt.call_count, 3)
            self.assertEqual(list(synthesizer._voice_prompts), ["lethe"])

    def test_prompt_creation_rejects_reference_mutated_after_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root / "lethe", "lethe")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            catalog.voices["lethe"].reference_text_file.write_text(
                "変更された参照文。", encoding="utf-8"
            )

            with self.assertRaisesRegex(ValueError, "text digest mismatch"):
                synthesizer._voice_prompt("lethe")

            fake_model.create_voice_clone_prompt.assert_not_called()

    def test_preprocess_applies_lexicon_and_chunking(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(
                root / "lethe", "lethe", lexicon={"重複": "ちょうふく"}
            )
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, _ = self.build_synthesizer(catalog)

            chunks = synthesizer.preprocess(
                "重複を\n確認します。以上です。", "lethe"
            )

            self.assertEqual(chunks, ["ちょうふくを 確認します。以上です。"])

    def test_preprocess_expands_numbers_for_japanese_voice(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root / "lethe", "lethe")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, _ = self.build_synthesizer(catalog)

            chunks = synthesizer.preprocess("会議は9時と18時よ。", "lethe")

            self.assertEqual(chunks, ["会議はくじとじゅうはちじよ。"])

    def test_preprocess_rejects_lexicon_mutated_after_validation(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(
                root / "lethe", "lethe", lexicon={"重複": "ちょうふく"}
            )
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, _ = self.build_synthesizer(catalog)
            catalog.voices["lethe"].lexicon_file.write_text(
                '{"重複": "改変"}', encoding="utf-8"
            )

            with self.assertRaisesRegex(ValueError, "lexicon digest mismatch"):
                synthesizer.preprocess("重複を確認します。", "lethe")

    def test_generate_segments_resets_seed_per_chunk(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root / "lethe", "lethe")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            fake_model.generate_voice_clone.return_value = ([[0.0] * 4], 24000)

            segments, sample_rate = synthesizer._generate_segments(
                ["一文目。", "二文目。"], "lethe"
            )

            self.assertEqual(sample_rate, 24000)
            self.assertEqual(len(segments), 2)
            self.assertEqual(fake_model.generate_voice_clone.call_count, 2)
            self.assertEqual(
                [
                    call.kwargs["text"]
                    for call in fake_model.generate_voice_clone.call_args_list
                ],
                ["一文目。", "二文目。"],
            )
            self.assertEqual(synthesizer._torch.manual_seed.call_count, 2)
            synthesizer._torch.manual_seed.assert_called_with(17)

    def test_generate_segments_forwards_sampling_overrides(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(
                root / "lethe",
                "lethe",
                generation={
                    "seed": 17,
                    "temperature": 0.75,
                    "subtalker_temperature": 0.75,
                },
            )
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            fake_model.generate_voice_clone.return_value = ([[0.0] * 4], 24000)

            synthesizer._generate_segments(["一文目。"], "lethe")

            kwargs = fake_model.generate_voice_clone.call_args.kwargs
            self.assertEqual(kwargs["temperature"], 0.75)
            self.assertEqual(kwargs["subtalker_temperature"], 0.75)

    def test_generate_segments_without_overrides_uses_model_defaults(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root / "lethe", "lethe")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            fake_model.generate_voice_clone.return_value = ([[0.0] * 4], 24000)

            synthesizer._generate_segments(["一文目。"], "lethe")

            kwargs = fake_model.generate_voice_clone.call_args.kwargs
            self.assertNotIn("temperature", kwargs)
            self.assertNotIn("subtalker_temperature", kwargs)

    def test_synthesize_joins_chunks_with_silence_gap(self) -> None:
        try:
            import numpy as np
            import soundfile  # noqa: F401
        except ImportError:
            self.skipTest("numpy/soundfile unavailable")
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            manifest_path = write_voice_manifest(root / "lethe", "lethe")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [manifest_path])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            fake_model.generate_voice_clone.return_value = (
                [np.full(2400, 0.5, dtype=np.float32)],
                24000,
            )
            long_text = "。".join(["長めの一文がここに入ります" * 3] * 8) + "。"

            audio = synthesizer.synthesize(long_text, "lethe")

            self.assertGreater(fake_model.generate_voice_clone.call_count, 1)
            chunk_count = fake_model.generate_voice_clone.call_count
            gap_frames = int(24000 * self.module._CHUNK_GAP_SECONDS)
            with wave.open(io.BytesIO(audio), "rb") as result:
                self.assertEqual(result.getframerate(), 24000)
                self.assertEqual(
                    result.getnframes(),
                    2400 * chunk_count + gap_frames * (chunk_count - 1),
                )

    def test_evicted_prompt_reuses_approved_reference_snapshot(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            catalog = self.module.load_voice_catalog(
                write_voice_catalog(root / "catalog.json", [lethe, echo])
            )
            synthesizer, _, fake_model = self.build_synthesizer(catalog)
            first_prompt = synthesizer._voice_prompt("lethe")
            catalog.voices["lethe"].reference_audio.write_bytes(b"mutated")
            synthesizer._voice_prompt("echo")
            second_prompt = synthesizer._voice_prompt("lethe")

            self.assertEqual(first_prompt, second_prompt)
            self.assertEqual(fake_model.create_voice_clone_prompt.call_count, 3)


class LaunchctlScriptTest(unittest.TestCase):
    def test_release_identity_includes_schema_and_python_version(self) -> None:
        script = LAUNCHCTL_PATH.read_text(encoding="utf-8")

        self.assertIn('RELEASE_SCHEMA="2"', script)
        self.assertIn('PYTHON_VERSION="3.12.11"', script)
        self.assertIn('"$RELEASE_SCHEMA" "$PYTHON_VERSION"', script)

    def test_lock_path_points_at_engines_definition_dir(self) -> None:
        script = LAUNCHCTL_PATH.read_text(encoding="utf-8")

        self.assertIn(
            'LOCK="$HOME/.config/hermes/engines/qwen3-tts/requirements.lock"',
            script,
        )
        self.assertTrue(
            (HERMES_DIR / "engines" / "qwen3-tts" / "requirements.lock").is_file()
        )

    def make_home(self, root: Path) -> tuple[Path, dict[str, str]]:
        home = root / "home"
        hermes = home / ".config" / "hermes"
        runtime = home / ".hermes" / "local" / "qwen3-tts"
        scripts = hermes / "scripts"
        launchd = hermes / "launchd"
        launch_agents = home / "Library" / "LaunchAgents"
        fake_bin = root / "bin"
        for directory in (runtime, scripts, launchd, launch_agents, fake_bin):
            directory.mkdir(parents=True)
        shutil.copy2(SERVER_PATH, scripts / SERVER_PATH.name)
        shutil.copy2(PLIST_PATH, launchd / PLIST_PATH.name)
        deps = hermes / "engines" / "qwen3-tts"
        deps.mkdir(parents=True)
        (deps / "requirements.lock").write_text(
            "qwen-tts==0.1.1 --hash=sha256:" + "0" * 64 + "\n",
            encoding="utf-8",
        )

        # A shim, not a symlink: uv now materialises the venv interpreter as a
        # real copy of its managed CPython rather than a link to it, and such a
        # binary locates its stdlib through the pyvenv.cfg sitting NEXT TO it.
        # Symlinked into this fake bin/ it finds none, so the child dies with
        # "ModuleNotFoundError: No module named 'encodings'" before running a
        # line. Exec'ing the absolute interpreter keeps the venv intact — the
        # uv stub below already does exactly this.
        python3 = fake_bin / "python3"
        python3.write_text(
            "#!/bin/sh\n"
            f"exec \"{sys.executable}\" \"$@\"\n",
            encoding="utf-8",
        )
        python3.chmod(0o755)
        # The release interpreter answers `check-model` itself (the real one
        # would need torch and the model): it logs the call and its environment
        # and fails on request. The check runs under `env -i`, so the failure
        # switch is a file under HOME, not a variable.
        venv_python = fake_bin / "venv-python"
        venv_python.write_text(
            "#!/bin/sh\n"
            "if [ \"${1:-}\" = \"--version\" ]; then echo \"Python 3.12.11\"; exit 0; fi\n"
            "if [ \"${2:-}\" = check-model ]; then\n"
            "  printf '%s\\n' \"HF_HOME=$HF_HOME $*\" >> \"$HOME/model-check.log\"\n"
            "  env > \"$HOME/model-check.env\"\n"
            "  if [ -e \"$HOME/fail-model-check\" ]; then echo \"fake load failure\" >&2; exit 1; fi\n"
            "  exit 0\n"
            "fi\n"
            f"exec \"{sys.executable}\" \"$@\"\n",
            encoding="utf-8",
        )
        venv_python.chmod(0o755)
        uv = fake_bin / "uv"
        uv.write_text(
            "#!/bin/sh\n"
            "if [ \"${1:-}\" = venv ]; then\n"
            "  mkdir -p \"$2/bin\"\n"
            f"  printf '%s\\n' '#!/bin/sh' 'exec \"{venv_python}\" \"$@\"' > \"$2/bin/python\"\n"
            "  chmod +x \"$2/bin/python\"\n"
            "fi\n"
            "exit 0\n",
            encoding="utf-8",
        )
        uv.chmod(0o755)
        launchctl = fake_bin / "launchctl"
        launchctl.write_text(
            "#!/bin/sh\n"
            "printf '%s\\n' \"$*\" >> \"$HOME/launchctl.log\"\n"
            "if [ \"${1:-}\" = load ] && [ \"${SLOW_LOAD_SECONDS:-0}\" != 0 ]; then touch \"$HOME/load.started\"; sleep \"$SLOW_LOAD_SECONDS\"; fi\n"
            "if [ \"${1:-}\" = load ] && [ \"${FAIL_LAUNCHCTL_LOAD:-0}\" = 1 ]; then exit 1; fi\n"
            "exit 0\n",
            encoding="utf-8",
        )
        launchctl.chmod(0o755)
        curl = fake_bin / "curl"
        curl.write_text(
            "#!/bin/sh\n"
            "printf '%s\\n' \"$*\" >> \"$HOME/curl.log\"\n"
            "[ \"${FAIL_HEALTH:-0}\" = 1 ] && exit 1\n"
            "exit 0\n",
            encoding="utf-8",
        )
        curl.chmod(0o755)
        mv = fake_bin / "mv"
        mv.write_text(
            "#!/bin/sh\n"
            "for arg in \"$@\"; do last=$arg; done\n"
            "if [ \"${FAIL_PLIST_MOVE:-0}\" = 1 ] && [ \"$last\" = \"$HOME/Library/LaunchAgents/local.hermes.qwen3-tts.engine.plist\" ]; then exit 1; fi\n"
            "exec /bin/mv \"$@\"\n",
            encoding="utf-8",
        )
        mv.chmod(0o755)
        rm = fake_bin / "rm"
        rm.write_text(
            "#!/bin/sh\n"
            "for arg in \"$@\"; do last=$arg; done\n"
            "case \"$last\" in\n"
            "  \"$HOME/.hermes/local/qwen3-tts/releases/\"*)\n"
            "    if [ \"${SLOW_PRUNE_SECONDS:-0}\" != 0 ]; then touch \"$HOME/prune.started\"; sleep \"$SLOW_PRUNE_SECONDS\"; fi\n"
            "    ;;\n"
            "esac\n"
            "exec /bin/rm \"$@\"\n",
            encoding="utf-8",
        )
        rm.chmod(0o755)
        env = os.environ.copy()
        env["HOME"] = str(home)
        env["PATH"] = f"{fake_bin}:/usr/bin:/bin:/usr/sbin:/sbin"
        env["QWEN3_TTS_STARTUP_ATTEMPTS"] = "1"
        env["QWEN3_TTS_STARTUP_SLEEP_SECONDS"] = "0"
        env["QWEN3_TTS_MODEL_CHECK"] = "0"
        env.pop("QWEN3_TTS_IDLE_UNLOAD_SECONDS", None)
        return home, env

    def seed_catalog(
        self,
        home: Path,
        manifests: list[Path],
        default_voice: str = "lethe",
    ) -> Path:
        catalog = (
            home / ".hermes" / "local" / "qwen3-tts" / "catalog.json"
        )
        return write_voice_catalog(catalog, manifests, default_voice)

    def run_action(
        self, env: dict[str, str], *arguments: str
    ) -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            ["sh", str(LAUNCHCTL_PATH), *arguments],
            cwd=HERMES_DIR,
            env=env,
            capture_output=True,
            text=True,
            timeout=30,
        )

    def test_invalid_replacement_preserves_registration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old")
            catalog = self.seed_catalog(home, [old_manifest])
            original_catalog = catalog.read_bytes()
            bad_manifest = root / "bad.json"
            bad_manifest.write_text('{"schema_version": 2}', encoding="utf-8")

            result = self.run_action(
                env, "install", "--voice-manifest", str(bad_manifest)
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertFalse((home / "launchctl.log").exists())

    def test_load_failure_restores_registration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old", "old-voice")
            new_manifest = write_voice_manifest(root / "new", "new-voice")
            catalog = self.seed_catalog(home, [old_manifest], "old-voice")
            original_catalog = catalog.read_bytes()
            old_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            old_plist.write_text("old plist", encoding="utf-8")
            env["FAIL_LAUNCHCTL_LOAD"] = "1"

            result = self.run_action(
                env, "install", "--voice-manifest", str(new_manifest)
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertEqual(old_plist.read_text(encoding="utf-8"), "old plist")
            self.assertIn("failed to reload previous", result.stderr)

    def test_async_startup_failure_restores_registration_and_plist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old", "old-voice")
            new_manifest = write_voice_manifest(root / "new", "new-voice")
            catalog = self.seed_catalog(home, [old_manifest], "old-voice")
            original_catalog = catalog.read_bytes()
            old_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            old_plist.write_text("old plist", encoding="utf-8")
            env["FAIL_HEALTH"] = "1"

            result = self.run_action(
                env, "install", "--voice-manifest", str(new_manifest)
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertEqual(old_plist.read_text(encoding="utf-8"), "old plist")

    def test_plist_move_failure_after_registration_swap_rolls_back(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old", "old-voice")
            new_manifest = write_voice_manifest(root / "new", "new-voice")
            catalog = self.seed_catalog(home, [old_manifest], "old-voice")
            original_catalog = catalog.read_bytes()
            old_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            old_plist.write_text("old plist", encoding="utf-8")
            env["FAIL_PLIST_MOVE"] = "1"

            result = self.run_action(
                env, "install", "--voice-manifest", str(new_manifest)
            )

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertEqual(old_plist.read_text(encoding="utf-8"), "old plist")

    def test_successful_install_polls_identity_bound_health(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            health_call = (home / "curl.log").read_text(encoding="utf-8")
            self.assertIn("release_id=", health_call)
            self.assertIn("catalog_sha256=", health_call)

    def installed_arguments(self, home: Path) -> list[str]:
        plist = (
            home / "Library" / "LaunchAgents"
            / "local.hermes.qwen3-tts.engine.plist"
        )
        with plist.open("rb") as handle:
            return plistlib.load(handle)["ProgramArguments"]

    def test_rendered_plist_carries_device_dtype_and_idle_unload(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = "123"

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            arguments = self.installed_arguments(home)
            self.assertEqual(arguments[arguments.index("--device") + 1], "mps")
            self.assertEqual(arguments[arguments.index("--dtype") + 1], "bfloat16")
            self.assertEqual(
                arguments[arguments.index("--idle-unload-seconds") + 1], "123"
            )
            self.assertFalse(any("__" in argument for argument in arguments))

    def test_idle_unload_defaults_to_ten_minutes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            arguments = self.installed_arguments(home)
            self.assertEqual(
                arguments[arguments.index("--idle-unload-seconds") + 1], "600"
            )

    def idle_seconds(self, home: Path) -> str:
        arguments = self.installed_arguments(home)
        return arguments[arguments.index("--idle-unload-seconds") + 1]

    def test_idle_unload_without_installed_plist_reports_the_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "600")
            self.assertIn("idle unload: 600s (default)", result.stdout)

    def test_catalog_change_keeps_the_installed_idle_unload_seconds(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = "0"
            first = self.run_action(
                env, "install", "--voice-manifest", str(lethe)
            )
            env.pop("QWEN3_TTS_IDLE_UNLOAD_SECONDS")

            second = self.run_action(
                env, "register", "--voice-manifest", str(echo)
            )
            third = self.run_action(env, "unregister", "--voice", "echo")

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertIn("idle unload: 0s (override)", first.stdout)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(self.idle_seconds(home), "0")
            self.assertIn("idle unload: 0s (installed plist)", second.stdout)
            self.assertEqual(third.returncode, 0, third.stderr)
            self.assertIn("idle unload: 0s (installed plist)", third.stdout)

    def test_empty_override_counts_as_unset(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = "90"
            self.run_action(env, "install", "--voice-manifest", str(lethe))
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = ""

            result = self.run_action(
                env, "register", "--voice-manifest", str(echo)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "90")

    def test_explicit_override_replaces_the_installed_idle_unload_seconds(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = "0"
            self.run_action(env, "install", "--voice-manifest", str(lethe))
            env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = "45"

            result = self.run_action(
                env, "register", "--voice-manifest", str(echo)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "45")
            self.assertIn("idle unload: 45s (override)", result.stdout)

    def write_plist_arguments(self, path: Path, arguments: list[str]) -> None:
        with path.open("wb") as handle:
            plistlib.dump({"ProgramArguments": arguments}, handle)

    def test_installed_plist_without_the_argument_falls_back_to_the_default(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            plist = (
                home / "Library" / "LaunchAgents"
                / "local.hermes.qwen3-tts.engine.plist"
            )
            self.write_plist_arguments(plist, ["python", "--idle-unload-seconds"])

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "600")
            self.assertIn("idle unload: 600s (default)", result.stdout)

    def test_invalid_installed_idle_unload_seconds_warns_and_uses_the_default(
        self,
    ) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            plist = (
                home / "Library" / "LaunchAgents"
                / "local.hermes.qwen3-tts.engine.plist"
            )
            self.write_plist_arguments(
                plist, ["python", "--idle-unload-seconds", "soon"]
            )

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "600")
            self.assertIn("installed idle unload seconds", result.stderr)
            self.assertIn("idle unload: 600s (default)", result.stdout)

    def test_idle_unload_seconds_are_read_from_the_legacy_plist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            legacy, _, _ = self.seed_legacy_plist(home)
            self.write_plist_arguments(
                legacy, ["python", "serve", "--idle-unload-seconds", "77"]
            )

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(self.idle_seconds(home), "77")
            self.assertIn("idle unload: 77s (installed plist)", result.stdout)

    def test_invalid_idle_unload_seconds_is_refused(self) -> None:
        for bad in ("abc", "-5", "1.5"):
            with self.subTest(value=bad), tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                home, env = self.make_home(root)
                old_manifest = write_voice_manifest(root / "old", "old-voice")
                new_manifest = write_voice_manifest(root / "new", "new-voice")
                catalog = self.seed_catalog(home, [old_manifest], "old-voice")
                original_catalog = catalog.read_bytes()
                env["QWEN3_TTS_IDLE_UNLOAD_SECONDS"] = bad

                result = self.run_action(
                    env, "install", "--voice-manifest", str(new_manifest)
                )

                self.assertEqual(result.returncode, 1)
                self.assertIn("QWEN3_TTS_IDLE_UNLOAD_SECONDS", result.stderr)
                self.assertEqual(catalog.read_bytes(), original_catalog)
                self.assertFalse((home / "launchctl.log").exists())

    def test_model_check_runs_with_service_settings_before_the_swap(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            env["QWEN3_TTS_MODEL_CHECK"] = "1"

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            runtime = home / ".hermes" / "local" / "qwen3-tts"
            checks = (home / "model-check.log").read_text(encoding="utf-8").splitlines()
            self.assertEqual(len(checks), 1)
            self.assertIn(f"HF_HOME={runtime / 'cache'} ", checks[0])
            self.assertIn("check-model --voice-catalog ", checks[0])
            self.assertIn("--device mps --dtype bfloat16", checks[0])

    def test_model_check_sees_the_service_environment_not_the_callers(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            env["QWEN3_TTS_MODEL_CHECK"] = "1"
            env["HF_HUB_CACHE"] = str(root / "caller-hub-cache")
            env["HF_HUB_OFFLINE"] = "1"
            env["CALLER_ONLY_VARIABLE"] = "leaks"

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            seen = dict(
                line.split("=", 1)
                for line in (home / "model-check.env")
                .read_text(encoding="utf-8")
                .splitlines()
                if "=" in line
            )
            for leaked in ("HF_HUB_CACHE", "HF_HUB_OFFLINE", "CALLER_ONLY_VARIABLE"):
                self.assertNotIn(leaked, seen)
            runtime = home / ".hermes" / "local" / "qwen3-tts"
            with PLIST_PATH.open("rb") as handle:
                service_environment = plistlib.load(handle)["EnvironmentVariables"]
            for name, value in service_environment.items():
                self.assertEqual(
                    seen[name], value.replace("__HF_HOME__", str(runtime / "cache"))
                )
            self.assertEqual(seen["HOME"], str(home))

    def test_model_check_failure_leaves_catalog_plist_and_job_untouched(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old", "old-voice")
            new_manifest = write_voice_manifest(root / "new", "new-voice")
            catalog = self.seed_catalog(home, [old_manifest], "old-voice")
            original_catalog = catalog.read_bytes()
            old_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            old_plist.write_text("old plist", encoding="utf-8")
            env["QWEN3_TTS_MODEL_CHECK"] = "1"
            (home / "fail-model-check").touch()

            result = self.run_action(
                env, "install", "--voice-manifest", str(new_manifest)
            )

            self.assertEqual(result.returncode, 1)
            self.assertIn(
                "model check failed; the catalog and service were not changed",
                result.stderr,
            )
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertEqual(old_plist.read_text(encoding="utf-8"), "old plist")
            self.assertFalse((home / "launchctl.log").exists())
            self.assertFalse((home / "curl.log").exists())
            self.assertEqual(
                sorted(path.name for path in catalog.parent.glob(".*")), []
            )

    def test_model_check_can_be_skipped(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            env["QWEN3_TTS_MODEL_CHECK"] = "0"
            (home / "fail-model-check").touch()

            result = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse((home / "model-check.log").exists())

    def test_successful_install_prunes_inactive_releases(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")

            first = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            releases = (
                home / ".hermes" / "local" / "qwen3-tts" / "releases"
            )
            active_release = next(releases.iterdir())
            previous_id = "b" * 64
            stale_id = "c" * 64
            previous_release = releases / previous_id
            stale_release = releases / stale_id
            previous_release.mkdir()
            stale_release.mkdir()
            plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            with plist.open("wb") as handle:
                plistlib.dump(
                    {
                        "ProgramArguments": [
                            str(
                                home / ".config" / "hermes" / "launchd" / "bin"
                                / "hermes-qwen3-tts-engine"
                            ),
                            str(previous_release / "venv" / "bin" / "python"),
                        ]
                    },
                    handle,
                )

            second = self.run_action(
                env, "install", "--voice-manifest", str(manifest)
            )

            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertTrue(active_release.is_dir())
            self.assertTrue(previous_release.is_dir())
            self.assertFalse(stale_release.exists())

    def seed_legacy_plist(self, home: Path) -> tuple[Path, Path, Path]:
        """A pre-rename agent: old label, venv python as argument 0."""
        releases = home / ".hermes" / "local" / "qwen3-tts" / "releases"
        previous_release = releases / ("b" * 64)
        stale_release = releases / ("c" * 64)
        previous_release.mkdir(parents=True)
        stale_release.mkdir()
        legacy = home / "Library" / "LaunchAgents" / LEGACY_PLIST_NAME
        with legacy.open("wb") as handle:
            plistlib.dump(
                {"ProgramArguments": [str(previous_release / "venv" / "bin" / "python")]},
                handle,
            )
        return legacy, previous_release, stale_release

    def test_install_replaces_legacy_label(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            legacy, previous_release, stale_release = self.seed_legacy_plist(home)

            result = self.run_action(env, "install", "--voice-manifest", str(manifest))

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertFalse(legacy.exists())
            new_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            with new_plist.open("rb") as handle:
                arguments = plistlib.load(handle)["ProgramArguments"]
            self.assertTrue(arguments[0].endswith("/launchd/bin/hermes-qwen3-tts-engine"))
            self.assertTrue(arguments[1].endswith("/venv/bin/python"))
            calls = (home / "launchctl.log").read_text(encoding="utf-8").splitlines()
            self.assertLess(calls.index(f"unload {legacy}"), calls.index(f"load -w {new_plist}"))
            self.assertTrue(previous_release.is_dir())
            self.assertFalse(stale_release.exists())

    def test_failed_install_restores_legacy_label(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            manifest = write_voice_manifest(root / "voice")
            legacy, _, stale_release = self.seed_legacy_plist(home)
            original = legacy.read_bytes()
            env["FAIL_HEALTH"] = "1"

            result = self.run_action(env, "install", "--voice-manifest", str(manifest))

            self.assertNotEqual(result.returncode, 0)
            self.assertEqual(legacy.read_bytes(), original)
            new_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            self.assertFalse(new_plist.exists())
            calls = (home / "launchctl.log").read_text(encoding="utf-8").splitlines()
            self.assertEqual(calls[-1], f"load -w {legacy}")
            self.assertTrue(stale_release.is_dir())

    def test_register_adds_voice_without_changing_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")

            first = self.run_action(
                env, "install", "--voice-manifest", str(lethe)
            )
            second = self.run_action(
                env, "register", "--voice-manifest", str(echo)
            )
            catalog_path = (
                home / ".hermes" / "local" / "qwen3-tts" / "catalog.json"
            )
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

            self.assertEqual(first.returncode, 0, first.stderr)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertEqual(catalog["default_voice"], "lethe")
            self.assertEqual(set(catalog["voices"]), {"lethe", "echo"})

    def test_unregister_removes_non_default_and_rejects_default(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            self.seed_catalog(home, [lethe, echo])

            removed = self.run_action(env, "unregister", "--voice", "echo")
            rejected = self.run_action(env, "unregister", "--voice", "lethe")
            catalog_path = (
                home / ".hermes" / "local" / "qwen3-tts" / "catalog.json"
            )
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

            self.assertEqual(removed.returncode, 0, removed.stderr)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("cannot unregister the default voice", rejected.stderr)
            self.assertEqual(set(catalog["voices"]), {"lethe"})

    def test_install_migrates_legacy_registration(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            legacy = (
                home / ".hermes" / "local" / "qwen3-tts" / "voice.json"
            )
            legacy.symlink_to(lethe)

            result = self.run_action(env, "install")
            catalog_path = legacy.with_name("catalog.json")
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(catalog["default_voice"], "lethe")
            self.assertFalse(legacy.exists())

    def test_signal_after_swap_restores_registration_and_plist(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_manifest = write_voice_manifest(root / "old", "old-voice")
            new_manifest = write_voice_manifest(root / "new", "new-voice")
            catalog = self.seed_catalog(home, [old_manifest], "old-voice")
            original_catalog = catalog.read_bytes()
            old_plist = home / "Library" / "LaunchAgents" / "local.hermes.qwen3-tts.engine.plist"
            old_plist.write_text("old plist", encoding="utf-8")
            env["SLOW_LOAD_SECONDS"] = "2"
            process = subprocess.Popen(
                [
                    "sh",
                    str(LAUNCHCTL_PATH),
                    "install",
                    "--voice-manifest",
                    str(new_manifest),
                ],
                cwd=HERMES_DIR,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            deadline = time.monotonic() + 5
            while not (home / "load.started").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue((home / "load.started").exists())
            process.terminate()
            process.communicate(timeout=10)

            self.assertNotEqual(process.returncode, 0)
            self.assertEqual(catalog.read_bytes(), original_catalog)
            self.assertEqual(old_plist.read_text(encoding="utf-8"), "old plist")
            self.assertFalse(
                (
                    home
                    / ".hermes"
                    / "local"
                    / "qwen3-tts"
                    / ".mutation.lock"
                ).exists()
            )

    def test_overlapping_mutation_cannot_rollback_successful_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            old_voice = write_voice_manifest(root / "old", "old-voice")
            new_voice = write_voice_manifest(root / "new", "new-voice")
            third_voice = write_voice_manifest(root / "third", "third-voice")
            catalog_path = self.seed_catalog(home, [old_voice], "old-voice")
            slow_env = env.copy()
            slow_env["SLOW_LOAD_SECONDS"] = "2"
            first = subprocess.Popen(
                [
                    "sh",
                    str(LAUNCHCTL_PATH),
                    "install",
                    "--voice-manifest",
                    str(new_voice),
                ],
                cwd=HERMES_DIR,
                env=slow_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            deadline = time.monotonic() + 5
            while not (home / "load.started").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue((home / "load.started").exists())

            overlapping = self.run_action(
                env, "register", "--voice-manifest", str(third_voice)
            )
            first_stdout, first_stderr = first.communicate(timeout=10)
            catalog = json.loads(catalog_path.read_text(encoding="utf-8"))

            self.assertEqual(first.returncode, 0, first_stderr or first_stdout)
            self.assertNotEqual(overlapping.returncode, 0)
            self.assertIn("mutation is in progress", overlapping.stderr)
            self.assertEqual(catalog["default_voice"], "new-voice")
            self.assertEqual(set(catalog["voices"]), {"old-voice", "new-voice"})

    def test_pruning_retains_mutation_lock(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            first = self.run_action(
                env, "install", "--voice-manifest", str(lethe)
            )
            self.assertEqual(first.returncode, 0, first.stderr)
            releases = (
                home / ".hermes" / "local" / "qwen3-tts" / "releases"
            )
            (releases / ("c" * 64)).mkdir()

            slow_env = env.copy()
            slow_env["SLOW_PRUNE_SECONDS"] = "2"
            pruning = subprocess.Popen(
                ["sh", str(LAUNCHCTL_PATH), "install"],
                cwd=HERMES_DIR,
                env=slow_env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            deadline = time.monotonic() + 5
            while not (home / "prune.started").exists() and time.monotonic() < deadline:
                time.sleep(0.02)
            self.assertTrue((home / "prune.started").exists())
            server = home / ".config" / "hermes" / "scripts" / SERVER_PATH.name
            server.write_text(
                server.read_text(encoding="utf-8") + "\n",
                encoding="utf-8",
            )

            overlapping = self.run_action(env, "install")
            _, pruning_stderr = pruning.communicate(timeout=10)

            self.assertEqual(pruning.returncode, 0, pruning_stderr)
            self.assertNotEqual(overlapping.returncode, 0)
            self.assertIn("mutation is in progress", overlapping.stderr)

    def test_incomplete_lock_file_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            catalog_path = self.seed_catalog(home, [lethe])
            original_catalog = catalog_path.read_bytes()
            lock = catalog_path.with_name(".mutation.lock")
            lock.write_text("", encoding="utf-8")

            result = self.run_action(env, "install")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("invalid or incomplete", result.stderr)
            self.assertEqual(catalog_path.read_bytes(), original_catalog)
            self.assertFalse((home / "launchctl.log").exists())

    def test_directory_at_lock_path_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            catalog_path = self.seed_catalog(home, [lethe])
            original_catalog = catalog_path.read_bytes()
            lock = catalog_path.with_name(".mutation.lock")
            lock.mkdir()

            result = self.run_action(env, "install")

            self.assertNotEqual(result.returncode, 0)
            self.assertIn("invalid or incomplete", result.stderr)
            self.assertEqual(catalog_path.read_bytes(), original_catalog)
            self.assertTrue(lock.is_dir())
            self.assertEqual(list(lock.iterdir()), [])

    def test_concurrent_stale_lock_recovery_fails_closed(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            home, env = self.make_home(root)
            lethe = write_voice_manifest(root / "lethe", "lethe")
            echo = write_voice_manifest(root / "echo", "echo")
            catalog_path = self.seed_catalog(home, [lethe])
            original_catalog = catalog_path.read_bytes()
            lock = catalog_path.with_name(".mutation.lock")
            lock.write_text("99999999\n", encoding="utf-8")
            first = subprocess.Popen(
                ["sh", str(LAUNCHCTL_PATH), "install"],
                cwd=HERMES_DIR,
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            second = self.run_action(
                env, "register", "--voice-manifest", str(echo)
            )
            _, first_stderr = first.communicate(timeout=10)

            self.assertNotEqual(first.returncode, 0)
            self.assertNotEqual(second.returncode, 0)
            self.assertIn("stale", first_stderr)
            self.assertIn("stale", second.stderr)
            self.assertEqual(catalog_path.read_bytes(), original_catalog)
            self.assertEqual(lock.read_text(encoding="utf-8"), "99999999\n")


class ServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_server_test", SERVER_PATH)

    def setUp(self) -> None:
        self.synthesizer = FakeSynthesizer()
        self.server = self.module.QwenHTTPServer(
            ("127.0.0.1", 0), self.synthesizer
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)

    def test_health_and_voice_catalog(self) -> None:
        with urllib.request.urlopen(self.base_url + "/health") as response:
            health = json.loads(response.read())
        with urllib.request.urlopen(self.base_url + "/v1/audio/voices") as response:
            voices = json.loads(response.read())

        self.assertEqual(health["status"], "ok")
        self.assertEqual(health["default_voice"], "lethe")
        self.assertEqual(health["voice_count"], 2)
        self.assertEqual(health["revision"], "test-revision")
        self.assertEqual(health["release_id"], "test-release")
        self.assertEqual(voices["voices"][0]["id"], "lethe")
        self.assertEqual(voices["voices"][1]["id"], "echo")

    def test_health_rejects_stale_release(self) -> None:
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(self.base_url + "/health?release_id=stale")

        self.assertEqual(raised.exception.code, 409)
        raised.exception.close()

    def test_health_rejects_stale_catalog(self) -> None:
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(self.base_url + "/health?catalog_sha256=stale")

        self.assertEqual(raised.exception.code, 409)
        raised.exception.close()

    def test_speech_endpoint_forwards_text_and_language(self) -> None:
        request = urllib.request.Request(
            self.base_url + "/v1/audio/speech",
            data=json.dumps(
                {"input": "おかえりなさい。", "language": "Japanese"}
            ).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request) as response:
            audio = response.read()

        self.assertEqual(audio, b"RIFF-test-wave")
        self.assertEqual(
            self.synthesizer.calls, [("おかえりなさい。", "lethe")]
        )

    def test_speech_endpoint_selects_registered_voice(self) -> None:
        request = urllib.request.Request(
            self.base_url + "/v1/audio/speech",
            data=json.dumps({"input": "hello", "voice": "echo"}).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request) as response:
            response.read()

        self.assertEqual(self.synthesizer.calls, [("hello", "echo")])

    def test_speech_endpoint_rejects_empty_input(self) -> None:
        request = urllib.request.Request(
            self.base_url + "/v1/audio/speech",
            data=b'{"input": ""}',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)

        self.assertEqual(raised.exception.code, 400)
        raised.exception.close()
        self.assertEqual(self.synthesizer.calls, [])

    def test_speech_endpoint_rejects_mismatched_voice(self) -> None:
        request = urllib.request.Request(
            self.base_url + "/v1/audio/speech",
            data=b'{"input": "hello", "voice": "someone-else"}',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)

        self.assertEqual(raised.exception.code, 400)
        raised.exception.close()
        self.assertEqual(self.synthesizer.calls, [])

    def test_speech_endpoint_rejects_path_like_voice(self) -> None:
        request = urllib.request.Request(
            self.base_url + "/v1/audio/speech",
            data=b'{"input": "hello", "voice": "../../voice.json"}',
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with self.assertRaises(urllib.error.HTTPError) as raised:
            urllib.request.urlopen(request)

        self.assertEqual(raised.exception.code, 400)
        raised.exception.close()
        self.assertEqual(self.synthesizer.calls, [])

    def test_speech_endpoint_rejects_overlapping_request(self) -> None:
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(timeout=2)
        self.synthesizer = BlockingSynthesizer()
        self.server = self.module.QwenHTTPServer(
            ("127.0.0.1", 0), self.synthesizer
        )
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base_url = f"http://127.0.0.1:{self.server.server_port}"

        first_result: list[bytes] = []

        def request_speech(text: str) -> bytes:
            request = urllib.request.Request(
                self.base_url + "/v1/audio/speech",
                data=json.dumps({"input": text}).encode(),
                method="POST",
                headers={"Content-Type": "application/json"},
            )
            with urllib.request.urlopen(request) as response:
                return response.read()

        first = threading.Thread(
            target=lambda: first_result.append(request_speech("first")), daemon=True
        )
        first.start()
        self.assertTrue(self.synthesizer.started.wait(timeout=2))
        started = time.monotonic()
        with self.assertRaises(urllib.error.HTTPError) as raised:
            request_speech("second")
        elapsed = time.monotonic() - started
        self.assertEqual(raised.exception.code, 503)
        raised.exception.close()
        self.assertLess(elapsed, 1.0)

        self.synthesizer.release.set()
        first.join(timeout=2)
        self.assertEqual(first_result, [b"RIFF-test-wave"])


class IdleUnloadServerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_idle_unload_test", SERVER_PATH)

    def start_server(
        self,
        synthesizer: FakeSynthesizer,
        *,
        idle_unload_seconds: float = 5.0,
        clock: FakeClock | None = None,
        serve: bool = True,
    ):
        server = self.module.QwenHTTPServer(
            ("127.0.0.1", 0),
            synthesizer,
            idle_unload_seconds=idle_unload_seconds,
            **({"clock": clock} if clock is not None else {}),
        )
        self.addCleanup(server.server_close)
        if serve:
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(thread.join, 2)
            self.addCleanup(server.shutdown)
        return server

    def get_json(self, server, path: str) -> dict:
        url = f"http://127.0.0.1:{server.server_port}{path}"
        with urllib.request.urlopen(url) as response:
            return json.loads(response.read())

    def post_speech(self, server, text: str = "hello") -> bytes:
        request = urllib.request.Request(
            f"http://127.0.0.1:{server.server_port}/v1/audio/speech",
            data=json.dumps({"input": text}).encode(),
            method="POST",
            headers={"Content-Type": "application/json"},
        )
        with urllib.request.urlopen(request) as response:
            return response.read()

    def test_health_reports_loaded_state_and_idle_setting(self) -> None:
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer, idle_unload_seconds=42.0)

        before = self.get_json(server, "/health")
        self.post_speech(server)
        after = self.get_json(server, "/health")

        self.assertIs(before["loaded"], False)
        self.assertIs(after["loaded"], True)
        self.assertEqual(before["idle_unload_seconds"], 42.0)
        self.assertEqual(before["voice_count"], 2)

    def test_health_and_voices_do_not_load_the_model(self) -> None:
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer)

        self.get_json(server, "/health")
        self.get_json(server, "/v1/audio/voices")

        self.assertFalse(synthesizer.loaded)
        self.assertEqual(synthesizer.calls, [])

    def test_unload_if_idle_waits_for_the_idle_time(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer, clock=clock, serve=False)
        synthesizer.loaded = True

        clock.now = 4.9
        self.assertFalse(server.unload_if_idle())
        self.assertTrue(synthesizer.loaded)

        clock.now = 5.0
        self.assertTrue(server.unload_if_idle())
        self.assertFalse(synthesizer.loaded)
        self.assertEqual(synthesizer.unload_calls, 1)

    def test_unload_if_idle_is_false_when_nothing_is_loaded(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer, clock=clock, serve=False)

        clock.now = 100.0

        self.assertFalse(server.unload_if_idle())
        self.assertEqual(synthesizer.unload_calls, 0)

    def test_unload_if_idle_is_disabled_by_zero_seconds(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        server = self.start_server(
            synthesizer, idle_unload_seconds=0.0, clock=clock, serve=False
        )
        synthesizer.loaded = True

        clock.now = 10_000.0

        self.assertFalse(server.unload_if_idle())
        self.assertTrue(synthesizer.loaded)

    def test_unload_if_idle_skips_while_the_synthesis_lock_is_held(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer, clock=clock, serve=False)
        synthesizer.loaded = True
        clock.now = 100.0

        self.assertTrue(server.synthesis_lock.acquire(blocking=False))
        try:
            self.assertFalse(server.unload_if_idle())
        finally:
            server.synthesis_lock.release()

        self.assertEqual(synthesizer.unload_calls, 0)
        self.assertTrue(server.unload_if_idle())

    def test_unload_failure_is_contained_and_releases_the_lock(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        synthesizer.unload_error = RuntimeError("device went away")
        server = self.start_server(synthesizer, clock=clock, serve=False)
        synthesizer.loaded = True
        clock.now = 100.0

        with self.assertLogs("qwen3-tts-server", level="ERROR"):
            self.assertFalse(server.unload_if_idle())

        self.assertTrue(server.synthesis_lock.acquire(blocking=False))
        server.synthesis_lock.release()

    def test_idle_time_counts_from_the_end_of_a_failed_synthesis(self) -> None:
        clock = FakeClock()
        synthesizer = FailingSynthesizer()
        server = self.start_server(synthesizer, clock=clock)
        synthesizer.loaded = True
        clock.now = 100.0

        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post_speech(server)
        self.assertEqual(raised.exception.code, 500)
        raised.exception.close()
        wait_for_handler(self, server)

        clock.now = 104.0
        self.assertFalse(server.unload_if_idle())
        clock.now = 105.0
        self.assertTrue(server.unload_if_idle())

    def test_failed_synthesis_releases_unused_memory_and_success_does_not(
        self,
    ) -> None:
        failing = FailingSynthesizer()
        failing_server = self.start_server(failing)
        succeeding = FakeSynthesizer()
        succeeding_server = self.start_server(succeeding)

        self.post_speech(succeeding_server)
        wait_for_handler(self, succeeding_server)
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post_speech(failing_server)
        raised.exception.close()
        wait_for_handler(self, failing_server)

        self.assertEqual(succeeding.release_calls, 0)
        self.assertEqual(failing.release_calls, 1)

    def test_failing_memory_release_does_not_replace_the_error_response(self) -> None:
        clock = FakeClock()
        synthesizer = FailingSynthesizer()
        synthesizer.release_error = RuntimeError("cache gone")
        server = self.start_server(synthesizer, clock=clock)
        synthesizer.loaded = True
        clock.now = 100.0

        with self.assertLogs("qwen3-tts-server", level="ERROR"):
            with self.assertRaises(urllib.error.HTTPError) as raised:
                self.post_speech(server)
            body = json.loads(raised.exception.read())
            raised.exception.close()
            wait_for_handler(self, server)

        self.assertEqual(raised.exception.code, 500)
        self.assertEqual(body, {"error": "synthesis failed: model exploded"})
        self.assertEqual(synthesizer.release_calls, 1)
        clock.now = 105.0
        self.assertTrue(server.unload_if_idle())

    def test_begin_synthesis_refuses_only_while_a_synthesis_holds_the_lock(
        self,
    ) -> None:
        server = self.start_server(FakeSynthesizer(), serve=False)

        self.assertTrue(server.begin_synthesis())
        self.assertFalse(server.begin_synthesis())
        server.synthesis_lock.release()

        self.assertTrue(server.begin_synthesis())
        server.synthesis_lock.release()

    def test_request_during_an_idle_unload_waits_for_it_and_loads_again(self) -> None:
        clock = FakeClock()
        synthesizer = BlockingUnloadSynthesizer()
        server = self.start_server(synthesizer, clock=clock)
        synthesizer.loaded = True
        clock.now = 100.0
        reached_begin = threading.Event()
        begin_synthesis = server.begin_synthesis

        def announce_begin() -> bool:
            reached_begin.set()
            return begin_synthesis()

        unloads: list[bool] = []
        unloader = threading.Thread(
            target=lambda: unloads.append(server.unload_if_idle()), daemon=True
        )
        unloader.start()
        self.assertTrue(synthesizer.unload_started.wait(timeout=5))

        outcome: list[object] = []

        def request() -> None:
            try:
                outcome.append(self.post_speech(server))
            except urllib.error.HTTPError as error:
                outcome.append(error.code)
                error.close()

        with mock.patch.object(server, "begin_synthesis", announce_begin):
            requester = threading.Thread(target=request, daemon=True)
            requester.start()
            self.assertTrue(reached_begin.wait(timeout=5))
            requester.join(timeout=0.3)
            self.assertTrue(requester.is_alive())
            self.assertEqual(outcome, [])
            self.assertEqual(synthesizer.calls, [])

            synthesizer.release_unload.set()
            unloader.join(timeout=5)
            requester.join(timeout=5)

        self.assertFalse(requester.is_alive())
        self.assertEqual(unloads, [True])
        self.assertEqual(outcome, [b"RIFF-test-wave"])
        self.assertEqual(synthesizer.calls, [("hello", "lethe")])
        self.assertTrue(synthesizer.loaded)

    def test_request_during_a_synthesis_is_still_refused_at_once(self) -> None:
        clock = FakeClock()
        synthesizer = BlockingSynthesizer()
        server = self.start_server(synthesizer, clock=clock)
        first = threading.Thread(
            target=lambda: self.post_speech(server, "first"), daemon=True
        )
        first.start()
        self.assertTrue(synthesizer.started.wait(timeout=5))

        started = time.monotonic()
        with self.assertRaises(urllib.error.HTTPError) as raised:
            self.post_speech(server, "second")
        elapsed = time.monotonic() - started

        self.assertEqual(raised.exception.code, 503)
        self.assertEqual(
            json.loads(raised.exception.read()), {"error": "synthesizer is busy"}
        )
        raised.exception.close()
        self.assertLess(elapsed, 1.0)
        synthesizer.release.set()
        first.join(timeout=5)

    def test_speech_after_an_idle_unload_loads_again(self) -> None:
        clock = FakeClock()
        synthesizer = FakeSynthesizer()
        server = self.start_server(synthesizer, clock=clock)
        self.post_speech(server, "first")
        self.assertTrue(synthesizer.loaded)

        clock.now = 60.0
        self.assertTrue(server.unload_if_idle())
        self.assertFalse(synthesizer.loaded)

        self.assertEqual(self.post_speech(server, "second"), b"RIFF-test-wave")
        self.assertTrue(synthesizer.loaded)
        self.assertEqual(
            synthesizer.calls, [("first", "lethe"), ("second", "lethe")]
        )

    def test_idle_watch_is_not_started_when_disabled(self) -> None:
        server = self.start_server(
            FakeSynthesizer(), idle_unload_seconds=0.0, serve=False
        )

        self.assertIsNone(server.start_idle_watch())

    def test_idle_watch_unloads_and_server_close_stops_it(self) -> None:
        synthesizer = FakeSynthesizer()
        server = self.module.QwenHTTPServer(
            ("127.0.0.1", 0), synthesizer, idle_unload_seconds=0.01
        )
        self.addCleanup(server.server_close)
        synthesizer.loaded = True

        watcher = server.start_idle_watch()

        self.assertIsNotNone(watcher)
        self.assertTrue(watcher.daemon)
        self.assertTrue(synthesizer.unloaded.wait(timeout=5))
        server.server_close()
        watcher.join(timeout=5)
        self.assertFalse(watcher.is_alive())


class CommandLineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.module = load_module("qwen3_tts_cli_test", SERVER_PATH)

    def make_catalog_path(self) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        root = Path(directory.name)
        manifest = write_voice_manifest(root / "lethe", "lethe")
        return write_voice_catalog(root / "catalog.json", [manifest])

    def stub_model_runtime(self):
        fake_model = mock.Mock()
        fake_model.get_supported_languages.return_value = ["Japanese"]
        model_class = mock.Mock()
        model_class.from_pretrained.return_value = fake_model
        torch = types.ModuleType("torch")
        torch.bfloat16 = object()
        torch.float16 = object()
        torch.float32 = object()
        torch.mps = types.SimpleNamespace(empty_cache=mock.Mock())
        qwen_tts = types.ModuleType("qwen_tts")
        qwen_tts.Qwen3TTSModel = model_class
        for patcher in (
            mock.patch.dict(sys.modules, {"torch": torch, "qwen_tts": qwen_tts}),
            mock.patch.object(
                self.module,
                "resolve_model_snapshot",
                return_value=Path("/tmp/model"),
            ),
            mock.patch.object(self.module.logging, "basicConfig"),
        ):
            patcher.start()
            self.addCleanup(patcher.stop)
        return model_class

    def run_main(self, *arguments: str) -> str:
        output = io.StringIO()
        with mock.patch.object(
            sys, "argv", ["qwen3_tts_server.py", *arguments]
        ), mock.patch("sys.stdout", output):
            self.module.main()
        return output.getvalue()

    def test_check_model_prints_ok_without_binding_a_port(self) -> None:
        catalog_path = self.make_catalog_path()
        model_class = self.stub_model_runtime()

        with mock.patch.object(self.module, "QwenHTTPServer") as http_server:
            output = self.run_main(
                "check-model", "--voice-catalog", str(catalog_path)
            )

        self.assertEqual(
            json.loads(output),
            {
                "status": "ok",
                "model": "test-model-Base",
                "revision": "a" * 40,
                "voice_count": 1,
            },
        )
        model_class.from_pretrained.assert_called_once()
        http_server.assert_not_called()

    def test_check_model_fails_with_a_message_and_still_closes(self) -> None:
        catalog_path = self.make_catalog_path()
        model_class = self.stub_model_runtime()
        model_class.from_pretrained.side_effect = RuntimeError("weights missing")
        close = self.module.QwenSynthesizer.close

        with mock.patch.object(
            self.module.QwenSynthesizer, "close", autospec=True, side_effect=close
        ) as spy:
            with self.assertRaises(SystemExit) as raised:
                self.run_main("check-model", "--voice-catalog", str(catalog_path))

        self.assertEqual(
            raised.exception.code, "model check failed: weights missing"
        )
        spy.assert_called_once()

    def test_check_model_reports_a_missing_runtime(self) -> None:
        catalog_path = self.make_catalog_path()

        with mock.patch.dict(sys.modules, {"torch": None, "qwen_tts": None}):
            with self.assertRaises(SystemExit) as raised:
                self.run_main("check-model", "--voice-catalog", str(catalog_path))

        self.assertTrue(str(raised.exception.code).startswith("model check failed"))

    def test_check_model_rejects_an_invalid_catalog(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            missing = Path(directory) / "catalog.json"

            with self.assertRaises(SystemExit) as raised:
                self.run_main("check-model", "--voice-catalog", str(missing))

        self.assertIn("cannot read voice catalog", str(raised.exception.code))

    def test_serve_rejects_negative_idle_unload_seconds(self) -> None:
        catalog_path = self.make_catalog_path()

        with mock.patch.object(
            self.module, "QwenHTTPServer"
        ) as http_server, mock.patch.object(
            self.module, "QwenSynthesizer"
        ) as synthesizer:
            with self.assertRaises(SystemExit) as raised:
                self.run_main(
                    "serve",
                    "--voice-catalog", str(catalog_path),
                    "--release-id", "release",
                    "--idle-unload-seconds=-1",
                )

        self.assertEqual(
            raised.exception.code, "idle unload seconds must not be negative"
        )
        http_server.assert_not_called()
        synthesizer.assert_not_called()

    def test_serve_rejects_non_finite_idle_unload_seconds(self) -> None:
        catalog_path = self.make_catalog_path()

        for value in ("nan", "inf", "-inf"):
            with self.subTest(value=value), mock.patch.object(
                self.module, "QwenHTTPServer"
            ) as http_server, mock.patch.object(
                self.module, "QwenSynthesizer"
            ) as synthesizer:
                with self.assertRaises(SystemExit) as raised:
                    self.run_main(
                        "serve",
                        "--voice-catalog", str(catalog_path),
                        "--release-id", "release",
                        f"--idle-unload-seconds={value}",
                    )

                self.assertEqual(
                    raised.exception.code,
                    "idle unload seconds must be a finite number",
                )
                http_server.assert_not_called()
                synthesizer.assert_not_called()

    def test_serve_starts_the_idle_watch_and_loads_no_model(self) -> None:
        catalog_path = self.make_catalog_path()

        with mock.patch.object(
            self.module, "QwenHTTPServer"
        ) as http_server, mock.patch.object(
            self.module.logging, "basicConfig"
        ), mock.patch.dict(sys.modules, {"torch": None, "qwen_tts": None}):
            self.run_main(
                "serve",
                "--port", "0",
                "--voice-catalog", str(catalog_path),
                "--release-id", "release",
                "--idle-unload-seconds", "30",
            )

        server = http_server.return_value
        self.assertEqual(
            http_server.call_args.kwargs, {"idle_unload_seconds": 30.0}
        )
        server.start_idle_watch.assert_called_once_with()
        server.serve_forever.assert_called_once_with()
        server.server_close.assert_called_once_with()

    def test_serve_defaults_to_ten_minutes_idle_unload(self) -> None:
        args = self.module.build_parser().parse_args(
            ["serve", "--voice-catalog", "catalog.json", "--release-id", "r"]
        )

        self.assertEqual(args.idle_unload_seconds, 600.0)


class FakeResponse:
    status = 200

    def __init__(self, body: bytes) -> None:
        self.body = body

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, traceback) -> None:
        return None

    def read(self) -> bytes:
        return self.body


class ProviderTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        agent = types.ModuleType("agent")
        tts_provider = types.ModuleType("agent.tts_provider")
        tts_provider.TTSProvider = object
        agent.tts_provider = tts_provider
        with mock.patch.dict(
            sys.modules,
            {"agent": agent, "agent.tts_provider": tts_provider},
        ):
            cls.module = load_module("qwen3_tts_provider_test", PLUGIN_PATH)

    def test_synthesize_writes_wav_and_sends_expected_payload(self) -> None:
        provider = self.module.Qwen3TTSProvider()
        wav = b"RIFF-test-wave"
        captured = {}

        def urlopen(request, timeout):
            captured["request"] = request
            captured["timeout"] = timeout
            return FakeResponse(wav)

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "speech.wav"
            with mock.patch.object(
                self.module.urllib.request, "urlopen", side_effect=urlopen
            ):
                result = provider.synthesize(
                    "おかえりなさい。",
                    str(output),
                    format="wav",
                )

            payload = json.loads(captured["request"].data)
            self.assertEqual(result, str(output))
            self.assertEqual(output.read_bytes(), wav)
            self.assertEqual(payload["input"], "おかえりなさい。")
            self.assertNotIn("voice", payload)
            self.assertNotIn("model", payload)
            self.assertNotIn("language", payload)

    def test_synthesize_forwards_explicit_voice_and_model(self) -> None:
        provider = self.module.Qwen3TTSProvider()
        captured = {}

        def urlopen(request, timeout):
            captured["payload"] = json.loads(request.data)
            return FakeResponse(b"RIFF-test-wave")

        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "speech.wav"
            with mock.patch.object(
                self.module.urllib.request, "urlopen", side_effect=urlopen
            ):
                provider.synthesize(
                    "hello",
                    str(output),
                    voice="wrong-voice",
                    model="wrong-model",
                    format="wav",
                )

        self.assertEqual(captured["payload"]["voice"], "wrong-voice")
        self.assertEqual(captured["payload"]["model"], "wrong-model")

    def test_atempo_filter_covers_hermes_speed_range(self) -> None:
        provider = self.module.Qwen3TTSProvider()

        self.assertEqual(provider._atempo_filter(0.25), "atempo=0.5,atempo=0.5")
        self.assertEqual(provider._atempo_filter(0.5), "atempo=0.5")
        self.assertEqual(provider._atempo_filter(1.2), "atempo=1.2")
        self.assertEqual(provider._atempo_filter(4.0), "atempo=2,atempo=2")

    def test_speed_normalization_rejects_non_finite_values(self) -> None:
        provider = self.module.Qwen3TTSProvider()

        with self.assertRaises(ValueError):
            provider._normalize_speed(float("inf"))
        with self.assertRaises(ValueError):
            provider._normalize_speed(float("nan"))
        self.assertEqual(provider._normalize_speed(0.1), 0.25)
        self.assertEqual(provider._normalize_speed(5.0), 4.0)


if __name__ == "__main__":
    unittest.main()
