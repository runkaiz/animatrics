"""Reimport a GLB into a fresh Blender process and check the exported character."""
import sys,json
from pathlib import Path
import bpy,numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import BASE,CREDIT,mesh,world,Model

def check(path):
    base_body = None
    if path == BASE.with_suffix('.glb'):
        bpy.ops.wm.open_mainfile(filepath=str(BASE), load_ui=False, use_scripts=False)
        source = Model().parts['Body']
        # GLB only carries vertices referenced by polygons.
        used = np.unique([loop.vertex_index for loop in mesh(source).data.loops])
        base_body = world(source)[used]
    payload=path.read_bytes()
    assert payload[:4]==b'glTF'
    doc=json.loads(payload[20:20+int.from_bytes(payload[12:16],'little')])
    assert doc['asset']['copyright']==CREDIT
    assert len(doc['skins'])==1
    assert all('uri' not in x for x in doc.get('images',[]))
    info=json.loads(path.with_suffix('.report.json').read_text())
    assert info['ok'] and info['bytes']==len(payload)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.ops.import_scene.gltf(filepath=str(path))
    rig=bpy.data.objects['Animatrics']
    assert len(rig.data.bones)==info['bones']==54
    for bone in rig.data.bones:
        assert info['parents'][bone.name]==(bone.parent.name if bone.parent else None)
    assert set(info['triangles']) in ({'Body','Face','Scalp'},{'Body','Face','Scalp','HumanEars'})
    assert len(doc['meshes'])==len(info['triangles'])
    for name,count in info['triangles'].items():
        obj=bpy.data.objects[name]
        assert obj.find_armature()==rig
        assert len(obj.data.loop_triangles)==count,(name,len(obj.data.loop_triangles),count)
        assert obj.data.color_attributes
        for v in obj.data.vertices:
            assert 1<=len(v.groups)<=4 and abs(sum(g.weight for g in v.groups)-1)<1e-5
            assert all(obj.vertex_groups[g.group].name in rig.data.bones for g in v.groups)
    face=bpy.data.objects['Face']
    shapes=face.data.shape_keys.key_blocks
    assert len(info['morphs'])==11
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
    if base_body is not None:
        # glTF can reorder and split vertices at UV or material boundaries.
        from mathutils.kdtree import KDTree
        tree = KDTree(len(rest))
        for i, point in enumerate(rest):
            tree.insert(point, i)
        tree.balance()
        error = max(tree.find(point)[2] for point in base_body)
        assert error < 1e-5, ('Stale base GLB geometry', error)
        print('Base GLB matches the Blender body within 0.01 mm')
    h,head,_=Model.dimensions({'Body':rest,'Face':world(face),'Scalp':world(bpy.data.objects['Scalp'])})
    assert abs(h*100-info['measurements']['heightCm'])<.04
    assert abs(h/head-info['measurements']['heads'])<.003
    for name in ['LeftLowerArm','RightLowerLeg','LeftUpperArm','Head','RightIndexProximal','Chest']:
        b=rig.pose.bones[name]
        b.rotation_mode='XYZ'
        b.rotation_euler.x=.7
        bpy.context.view_layer.update()
        delta=np.linalg.norm(world(body)-rest,axis=1)
        assert np.isfinite(delta).all() and delta.max()>.001,name
        b.rotation_euler.x=0
        bpy.context.view_layer.update()
        assert np.max(abs(world(body)-rest))<1e-5
    print('Verified',path.name,'bones, skin, expressions, grounding and poses')

if not bpy.app.background or bpy.data.filepath or '--' not in sys.argv:
    raise RuntimeError('Use a factory background session and supply GLB paths after --')
for file in sys.argv[sys.argv.index('--')+1:]:check(Path(file).resolve())
