#!/usr/bin/env bash
# Engine manager for the youtube-access plugin (yt-dlp for transcripts and downloads).
#
# The plugin runs plugins/social/youtube-access/bridge.py with the interpreter of an isolated venv
# under the machine-local ~/.hermes/local/yt-dlp/, built from the hash-locked
# engines/yt-dlp/requirements.lock. YouTube's player challenges are solved by Deno (Brewfile);
# merged video downloads need ffmpeg. The YouTube APIs are not this script's business: they
# are the google_youtube_* tools of google-tools.
#
#   install   build or refresh the venv from the lock (Python 3.12.11, uv)
#   status    engine version, Deno / ffmpeg (no request to YouTube)
set -euo pipefail

HERMES_DIR="$(cd "$(dirname "$0")/.." && pwd)"
LOCK="$HERMES_DIR/engines/yt-dlp/requirements.lock"
# Engine runtime root: machine-local, outside the repository (HERMES_LOCAL overrides).
HERMES_LOCAL="${HERMES_LOCAL:-$HOME/.hermes/local}"
VENV="$HERMES_LOCAL/yt-dlp/venv"
PYTHON_VERSION="3.12.11"

die() { echo "error: $*" >&2; exit 1; }

version() {
  "$VENV/bin/python" -c 'import importlib.metadata as m; print(m.version("yt-dlp"))'
}

case "${1:-}" in
  install)
    command -v uv >/dev/null 2>&1 || die "uv not found"
    [ -f "$LOCK" ] || die "missing $LOCK"
    if [ ! -x "$VENV/bin/python" ]; then
      UV_NO_CONFIG=1 uv venv "$VENV" --python "$PYTHON_VERSION" --managed-python
    fi
    [ "$("$VENV/bin/python" --version 2>&1)" = "Python $PYTHON_VERSION" ] \
      || die "unexpected Python in $VENV; remove it and run install again"
    UV_NO_CONFIG=1 uv pip sync --python "$VENV/bin/python" --require-hashes --strict "$LOCK"
    echo "installed yt-dlp $(version) in $VENV"
    command -v deno >/dev/null 2>&1 || echo "warning: deno not found; YouTube downloads need it (brew install deno)"
    command -v ffmpeg >/dev/null 2>&1 || echo "warning: ffmpeg not found; merged video downloads need it"
    ;;
  status)
    if [ -x "$VENV/bin/python" ]; then
      echo "engine:   yt-dlp $(version) ($VENV)"
    else
      echo "engine:   not installed (run: $0 install)"
    fi
    echo "deno:     $(command -v deno || echo missing)"
    echo "ffmpeg:   $(command -v ffmpeg || echo missing)"
    ;;
  *)
    sed -n '2,11p' "$0" | sed 's/^# \{0,1\}//'
    exit 2
    ;;
esac
