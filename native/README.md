# Character editor and automation

## Build and export

Run commands from the repository root. The generator constructs the body and armature in memory using the source in `base/`. It refuses to run in an interactive Blender session or on an existing scene file.

```sh
npm ci
npm run studio
```

Open [the studio](http://127.0.0.1:8766/). The server listens on loopback only. For a headless build without starting the server or installing npm packages, use Blender directly.

```sh
mkdir -p .local/native
blender -b --factory-startup --python-exit-code 1 -P native/run.py -- \
  --preset native/traveler.json --save .local/native/Traveler.blend \
  --glb .local/native/Traveler.glb --lod 0
```

Omit `--preset` for the neutral base. Use a fresh output name for each build. When making multiple detail levels, use distinct GLB stems to keep their reports. The editor and agent always generate timestamped names. Each saved model gets a sibling `.report.json`. Blender copies embed the character document as a scene property. The local server also saves the input settings as JSON.

| Detail | Body | Face and ears |
| --- | --- | --- |
| 0 · Full | One subdivision step | Full resolution |
| 1 · Medium | Original cage | Full resolution |
| 2 · Low | Reduced cage with protected extremities | Full resolution |

The Blender copy keeps the body cage, editable subdivision modifier, shape keys, and rig. Shape keys labeled `.min` and `.max` are local endpoint edits from the baked shape. Rebuild from JSON to change bone lengths and joint placement. GLB includes rest transforms, skin weights with at most four influences, UVs, vertex colors, and morph targets. It excludes the source controls, preview shaders, outfits, hairstyles and animation clips. The cylindrical base UVs are a starting point for custom painting. The face uses separate eye and ink surfaces. The head and ears overlap the body as separate rigged meshes.

## Controls

- Stature is in centimeters. Head count uses chin to crown and ignores accessories. The two rulers share a fixed camera scale in full-body views.
- **Simple** and **Advanced** edit the same settings. **Linked controls** add offsets and clamp the combined value to the underlying range. Arrows show before and after. **Apply to individual sliders** bakes the offsets and clears the links.
- The smooth mannequin is the default. The optional Genitals and Nipples switches change external relief in the original surface. **SFW** clears both and restores the previous combination when clicked again. No hidden body alternatives are saved.
- Changing identity preserves the active expression. Use **Neutral** to clear all eight independent channels. Signed controls use separate positive and negative export targets. For example, a negative mouth curve uses `mouth_curve_negative` with the absolute value. Shapes are additive, so extreme combinations may need adjustment.
- **Materials & export** controls skin, iris, brow, lash and blush colors. Cel and Clay are available for inspection. GLB carries portable colors and a generated iris texture. Lighting, contour effects and wireframe are viewer dependent.
- [Compare both studies](http://127.0.0.1:8766/duo). The optional [drawing comparison](http://127.0.0.1:8766/traveler) requires the project owner’s local reference at `.local/traveler/reference.png`.

## Character document v1

```json
{
  "version": 1,
  "controls": {"height": 178, "heads": 5.9, "waist_fill": 0.22, "eye_tilt": 0.15},
  "appearance": {"skin": "#f4be97", "iris": "#276861", "finish": "cel"},
  "visibility": {"ears": true}
}
```

All three sections are optional. The editor accepts flat control JSON too. Missing fields use neutral defaults. Unknown keys and values outside the supported ranges are rejected. Earlier topology-specific documents may require removing obsolete fields. **Controls JSON** contains only slider values. **Save JSON** includes appearance and visibility. Neutral character and expression exports are independent control layers.

## CLI and MCP

With the studio running, use the Python 3 client from this repository. The client emits JSON. Errors go to stderr and return a nonzero exit code. The following commands use existing face settings as inputs.

```sh
python3 native/agent.py controls
python3 native/agent.py validate native/traveler.json
python3 native/agent.py measure native/traveler.json
python3 native/agent.py compare native/traveler.json --other native/cartographer.json
python3 native/agent.py inspect native/traveler.json
python3 native/agent.py export native/traveler.json --lod 1
python3 native/agent.py save native/traveler.json
```

Use `modify INPUT --patch PATCH` to merge a partial document and print the result. The patch must contain named sections such as `{"controls":{"height":180}}`. The inspection command takes five screenshots using Chrome and Playwright. All files remain local under `.local/native/`.

For an MCP stdio client, set the command to `python3` and the arguments to the absolute path of `native/agent.py` followed by `mcp`. The bridge supports the [2025-06-18 stdio transport](https://modelcontextprotocol.io/specification/2025-06-18/basic/transports) and exposes the eight CLI operations as tools. Pass the character object directly. Save, export and inspection tools write files to the local machine. The bridge accepts no arbitrary output paths. Use `--port` to connect to a different local studio instance.

## Tests

```sh
npm run base:test
# With the server running and Chrome installed
node native/slider-check.mjs
node native/workflow-review.mjs
node native/coverage-review.mjs
node native/rig-review.mjs
node native/duo-review.mjs
```

The geometry checks cover the body manifold, vertex weights, dimensions, self-intersections, isolated sliders, combined frame settings, expression reset, and six sample joint rotations. The slider test writes `.local/native/checks/slider-check.csv` with peak motion between minimum, midpoint and maximum. Motion alone does not prove the intended silhouette or rule out every unwanted interaction.

Rebuild the published base with `npm run base:build`. Validate another file with one of these commands, keeping its matching report alongside it.

```sh
blender -b path/to/model.blend --python-exit-code 1 -P native/reopen.py
blender -b --factory-startup --python-exit-code 1 -P native/reopen.py -- path/to/model.glb
```
