"""Run with Blender -b -Y on the supplied donor. Cache only its external patch."""
from collections import Counter, defaultdict
from pathlib import Path
import bpy
import numpy as np
from mathutils.bvhtree import BVHTree

obj=bpy.data.objects['Saitama']
mesh=obj.data
slot=obj.material_slots.find('Dick')
assert slot>=0
selected=[p for p in mesh.polygons if p.material_index==slot]
ids=sorted({i for p in selected for i in p.vertices})
index={v:i for i,v in enumerate(ids)}
points=np.array([obj.matrix_world@mesh.vertices[i].co for i in ids],dtype=float)
faces=[tuple(index[i] for i in p.vertices) for p in selected]
edges=Counter(tuple(sorted((a,b))) for face in faces for a,b in zip(face,face[1:]+face[:1]))
border=defaultdict(list)
for (i,j),count in edges.items():
    assert count in (1,2)
    if count==1:
        border[i].append(j)
        border[j].append(i)
assert (len(ids),len(faces),len(border))==(6412,6422,30)
assert len(ids)-len(edges)+len(faces)==1
# Center front toward the character's left, as in the host boundary.
rim=[index[20294],index[20281]]
while len(rim)<len(border):
    nxt,=[i for i in border[rim[-1]] if i!=rim[-2]]
    assert nxt not in rim
    rim.append(nxt)
assert rim[0] in border[rim[-1]] and rim[15]==index[0]
uv=mesh.uv_layers.active.data
tree=BVHTree.FromPolygons(points,faces)
hits=[(i,j) for i,j in tree.overlap(tree) if i<j and set(faces[i]).isdisjoint(faces[j])]
print('Source patch',len(points),len(faces),'overlap pairs',len(hits))
path=Path(__file__).resolve().parents[1]/'.local/native/saitama.npz'
path.parent.mkdir(parents=True,exist_ok=True)
np.savez_compressed(path,points=points,rim=rim,ids=ids,lengths=[len(f) for f in faces],
                    indices=[i for f in faces for i in f],uv=[uv[i].uv[:] for p in selected for i in p.loop_indices])
