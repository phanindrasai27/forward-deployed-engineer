#!/usr/bin/env bash
# One entry point. It resolves its own directory, so the operator can call it
# from anywhere, which is the first thing that breaks at 2am.
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
exec python3 "$here/pipeline.py" "$@"
