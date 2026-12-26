"""Checks against the packaged character, with no construction inputs."""
from pathlib import Path
import json
import bpy
import numpy as np
from controls import FIELDS,PRESETS
from model import mesh,world
from spec import report

def check_face_rim(model):
    # Coincident vertices on the internal cap can pass a distance check
    # while their triangle normals point back into the skull. Every rim
    # edge must instead follow an actual edge of the outer face.
    model.set({})
    face=mesh(model.parts['Face']).data
    scalp=mesh(model.parts['Scalp']).data
    edges={e.key for e in face.edges}
    pairs={i:j for i,name,j in model.seams if name=='Face'}
    assert len(pairs)==46
    for seams in model.surface_seams:
        assert {i:j for i,name,j in seams if name=='Face'}==pairs
    for a,b in (e.vertices for e in scalp.edges):
        if a in pairs and b in pairs:
            assert tuple(sorted((pairs[a],pairs[b]))) in edges,(a,b)
    # Verify the custom normals stored in the packaged Blender asset.
    normals={loop.vertex_index:scalp.corner_normals[loop.index].vector.copy()
             for loop in scalp.loops if loop.vertex_index in pairs}
    for i,j in pairs.items():
        assert normals[i].dot(face.vertices[j].normal)>.999,(i,j)
    for key in ('mouth_open','lip_round','blink'):
        model.set({key:1.})
        assert report(model)['ok'],key
    model.set({})
    print('Face and scalp rim topology, normals and expression seams passed')

def check_lashes(model):
    field=model.fields['lash_wing']
    assert (field['group'],field['min'],field['default'],field['max'])==('Eyes and brows',-1,0,1)
    face=model.parts['Face']
    style=np.asarray(model.face_info['style'])
    lashes=(style==1) & ~np.asarray(model.paint['brow'],bool)
    assert np.bincount(style).tolist()==[1259,1074,132,266,68,0,1271]
    triangles=np.array([t.vertices[:] for t in mesh(face).data.loop_triangles])
    ink=triangles[lashes[triangles].all(axis=1)]

    # Measure the overhang at each outer corner relative to the eye whites.
    def reach(points):
        x=points[:,0]
        return np.array([(side*x[lashes]).max()-(side*x[style==2]).max() for side in (-1,1)])

    short=dict(lash_length=-1,lash_weight=-1)
    model.set(short)
    original=world(face)
    model.set(dict(short,lash_wing=1))
    assert np.all(reach(world(face))>reach(original))
    for pose in ({},dict(blink=.5),dict(blink=1),dict(eye_action=-1),dict(eye_action=1),
                 dict(lid_drop=-1),dict(lid_drop=1)):
        model.set(dict(short,lash_wing=-1,**pose))
        points=world(face)
        assert np.all(reach(points)<.001),pose
        a,b,c=points[ink].transpose(1,0,2)
        assert np.all(np.linalg.norm(np.cross(b-a,c-a),axis=1)>0),pose
        model.set(short|pose)
        assert np.array_equal(points[style==3],world(face)[style==3]),pose
    model.set(dict(short,lash_wing=0))
    assert np.array_equal(original,world(face))
    # Changing either frame should keep the chosen eye size, including
    # the corrective keys used by a partial blink with straight lashes.
    keys=face.data.shape_keys.key_blocks
    for frame in (dict(masculinity=1),dict(link_face=0,face_frame=1)):
        model.set(frame|dict(eye_height=.4,eye_width=-.2,blink=.5,lash_wing=-1))
        for prefix in ('Animatric.','Animatric.lash_wing.'):
            for key,value in [('eye_height',.4),('eye_width',-.2)]:
                assert np.isclose(keys[prefix+key].value,value)
                assert np.isclose(keys[prefix+'expr.blink.'+key].value,value*.5)
    model.set({})
    print('Lash wing range, eyelid tracking and reset passed')

