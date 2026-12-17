from __future__ import annotations

import contextlib
import importlib.abc
import importlib.machinery
import importlib.util
import os
import sys
import types
import unittest
from pathlib import Path
from typing import Dict
from unittest import mock


PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("stt_fallback", PLUGIN)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class KeyAvailabilityTest(unittest.TestCase):
    """Availability must read keys where the built-in transcribers read them (the profile's
    secret scope under a multiplexed gateway), not only the process environment."""

    def test_scoped_key_absent_from_process_env_still_counts(self) -> None:
        def resolver(env_var: str, provider_id: str) -> str:
            return "scoped-key" if (env_var, provider_id) == ("GROQ_API_KEY", "groq") else ""

        with mock.patch.dict(os.environ, {}, clear=False), \
                mock.patch("tools.tool_backend_helpers.resolve_provider_secret", side_effect=resolver), \
                mock.patch.object(MODULE._tt(), "_HAS_OPENAI", True):
            os.environ.pop("GROQ_API_KEY", None)
            os.environ.pop("ELEVENLABS_API_KEY", None)
            provider = MODULE.FallbackSTTProvider()
            self.assertTrue(provider._available("groq"))
            self.assertFalse(provider._available("elevenlabs"))


class XaiCredentialResolverTest(unittest.TestCase):
    """xAI availability must read whichever module the runtime keeps the credential
    resolver in; a missing module must read as unavailable, never raise."""

    @staticmethod
    def _resolver_module(name: str, api_key: str) -> types.ModuleType:
        module = types.ModuleType(name)
        module.resolve_xai_http_credentials = lambda: {"api_key": api_key}
        return module

    def test_current_runtime_resolver_is_preferred(self) -> None:
        modules = {
            "hermes_cli.auth_xai": self._resolver_module("hermes_cli.auth_xai", "key"),
            "tools.xai_http": self._resolver_module("tools.xai_http", ""),
        }
        with mock.patch.dict(sys.modules, modules):
            self.assertTrue(MODULE.FallbackSTTProvider()._available("xai"))

    def test_older_runtime_resolver_is_the_fallback(self) -> None:
        without_resolver = types.ModuleType("hermes_cli.auth_xai")
        modules = {
            "hermes_cli.auth_xai": without_resolver,
            "tools.xai_http": self._resolver_module("tools.xai_http", "key"),
        }
        with mock.patch.dict(sys.modules, modules):
            self.assertTrue(MODULE.FallbackSTTProvider()._available("xai"))

    def test_resolver_without_key_is_unavailable(self) -> None:
        modules = {"hermes_cli.auth_xai": self._resolver_module("hermes_cli.auth_xai", "")}
        with mock.patch.dict(sys.modules, modules):
            self.assertFalse(MODULE.FallbackSTTProvider()._available("xai"))


