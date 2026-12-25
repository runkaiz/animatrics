# RPG character trial

This sample is a compatibility test for a custom Three.js renderer. Both clothed meshes, their face geometry and the rig are generated locally. The two hairstyles use the same procedural curves as the portrait studies at a reduced resolution. The full Lucielle rig, materials, body shapes and native expressions are separate.

## Run or transfer

From the Animatrics repository, use Node.js 20 or newer.

```sh
npm ci
npm run trial
```

Open [the workshop](http://127.0.0.1:8780/). Alternatively, run `npm run trial:build` and transfer the entire `.local/rpg/` directory. In that directory run `node serve.mjs` or use any same-origin static host that serves ES modules. Double-clicking the HTML file bypasses the required HTTP origin. No npm install or Blender is needed on the receiving machine when using the prepared bundle.

The sample uses Three.js 0.180.0 and one detached WebGL2 canvas. Each frame is copied immediately to one of two ordinary 2D canvases. The trial server allows scripts, styles, images and fetches from the same origin only. All module imports are relative. The build includes the Three.js MIT notice. No external textures, WebAssembly, CDN, Draco or Meshopt are needed.

## Use the assets in a shared renderer

For a host with its own renderer, copy only `runtime.mjs` and each desired GLB, JSON and PNG. Use the host’s existing Three.js and GLTFLoader. The adapter creates no WebGL context, scene loop, cameras or DOM nodes. The example assumes `THREE`, `loader`, `scene` and the host frame callback are already available.

```js
import {loadFigure, repaint, disposeFigure} from './runtime.mjs'

const hero = await loadFigure(THREE, loader, '/characters/traveler.json')
scene.add(hero.model)
const mixer = new THREE.AnimationMixer(hero.model)
mixer.clipAction(hero.clips.find(clip => clip.name === 'Walk')).play()
repaint(THREE, hero, 'coat', '#297168')
hero.mesh.morphTargetInfluences[hero.rig.expressions.Smile] = 0.6

// Call immediately before the host draws the character.
function update(deltaSeconds) {
  mixer.update(deltaSeconds)
}

function remove() {
  mixer.stopAllAction()
  mixer.uncacheRoot(hero.model)
  scene.remove(hero.model)
  disposeFigure(hero)
}
```

For multiple independent characters, load an instance per character or clone the skeleton and any geometry you intend to recolor. The adapter expects trusted, locally compiled bundles. The trial doesn't depend on any external game's code.

| Channel | Contract |
| --- | --- |
| Geometry | One skinned mesh named `Character`, in meters, Y up, facing +Z. T-pose at rest. |
| Rig | 55 named bones. `Root` → `Hips` → `Spine` → `Chest` → `UpperChest` → `Neck` → `Head`. The JSON lists each parent and rest translation. |
| Animation | Idle (3 s) and Walk (1 s) use local rotations. Advance locomotion in the host. No root motion, contact solver or equipment logic. |
| Shading | `POSITION`, `NORMAL`, `TEXCOORD_0`, `COLOR_0`, `JOINTS_0`, `WEIGHTS_0`. Preserve skinning and morphs when substituting the host’s cel material. |
| Paint | Vertex colors are linear RGB. The separate 256 × 16 sRGB PNG contains 16 horizontal swatches. UVs sample their centers. Use either the PNG or the vertex colors for albedo to avoid multiplying the same color twice. |
| Face | Blink and Smile are independent morphs. Each accepts a weight from 0 to 1. |

The two bundled meshes have about 25k triangles each. They are segmented trial geometry. Test deformations in the intended poses before using them for combat. Extreme poses can show seams or clipping at the shoulders, wrists and tunic.

## Customization

The left figure in the demo is rebuilt from the settings in `character.mjs`. The right is imported from GLB. Both play clips from that GLB. The same hierarchy allows the animation tracks to survive changes in bone lengths. Rebuild only after a settings change and dispose the replaced instance. See `demo.js` for the swap and shared-canvas code.

Select **Save settings** to download a JSON recipe. In the repository root compile it with the following command.

```sh
npm run trial:export -- .local/custom path/to/character.json
```

This writes `custom.glb`, `custom.png` and `custom.json` to the chosen folder. The generated manifest is distinct from the input recipe. Its `settings` field contains the recipe. Use a fresh folder to preserve earlier exports.

Height is in centimeters, from 145 to 205. Head count ranges from 5.5 to 6. `build`, `waist`, `legs`, `reach`, `faceWidth`, `eyeSize` and `eyeTilt` range from −1 to 1. Hair is `bob`, `knot` or `none`. Colors are six-digit hexadecimal strings prefixed with #. Unspecified fields default to the Traveler. Size and shape changes require rebuilding the mesh. The PNG palette can be changed independently.

## Verify

Run `npm run trial:test` with Chrome installed to rebuild and validate both bundles, exercise the customization controls, and check the WebGL2 context count and CSP. To import the GLBs and verify bones, shape keys, UVs and clips in a separate process, run the following from the repository root.

```sh
blender -b --factory-startup --python-exit-code 1 -P rpg/check_blender.py
```
