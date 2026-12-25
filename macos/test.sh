#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT
xcrun swiftc macos/Viewport.swift macos/tests/Camera.swift -o "$work/camera"
"$work/camera"
xcrun swiftc macos/{Engine,Inspector,Viewport}.swift macos/tests/Smoke.swift -o "$work/smoke"
ditto "${OUTPUT_DIR:-output}/Animatrics.app" "$work/Offline test.app"
cd "$work"
env -i HOME="$work" PATH=/usr/bin:/bin ./smoke "$work/Offline test.app"
codesign --verify --deep --strict "$work/Offline test.app"
