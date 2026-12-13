#!/bin/bash
# Rebuild the practice machine and the files in ../lab/.
# Only maintainers need this; people using the lab just open index.html.
# Needs: Docker, Node/npm, Python 3, curl.
set -euo pipefail
cd "$(dirname "$0")"
V86_VERSION=0.5.494
XTERM_VERSION=5.5.0
FIT_VERSION=0.10.0
ALPINE=3.25
W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT

echo "1/4 Building the Alpine Linux image (kernel + initrd)"
mkdir -p "$W/img"
docker run --rm --platform linux/386 -v "$W/img":/out -v "$PWD":/src:ro "alpine:$ALPINE" sh /src/rootfs.sh

echo "2/4 Fetching v86 $V86_VERSION and its BIOS files"
(cd "$W" && npm pack "v86@$V86_VERSION" --silent >/dev/null && mkdir v86 && tar -xzf v86-*.tgz -C v86)
mkdir -p "$W/bios"
for f in seabios.bin vgabios.bin; do
  curl -sfLo "$W/bios/$f" "https://raw.githubusercontent.com/copy/v86/master/bios/$f"
done

echo "3/4 Fetching xterm.js"
(cd "$W" && npm pack "@xterm/xterm@$XTERM_VERSION" "@xterm/addon-fit@$FIT_VERSION" --silent >/dev/null \
  && mkdir xt fit && tar -xzf xterm-xterm-*.tgz -C xt && tar -xzf xterm-addon-fit-*.tgz -C fit)
mkdir -p ../lab
cp "$W/xt/package/lib/xterm.js" "$W/xt/package/css/xterm.css" "$W/fit/package/lib/addon-fit.js" ../lab/
cp "$W/xt/package/LICENSE" ../lab/LICENSE-xterm.txt
cp "$W/fit/package/LICENSE" ../lab/LICENSE-xterm-addon-fit.txt

echo "4/4 Bundling"
python3 bundle.py "$W/v86/package" "$W/bios" "$W/img"
echo "Done. Open ../index.html to test."
