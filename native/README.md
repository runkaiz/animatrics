# Lucielle native prototype

[Open the local viewer](http://127.0.0.1:8766/) · [Head](http://127.0.0.1:8766/#head) · [Profile](http://127.0.0.1:8766/#profile) · [Nape](http://127.0.0.1:8766/#nape) · [Rear shoulder](http://127.0.0.1:8766/#rear).

The viewer requests Blender's evaluated vertex positions after each change. It keeps the author's rest mesh, vertex groups, armature, UVs and existing shape keys. The clay preview includes optional colored eye and brow details using Lucielle’s packed iris texture. Lucielle’s original face ends under the hair. The new Lucielle.Scalp object spans the crown, nape and underside of the chin. Lucielle.HumanEars is an optional pair of human ears. Both follow the head.x bone. These are separate surfaces fitted to the existing mesh boundaries. The preview blends their rim normals. The Blender copy may show fine seams. Hair and ear visibility carry into **Save Blender copy**. Wireframe is preview-only, and exported JSON contains body controls including the stance. The Blender copy hides clothing and accessories and disables outlines and the face geometry-nodes modifier for inspection. Those objects and modifiers remain in the file.

## Stature and slider checks

Front, Side and Back keep the same camera scale and ground position as stature changes. The right ruler uses centimeters. The left ruler uses the current chin-to-scalp length. Head and shoulder close-ups track the subject while preserving zoom.

With the native server running, `node native/slider-check.mjs` exercises every range input at its minimum, midpoint and maximum. The file `.local/native/checks/slider-check.csv` records peak vertex motion for both intervals. This detects inactive ranges. It cannot establish that every affected vertex belongs to the intended anatomy.

The saved rig retains an editable mask for the extra upper lash strips. The shape controls and native expression data remain on the original cage. Waist width, depth and fullness fade out across the torso side of the arm joint. Run the waist isolation check below to measure movement on arm-dominant vertices across three frames.

## Mannequin view

Open [SFW mode](http://127.0.0.1:8766/#sfw) or click **SFW** above the height slider. Genitals and Nipples work independently in both modes. Clicking SFW again restores the previous combination within this session. The settings `show_genitals` and `show_nipples` are each 0 or 1. Both default to 1 for compatibility. Set them to 0 for a smooth mannequin. The body selector and nipple slider values stay intact while hidden.

The smooth pelvic surface works without a donor file. The smooth chest uses a separate mesh with fitted caps, inherited morphs and weights, and a plain material. Saved Blender files retain all hidden variants, including detailed meshes. Visibility is reversible and is not a sanitization or distribution feature.

## Hair studies

[Compare both heads](http://127.0.0.1:8766/duo). Select a hairstyle to compare it on the two characters. The selector is temporary. Use the commands below to build a Blender copy with a specific hairstyle. See the [gallery instructions](../README.md) for optional packs. For the Cartographer’s pearl studs, optionally save [Jewelry 01](https://static.makehumancommunity.org/assets/assetpacks/jewelry01.html) as `.local/mh/jewelry01.zip` and run `python3 native/fit_pearls.py`.

## Traveler and expressions

[Compare the Traveler drawing](http://127.0.0.1:8766/traveler) or [edit the resting face](http://127.0.0.1:8766/#traveler). The optional reference page uses the supplied drawing in `.local/traveler/reference.png` and a separate 3D bob fitted to this preset. The collar, iris shading and blush are preview materials. The browser editor uses the regular clay model. The comparison page reloads the saved study, independently of edits in the editor.

**Advanced → Face → Adjust expression** controls the transient pose. Face presets contain no expression values. A face change keeps the current expression, and Neutral clears it. Reset face changes only identity settings and their face link. The authored source retains its slight smile. In v16, zero mouth curve is the neutral baseline. To translate a v13 mouth curve to v16, add 0.37 and clamp to the slider range.

**Neutral character JSON** omits the eight expression channels. **Expression JSON** contains only those channels. Merge the two JSON objects to apply an expression to another character. Full JSON and Blender copies preserve the current pose. `mouth_curve`, `eye_action` and `brow_knit` are signed. `mouth_open`, `lip_round`, `blink`, `brow_drop` and `brow_raise` run from 0 to 1. All eight default to zero.

The separate Traveler Blender copy includes the bob as a removable collection parented to the head bone. It is a fixed hairstyle study. To rebuild and verify it from the neutral v16 file, run the following commands from the repository root.

```sh
node native/bob-export.mjs
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/traveler_blend.py -- cartographer
# Optional Hair 01 variation after fitting the pack
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/traveler_blend.py -- traveler --hair toigo_curled_under_bob_with_bangs
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/traveler_blend.py
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/expression_check.py
# Requires a local Traveler reference image
node native/traveler-review.mjs
```

## Body-part controls in v16

[Simple](http://127.0.0.1:8766/#simple) groups sliders by body part. Height and body frame remain available in both modes. The local Blender file is `.local/native/Animatric-Lucielle-v16.blend`.

**Breast size** and **Breast diameter** are directly accessible. Expand **Breast and nipple details** for cleavage, nipple size, projection and rotation. Moving Breast size disables **Follow body frame for breast size** so the native size stays fixed when changing frames. In Blender or JSON, set `link_chest` to 0 to use `chest` directly. The default of 1 preserves the frame adjustment for older presets.

**Waist fullness** straightens the sides between the hips and ribs. The broad end of Build increases it, with less correction on the already straighter masculine frame. The original waist width and depth settings remain available in Advanced.

Expand **Linked controls** below the body parts for these optional adjustments.

| Slider | At −100% | At +100% |
| --- | --- | --- |
| Build | Narrower shoulders, ribs and hips | Broader frame, straighter waist and thicker neck |
| Muscularity | Lighter arms and slimmer legs | More definition and fuller limbs |
| Softness | Shallower waist and leaner contours | Fuller abdomen, seat, thighs and cheeks |
| Proportions | Longer torso and shorter reach | Longer legs and reach |
| Facial structure | Rounded jaw and cheeks | Angular jaw, chin and brows |
| Styling | Smaller eyes and 6 heads tall at the default | Larger eyes and 5.5 heads tall at the default |

[Advanced](http://127.0.0.1:8766/#advanced) shows the individual values. An arrow shows how the linked sliders change a value. Switching modes preserves edits. **Reset linked sliders** clears only the six offsets. **Apply to individual sliders** replaces the base values with the combined results and clears the offsets. Export JSON before applying if you want to recover the original mix.

Both Blender and JSON store the six inputs from −1 to 1. Missing inputs default to zero. Blender adds the offsets to each individual setting and clamps the sum to its slider range before applying the rig and face drivers. An individual setting near its limit can therefore reduce the visible effect of a linked slider. Styling offsets the selected head ratio by up to 0.25. Edit **Animatric Controls** in Blender. **Animatric Resolved** holds the driven values. See [linked.py](linked.py) for the endpoint offsets.

## Skeleton

[Open the skeleton editor](http://127.0.0.1:8766/#skeleton). The 19 guide points track evaluated bones in Blender, including the live model and both comparison figures. The six measurements in centimeters refer to the live model. Hip-to-ankle and shoulder-to-wrist distances sum the two bone segments.

| JSON key | Range | Effect before fitting to stature |
| --- | --- | --- |
| `leg_length` | −7 to 7% | Both leg chains and pelvis height |
| `torso_length` | −10 to 10% | Spacing across the spine controls |
| `arm_reach` | −10 to 10% | Both arm chains and hand targets |
| `shoulder_width` | −18 to 30 mm | Total distance between shoulder pivots |
| `pelvis_width` | −12 to 18 mm | Total distance between hip pivots |
| `hand_size`, `foot_size` | −12 to 14% | Hand and foot scales |

Use numeric offsets, such as `{"leg_length":7,"torso_length":-10}`. All seven default to zero. The two shortcuts change leg and torso length together. Reset skeleton leaves all other controls intact. Uniform height fitting affects final distances, so a longer leg at the same stature also shortens the apparent torso. Final measurements update after this fit. The original 687-bone armature is retained. The new drivers use the rig’s stretch channels and additive constraints, and are intended for the supplied native rig. Height and grounding are calibrated in the standing pose.

## Face and anatomy

[Edit the face](http://127.0.0.1:8766/#face) · [Compare face frames](http://127.0.0.1:8766/#faces) · [Body and anatomy](http://127.0.0.1:8766/#anatomy)

In **Advanced → Face**, choose any of ten face studies, then adjust the individual settings. Each study replaces the face and ear settings, clears Facial structure, and detaches the facial frame. Styling and Softness still contribute their linked offsets. The ten sets of values are stored in [identities.json](identities.json). For batch use set `link_face` to 0 and merge the selected study into a neutral preset.

**Face** has 38 shape controls from −1 to 1. **Follow body frame** is enabled by default. Moving **Facial frame** detaches it. In Blender or JSON use `link_face: 0` and set `face_frame` between 0 and 1 to choose an independent frame. **Reset face** restores the link and clears those refinements. The iris and brow color switch only changes the web preview.

| Area | Preset keys |
| --- | --- |
| Skull | `skull_width`, `skull_height`, `skull_depth`, `forehead` |
| Human ears | `ear_size`, `ear_level`, `ear_flare`, `ear_point` |
| New portrait controls | `face_length`, `lid_drop`, `lash_length`, `lash_weight`, `nose_length`, `lip_span` |
| Contour | `face_width`, `face_level`, `jaw_angle`, `chin_length`, `cheek_height` |
| Lower face | `jaw`, `chin`, `chin_depth`, `cheeks` |
| Eyes | `eye_spacing`, `eye_width`, `eye_height`, `eye_tilt`, `eye_level`, `eye_round`, `iris_size` |
| Brows | `brow_height`, `brow_angle`, `brow_arch` |
| Nose and mouth | `bridge`, `nose_level`, `mouth_width`, `mouth_level`, `nose_width` |

Choose **Body → External anatomy** independently of either frame slider. The Blender selector `male_anatomy` supports 0 for Lucielle, 1 for the procedural alternate, 2 for the [Saitama graft](http://127.0.0.1:8766/#graft) and 3 for the [smooth base](http://127.0.0.1:8766/#smooth) when the optional donor cache is present. Existing 0 and 1 presets keep their previous meanings. The graft link opens a masculine example. Changing just the anatomy in the sidebar keeps all other settings.

## Saitama graft

With a donor cache present, four pelvic variants and their smooth-chest counterparts share one armature. Visibility drivers choose the mesh to display and render. Export only the visible mesh. The copies share shape controls but have different vertex indices.

The smooth base is a separate, closed patch for reviewing the contour without the attachment. Both it and the graft use the same rounded profile from the lower abdomen through the underside. The graft border follows that profile and spreads shape-key changes across its adjacent loops. Use `native/seam_check.py` to check continuity and the angles between neighboring faces along the subdivided border.

The graft uses 6,412 vertices and 6,422 faces from the supplied donor, fitted into a relaxed position. A transition strip connects the donor’s 30 boundary edges to the host’s 22. The original donor coordinates are cached in `.local/native/saitama.npz`. The separate `Saitama` UV layer contains the donor mapping. The bridge needs texture work for a finished skin material. The graft follows the pelvis and uses left and right thigh clearance correctives. The donor’s materials, rig, animation and secondary motion are excluded.

To regenerate the optional cache, run the following before starting the server. No donor file is needed by the saved Blender copies.

```sh
blender -b -Y "$HOME/Downloads/Saitama.blend" --python-exit-code 1 -P native/extract_saitama.py
```

Use `native/graft_check.py` to test six standing, stride and seated hip configurations across three frames. The check measures intersections involving the subdivided donor faces. It does not certify all poses or the rest of the host mesh.

## Body frame

[Compare three frames](http://127.0.0.1:8766/#frames) · [Masculine preset](http://127.0.0.1:8766/#masculine)

The center figure is live. The outer figures show 0% and 100% with the same height, head ratio and advanced settings. The three preset buttons change only the frame slider. Saving and exporting use the live figure. The comparison starts with the hair hidden.

The programmatic field is `masculinity` from 0 to 1. Its default of 0 preserves older presets. A single additive shape key changes the torso and limb contours. Local constraints shift the shoulder pivots and hand targets together while retaining the existing rig. The chest volume control shows the input and its resulting native value. At a frame value of 1, inputs up to 0.45 reach the native lower limit of −1. The chest can still be increased above that threshold.

At 170 cm and 5.75 heads, shoulder pivot separation measures 22.13, 24.70 and 27.28 cm at the three stops. Hip surface width measures 33.12, 31.08 and 29.03 cm. The source mesh has existing open boundaries and intersections. The pose and dimension tests do not certify a watertight mesh.

## Version 4 fit

The visual references were the standard and slim frames in [Clip Studio’s male anatomy guide](https://www.clipstudio.net/oekaki/archives/150000) and the paired [AnimeOutline front and side drawings](https://www.animeoutline.com/how-to-draw-an-anime-guy-step-by-step-tutorial/). The fit uses their relative shoulder, rib, waist and pelvis contours while retaining the existing height range. The dimensions above were measured on the generated body.

**Barefoot stance** removes the source shoe pitch from both foot IK controls, then recalculates the height scale using the new sole position. It is on by default. Set `barefoot` to 0 in an older JSON preset to reproduce the shoe stance. **As authored** restores the source stance and initial shape controls. The newer silhouette calibration applies to every nonzero body-frame value. Existing version 3 Blender copies keep the previous calibration.

## Controls

Select **Animatric Controls** in Blender and use **Object Properties → Custom Properties**. The values drive the native keys and rig without requiring a running viewer. In the browser, **As authored** restores the source values, with grounding and the same inspection settings. **170 cm preset** keeps the source body controls and changes head scale and overall scale to reach 5.75 heads. The ruler measures standing height from the sole to the scalp and head length from chin to scalp. Crown height and chin length automatically adjust head scale to maintain the requested ratio. The second measurement row includes the original hair even when hidden. The original hair and bangs have matching skull adjustments. Extreme combinations can still clip.

**Migration from v11** — Previous presets load with their existing numbers, now interpreted anatomically. Their silhouettes will change. Use the v11 file to reproduce the earlier hair-based measurements. The original source has a ratio of about 7.40 anatomical heads, so the upper bound is now 7.5.

Advanced mode has 98 individual controls, including seven skeletal proportions, 40 head and face settings, eight expression channels and one anatomy selector and two visibility switches. One switches the foot stance, one changes the body frame, two set height and proportions, one links breast size to the frame, 15 use Lucielle’s original key ranges, and 20 are additive body shape keys. Existing presets still work. Zero on a new slider preserves the original surface.

| Group | Additive controls |
| --- | --- |
| Shoulders and arms | Shoulder span and slope, deltoid fullness, upper arm fullness and muscle definition, elbow and wrist width, forearm fullness |
| Torso and seat | Neck thickness, rib width, waist width, depth and natural fullness, glute width, height and lift |
| Legs | Thigh and calf taper, knee and ankle width |

Positive taper values slim the limb, extending the native range. The source thigh key already starts at its minimum. Shoulder span changes the outer contour while keeping the bone pivots fixed. Clothing fit and a production export rig remain separate work. The original body has 570 boundary edges. It has not been converted into a welded, closed mesh.

## Run from the repository root

The cached input is an untouched extraction of the packed Blender file. Keep input, derivatives and presets containing local data under the ignored `.local/native/` directory.

```sh
mkdir -p .local/native
bsdtar -xOf "$HOME/Downloads/Lucielle_V1.2_Packed.7z" Lucielle_V1.2_Packed.blend > .local/native/source.blend
blender -b -Y .local/native/source.blend --python-exit-code 1 -P native/run.py -- --serve
```

The viewer listens on loopback port 8766. Use **Save Blender copy** for a timestamped Blender file and JSON beside it, or **Export JSON** for only the settings. The endpoint writes to the local machine running Blender. A full copy occupies about 240 MB. Run the following for batch generation with an exported preset, choosing a new output name each time.

```sh
blender -b -Y .local/native/source.blend --python-exit-code 1 -P native/run.py -- --preset my-preset.json --save .local/native/my-character.blend
```

Each key in the JSON is optional. Unspecified fields use the 170 cm preset. Read the exact ranges from the viewer or its local `/meta` endpoint.

```json
{"height": 180, "heads": 5.9, "upper_arm": 0.3, "waist": -0.1, "hip": 0.2}
```

## Checks

```sh
blender -b -Y .local/native/source.blend --python-exit-code 1 -P native/run.py -- --test --save "$PWD/.local/native/Animatric-Lucielle-v16.blend"
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/waist_check.py
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/coverage_check.py
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/reopen.py
# These two checks require the optional donor
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/graft_check.py
blender -b -Y .local/native/Animatric-Lucielle-v16.blend --python-exit-code 1 -P native/seam_check.py
node native/coverage-review.mjs
node native/duo-review.mjs
node native/hair-review.mjs
node native/review.mjs
node native/linked-review.mjs
node native/rig-review.mjs
node native/lineup.mjs
node native/head-review.mjs
node native/head-review.mjs 8766 --ink
```

The first check verifies source positions, scale, slider endpoints, reset behavior, scalp intersections and head seam alignment through a turn. The coverage check exercises each visibility combination. The reopen check changes controls and poses an arm in memory without saving. The browser check needs the live server and writes local screenshots. These checks do not certify every combination of morphs or every animation pose.

## Portrait comparison

[Open the local board](http://127.0.0.1:8766/portraits). The left column uses the official [Bleach](https://bleach-anime.com/character/) and [Chainsaw Man](https://chainsawman.dog/tvseries/character/) character art. The right shows static head renders with review-only skin and iris colors. Use Clay to check contours and Neutral mesh to compare with the starting face.

The first eight entries in each row of `portrait-targets.json` are the image ID and manual pixel landmarks for center X, eye line, chin, pupil separation, nose Y, mouth Y, mouth width and lid opening. The last four values guide the face frame, brow lowering, angle and expression. Each fit also uses manually chosen shape settings in `portrait_fit.py`. The report records five ratios in order of pupil separation, eye-to-nose distance, eye-to-mouth distance, mouth width and lid gap, each divided by eye-to-chin distance. The before and after scores are mean absolute differences in percentage points. They measure fit to these same observations. They do not validate recognition, profile likeness or new faces.

The original references and generated board stay under `.local/portraits/`. The reference filenames are `f01.png`, `f03.png`, `f11.png`, `f20.png`, `f39.png`, `f71.png`, `f76.png` from the official Bleach face sheets and `c7.png` from the Kobeni standing illustration. With these files present and the viewer running, regenerate the report and board from the repository root.

```sh
blender -b -Y .local/native/source.blend --python-exit-code 1 -P native/portrait_fit.py
node native/portrait-review.mjs 8766
```

The board is a snapshot. Restart the server after its first creation to expose the link under Advanced → Face.