def check_cheeks_and_lids(model):
    model.set({})
    face=model.parts['Face']
    rest=world(face)
    style=np.asarray(model.face_info['style'])
    skin=style==0
    lashes=(style==1) & ~np.asarray(model.paint['brow'],bool)
    # Keep every copy of each split paint edge, including the eye corners.
    rim={}
    for i in np.flatnonzero(lashes):
        rim.setdefault(tuple(rest[i]),[]).append(i)
    pairs=[(i,j) for i in np.flatnonzero(skin) for j in rim.get(tuple(rest[i]),[])]
    assert len(pairs)==120
    lid,lash=np.array(pairs).T

    # Select both cheeks on the neutral 170 cm frame and follow the same
    # vertices through each pose. The lower cheek must recede as it narrows.
    x,y,z=rest.T*1000
    cheek=skin & (abs(x)>22) & (abs(x)<60) & (y<-65) & (z>1437) & (z<1480)
    lower=cheek & (abs(x)>44) & (abs(x)<57) & (y<-68) & (z>1443) & (z<1464)
    edges=np.array([e.vertices[:] for e in mesh(face).data.edges])
    a,b=edges[cheek[edges].all(axis=1)].T
    assert len(a)>150 and lower.sum()>10
    temple=skin & (abs(x)>35) & (y<-30) & (z>1473) & (z<1575)
    u,v=edges[temple[edges].all(axis=1)].T
    # Follow near-vertical edges from the jaw towards the cheekbone.
    side=skin & (abs(x)>22) & (y>-58) & (y<0) & (z>1410) & (z<1500)
    i,j=edges[side[edges].all(axis=1)].T
    vertical=(abs(z[i]-z[j])>4) & (abs(y[i]-y[j])<4)
    i,j=i[vertical],j[vertical]
    assert len(u)>800 and len(i)>60
    model.set(dict(cheeks=-1))
    lean=world(face)[lower]
    assert np.all(abs(lean[:,0])<abs(rest[lower,0]))
    assert np.all(lean[:,1]-rest[lower,1]>.002)

    # Keep a broad jaw while bringing the lateral cheek in on both sides.
    from editor import FACE_PARTS
    broad=FACE_PARTS['Structure']['Broad']
    model.set(broad)
    wide=world(face)
    model.set(broad | dict(cheeks=-1))
    tapered=world(face)
    for side in (-1,1):
        outer=skin & (side*x>65) & (z>1451) & (z<1468) & (y<-20) & (y>-58)
        jaw=skin & (side*x>34) & (z>1420) & (z<1434) & (y<-20)
        assert outer.any() and jaw.any()
        dx=side*(wide[:,0]-tapered[:,0])
        assert dx[outer].mean()>.008 and abs(dx[jaw].mean())<.001

    # Straightening the rim should preserve the iris, brows and central opening.
    fixed=(style==3) | np.asarray(model.paint['brow'],bool)
    center=lid[(abs(x[lid])>42) & (abs(x[lid])<57)]
    for wing in (-1,0,1):
        for blink in (0,.5,1):
            model.set(dict(lash_wing=wing,blink=blink))
            original=world(face)
            model.set(dict(lash_wing=wing,blink=blink,eye_round=-1))
            shaped=world(face)
            assert np.array_equal(original[fixed],shaped[fixed])
            assert np.array_equal(shaped[lid],shaped[lash])
            if blink==1:
                assert np.array_equal(original,shaped)
            elif blink==0:
                assert np.ptp(shaped[center,2])>=.95*np.ptp(original[center,2])
                assert np.max(abs(shaped[lid,0]-original[lid,0]))>.001

    poses=list(PRESETS.values())
    for key,(_,lo,hi) in FIELDS.items():
        for value in (lo,hi):
            if value and {key:value} not in poses:poses.append({key:value})
    assert len(poses)==16  # Neutral, eleven signed targets and four blends.
    for identity,frame,jaw,wing in [('traveler',0,-.45,0),('cartographer',1,-.95,-.8)]:
        values=json.loads(Path(__file__).with_name(identity+'.json').read_text())
        values.update(face_frame=frame,cheeks=-1,jaw=jaw,lash_wing=wing)
        for pose in poses:
            model.set(values|pose)
            points=world(face)
            assert np.array_equal(points[lid],points[lash]),(identity,pose)
            normals=np.array([v.normal[:] for v in mesh(face).data.vertices])
            assert np.all((normals[a]*normals[b]).sum(axis=1)>.99),(identity,pose)
            # Match the cel material's light and threshold on either side.
            nx,ny,nz=normals[cheek].T
            assert np.all(-.36*abs(nx)-.55*ny+.75*nz>.12),(identity,pose)
            # At 90 degrees the light should sweep across the jaw once,
            # without reversing direction or casting patches under the brow.
            assert np.all((normals[u]*normals[v]).sum(axis=1)>.96),(identity,pose)
            nx,ny,nz=normals.T
            profile=.55*abs(nx)-.36*ny+.75*nz
            assert np.all(profile[temple]>.12),(identity,pose)
            assert np.all((profile[j]-profile[i])*np.sign(z[j]-z[i])>-.01),(identity,pose)
    model.set({})
    print('Lean cheeks, profile shading and split eyelid edges passed')

