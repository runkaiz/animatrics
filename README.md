# Animatrics

Create stylized 3D characters with an original parametric mesh, a shared skeleton, and independent facial expressions. Open the base model directly or adjust it in the local editor. No external body model, texture pack, or add-on is required.

![Traveler, clay head study, and Cartographer generated with Animatrics Base](docs/images/characters.png)

## Download the base

| File | Use |
| --- | --- |
| [Editable Blender model](base/Animatrics-Base.blend) | Pose the 54-bone rig and edit the mesh and shape keys |
| [Portable glTF 2.0 model](base/Animatrics-Base.glb) | Import the skinned character with 11 expression targets |
| [Build report](base/Animatrics-Base.report.json) | Inspect dimensions, joint hierarchy, triangle counts and validation results |
| [Geometry source](base/) | Study the edge loops, skin weights, face construction and joint positions |

**[Animatrics Base is licensed under CC BY 4.0](base/LICENSE.md).** The license covers the original mesh and rig. Credit Animatrics, link to the license, and indicate changes. Separate software, accessories, and reference materials have their own terms. See [asset provenance](ASSETS.md).

The base is a 170 cm smooth mannequin at 5.75 heads. The two portrait hairstyles above are separate preview assets. The base files contain no hair or clothing.

## Run the character editor

Install Blender with the `blender` command on your path and Node.js 20 or newer. Tested with Blender 5.3.1.

```sh
git clone https://github.com/runkaiz/animatrics.git
cd animatrics
npm ci
npm run studio
```

Open [the editor](http://127.0.0.1:8766/). Stature changes against a fixed centimeter ruler. Switch between Simple and Advanced to refine body proportions, or open **Materials & export** to edit colors, save a versioned character document, and export the current character. The smooth body is the default. The editor includes optional external adult anatomical detail.

- [Skeleton](http://127.0.0.1:8766/#skeleton) shows joint placement and live measurements.
- [Face controls](http://127.0.0.1:8766/#face) separate facial identity from expression.
- [Character pair](http://127.0.0.1:8766/duo) synchronizes angles and expressions on two heads.

![The same face in neutral, smile, concern, surprise and blink](docs/images/expressions.png)

See the [editor and automation guide](native/README.md) for batch generation, measurements, validation, the CLI, and MCP tools.

## Run the hair gallery

After `npm ci`, run `npm start` and open [the gallery](http://127.0.0.1:8770/). This viewer works independently of Blender. Drag to orbit, scroll to zoom, and turn on wireframe to inspect the procedural locks.

![The swept knot on the standalone hair display](docs/images/gallery.png)

The two built-in styles are generated locally. The [optional pack instructions](ASSETS.md) cover additional styles. Hairstyle selection is confined to the gallery and head studies.

## Check a build

Run `npm test` with Chrome installed to smoke-test the gallery. Run `npm run base:test` with Blender installed to check the original mesh and the included Blender and GLB files. The checks cover sampled poses and parameter combinations. Inspect custom poses and extreme combinations before production use.
