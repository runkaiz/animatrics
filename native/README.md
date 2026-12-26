# Editor guide

## Editing a character

Run `npm ci` and `npm start` from the repository root. The editor listens on [127.0.0.1:8766](http://127.0.0.1:8766/). Stop the server with Ctrl+C.

Blender opens the included `base/Animatrics-Base.blend` with embedded scripts disabled. Shape keys, constraints, drivers and the selectable surfaces are already in that file. In Blender, select **Animatric Controls** and open **Object Properties → Custom Properties** to edit the rig directly.

- Stature is in centimeters. The head ruler uses the chin and scalp. Front, side and back views keep the same scale when stature changes.
- Simple and Advanced share settings. Linked adjustments layer over individual values. Arrows show the input and resulting value. **Apply to individual sliders** commits those results and zeros the linked sliders.
- **SFW** hides both types of anatomical detail. Its second click restores your previous selection within the session. The individual switches work independently.
- **Eyes and brows → Lash wing** runs from a straight upper rim at −1 through the original lashes at 0 to a lifted fan at +1. Use **Lash weight** for a finer or heavier line. Existing characters open at 0.
- Facial identity and expression are independent. Changing the face keeps the current expression. Use **Neutral** to clear it.

![Cartographer with Lash wing at −1, 0 and +1 from left to right](../docs/images/lash-wing.png)

## Compose a face

Use **Face shape** on Mac or **Advanced → Face** in the browser. Start with a complete preset if desired, then choose individual features. Each button replaces only the sliders listed in [face-parts.json](face-parts.json). You can keep editing those sliders. Linked adjustments such as Facial structure still layer over the selections.

**Straight lid** flattens the top rim and brings the lower corners in. It leaves eye height at zero. The negative side of **Eye roundness** now follows this contour without deforming the iris or brows. Older files with negative roundness keep their values and render with the revised contour. **Lean** also tapers the outer cheek on wide jaws. Check the silhouette in profile before increasing jaw width or reducing eye height.

For automated creation, choose the proportions and styling separately. For example, keep the structure, cheeks and eyes fixed while comparing two brow and lash combinations.

```sh
blender -b --factory-startup -Y --python-exit-code 1 -P native/run.py -- \
  --face-part Long --face-part Lean --face-part "Straight lid" \
  --face-part Straight --face-part Fine --json-out first.json
blender -b --factory-startup -Y --python-exit-code 1 -P native/run.py -- \
  --preset first.json --face-part Arched --face-part Flared --json-out second.json
```

Parts apply in order after loading the file. The last selection in each group wins. Both outputs are standard character documents with explicit slider values. The body, colors and expression carry over from the input.

New editor characters and CLI runs without a preset start with **Follow body frame** off. Choosing a structure also turns it off. Older partial files that omit `link_face` retain the rig's linked default. When writing controls directly, include `"link_face": 0` to control `face_frame` independently of `masculinity`.

## Files

Use **Materials & export → Save JSON** to preserve controls, colors and ear visibility. **Controls JSON** saves only the sliders. Neutral character and expression JSON are also available separately in the Face tab.

All file outputs from Blender go to `.local/native/`. The editor shows the generated path. Save a Blender copy to continue editing the full rig. Blender copies retain hidden variants. To share only the visible surface, select it and export a GLB.

GLB includes the selected body, face, scalp, and optionally ears. It uses a 54-bone deformation skeleton with at most four weights per vertex. The 11 facial targets include positive and negative directions for the three signed expression controls. The Blender control rig, hidden variants and animation clips are excluded. Vertex colors and the embedded iris texture travel with the mesh. Lighting and edge shading depend on the receiving viewer.

The body detail selector offers full, medium and low resolution. Facial topology is preserved at all three levels. The report beside each GLB records its measurements, pose checks and actual triangle counts. Inspect the intended poses before production use.

## Verification

Run `npm test` to check the packaged surfaces, proportions, expressions and included GLB in Blender. With Chrome installed and the editor running, use `npm run test:editor` to check browser controls, Blender saves, and GLB export. The slider sweep writes `.local/native/checks/slider-check.csv`.

To verify another exported GLB, keep the matching report beside it and run the following from the repository root.

```sh
blender -b --factory-startup -Y --python-exit-code 1 -P native/reopen.py -- path/to/model.glb
```

## Maintaining the shared engine

- Edit shape keys, rig drivers and body surfaces in `base/Animatrics-Base.blend`. Both editors open it directly. Save the neutral character with hidden anatomy as the default.
- Put shared model behavior in `model.py`, control groups and expression presets in `controls.py`, and document validation in `spec.py`. The shared `editor.py` module loads the rig, assembles the control catalog, reads linked values and handles Blender copies. `portable.py` exports GLB.
- Keep HTTP and browser preview packing in `server.py`. The Mac adapter in `../macos/worker.py` handles private process messages and packs buffers for Metal. The Mac build copies the shared Python files and model into the bundle.

After editing the rig, regenerate the GLB and its report from the repository root, then verify the base files.

```sh
blender -b --factory-startup -Y --python-exit-code 1 -P native/run.py -- --glb base/Animatrics-Base.glb
npm test
```

After changing shared code or assets, rebuild the Mac app and restart the browser server with `npm start`. With the server running, run these checks in a second terminal.

```sh
./macos/build.sh
./macos/test.sh
npm run test:editor
python3 macos/tests/parity.py
```

The last check compares the control catalog and every preview vertex between the running browser server and the bundled Mac worker at minimum, neutral and maximum neck thickness on each body variant.
