#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
umask 077
app="$PWD/dist/Camera Takes.app"
mkdir -p "$app/Contents/MacOS" "$app/Contents/Resources"
cp "Camera Takes.command" takes.py panel.html "$app/Contents/Resources/"
chmod +x "$app/Contents/Resources/Camera Takes.command"
swiftc script/Launcher.swift -o "$app/Contents/MacOS/CameraTakes"
cat > "$app/Contents/Info.plist" <<'PLIST'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
<key>CFBundleIdentifier</key><string>local.cameratakes.launcher</string>
<key>CFBundleName</key><string>Camera Takes</string>
<key>CFBundleExecutable</key><string>CameraTakes</string>
<key>CFBundleIconFile</key><string>Camera.icns</string>
<key>CFBundlePackageType</key><string>APPL</string>
<key>CFBundleShortVersionString</key><string>1.0</string>
<key>CFBundleVersion</key><string>1</string>
<key>LSMinimumSystemVersion</key><string>14.0</string>
<key>NSHighResolutionCapable</key><true/>
</dict></plist>
PLIST
bash artwork/build.sh Camera "$app"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
echo "Camera Takes is ready in dist."
