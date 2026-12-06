#!/bin/sh
# Install the pinned mermaid renderer into a cache folder outside the skill.
# Exact versions and checksums come from tools/mermaid/package-lock.json, and no package
# install script runs. Figures are drawn with the Chrome already on this machine.
# Run it only when the person asks: it downloads third-party code.
set -eu
here=$(cd "$(dirname "$0")/.." && pwd)
dir=${VH_MERMAID_DIR:-${XDG_CACHE_HOME:-$HOME/.cache}/vault-html/mermaid}
mkdir -p "$dir"
cp "$here/tools/mermaid/package.json" "$here/tools/mermaid/package-lock.json" "$dir/"
cd "$dir"
PUPPETEER_SKIP_DOWNLOAD=1 npm ci --ignore-scripts --no-audit --no-fund
echo "installed in $dir"
