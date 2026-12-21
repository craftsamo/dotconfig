"""plugin_audience — the skills a plugin registers for one agent, asked in a process of its own.

``team_skills.py`` must know which of a plugin's skills reach an agent, and only the plugin's own
``register_skills(ctx, profile)`` says (its ``SKILLS`` table and the owner setting). That is plugin code, so
the validator never runs it: it starts this script with the interpreter it runs on, with bytecode off, a
working directory outside the tree and a minimal environment (``HOME`` and ``HERMES_HOME`` are fresh
temporary directories, removed afterwards), and reads the answer. The plugin is imported as the runtime
imports a directory plugin (see ``NAMESPACE``). Writes beside the plugin's own source, which is tracked
code, are not prevented.

    plugin_audience.py PLUGIN_DIR PLUGIN_ID AGENT SETTINGS_JSON

``PLUGIN_ID`` is the key of ``plugins.entries`` (``<group>/<name>``) and ``SETTINGS_JSON`` that entry's
``settings``, which the plugin reads through ``ctx.get_config``. One JSON object goes to stdout:
``{"skills": [names]}``, or ``{"error": why}`` when the plugin does not load, has no ``register_skills`` or
fails in it. Whatever the plugin prints goes to stderr. Where no Hermes runtime provides
``agent.skill_utils.parse_frontmatter``, which ``register_skills`` imports, a stand-in is installed.
"""

from __future__ import annotations

import importlib.util
import json
import sys
import types
from pathlib import Path
from typing import Any

ARGUMENT_COUNT = 4
# The package a directory plugin is imported under, as the runtime does (hermes_cli/plugins_loader.py,
# ``_load_directory_module``): ``hermes_plugins.<key with "/" as "__" and "-" as "_">``, a package whose
# search path is the plugin's directory, so its relative imports resolve.
NAMESPACE = "hermes_plugins"


class _Context:
    """What a plugin's ``register_skills`` reads of the runtime's context, and the skills it registers."""

    def __init__(self, plugin_id: str, profile: str, settings: dict[str, Any]) -> None:
        self.plugin_id = plugin_id
        self.profile_name = profile
        self._settings = settings
        self.skills: dict[str, Path] = {}

    def get_config(self, key: str, default: Any = None) -> Any:
        return self._settings.get(key, default)

    def register_skill(self, name: str, path: Path, description: str = "", frontmatter: Any = None) -> None:
        self.skills[name] = path


def _install_runtime_stand_in() -> None:
    try:
        import agent.skill_utils  # noqa: F401
        return
    except ImportError:
        pass
    path = Path(__file__).resolve().parent / "skill_files.py"
    spec = importlib.util.spec_from_file_location("hermes_skill_files", path)
    skill_files = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(skill_files)
    package = types.ModuleType("agent")
    package.__path__ = []
    utils = types.ModuleType("agent.skill_utils")
    utils.parse_frontmatter = lambda text: (skill_files.parse_frontmatter(text), "")
    package.skill_utils = utils
    sys.modules.update({"agent": package, "agent.skill_utils": utils})


def audience(plugin_dir: Path, plugin_id: str, agent: str, settings: dict[str, Any]) -> dict[str, Any]:
    """``{"skills": [...]}`` for what the plugin registers for ``agent``, or ``{"error": why}``."""
    plugin = plugin_dir.name
    init = plugin_dir / "__init__.py"
    if not init.is_file():
        return {"error": f"the plugin {plugin} has no __init__.py"}
    _install_runtime_stand_in()
    module_name = f"{NAMESPACE}.{plugin_id.replace('/', '__').replace('-', '_')}"
    if NAMESPACE not in sys.modules:
        namespace = types.ModuleType(NAMESPACE)
        namespace.__path__ = []
        namespace.__package__ = NAMESPACE
        sys.modules[NAMESPACE] = namespace
    spec = importlib.util.spec_from_file_location(module_name, init, submodule_search_locations=[str(plugin_dir)])
    module = importlib.util.module_from_spec(spec)
    module.__package__ = module_name
    module.__path__ = [str(plugin_dir)]
    sys.modules[module_name] = module
    try:
        spec.loader.exec_module(module)
    except Exception as exc:  # noqa: BLE001 - any failure of the plugin's own import is the finding
        return {"error": f"the plugin {plugin} does not load ({type(exc).__name__}: {exc})"}
    register = getattr(module, "register_skills", None)
    if register is None:
        return {"error": f"the plugin {plugin} has no register_skills"}
    context = _Context(plugin_id, agent, settings)
    try:
        register(context, agent)
    except Exception as exc:  # noqa: BLE001
        return {"error": f"the plugin {plugin} fails to register its skills ({type(exc).__name__}: {exc})"}
    return {"skills": sorted(context.skills)}


def main(argv: list[str]) -> int:
    if len(argv) != ARGUMENT_COUNT + 1:
        print(__doc__, file=sys.stderr)
        return 2
    plugin_dir, plugin_id, agent, settings_json = argv[1:]
    settings = json.loads(settings_json)
    answer_stream = sys.stdout
    sys.stdout = sys.stderr
    answer = audience(Path(plugin_dir), plugin_id, agent, settings if isinstance(settings, dict) else {})
    answer_stream.write(json.dumps(answer) + "\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
