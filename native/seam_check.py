"""Run on the saved alternate to check the border at viewport subdivision."""
import sys,math
from pathlib import Path
import bpy,bmesh
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import mesh
body=bpy.data.objects['Lucielle.Body.Saitama']
ctrl=bpy.data.objects['Animatric Controls']
ctrl['male_anatomy']=2.
for frame in (0.,.5,1.):
    ctrl['masculinity']=frame
    ctrl.update_tag()
    bpy.context.view_layer.update()
    bm=bmesh.new()
    bm.from_mesh(mesh(body).data)
    uv=bm.loops.layers.uv['Saitama']
    patch={f for f in bm.faces if any(l[uv].uv.length>0 for l in f.loops)}
    seam={e for f in patch for e in f.edges if any(g not in patch for g in e.link_faces)}
    assert len(seam)==60 and all(e.is_manifold and e.is_contiguous for e in seam)
    angles=[math.degrees(e.calc_face_angle()) for e in seam]
    print('frame',frame,'mean and maximum seam angle',round(sum(angles)/len(angles),2),round(max(angles),2))
    assert max(angles)<30 and sum(angles)/len(angles)<17,frame
    bm.free()
