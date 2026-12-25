# Animatrics

Build stylized characters, swap hairstyles and test skeletal animation. The RPG workshop and hair gallery run locally with Node.js 20 or newer. The Blender editor uses a separately supplied character rig.

![The Traveler, a three-quarter clay view of her head, and the Cartographer rendered by the native editor](docs/images/characters.png)

*Native Blender studies, shown in the browser. The portable trial below uses simpler, independently generated meshes.*

## Try the RPG workshop

```sh
git clone https://github.com/runkaiz/animatrics.git
cd animatrics
npm ci
npm run trial
```

Open [the workshop](http://127.0.0.1:8780/). Change the left character’s stature, proportions, hair and colors. Select Walk and turn on Skeleton. The live character and the imported Cartographer use the same animation clips on a 55-bone rig.

![Character workshop showing two clothed figures with skeleton guides and customization sliders](docs/images/workshop.png)

**Taking it into another project?** Run `npm run trial:build` and copy the contents of `.local/rpg/`. Each of the two figures has an uncompressed glTF 2.0 GLB under 1.5 MiB, a PNG palette and a JSON rig manifest. The [integration guide](rpg/README.md) covers Three.js r180, the single WebGL2 canvas, same-origin hosting, custom settings and headless Blender validation.

## Start the hair gallery

Install Node.js 20 or newer, then run the following from the repository root.

```sh
npm ci
npm start
```

Open [the gallery](http://127.0.0.1:8770/). Switch between the Traveler’s layered bob and the Cartographer’s swept knot. Drag to orbit, scroll to zoom, or turn on the wireframe to inspect the tapered locks. Both hairstyles and the display form are generated locally. No external model is needed.

![The swept knot in the standalone hair gallery, with color and wireframe controls](docs/images/gallery.png)

Run `npm test` with Google Chrome installed to check the geometry and exercise the gallery in a headless browser. Use `npm run hair` to write the built-in hairstyle meshes to `.local/`.

## Add MakeHuman hair

The optional importer supports 13 selected meshes. Download any of the following packs and save the ZIP unchanged under the indicated name. Keep the ZIP files and generated meshes local.

| Official asset pack | Local file | Included selections |
| --- | --- | --- |
| [Hair 01](https://static.makehumancommunity.org/assets/assetpacks/hair01.html) | `.local/mh/hair01.zip` | Six Toigo bob variations |
| [Hair 02](https://static.makehumancommunity.org/assets/assetpacks/hair02.html) | `.local/mh/hair02.zip` | Six Elvaerwyn styles including braids and updos |
| [Hair 03](https://static.makehumancommunity.org/assets/assetpacks/hair03.html) | `.local/mh/hair03.zip` | O4saken’s Chinese bob |

Run `python3 native/fit_hair.py` with Python 3.10 or newer, then restart the gallery. The importer triangulates and fits the selected meshes. Hair cards use simplified solid shading. Check the temples, ears, and shoulders before using an imported style in production.

The gallery displays the author, pack, and license for each selection. Keep the original credits and review each asset’s terms before redistributing a derivative. See [asset provenance](ASSETS.md).

## Blender editor

The [native adapter](native/README.md) requires a separately obtained Lucielle V1.2 packed Blender model with the expected vertex order, rig and shape keys. Tested with Blender 5.3.1. The full editor includes optional adult anatomical detail.

![Traveler holding the same identity through neutral, smile, concern, surprise and blink expressions](docs/images/expressions.png)

Once the trusted input is in `.local/native/source.blend`, start the editor with the following command.

```sh
blender -b -Y .local/native/source.blend --python-exit-code 1 -P native/run.py -- --serve
```

- [Mannequin view](http://127.0.0.1:8766/#sfw) starts with genital and nipple details hidden.
- [Character pair](http://127.0.0.1:8766/duo) compares the two head studies with synchronized expressions, cameras, and hairstyle selection.
- [Face controls](http://127.0.0.1:8766/#face) keep identity and expression settings separate.
- [Skeleton](http://127.0.0.1:8766/#skeleton) shows joint guides and live measurements.

The Blender files are editable authoring copies. Hidden geometry and materials remain in them. Only share a separately inspected export that contains the intended visible meshes.

## Repository scope

This repository includes the two browser demos, the native adapter, original geometry generators, settings and checks. Private Blender files, donor geometry, reference artwork and downloaded packs are excluded. The portable workshop exports its own clothed characters. Exporting the native Blender character to a reduced runtime rig is still separate work.
