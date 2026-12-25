"""Save a character study with removable bone-parented hair on the neutral v16 rig."""
import sys,json,bpy,numpy as np
from pathlib import Path
from mathutils import Matrix
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from model import world,CACHE
from expression import FIELDS
study=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'traveler'
if study not in ('traveler','cartographer'):raise ValueError(study)
title=study.title()
folder=CACHE.parent/study
rig=bpy.data.objects['Lucielle.Rig.Body']
ctrl=bpy.data.objects['Animatric Controls']
for k,v in json.loads((here/(study+'.json')).read_text()).items():ctrl[k]=float(v)
for k in FIELDS:ctrl[k]=0.
ctrl.update_tag()
bpy.context.view_layer.update()
for name in ['Hair','Bangs']:
    obj=bpy.data.objects['Lucielle.'+name]
    obj.hide_set(True)
    obj.hide_render=True
v=world(bpy.data.objects['Lucielle.Face'])
from face import face_indices
_,_,first_iris=face_indices(bpy.data.objects['Lucielle.Face'])
eye=float(v[first_iris:,2].mean())
scale=86/(eye-float(v[:,2].min()))
parts=json.loads((folder/'locks.json').read_text())
suffix=''
if '--hair' in sys.argv:
    key=sys.argv[sys.argv.index('--hair')+1]
    library=CACHE.parent/'mh'/'styles'
    info=json.loads((library/'catalog.json').read_text())[key]
    if not key.replace('_','').isalnum():raise ValueError(key)
    part=json.loads((library/(key+'.json')).read_text())
    scalp=world(bpy.data.objects['Lucielle.Scalp'])
    size=np.array([scalp[:,0].max()*scale/79,((scalp[:,2].max()-eye)*scale+6)/139,scalp[:,1].max()*scale/101])
    coords=np.array(part['vertices']).reshape(-1,3)
    part['vertices']=(coords+[0,9,0])*size-[0,9,0]
    parts=[dict(part,**info,name=info['label'],shade=0,asset=info['original'])]
    suffix='-'+key
if study=='cartographer' and (folder/'pearls.json').is_file():
    parts.append(json.loads((folder/'pearls.json').read_text()))
collection=bpy.data.collections.new(title+' • Hair')
bpy.context.scene.collection.children.link(collection)
palette={}
for piece in parts:
    name=title+'.'+piece['name']
    pos=np.array(piece['vertices']).reshape(-1,3)
    x,y,z=pos.T
    verts=np.column_stack([x/scale,-z/scale,eye+(y+3)/scale])
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts.tolist(),[],np.array(piece['indices']).reshape(-1,3).tolist())
    mesh.update()
    for poly in mesh.polygons:poly.use_smooth=True
    obj=bpy.data.objects.new(name,mesh)
    collection.objects.link(obj)
    obj.parent=rig
    obj.parent_type='BONE'
    obj.parent_bone='head.x'
    bpy.context.view_layer.update()
    obj.matrix_world=Matrix.Identity(4)
    shade=piece['shade']
    if shade not in palette:
        mat=bpy.data.materials.new(title+' '+str(shade))
        if shade==3:mat.diffuse_color=(1.,.88,.66,1.)
        elif shade==2:mat.diffuse_color=(.94,.57,.18,1.)
        elif study=='cartographer':mat.diffuse_color=(.05+.01*shade,.044+.01*shade,.13+.035*shade,1.)
        else:mat.diffuse_color=(.22+shade*.04,.082+shade*.018,.041+shade*.008,1.)
        palette[shade]=mat
    for field in ('source','author','license','asset'):
        if field in piece:obj[field]=piece[field]
    mesh.materials.append(palette[shade])
bpy.context.view_layer.update()
assert np.max(abs(world(obj)-verts))<1e-5
bpy.ops.wm.save_as_mainfile(filepath=str(CACHE/('Animatric-'+title+suffix+'-v16.blend')),copy=True,compress=True)
