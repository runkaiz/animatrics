"""Geometry invariants for an independent build in Blender background mode."""
from pathlib import Path
import json
import bmesh
import numpy as np
from controls import FIELDS,PRESETS
from mathutils.bvhtree import BVHTree

def intersections(surface):
    v,f=surface.verts,surface.faces
    tree=BVHTree.FromPolygons(v,f)
    return sum(i<j and set(f[i]).isdisjoint(f[j]) for i,j in tree.overlap(tree))

def manifold(part):
    bm=bmesh.new()
    try:
        points=[bm.verts.new(xyz) for xyz in part.verts]
        for row in part.faces:bm.faces.new([points[i] for i in row])
        assert all(e.is_manifold for e in bm.edges)
        assert all(v.is_manifold for v in bm.verts)
        assert len(points)-len(bm.edges)+len(bm.faces)==2
    finally:bm.free()

def check(model):
    import spec
    model.set({})
    initial=model.capture()
    manifold(model.body)
    rig=[(k,parent) for k,parent,_,_ in model.bones]
    assert len(rig)==len(set(k for k,_ in rig))==54
    for s in model.parts.values():
        for w in s.weights:
            assert 1<=len(w)<=4 and abs(sum(w.values())-1)<1e-6 and min(w.values())>=0
            assert set(w)<=dict(rig).keys()
    assert intersections(model.body)==0
    for name,field in model.fields.items():
        outputs=[]
        for val in (field['min'],field['max']):
            config={name:val}
            if name in ('link_chest','link_face'):config['masculinity']=1
            if name.startswith('nipple'):config['show_nipples']=1
            if name=='male_anatomy':config['show_genitals']=1
            if name=='face_frame':config['link_face']=0
            model.set(config)
            data=model.capture()
            assert spec.report(model,data)['ok'],name
            assert [(k,p) for k,p,_,_ in model.bones]==rig
            if not np.array_equal(data['Body'],initial['Body']):
                hits=intersections(model.body)
                assert not hits,(name,val,hits)
            outputs.append(data)
        assert any(np.max(abs(outputs[0][k]-outputs[1][k]))>1e-6 for k in initial),name
    print('Passed control endpoints, measurements and topology',len(model.fields))
    for frame in (0,.5,1):
        model.set({'masculinity':frame})
        rest=model.body.verts
        arm=np.array([any('Arm' in k for k in w) for w in model.body.weights])
        for key in ('waist_fill','waist','waist_depth'):
            model.set({'masculinity':frame,key:1})
            assert np.max(abs(rest[arm]-model.body.verts[arm]))<1e-7
    print('Passed arm isolation on three frames')
    import random
    rng=random.Random(17)
    for j in range(36):
        c={key:round(rng.uniform(-.85,.85),3) for key in ('build','muscularity','softness','proportions','styling','facial_structure')}
        c.update(masculinity=j%3*.5,height=(145,170,195)[j%3],show_nipples=j%2,
                 show_genitals=(j//2)%2,male_anatomy=(j//4)%2)
        model.set(c)
        assert spec.report(model)['ok'],c
    print('Passed 36 combined frame and anatomy checks')
    root=Path(__file__).parent
    people=json.loads((root/'identities.json').read_text())
    for label in ('traveler','cartographer'):people[label]=json.loads((root/(label+'.json')).read_text())
    for person in people.values():
        assert set(person).isdisjoint(FIELDS)
        neutral=dict(person,link_face=0)
        model.set(neutral)
        before=model.capture()
        for name,expression in PRESETS.items():
            model.set(neutral|expression)
            after=model.capture()
            if expression:assert np.max(abs(after['Face']-before['Face']))>.0001
            assert np.array_equal(after['Body'],before['Body'])
            if name=='Blink':
                assert abs(after['Face'][model.face_info['upper'],2]-after['Face'][model.face_info['lower'],2])<.002
        model.set(neutral)
        assert np.array_equal(model.capture()['Face'],before['Face'])
    print('Passed identity isolation and expression cases',len(people)*len(PRESETS))
    model.set({})
