"""One private Blender process per Mac editor. Requests arrive on stdin."""
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import bpy
import numpy as np

directory = Path(__file__).resolve().parent
sys.path.insert(0, str(directory))
from controls import PRESETS, LINKS
from model import BASE, Model, coords, mesh
import appearance
import portable
import spec

if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Expected factory startup in background mode')
work = Path(sys.argv[sys.argv.index('--') + 1])
bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
model = Model()


def round_nape(model):
    def ramp(lo, hi, value):
        t = np.clip((value - lo) / (hi - lo), 0, 1)
        return t * t * (3 - 2 * t)

    # Neutral cage coordinates in millimeters. Taper a corrective shape key
    # toward the ears and pin the top ring shared with the scalp.
    for body in model.surfaces:
        basis = coords(body.data.shape_keys.reference_key.data)
        x, y, z = (basis * 1000).T
        inset = np.interp(z, [1163, 1169, 1174.7, 1179.3, 1183.8, 1187],
                          [0, 1.25, 5.3, 7.8, 5.5, 0])
        basis[:, 1] -= inset * ramp(6, 43, y) / 1000

        # Extend the lower-neck deformation up the sides, fading out earlier
        # under the jaw. Use the rest cage so stature and pose don't move the mask.
        weight = ramp(1122, 1150, z) * (1 - ramp(1154, 1187, z))
        weight *= 1 - ramp(23, 40, np.abs(x))
        weight *= ramp(-8, 12, y) * (1 - ramp(48, 63, y))
        weight *= 1 - ramp(1152, 1166, z) * (1 - ramp(8, 23, y))
        offset = np.zeros_like(basis)
        offset[:, 0] = x * 0.32 * weight / 1000
        offset[:, 1] = (y - 25) * 0.10 * weight / 1000
        # Adding the same offset to the neutral and driven keys gives
        # (1 + neck) times the offset, preserving the original minimum.
        key = body.shape_key_add(name='Animatrics.Nape', from_mix=False)
        key.value = 1
        neck = body.data.shape_keys.key_blocks['Animatric.neck']
        neck.data.foreach_set('co', (coords(neck.data) + offset).ravel())
        key.data.foreach_set('co', (basis + offset).ravel())
    bpy.context.view_layer.update()


round_nape(model)


# The rig deforms a fixed mesh until a body variant or ear visibility changes.
# Keep just the active surface so edits don't accumulate GPU or worker memory.
surface_key = None
surface_revision = 0


def preview(doc):
    global surface_key, surface_revision
    data = model.capture()
    height, head, _ = model.dimensions(data)
    if not doc['visibility']['ears']:
        data.pop('HumanEars', None)
    key = (model.parts['Body'].name, tuple(data), doc['appearance'])
    if key != surface_key:
        offset = 0
        with (work / 'indices').open('wb') as indices, (work / 'colors').open('wb') as colors:
            for name, vertices in data.items():
                surface = mesh(model.parts[name]).data
                surface.calc_loop_triangles()
                ids = np.empty(3 * len(surface.loop_triangles), dtype='<u4')
                surface.loop_triangles.foreach_get('vertices', ids)
                (ids + offset).tofile(indices)
                appearance.colors(model, name, len(vertices), doc['appearance']).tofile(colors)
                offset += len(vertices)
        surface_key = key
        surface_revision += 1

    count = sum(map(len, data.values()))
    packed = np.empty((2, count, 3), dtype='<f4')
    normals = {}
    offset = 0
    for name, vertices in data.items():
        obj = mesh(model.parts[name])
        end = offset + len(vertices)
        packed[0, offset:end] = vertices
        n = packed[1, offset:end]
        obj.data.vertices.foreach_get('normal', n.ravel())
        transform = np.asarray(obj.matrix_world, dtype='f')[:3, :3]
        if not np.array_equal(transform, np.eye(3)):
            n[:] = n @ np.linalg.inv(transform)
            n /= np.maximum(np.linalg.norm(n, axis=1, keepdims=True), 1e-8)
        normals[name] = n
        offset = end
    for i, name, j in model.seams:
        if name in normals:
            normal = normals['Scalp'][i] + normals[name][j]
            normals['Scalp'][i] = normals[name][j] = normal / max(np.linalg.norm(normal), 1e-8)
    packed.tofile(work / 'mesh')
    return dict(count=count, height=height, head=head, revision=surface_revision)


def handle(request):
    action = request['action']
    if action == 'start':
        faces = {key.title(): json.loads((directory / (key + '.json')).read_text())
                 for key in ('traveler', 'cartographer')}
        return dict(fields=model.fields, initial=spec.parse(model, {}),
                    expressions=PRESETS, faces=faces)
    doc = spec.parse(model, request['document'])
    if action == 'validate':
        return doc
    model.set(doc['controls'])
    if action == 'measure':
        return spec.report(model)
    if action == 'apply':
        for key in LINKS:
            doc['controls'][key] = 0
        for link in LINKS.values():
            for key in link['changes']:
                doc['controls'][key] = float(model.resolved[key])
        return spec.parse(model, doc)
    if action == 'preview':
        return preview(doc)
    if action == 'blend':
        with appearance.authoring(model, doc['appearance']):
            model.save(work / 'character.blend', **doc['visibility'])
    elif action == 'glb':
        portable.export(model, doc, work / 'character.glb', request['lod'])
    else:
        raise ValueError('Unknown request')
    return {}


for line in sys.stdin:
    try:
        response = json.dumps(handle(json.loads(line)))
    except Exception as error:
        traceback.print_exc()
        response = json.dumps(dict(error=str(error)))
    (work / 'reply.json').write_text(response)
    print('\nANIMATRICS_READY', flush=True)
