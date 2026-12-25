"""Check expression isolation on the saved rig, without changing the file."""
from pathlib import Path
import sys,json,numpy as np,bpy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from face import GROUPS,face_indices
from expression import PRESETS,FIELDS
from model import world
studies=json.loads((here/'identities.json').read_text())
studies['Traveler']=json.loads((here/'traveler.json').read_text())
studies['Cartographer']=json.loads((here/'cartographer.json').read_text())
ctrl=bpy.data.objects['Animatric Controls']
face=bpy.data.objects['Lucielle.Face']
upper,lower,_=face_indices(face)
def capture(expr):
    for k in FIELDS:ctrl[k]=float(expr.get(k,0))
    ctrl.update_tag()
    bpy.context.view_layer.update()
    return world(face)
for name,study in studies.items():
    assert FIELDS.keys().isdisjoint(study),name
    ctrl['link_face']=0.
    for k in ['face_frame',*(k for group in GROUPS.values() for k in group)]:
        ctrl[k]=float(study.get(k,0))
    neutral=capture({})
    original={k:ctrl[k] for k in ctrl.keys() if k not in FIELDS}
    for mood,expr in PRESETS.items():
        result=capture(expr)
        assert np.isfinite(result).all()
        if expr:assert np.max(abs(result-neutral))>.0005,(name,mood)
        if mood=='Blink':
            gap=abs(result[upper,2]-result[lower,2])
            assert gap<.002,(name,gap)
        assert all(ctrl[k]==v for k,v in original.items())
        assert np.max(abs(capture({})-neutral))<1e-6,(name,mood)
print('Expression reset and identity isolation passed',len(studies)*len(PRESETS),'cases')
