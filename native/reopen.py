"""Validate the editable base or reimport a portable GLB in a fresh process."""
import sys,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import Model
from portable import CREDIT,pose_check,quality,world
if not bpy.app.background:raise RuntimeError('Run in background mode')
if '--' in sys.argv:
    if bpy.data.filepath:raise RuntimeError('Import into a factory session')
    path=Path(sys.argv[sys.argv.index('--')+1]).resolve()
    payload=path.read_bytes()
    assert payload[:4]==b'glTF'
    doc=json.loads(payload[20:20+int.from_bytes(payload[12:16],'little')])
    assert doc['asset']['copyright']==CREDIT
    assert len(doc['skins'])==1
    assert all('uri' not in x for x in doc.get('images',[]))
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
else:
    path=Path(bpy.data.filepath)
    assert bpy.context.scene['Attribution']==CREDIT
    assert not bpy.data.libraries and not bpy.data.texts
    assert all(img.packed_file or img.source in ('GENERATED','VIEWER') for img in bpy.data.images)
info=json.loads(path.with_suffix('.report.json').read_text())
rig=bpy.data.objects['Animatrics']
assert len(rig.data.bones)==info['bones']==54
for bone in rig.data.bones:
    assert info['parents'][bone.name]==(bone.parent.name if bone.parent else None)
for name in info['triangles']:
    obj=bpy.data.objects[name]
    assert obj.find_armature()==rig
    assert len(obj.data.uv_layers) and obj.data.color_attributes
    for v in obj.data.vertices:
        assert 1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<1e-5
        assert all(obj.vertex_groups[g.group].name in rig.data.bones for g in v.groups)
face=bpy.data.objects['Face']
shapes=face.data.shape_keys.key_blocks
for label in info['morphs']:
    k=shapes[label]
    original=k.value
    k.value=0
    bpy.context.view_layer.update()
    before=world(face)
    k.value=1
    bpy.context.view_layer.update()
    after=world(face)
    assert np.isfinite(after).all() and np.max(abs(after-before))>1e-5,label
    k.value=original
bpy.context.view_layer.update()
body=bpy.data.objects['Body']
rest=world(body)
h,head,_=Model.dimensions({'Body':rest,'Face':world(face)})
assert abs(h*100-info['measurements']['heightCm'])<.04
assert abs(h/head-info['measurements']['heads'])<.003
checks=quality(body,split_uv=path.suffix=='.glb')
assert not checks['bodySelfIntersections'],checks
pose_check(rig,body)
print('Verified',path.name,'bones, skin, expressions, grounding, geometry and poses')
