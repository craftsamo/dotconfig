from __future__ import annotations

import importlib.util
import unittest
from pathlib import Path
from typing import Any, Dict, List
from unittest import mock


PLUGIN = Path(__file__).resolve().parents[1] / "__init__.py"
SPEC = importlib.util.spec_from_file_location("image_fallback", PLUGIN)
assert SPEC and SPEC.loader
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class StubProvider(MODULE.ImageGenProvider):
    """A chain member that records what it was asked to generate."""

    def __init__(
        self,
        name: str,
        *,
        available: bool = True,
        caps: Dict[str, Any] | None = None,
        result: Dict[str, Any] | None = None,
    ) -> None:
        self._name = name
        self._available = available
        self._caps = caps
        self._result = result or {"success": True, "image": f"{name}.png"}
        self.calls: List[Dict[str, Any]] = []

    @property
    def name(self) -> str:
        return self._name

    @property
    def display_name(self) -> str:
        return self._name

    def is_available(self) -> bool:
        return self._available

    def capabilities(self) -> Dict[str, Any]:
        if self._caps is None:
            return super().capabilities()
        return dict(self._caps)

    def generate(self, prompt: str, aspect_ratio: str = "square", **kwargs: Any) -> Dict[str, Any]:
        self.calls.append({"prompt": prompt, "aspect_ratio": aspect_ratio, **kwargs})
        return dict(self._result)


def _chain(*members: StubProvider, name: str = "test-chain") -> MODULE.ChainProvider:
    registry = {m.name: m for m in members}
    chain = MODULE.ChainProvider(name, [m.name for m in members])
    patcher = mock.patch.object(MODULE.image_gen_registry, "get_provider", registry.get)
    patcher.start()
    chain._patcher = patcher  # type: ignore[attr-defined]
    return chain


class RegistrationTest(unittest.TestCase):
    def test_the_subscription_chains_keep_their_order_and_hold_no_fal(self) -> None:
        ctx = mock.Mock()
        MODULE.register(ctx)
        providers = [call.args[0] for call in ctx.register_image_gen_provider.call_args_list]
        chains = {provider.name: provider._chain for provider in providers}
        self.assertEqual(["openai-codex", "xai"], chains["img-codex-xai"])
        self.assertEqual(["xai", "openai-codex"], chains["img-xai-codex"])
        for name in ("img-codex-xai", "img-xai-codex"):
            self.assertNotIn("fal", chains[name])


class CapabilitiesTest(unittest.TestCase):
    """The chain advertises the surface of the member that will serve the call."""

    def tearDown(self) -> None:
        mock.patch.stopall()

    def test_first_available_member_is_reported(self) -> None:
        codex = StubProvider("codex", available=False,
                             caps={"modalities": ["text", "image"], "max_reference_images": 9})
        xai = StubProvider("xai", caps={"modalities": ["text", "image"], "max_reference_images": 2})
        chain = _chain(codex, xai)
        self.assertEqual({"modalities": ["text", "image"], "max_reference_images": 2},
                         chain.capabilities())

    def test_no_available_member_is_text_only(self) -> None:
        chain = _chain(StubProvider("codex", available=False,
                                    caps={"modalities": ["text", "image"]}))
        self.assertEqual({"modalities": ["text"], "max_reference_images": 0},
                         chain.capabilities())

    def test_member_without_declaration_stays_text_only(self) -> None:
        chain = _chain(StubProvider("legacy"))
        self.assertEqual(["text"], chain.capabilities()["modalities"])


class ImageRoutingTest(unittest.TestCase):
    """A call carrying images never lands on a member that would drop them."""

    def tearDown(self) -> None:
        mock.patch.stopall()

    def test_text_only_member_is_skipped_for_reference_calls(self) -> None:
        text_only = StubProvider("fal", caps={"modalities": ["text"], "max_reference_images": 0})
        editor = StubProvider("xai", caps={"modalities": ["text", "image"], "max_reference_images": 2})
        chain = _chain(text_only, editor)
        result = chain.generate("a shiba", reference_image_urls=["/tmp/anchor.png"])
        self.assertTrue(result["success"])
        self.assertEqual([], text_only.calls)
        self.assertEqual(["/tmp/anchor.png"], editor.calls[0]["reference_image_urls"])

    def test_text_only_member_still_serves_plain_prompts(self) -> None:
        text_only = StubProvider("fal", caps={"modalities": ["text"]})
        chain = _chain(text_only)
        self.assertTrue(chain.generate("a shiba")["success"])
        self.assertEqual(1, len(text_only.calls))

    def test_references_are_trimmed_to_the_member_cap(self) -> None:
        editor = StubProvider("xai", caps={"modalities": ["text", "image"], "max_reference_images": 2})
        chain = _chain(editor)
        chain.generate("a shiba", reference_image_urls=["a", "b", "c"])
        self.assertEqual(["a", "b"], editor.calls[0]["reference_image_urls"])

    def test_all_members_text_only_reports_failure(self) -> None:
        chain = _chain(StubProvider("fal", caps={"modalities": ["text"]}))
        result = chain.generate("a shiba", image_url="/tmp/src.png")
        self.assertFalse(result["success"])
        self.assertIn("text-only", result["error"])

    def test_failed_editor_falls_through_to_next_editor(self) -> None:
        broken = StubProvider("codex", caps={"modalities": ["text", "image"], "max_reference_images": 9},
                              result={"success": False, "error": "quota"})
        editor = StubProvider("xai", caps={"modalities": ["text", "image"], "max_reference_images": 2})
        chain = _chain(broken, editor)
        result = chain.generate("a shiba", image_url="/tmp/src.png")
        self.assertEqual("xai.png", result["image"])
        self.assertEqual("/tmp/src.png", editor.calls[0]["image_url"])


