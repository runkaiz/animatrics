"""Fit MakeHuman Jewelry 01 pearl studs to the Cartographer's ear lobes."""
from pathlib import Path
from zipfile import ZipFile
import json
root=Path(__file__).resolve().parents[1]/'.local'
source='https://files.makehumancommunity.org/asset_packs/jewelry01/jewelry01_cc0.zip'
folder='clothes/toigo_pearl_earrings/'
with ZipFile(root/'mh/jewelry01.zip') as pack:
    mesh=pack.read(folder+'pearl_earrings.obj').decode()
    garment=pack.read(folder+'toigo_pearl_earrings.mhclo').decode()
    for text in (mesh,garment):
        if '# license CC0' not in text.splitlines()[:10]:raise ValueError('Unexpected asset license')
points=[]
indices=[]
for line in mesh.splitlines():
    words=line.split()
    if not words:continue
    if words[0]=='v':points.append(tuple(map(float,words[1:4])))
    if words[0]=='f':
        ids=[int(v.split('/')[0])-1 for v in words[1:]]
        if min(ids)<0 or max(ids)>=len(points):raise ValueError('Invalid OBJ face')
        for j in range(1,len(ids)-1):indices.extend([ids[0],ids[j],ids[j+1]])
vertices=[]
for side in (-1,1):
    group=[v for v in points if v[0]*side>0]
    axes=list(zip(*group))
    centers=[(min(a)+max(a))/2 for a in axes]
    scale=11/max(max(a)-min(a) for a in axes)
    for i,v in enumerate(points):
        if v[0]*side>0:
            x,y,z=[(a-b)*scale for a,b in zip(v,centers)]
            points[i]=(x+side*72,y-24,z-.5)
for v in points:vertices.extend(round(p,5) for p in v)
out=root/'cartographer/pearls.json'
out.parent.mkdir(exist_ok=True)
out.write_text(json.dumps(dict(name='Pearl earrings',shade=3,vertices=vertices,indices=indices,
    source=source,asset=folder+'pearl_earrings.obj',license='CC0',author='Toigo / MRT'),separators=(',',':')))
