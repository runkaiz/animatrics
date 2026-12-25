# Changelog

## [0.20.0](https://github.com/runkaiz/animatrics/tree/v0.20.0) · 2026-12-24

- Moved the neck correction into the shared Blender asset and regenerated the GLB. Browser and Blender users now get the same neck shape as the Mac editor.
- Shared control groups, face presets and linked adjustments between editors. Added checks for differences between the two previews and the packaged models.

## [0.19.0](https://github.com/runkaiz/animatrics/tree/v0.19.0) · 2026-12-24

First tagged release.

- Added a self-contained macOS editor with SwiftUI controls, a Metal-backed SceneKit viewport, and an offline Blender runtime.
- Added a sidebar for all 104 rig controls, face and expression presets, material editing, model checks, and JSON, GLB, and Blender file support.
- Added left-drag orbit, right-drag pan, and pointer-centered scroll zoom.
- Smoothed the nape and extended neck thickness adjustments up to the jaw in the Mac editor and its exports. Existing settings above the minimum now produce a fuller neck on Mac.