def check_mouth(model):
    from mathutils.bvhtree import BVHTree
    from appearance import colors
    from spec import DEFAULTS
    face=model.parts['Face']
    style=np.asarray(model.face_info['style'])
    center=world(face)[style==4].mean(axis=0)
    model.set({'mouth_open':1.})
    geo=mesh(face).data
    points=world(face)
    polygons=[tuple(poly.vertices) for poly in geo.polygons]
    tree=BVHTree.FromPolygons(points,polygons)
    paint=colors(model,'Face',len(points),DEFAULTS)
    # Cast through the lip opening at the tongue, rear wall and upper teeth.
    for height,role,minimum in [(0,'tongue',.01),(.002,'cavity',.04),(.004,'teeth',-.01)]:
        origin=center+[.00045,-.08,height]
        point,_,index,_=tree.ray_cast(origin,(0,1,0))
        assert index is not None and point.y-center[1]>minimum,role
        group=face.vertex_groups['Mouth.'+role].index
        for i in polygons[index]:
            assert style[i]==6 and any(g.group==group for g in geo.vertices[i].groups)
            assert np.allclose(geo.color_attributes['AnimatricsPaint'].data[i].color,paint[i],atol=1e-5)
        red,green,blue,_=paint[polygons[index][0]]
        if role=='cavity':assert red<.2 and green<.05
        if role=='tongue':assert red>.25 and green<.35
        if role=='teeth':assert min(red,green,blue)>.6
    model.set({})
    print('Open mouth depth and interior colors passed')

def check_neck(model):
    # Sample the middle and upper neck on the default 170 cm frame.
    for i, body in enumerate(model.surfaces):
        keys = body.data.shape_keys.key_blocks
        assert keys['Animatrics.Nape'].value == 1
        previous = None
        for neck in (-1, 0, 1):
            model.set(dict(neck=neck, male_anatomy=i % model.base_count,
                           show_genitals=1, show_nipples=int(i < model.base_count)))
            data = model.capture()
            assert report(model, data)['ok'], (i, neck)
            x, y, z = data['Body'].T
            sides = (y >= .010) & (y <= .070)
            widths = np.array([np.ptp(x[sides & (abs(z - h) < .003)]) for h in (1.405, 1.418)])
            if previous is not None:
                assert np.all(widths > previous + .010), (i, neck, widths)
            previous = widths
    model.set({})
    print('Middle and upper neck deformation passed on all eight body surfaces')


