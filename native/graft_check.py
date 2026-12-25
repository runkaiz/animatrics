"""Blender background regression for a saved graft. Does not save test poses."""
import sys,math
from pathlib import Path
import bpy
from mathutils import Quaternion
from mathutils.bvhtree import BVHTree
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import mesh,world

ctrl=bpy.data.objects['Animatric Controls']
body=bpy.data.objects['Lucielle.Body.Saitama']
rig=body.parent
ctrl['male_anatomy']=2.
ctrl.update_tag()
for side in ('.l','.r'):
    rig.pose.bones['c_foot_ik'+side]['ik_fk_switch']=1.
rig.update_tag()
bpy.context.view_layer.update()
assert body.visible_get()
uv=body.data.uv_layers['Saitama']
assert sum(any(uv.data[k].uv.length>0 for k in p.loop_indices) for p in body.data.polygons)==6422
surface=mesh(body).data
uv=surface.uv_layers['Saitama']
donor={p.index for p in surface.polygons if any(uv.data[i].uv.length>0 for i in p.loop_indices)}
faces=[tuple(p.vertices) for p in surface.polygons]
assert donor
del surface,uv
def check():
    vertices=world(body)
    tree=BVHTree.FromPolygons(vertices,faces)
    return [(i,j) for i,j in tree.overlap(tree) if i<j and (i in donor or j in donor)
            and set(faces[i]).isdisjoint(faces[j])]

for amount in (0.,.5,1.):
    ctrl['masculinity']=amount
    ctrl.update_tag()
    for angles in [(0,0),(-20,15),(-45,20),(-65,-10),(-85,-85),(10,-45)]:
        for side,angle in zip(('.l','.r'),angles):
            bone=rig.pose.bones['c_thigh_fk'+side]
            bone.rotation_mode='QUATERNION'
            q=bone.bone.matrix_local.to_quaternion()
            bone.rotation_quaternion=q.inverted()@Quaternion((1,0,0),math.radians(angle))@q
        bpy.context.view_layer.update()
        hits=check()
        assert not hits,(amount,angles,len(hits))
print('18 graft pose checks passed')
