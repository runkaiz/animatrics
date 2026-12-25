"""Run on a saved neutral native rig. Verify visibility in both render and viewport."""
import sys,bpy,numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import world
c=bpy.data.objects['Animatric Controls']
body='Lucielle.Body'
names=[body,body+'.Male']
if body+'.Saitama' in bpy.data.objects:names.append(body+'.Saitama')
names.append(body+'.Smooth')
def switch(choice,g,n):
    c['show_genitals']=float(g)
    c['show_nipples']=float(n)
    c['male_anatomy']=float(choice)
    c.update_tag()
    bpy.context.view_layer.update()
    expected=names[choice if g else -1]+('' if n else '.Plain')
    for base in names:
        for obj in (bpy.data.objects[base],bpy.data.objects[base+'.Plain']):
            assert obj.visible_get()==(obj.name==expected),obj.name
            assert obj.hide_render==(obj.name!=expected),obj.name
    surface=bpy.data.objects[expected]
    if not n:
        assert len(surface.data.vertices)==len(bpy.data.objects[expected[:-6]].data.vertices)-528
        assert surface.data.materials[0].name=='Animatric clay'
    result=world(surface)
    assert np.isfinite(result).all()
    return result
for frame in (0.,.5,1.):
    c['masculinity']=frame
    for choice in range(4 if len(names)==4 else 2):
        before=switch(choice,1,1)
        for g,n in ((0,1),(1,0),(0,0)):
            switch(choice,g,n)
        assert np.max(abs(switch(choice,1,1)-before))<1e-5
print('Coverage and restoration checks passed',names)
