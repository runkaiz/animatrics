# Animatrics

Animatrics is a local editor for a rigged, stylized character. The finished character ships in the repository. Open it directly in Blender or use the browser to adjust proportions, facial identity, and expression.

![The Traveler in front and profile views and the Cartographer seen from the front](docs/images/characters.png)

## Get the model

| Download | Contents |
| --- | --- |
| [Blender model](https://github.com/runkaiz/animatrics/raw/refs/heads/main/base/Animatrics-Base.blend) | Editable character, authoring rig, shape keys, and packaged body variants |
| [GLB model](https://github.com/runkaiz/animatrics/raw/refs/heads/main/base/Animatrics-Base.glb) | Smooth mannequin with a 54-bone deformation rig and 11 facial morph targets |
| [Export report](base/Animatrics-Base.report.json) | Measurements, hierarchy, triangle counts, and pose checks |

The default character stands 170 cm tall at 5.75 heads. The Blender file includes optional adult anatomical details, hidden by default. The GLB contains only the selected body surface and visible head parts.

The model and rig are an adaptation of Lucielle V1.2, distributed under [CC BY 4.0](base/LICENSE.md). See [credits and changes](ASSETS.md).

## Run the editor

Install Node.js 20 or newer and Blender with the `blender` command on your path. Tested with Blender 5.3.1.

```sh
git clone https://github.com/runkaiz/animatrics.git
cd animatrics
npm ci
npm start
```

Open [the editor](http://127.0.0.1:8766/). Blender loads the packaged character directly. No additional model downloads or build step are required.

- **Simple** groups controls by body part. **Advanced** exposes the body, [skeleton](http://127.0.0.1:8766/#skeleton), and [face](http://127.0.0.1:8766/#face) controls.
- **Neutral** clears the expression while keeping the current face.
- **Materials & export** saves and loads character settings, checks the current model, and exports GLB.
- **Save Blender copy** preserves the editable rig and all body variants.

![The same face in neutral, smile, concern, surprise and blink](docs/images/expressions.png)

See the [editor guide](native/README.md) for the file formats and verification commands.
