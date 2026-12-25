# Editor guide

## Editing a character

Run `npm ci` and `npm start` from the repository root. The editor listens on [127.0.0.1:8766](http://127.0.0.1:8766/). Stop the server with Ctrl+C.

Blender opens the included `base/Animatrics-Base.blend` with embedded scripts disabled. Shape keys, constraints, drivers and the selectable surfaces are already in that file. In Blender, select **Animatric Controls** and open **Object Properties → Custom Properties** to edit the rig directly.

- Stature is in centimeters. The head ruler uses the chin and scalp. Front, side and back views keep the same scale when stature changes.
- Simple and Advanced share settings. Linked adjustments layer over individual values. Arrows show the input and resulting value. **Apply to individual sliders** commits those results and zeros the linked sliders.
- **SFW** hides both types of anatomical detail. Its second click restores your previous selection within the session. The individual switches work independently.
- Facial identity and expression are independent. Changing the face keeps the current expression. Use **Neutral** to clear it.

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
