"""A stand-in for the keystow CLI that the shell-script tests put in front of the scripts.

It answers the three subcommands the scripts use (`ls <folder> --exposure inject`, `show <name>`,
`run VAR=NAME... -- <command>`) from a fixture directory, logs the arguments of every call and fails
with a chosen status. No test starts the real keystow, which reads the Keychain.
"""

from __future__ import annotations

from pathlib import Path

#: The variables keystow-env.sh keeps for itself, none of which may reach the command it starts.
WORKING_VARIABLES = frozenset({
    "KEYSTOW", "ITEMS", "HAVE_ITEMS", "MERGED", "SORTED", "REVERSED", "NL", "WHO", "VERB", "PROFILE", "listing",
    "found", "assignment", "candidate", "status"})

_SCRIPT = r"""#!/bin/sh
STUB="@ROOT@"
printf '%s' "$*" | tr '\n' ' ' >> "$STUB/log"
echo >> "$STUB/log"
key() { printf '%s' "$1" | tr '/' '%'; }
verb=${1:-}
[ $# -eq 0 ] || shift
status_file="$STUB/status/$verb"
if [ "$verb" = ls ] && [ -f "$STUB/status/ls%$(key "${1:-}")" ]; then
  exit "$(cat "$STUB/status/ls%$(key "$1")")"
fi
if [ -f "$status_file" ]; then
  exit "$(cat "$status_file")"
fi
case "$verb" in
  ls)
    [ "${2:-}" = --exposure ] && [ "${3:-}" = inject ] && [ $# -eq 3 ] || exit 64
    [ ! -f "$STUB/ls/$(key "$1")" ] || cat "$STUB/ls/$(key "$1")"
    exit 0
    ;;
  show)
    [ -f "$STUB/value/$(key "${1:-}")" ] && exit 0
    exit 4
    ;;
  run)
    while [ $# -gt 0 ] && [ "$1" != -- ]; do
      name=${1#*=}
      [ -f "$STUB/value/$(key "$name")" ] || exit 125
      value=$(cat "$STUB/value/$(key "$name")"; printf x)
      export "${1%%=*}=${value%x}"
      shift
    done
    [ $# -ge 2 ] || exit 64
    shift
    exec "$@"
    ;;
esac
exit 64
"""


class KeystowStub:
    """A fixture store plus the executable `keystow` in front of it."""

    def __init__(self, root: Path) -> None:
        self.root = root
        for sub in ("bin", "ls", "value", "status"):
            (root / sub).mkdir(parents=True, exist_ok=True)
        self.executable = root / "bin" / "keystow"
        self.executable.write_text(_SCRIPT.replace("@ROOT@", str(root)), encoding="utf-8")
        self.executable.chmod(0o755)
        self._listing: dict[str, list[str]] = {}

    @staticmethod
    def _key(text: str) -> str:
        return text.replace("/", "%")

    def add(self, name: str, value: str | None = None, *, inject: bool = True) -> None:
        """Store an item; an `inject` item is listed in every folder above it, as keystow lists recursively."""
        stored = value if value is not None else f"value-of-{name}"
        (self.root / "value" / self._key(name)).write_bytes(stored.encode())
        if not inject:
            return
        parts = name.split("/")
        for depth in range(1, len(parts)):
            folder = "/".join(parts[:depth]) + "/"
            self._listing.setdefault(folder, []).append(name)
            (self.root / "ls" / self._key(folder)).write_text("".join(f"{n}\n" for n in sorted(self._listing[folder])))

    def fail(self, verb: str, status: int, folder: str | None = None) -> None:
        """Make `verb` (for `ls`, only `folder` when given) exit with `status` after logging the call."""
        target = f"{verb}%{self._key(folder)}" if folder else verb
        (self.root / "status" / target).write_text(str(status))

    def calls(self) -> list[str]:
        """The arguments of every call, one string each (a newline inside an argument reads as a space)."""
        log = self.root / "log"
        return log.read_text(encoding="utf-8").splitlines() if log.exists() else []

    def env(self, **extra: str) -> dict[str, str]:
        """A minimal environment in which `keystow` is this stand-in, by KEYSTOW_CLI and by PATH."""
        return {"PATH": f"{self.executable.parent}:/usr/bin:/bin", "KEYSTOW_CLI": str(self.executable),
                "HOME": str(self.root), **extra}


def listings(*folders: str) -> list[str]:
    """The calls `calls()` holds when the scripts list exactly these folders, in this order."""
    return [f"ls {folder} --exposure inject" for folder in folders]


def hermes_unquote(line: str) -> tuple[str, str]:
    """Read one `NAME=VALUE` line as Hermes does: strip the value, then one pair of matching quotes."""
    name, _, value = line.partition("=")
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        value = value[1:-1]
    return name, value
