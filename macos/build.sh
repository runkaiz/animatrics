#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export DEVELOPER_DIR="${DEVELOPER_DIR:-/Applications/Xcode.app/Contents/Developer}"
blender="${BLENDER_APP:-/Applications/Blender.app}"
test -x "$blender/Contents/MacOS/Blender" || { echo "Set BLENDER_APP to Blender.app" >&2; exit 1; }
app="${OUTPUT_DIR:-$PWD/output}/Animatrics.app"
contents="$app/Contents"
resources="$contents/Resources"
mkdir -p "$contents/MacOS" "$contents/Helpers" "$resources/base" "$resources/native"
xcrun swiftc -O -target "$(uname -m)-apple-macosx14.0" -sdk "$(xcrun --show-sdk-path)" \
    macos/*.swift -o "$contents/MacOS/Animatrics"
cp macos/Info.plist "$contents/"
version=$(plutil -extract version raw -o - package.json)
plutil -insert CFBundleShortVersionString -string "$version" "$contents/Info.plist"
cp base/{Animatrics-Base.blend,LICENSE.md} "$resources/base/"
cp ASSETS.md "$resources/"
cp native/{appearance,controls,editor,model,portable,spec}.py native/{cartographer,traveler,face-parts}.json macos/worker.py "$resources/native/"
rm -rf "$contents/Helpers/Blender.app"
ditto "$blender" "$contents/Helpers/Blender.app"
# Local Blender sessions can leave extra bytecode outside its signed manifest.
helper="$contents/Helpers/Blender.app"
while IFS= read -r line; do
    case "$line" in
        "file added: $helper/"*/__pycache__/*.pyc) rm -f "${line#file added: }" ;;
    esac
done < <(codesign --verify --verbose=2 "$helper" 2>&1)
codesign --verify --strict "$helper"
codesign --force --sign - "$app"
codesign --verify --deep --strict "$app"
echo "$app"
