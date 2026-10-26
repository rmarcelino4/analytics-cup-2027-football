#!/usr/bin/env bash
# Refresh the vendored copy of the movesync package (so this repository contains
# all code needed to reproduce the entry). Development happens in the movesync
# repository; this copies a tagged snapshot into vendor/movesync.
# Usage: scripts/vendor_movesync.sh [path-to-movesync-checkout]
set -e
cd "$(dirname "$0")/.."
SRC=${1:-../movesync}
rm -rf vendor/movesync && mkdir -p vendor/movesync
cp -R "$SRC/src" "$SRC/tests" "$SRC/pyproject.toml" "$SRC/LICENSE.md" "$SRC/README.md" "$SRC/CITATION.cff" vendor/movesync/
find vendor/movesync -name "__pycache__" -prune -exec rm -rf {} + 2>/dev/null; find vendor/movesync -name "._*" -delete 2>/dev/null
(cd "$SRC" && git describe --tags --always) > vendor/movesync/VERSION
echo "vendored movesync $(cat vendor/movesync/VERSION) into vendor/movesync"
