# Animatrics

Animatrics is a local editor for a rigged, stylized character. The finished character ships in the repository. Open it directly in Blender or use the Mac or browser editor to adjust proportions, facial identity, and expression.

![The Traveler in front and profile views and the Cartographer seen from the front](docs/images/characters.png)

## Get the model

| Download | Contents |
| --- | --- |
| [Blender model](https://github.com/runkaiz/animatrics/raw/refs/heads/main/base/Animatrics-Base.blend) | Editable character, authoring rig, shape keys, and packaged body variants |
| [GLB model](https://github.com/runkaiz/animatrics/raw/refs/heads/main/base/Animatrics-Base.glb) | Smooth mannequin with a 54-bone deformation rig and 11 facial morph targets |
| [Export report](base/Animatrics-Base.report.json) | Measurements, hierarchy, triangle counts, and pose checks |

The default character stands 170 cm tall at 5.75 heads. The Blender file includes optional adult anatomical details, hidden by default. The GLB contains only the selected body surface and visible head parts.

The model and rig are an adaptation of Lucielle V1.2, distributed under [CC BY 4.0](base/LICENSE.md). See [credits and changes](ASSETS.md).

## Shared character engine

The [Blender model](base/Animatrics-Base.blend) is the source for both editors and the downloadable GLB. All eight body variants include the editable `Animatrics.Nape` correction and the extended neck thickness control. The GLB contains the neutral result.

The Mac and browser editors use the same Python engine for rig evaluation, presets, character settings, measurements and exports. SwiftUI and SceneKit provide the Mac interface. The browser uses HTML and Three.js. See [maintaining the shared engine](native/README.md#maintaining-the-shared-engine) for the update and test workflow.

## Build a face

In **Face shape** on Mac or **Advanced → Face** in the browser, combine structure, cheeks, eye shape, brows and lashes. New faces stay independent of the body frame. [Compose a face from the command line](native/README.md#compose-a-face) to generate editable character JSON.

## Mac app

Open `output/Animatrics.app` after building. The app works offline and can be moved as a single bundle. It includes the model and a private copy of Blender. The Mac running the app needs no separate Blender, Node.js, or Python installation.

To build locally, install Xcode and Blender in Applications. From the repository root, run

```sh
./macos/build.sh
open output/Animatrics.app
```

The build targets the current Mac architecture and macOS 14 or later. The bundled Blender must also support the destination Mac. Set `DEVELOPER_DIR` or `BLENDER_APP` to use alternate installation paths. The build uses local ad hoc signing and retains Blender's license files inside `Contents/Helpers/Blender.app/Contents/Resources/text`. The generated app is ignored by Git.

- Drag the preview to orbit, right-drag to pan, scroll to zoom at the pointer, and use the toolbar to reframe. Inspect offers wireframe and model checks.
- Select a group in the sidebar to see its controls in the right inspector. Try **Neck and shoulders** for neck thickness or **Face shape** for the Cartographer and Traveler preset buttons. Face presets preserve the expression.
- **Anatomy** groups external anatomy choices and visibility switches. The smooth surface stays active until you enable genital detail. Nipple visibility is independent.
- During a drag, the editor displays each completed Blender evaluation and skips superseded inputs. SceneKit renders with Metal, sharing vertex buffers with the CPU and reusing surface colors and triangles across shape edits.
- Use ⌘O and ⌘S for shared character JSON. Export writes a GLB at the selected body detail or a Blender copy with the full editable rig. Save changes before closing.
- The SceneKit preview uses shaded vertex colors. The browser editor also offers cel outlines, textured eyes, comparison views and rig guides.

Run `./macos/test.sh` after building to test a relocated app's engine with a minimal environment, exercise live changes and exports, and verify the bundle signature.

## Run the browser editor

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

## Versioning

See the [changelog](CHANGELOG.md) for release notes. Releases use semantic versions and annotated Git tags such as `v0.19.0`. The Mac build reads its release version from `package.json`. To prepare a release, run `npm version patch --no-git-tag-version` (or use `minor` or `major`), update the changelog, and run the build and tests before tagging the release commit.
