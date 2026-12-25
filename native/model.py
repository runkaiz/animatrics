"""Evaluate the original base inside Blender without loading any input scene."""
import sys
from pathlib import Path
import numpy as np
from controls import fields,resolve
import spec

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.local/native'
CACHE.mkdir(exist_ok=True,parents=True)
sys.path.insert(0,str(ROOT))
from base.geometry import make_body
from base.head import head

class Model:
    def __init__(self):
        self.fields=fields()
        self.default={k:v['default'] for k,v in self.fields.items()}
        self.source=self.default.copy()
        self.ctrl={}
        self.set({})
        self.original=self.capture()
        f=self.parts['Face']
        ids=np.flatnonzero(f.style==1)
        self.face_info=dict(style=f.style.tolist(),uv=f.uv.ravel().tolist(),
            upper=int(ids[24]),lower=int(ids[50+18+24]))
        self.seams=[]

    def set(self,values):
        ctrl=spec.parse(self,values)['controls']
        if ctrl==self.ctrl:return
        self.resolved=c=resolve(ctrl,self.fields)
        self.body,self.bones=make_body(c)
        face,ears=head(c)
        self.parts={'Body':self.body,'Face':face,'HumanEars':ears}
        self.ctrl=ctrl

    def capture(self):
        return {name:part.verts for name,part in self.parts.items()}

    @staticmethod
    def dimensions(data):
        floor=float(data['Body'][:,2].min())
        chin=float(data['Face'][:,2].min())
        crown=float(data['Face'][:,2].max())
        return crown-floor,crown-chin,floor

    def landmarks(self):
        bones={k:(p,q) for k,_,p,q in self.bones}
        points=[bones[k][0] for k in ('Spine','Neck','Head')]
        for side in ('Left','Right'):
            points.extend(bones[side+k][0] for k in ['UpperArm','LowerArm','Hand','UpperLeg','LowerLeg','Foot'])
            points.extend(bones[side+k][1] for k in ['Foot','Hand'])
        return np.asarray(points)

    def save(self,path,doc):
        import portable
        return portable.export(self,doc,path,0,blend=True)
