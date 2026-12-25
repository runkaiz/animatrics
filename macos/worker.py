"""One private Blender process per Mac editor. Requests arrive on stdin."""
import json
from pathlib import Path
import sys
import traceback

sys.dont_write_bytecode = True
import numpy as np

directory = Path(__file__).resolve().parent
sys.path.insert(0, str(directory))
from controls import LINKS
from model import mesh
import editor
import appearance
import portable
import spec

work = Path(sys.argv[sys.argv.index('--') + 1])
model = editor.open_model()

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
                ids = editor.triangles(mesh(model.parts[name]).data)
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
        return editor.catalog(model)
    doc = spec.parse(model, request['document'])
    if action == 'validate':
        return doc
    model.set(doc['controls'])
    if action == 'measure':
        return spec.report(model)
    if action == 'apply':
        for key in LINKS:
            doc['controls'][key] = 0
        doc['controls'].update(editor.linked_values(model))
        return spec.parse(model, doc)
    if action == 'preview':
        return preview(doc)
    if action == 'blend':
        editor.save_blend(model, doc, work / 'character.blend')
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
