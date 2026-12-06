#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
stage=$(mktemp -d)
trap 'rm -rf "$stage"' EXIT

fetch() {
  local url=$1 digest=$2 member=$3 name=$4
  curl --fail --location --retry 3 "$url" -o "$stage/archive"
  echo "$digest  $stage/archive" | sha256sum --check
  tar -xOf "$stage/archive" "$member" > "$stage/$name"
  chmod 755 "$stage/$name"
}

fetch https://github.com/navidrome/navidrome/releases/download/v0.65.0/navidrome_0.65.0_linux_amd64.tar.gz \
  27a0509daa301c42a8e2b72acbec5152ac549b53f34f882eb48354c68ee7a3e8 navidrome navidrome
fetch https://github.com/FFmpeg-Builds/FFmpeg-Builds/releases/download/autobuild-2026-12-05-12-43/ffmpeg-N-129547-gf9808ae2ce-linux64-lgpl.tar.xz \
  c80a8350012949f4cda7afed4cd7c37f967adc17fb840f4973c4c6d86ee4efa2 ffmpeg-N-129547-gf9808ae2ce-linux64-lgpl/bin/ffmpeg ffmpeg
mkdir -p runtime
install -m755 "$stage/navidrome" "$stage/ffmpeg" runtime/
