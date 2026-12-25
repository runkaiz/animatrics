# Animatrics

A local studio for stylized 3D characters. Try the hair gallery with the two built-in hairstyles, or connect a compatible Blender rig to edit proportions, compare heads, and pose expressions.

## Start the hair gallery

Install Node.js 20 or newer, then run the following from the repository root.

```sh
npm ci
npm start
```

Open [the gallery](http://127.0.0.1:8770/). Switch between the Traveler’s layered bob and the Cartographer’s swept knot. Drag to orbit, scroll to zoom, or turn on the wireframe to inspect the tapered locks. Both hairstyles and the display form are generated locally. No external model is needed.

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

The repository contains the gallery, native adapter, original procedural hairstyles, settings, and checks. Blender models, donor geometry, reference artwork, external asset packs, generated outputs, and legacy fitting experiments are excluded. The project is a prototype. It does not yet include a game-runtime skeleton or an engine exporter.