def check_face_parts(model):
    import editor, spec
    from controls import FACE_GROUPS
    initial = editor.new_character(model)['controls']
    assert initial['link_face'] == 0
    assert spec.parse(model, {'masculinity': 1})['controls']['link_face'] == 1
    seen, names = set(), set()
    for choices in editor.FACE_PARTS.values():
        keys = set(next(iter(choices.values())))
        assert keys.isdisjoint(seen)
        seen.update(keys)
        for name, values in choices.items():
            assert name not in names and set(values) == keys
            names.add(name)
            assert all(k == 'link_face' or model.fields[k]['group'] in FACE_GROUPS for k in keys)
            spec.parse(model, values)
    for structure in editor.FACE_PARTS['Structure'].values():
        settings = initial | structure | dict(blink=.3, cheeks=-1)
        model.set(settings)
        face = world(model.parts['Face'])
        model.set(settings | dict(masculinity=1))
        assert np.array_equal(face, world(model.parts['Face']))
        assert report(model)['ok']
    model.set({})
    print('Independent face parts and legacy frame link passed')


def check(model):
    check_face_parts(model)
    check_neck(model)
    check_face_rim(model)
    check_mouth(model)
    check_lashes(model)
    check_cheeks_and_lids(model)
    assert len(model.fields)==105 and len(model.surfaces)==8
    assert not bpy.data.libraries and not bpy.data.texts
    assert not any(bpy.utils.blend_paths(absolute=False,packed=False))
    assert all(img.packed_file or img.source in ('GENERATED','VIEWER') for img in bpy.data.images)
    assert len(bpy.data.meshes)==len(model.surfaces)+3 and len(bpy.data.armatures)==1
    assert not any('hair' in b.name.lower() for b in model.rig.data.bones)
    assert all(f.driver.is_valid for item in [*bpy.data.objects,*bpy.data.shape_keys]
               if item.animation_data for f in item.animation_data.drivers)
    for i,body in enumerate(model.surfaces):
        for frame in (0.,.5,1.):
            model.set(dict(male_anatomy=i%4,show_genitals=1,show_nipples=int(i<4),masculinity=frame))
            assert body is model.parts['Body'] and body.visible_get() and not body.hide_render
            assert sum(o.visible_get() for o in model.surfaces)==1
            assert sum(not o.hide_render for o in model.surfaces)==1
            info=report(model)
            assert info['ok'],(i,frame,info['errors'])
    print('All eight stored surfaces passed visibility, height and seam checks')
    model.set({})
    body=model.parts['Body']
    ids={g.index for g in body.vertex_groups if 'arm' in g.name or 'shoulder' in g.name}
    arms=np.array([sum(g.weight for g in v.groups if g.group in ids)>.5 for v in mesh(body).data.vertices])
    assert arms.sum()>1000
    for frame in (0.,.5,1.):
        model.set(dict(masculinity=frame))
        rest=world(body)
        for key in ('waist','waist_fill','waist_depth'):
            model.set({key:1.,'masculinity':frame})
            d=np.linalg.norm(world(body)-rest,axis=1)
            assert d[arms].max()<1e-5 and d.max()>.001,key
    print('Waist isolation passed')
    for identity in ('traveler','cartographer'):
        values=json.loads(Path(__file__).with_name(identity+'.json').read_text())
        assert set(values).isdisjoint(FIELDS)
        model.set(values)
        rest=model.capture()
        for label,expr in PRESETS.items():
            model.set(values|expr)
            data=model.capture()
            if expr:assert np.max(abs(data['Face']-rest['Face']))>.0001,label
            if label=='Blink':
                upper,lower=[model.face_info[k] for k in ('upper','lower')]
                assert abs(data['Face'][upper,2]-data['Face'][lower,2])<.002
            assert np.max(abs(data['Body']-rest['Body']))<1e-5
            model.set(values)
            assert np.max(abs(world(model.parts['Face'])-rest['Face']))<1e-6
    print('Independent expressions and reset passed')
    model.set({})
