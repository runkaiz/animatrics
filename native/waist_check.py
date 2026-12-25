"""Check the subdivided arm on an exported Animatrics rig, without saving."""
from pathlib import Path
import sys
import bpy
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import mesh,world

ctrl=bpy.data.objects['Animatric Controls']
body=bpy.data.objects['Lucielle.Body']
def update():
    ctrl.update_tag()
    bpy.context.view_layer.update()
    return world(body)

for key in ('waist_fill','waist','waist_depth','build','softness','male_anatomy'):
    ctrl[key]=0.
ctrl['show_genitals']=ctrl['show_nipples']=1.
update()
groups={g.index for g in body.vertex_groups if 'arm' in g.name or 'shoulder' in g.name}
weights=np.array([sum(g.weight for g in v.groups if g.group in groups) for v in mesh(body).data.vertices])
assert np.count_nonzero(weights>.5)>1000
for frame in (0.,.5,1.):
    ctrl['masculinity']=frame
    before=update()
    for key in ('waist_fill','waist','waist_depth'):
        for value in ((1.,) if key=='waist_fill' else (-1.,1.)):
            ctrl[key]=value
            delta=1000*np.linalg.norm(update()-before,axis=1)
            assert delta.max()>1.,key
            peak=delta[weights>.5].max()
            assert peak<.01,(frame,key,peak)
            print(frame,key,value,'peak arm motion (mm)',round(float(peak),6))
        ctrl[key]=0.
print('Waist isolation passed')