class ShapeTest(unittest.TestCase):
    """A backend that ignores the shape sent with a request follows the one the words ask for."""

    def tearDown(self) -> None:
        mock.patch.stopall()

    def asked(self, **kwargs: Any) -> str:
        member = StubProvider("codex", caps={"modalities": ["text", "image"], "max_reference_images": 9})
        _chain(member).generate("a shiba ", **kwargs)
        return member.calls[0]["prompt"]

    def test_the_shape_is_said_at_the_end_of_the_prompt(self) -> None:
        for shape, words in (("landscape", "A wide picture, 16:9."), ("portrait", "A tall picture, 9:16."),
                             ("square", "A square picture, 1:1."), ("no such shape", "A wide picture, 16:9.")):
            with self.subTest(shape):
                self.assertEqual(f"a shiba\n\n{words}", self.asked(aspect_ratio=shape))

    def test_every_shape_of_the_tool_has_its_words(self) -> None:
        from agent.image_gen_provider import VALID_ASPECT_RATIOS
        self.assertEqual(set(VALID_ASPECT_RATIOS), set(MODULE._SHAPES))

    def test_reference_pictures_do_not_settle_the_shape(self) -> None:
        asked = self.asked(aspect_ratio="portrait", reference_image_urls=["/tmp/anchor.png"])
        self.assertTrue(asked.endswith("A tall picture, 9:16."))

    def test_an_edit_keeps_the_shape_of_its_picture(self) -> None:
        self.assertEqual("a shiba ", self.asked(aspect_ratio="portrait", image_url="/tmp/src.png"))


class BillingTest(unittest.TestCase):
    """xAI falls back to an API key, which bills a picture, where its subscription has no login."""

    def tearDown(self) -> None:
        mock.patch.stopall()

    def served_by(self, chain: str, paid_by: str | None) -> str:
        """The member that draws, with xAI's credentials coming from ``paid_by`` (None: they cannot be told)."""
        resolve = mock.Mock(return_value={"provider": paid_by})
        if paid_by is None:
            resolve.side_effect = RuntimeError("no store")
        mock.patch("hermes_cli.auth_xai.resolve_xai_http_credentials", resolve).start()
        return _chain(StubProvider("xai"), StubProvider("openai-codex"), name=chain).generate("a shiba")["image"]

    def test_the_subscription_chains_draw_with_xai_on_its_subscription_alone(self) -> None:
        for chain in ("img-xai-codex", "img-codex-xai"):
            for paid_by, member in (("xai-oauth", "xai"), ("xai", "openai-codex"), (None, "openai-codex")):
                with self.subTest(chain=chain, paid_by=paid_by):
                    self.assertEqual(f"{member}.png", self.served_by(chain, paid_by))

    def test_a_chain_that_ends_in_a_paid_service_takes_the_key(self) -> None:
        self.assertEqual("xai.png", self.served_by("img-xai-codex-fal", "xai"))


class LogTest(unittest.TestCase):
    """Why a member gave no picture is on record, since the answer names only the one that did."""

    def tearDown(self) -> None:
        mock.patch.stopall()

    def test_a_failure_is_logged_with_its_reason(self) -> None:
        broken = StubProvider("codex", result={"success": False, "error": "quota is spent"})
        with self.assertLogs(MODULE.logger, "WARNING") as logged:
            self.assertTrue(_chain(broken, StubProvider("xai")).generate("a shiba")["success"])
        self.assertIn("codex gave no picture: quota is spent", logged.output[0])


if __name__ == "__main__":
    unittest.main()
