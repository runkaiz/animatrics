"""Checks against the packaged character, with no construction inputs."""
from pathlib import Path
import json
import bpy
import numpy as np
from controls import FIELDS,PRESETS
from model import mesh,world
from spec import report

def check(model):
    assert len(model.fields)==104 and len(model.surfaces)==8
    assert not bpy.data.libraries and not bpy.data.texts
    assert not any(bpy.utils.blend_paths(absolute=False,packed=False))
    assert all(img.packed_file or img.source in ('GENERATED','VIEWER') for img in bpy.data.images)
    assert len(bpy.data.meshes)==len(model.surfaces)+3 and len(bpy.data.armatures)==1
    assert not any('hair' in b.name.lower() for b in model.rig.data.bones)
    assert all(f.driver.is_valid for item in [*bpy.data.objects,*bpy.data.shape_keys]
               if item.animation_data for f in item.animation_data.drivers)
    for i,body in enumerate(model.surfaces):
        for frame in (0.,.5,1.):
            model.set(dict(male_anatomy=i%4,show_genitals=1,show_nipples=int(i<4),masculinity=frame))
            assert body is model.parts['Body'] and body.visible_get() and not body.hide_render
            assert sum(o.visible_get() for o in model.surfaces)==1
            assert sum(not o.hide_render for o in model.surfaces)==1
            info=report(model)
            assert info['ok'],(i,frame,info['errors'])
    print('All eight stored surfaces passed visibility, height and seam checks')
    model.set({})
    body=model.parts['Body']
    ids={g.index for g in body.vertex_groups if 'arm' in g.name or 'shoulder' in g.name}
    arms=np.array([sum(g.weight for g in v.groups if g.group in ids)>.5 for v in mesh(body).data.vertices])
    assert arms.sum()>1000
    for frame in (0.,.5,1.):
        model.set(dict(masculinity=frame))
        rest=world(body)
        for key in ('waist','waist_fill','waist_depth'):
            model.set({key:1.,'masculinity':frame})
            d=np.linalg.norm(world(body)-rest,axis=1)
            assert d[arms].max()<1e-5 and d.max()>.001,key
    print('Waist isolation passed')
    for identity in ('traveler','cartographer'):
        values=json.loads(Path(__file__).with_name(identity+'.json').read_text())
        assert set(values).isdisjoint(FIELDS)
        model.set(values)
        rest=model.capture()
        for label,expr in PRESETS.items():
            model.set(values|expr)
            data=model.capture()
            if expr:assert np.max(abs(data['Face']-rest['Face']))>.0001,label
            if label=='Blink':
                upper,lower=[model.face_info[k] for k in ('upper','lower')]
                assert abs(data['Face'][upper,2]-data['Face'][lower,2])<.002
            assert np.max(abs(data['Body']-rest['Body']))<1e-5
            model.set(values)
            assert np.max(abs(world(model.parts['Face'])-rest['Face']))<1e-6
    print('Independent expressions and reset passed')
    model.set({})