class _FailingFinder(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Serves ``name`` as a module whose own import raises ``error``, as a broken dependency
    of the current module would (the module is found; running it fails)."""

    def __init__(self, name: str, error: ImportError) -> None:
        self.name, self.error = name, error

    def find_spec(self, fullname, path=None, target=None):
        if fullname == self.name:
            return importlib.machinery.ModuleSpec(fullname, self)
        return None

    def create_module(self, spec):
        return None

    def exec_module(self, module) -> None:
        raise self.error


@contextlib.contextmanager
def _current_module_fails(name: str, error: ImportError, stubs: Dict[str, types.ModuleType]):
    """``import name`` finds the module and fails inside it; ``stubs`` are the other modules the
    test needs in ``sys.modules`` (the package above it, the older module)."""
    finder = _FailingFinder(name, error)
    with mock.patch.dict(sys.modules, stubs):
        sys.modules.pop(name, None)
        sys.meta_path.insert(0, finder)
        try:
            yield
        finally:
            sys.meta_path.remove(finder)


def _package(name: str) -> types.ModuleType:
    package = types.ModuleType(name)
    package.__path__ = []
    return package


def _drop_package(name: str) -> None:
    """Forget ``name`` and everything under it, and make it unimportable."""
    for key in [k for k in sys.modules if k == name or k.startswith(name + ".")]:
        del sys.modules[key]
    sys.modules[name] = None


class CurrentModuleImportTest(unittest.TestCase):
    """The older location is used only where the current module (or its package) is absent, or
    lacks the moved name; an import failing inside the current module is never read as
    "an older runtime"."""

    TRANSCRIBER = "speech.transcription.transcriber"

    def _parents(self) -> Dict[str, types.ModuleType]:
        return {"speech": _package("speech"), "speech.transcription": _package("speech.transcription")}

    @staticmethod
    def _legacy_xai() -> types.ModuleType:
        legacy = types.ModuleType("tools.xai_http")
        legacy.resolve_xai_http_credentials = lambda: {"api_key": "legacy"}
        return legacy

    def test_absent_current_module_falls_back_to_the_older_one(self) -> None:
        legacy = types.ModuleType("tools.transcription_tools")
        with mock.patch.dict(sys.modules, {self.TRANSCRIBER: None, "tools.transcription_tools": legacy}):
            self.assertIs(MODULE._tt(), legacy)

    def test_absent_package_falls_back_to_the_older_module(self) -> None:
        legacy = types.ModuleType("tools.transcription_tools")
        with mock.patch.dict(sys.modules, {"tools.transcription_tools": legacy}):
            _drop_package("speech")
            self.assertIs(MODULE._tt(), legacy)

    def test_import_error_inside_the_current_module_is_not_swallowed(self) -> None:
        stubs = {**self._parents(), "tools.transcription_tools": types.ModuleType("tools.transcription_tools")}
        with _current_module_fails(self.TRANSCRIBER, ImportError("cannot import name 'x'"), stubs):
            with self.assertRaisesRegex(ImportError, "cannot import name 'x'"):
                MODULE._tt()

    def test_missing_dependency_of_the_current_module_is_not_swallowed(self) -> None:
        stubs = {**self._parents(), "tools.transcription_tools": types.ModuleType("tools.transcription_tools")}
        error = ModuleNotFoundError("No module named 'some_dep'", name="some_dep")
        with _current_module_fails(self.TRANSCRIBER, error, stubs):
            with self.assertRaises(ModuleNotFoundError) as caught:
                MODULE._tt()
        self.assertEqual(caught.exception.name, "some_dep")

    def test_xai_import_error_inside_the_current_module_is_not_swallowed(self) -> None:
        with _current_module_fails("hermes_cli.auth_xai", ImportError("broken inside"),
                                   {"tools.xai_http": self._legacy_xai()}):
            with self.assertRaisesRegex(ImportError, "broken inside"):
                MODULE._resolve_xai_credentials()

    def test_xai_absent_current_module_falls_back_to_the_older_resolver(self) -> None:
        with mock.patch.dict(sys.modules, {"hermes_cli.auth_xai": None, "tools.xai_http": self._legacy_xai()}):
            self.assertEqual(MODULE._resolve_xai_credentials(), {"api_key": "legacy"})


class OpenaiAudioProbeTest(unittest.TestCase):
    """The OpenAI tier reads the runtime's boolean probe, or its reason helper when the
    probe is gone."""

    def _tt(self, **attrs) -> types.SimpleNamespace:
        return types.SimpleNamespace(_HAS_OPENAI=True, **attrs)

    def test_boolean_probe_wins(self) -> None:
        self.assertTrue(MODULE._has_openai_audio(self._tt(_has_openai_audio_backend=lambda: True)))
        self.assertFalse(MODULE._has_openai_audio(self._tt(_has_openai_audio_backend=lambda: False)))

    def test_reason_helper_is_the_fallback(self) -> None:
        self.assertTrue(MODULE._has_openai_audio(self._tt(_openai_audio_unavailable_reason=lambda: None)))
        self.assertFalse(MODULE._has_openai_audio(self._tt(_openai_audio_unavailable_reason=lambda: "no key")))

    def test_neither_is_unavailable(self) -> None:
        self.assertFalse(MODULE._has_openai_audio(self._tt()))


if __name__ == "__main__":
    unittest.main()
