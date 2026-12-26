"""Shared Blender operations for the CLI, browser server and Mac worker."""
import json
from pathlib import Path
import sys

import bpy
import numpy as np

import appearance
import portable
import spec
from controls import FACE_GROUPS, LINKS, PRESETS
from model import BASE, Model


def open_model():
    if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
        raise RuntimeError('Run in background with --factory-startup and no input file')
    if not BASE.is_file():
        raise FileNotFoundError(BASE)
    bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
    return Model()


FACE_PARTS = json.loads(Path(__file__).with_name('face-parts.json').read_text())


def new_character(model):
    # Keep the rig's linked default for legacy partial documents.
    return spec.parse(model, {'link_face': 0})


def catalog(model):
    # Presets replace the entire identity, leaving expression and body intact.
    identity = {k: f['default'] for k, f in model.fields.items() if f['group'] in FACE_GROUPS}
    faces = {}
    for name in ('traveler', 'cartographer'):
        values = json.loads(Path(__file__).with_name(name + '.json').read_text())
        faces[name.title()] = identity | values | dict(link_face=0, facial_structure=0)
    return dict(fields=model.fields, initial=new_character(model), faceParts=FACE_PARTS, expressions=PRESETS,
                links=LINKS, faces=faces, faceGroups=list(FACE_GROUPS))


def linked_values(model):
    """Read evaluated rig drivers after model.set, including their range limits."""
    return {key: round(float(model.resolved[key]), 6) for link in LINKS.values() for key in link['changes']}


def triangles(surface):
    surface.calc_loop_triangles()
    indices = np.empty(3 * len(surface.loop_triangles), dtype='<u4')
    surface.loop_triangles.foreach_get('vertices', indices)
    return indices


def save_blend(model, doc, path):
    """Save the evaluated model with the document’s materials and visibility."""
    with appearance.authoring(model, doc['appearance']):
        model.save(path, **doc['visibility'])
