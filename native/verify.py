"""Regression checks against the supplied mesh and its saved key mix."""
import numpy as np
from model import world
import bpy

def seam_error(m,data):
    return max(np.linalg.norm(data['Scalp'][i]-data[k][j]) for i,k,j in m.seams)

def check_frames(m):
    # Reference measurements at identical height, with the original rig enabled.
    rig=m.rig
    def span(name):
        return (rig.matrix_world@rig.pose.bones[name+'.l'].head-
                rig.matrix_world@rig.pose.bones[name+'.r'].head).length
    for height,heads in [(145,5.5),(170,5.75),(205,6.)]:
        previous=None
        for amount in (0,.25,.5,.75,1):
            m.set(dict(masculinity=amount,height=height,heads=heads))
            data=m.capture()
            h,head,low=m.dimensions(data)
            assert abs(h-height*.01)<1e-5 and abs(h/head-heads)<.0001
            assert seam_error(m,data)<.00001 and np.isfinite(data['Body']).all()
            assert abs(m.keys['BreastsSize'].value-(.45-1.45*amount*(2-amount)))<1e-5
            pts=data['Body']/m.root.scale.x
            # The palms sit outside this band.
            width=np.ptp(pts[(pts[:,2]>.74)&(pts[:,2]<.815)&(abs(pts[:,0])<.15),0])
            for sign in (-1,1):
                foot=pts[(pts[:,0]*sign>0)&(pts[:,2]<.09)]
                assert abs(foot[foot[:,1]>.012,2].min()-foot[foot[:,1]<-.035,2].min())<.0001
            sample=(span('arm'),span('hand'),float(width))
            if previous:
                assert sample[0]>previous[0] and sample[1]>previous[1] and sample[2]<previous[2]
            previous=sample
            if height==170:print('frame, shoulder pivots, hand targets, hip width in cm',amount,
                                 *[round(x*100,2) for x in (sample[0],sample[1],width*m.root.scale.x)])
    m.set(m.default)

def check_skeleton(m):
    from skeleton import FIELDS,landmarks
    def measure(settings):
        m.set(settings)
        data=m.capture()
        h,span,low=m.dimensions(data)
        assert abs(h-settings.get('height',170)*.01)<.0002,(settings,h)
        assert abs(h/span-settings.get('heads',5.75))<.001
        assert abs(low)<.0002 and seam_error(m,data)<.00001
        p=landmarks(m.rig)
        dist=lambda a,b:(p[a]-p[b]).length
        return [dist(6,7)+dist(7,8),dist(0,1),dist(3,4)+dist(4,5),
                dist(3,11),dist(6,14),dist(5,10),dist(8,9)]
    baseline=measure({})
    for j,(key,(_,lo,hi)) in enumerate(FIELDS.items()):
        small=measure({key:lo})
        large=measure({key:hi})
        print(key,'cm',*(round(v[j]*100,2) for v in (small,baseline,large)))
        assert small[j]<baseline[j]<large[j],key
    for h,n in [(145,5.5),(170,5.75),(205,6.)]:
        for i in range(4):
            spec={k:v[1+((i+j*(i//2))%2)] for j,(k,v) in enumerate(FIELDS.items())}
            measure(dict(spec,height=h,heads=n,barefoot=i%2,masculinity=i/3,male_anatomy=i%len(m.bodies)))
    m.set(m.default)

def check(m):
    obj=m.body
    assert len(obj.data.vertices)==13517
    assert len(m.keys)==138 and len(m.rig.data.bones)==687
    assert len(m.fields)==104
    for spec in (m.source,m.default,dict(height=145,heads=5.5),
                 dict(height=205,heads=6.,chest=1.,hip=.55,upper_arm=.65)):
        m.set(spec)
        data=m.capture()
        assert seam_error(m,data)<1e-5
        height,head,low=m.dimensions(data)
        assert abs(height-spec['height']*.01)<.00001
        assert abs(height/head-spec['heads'])<.0001
        assert abs(low)<.00001
        if spec is m.source:
            origin=m.dimensions(m.original)[2]
            error=max(np.max(np.abs(v-data[key]-[0,0,origin])) for key,v in m.original.items())
            print('Maximum source error (mm)',error*1000)
            assert error<.00001
    m.set(m.default)
    from linked import LINKS
    for sign in (-1,1):
        raw=dict(waist=.2,masculinity=.5,height=182)
        m.set({**raw,**{key:sign for key in LINKS}})
        linked_mesh=m.capture()
        baked=raw.copy()
        for key in m.resolved.keys():
            field=m.fields[key]
            offset=sum(link['changes'].get(key,(0,0))[int(sign>0)] for link in LINKS.values())
            baked[key]=max(field['min'],min(field['max'],raw.get(key,m.default[key])+offset))
            assert abs(m.resolved[key]-baked[key])<1e-5,key
        m.set(baked)
        individual=m.capture()
        for part in ('Body','Face','Scalp'):
            assert np.max(abs(individual[part]-linked_mesh[part]))<.0001,part
    m.set(m.default)
    for frame in (0.,.5,1.):
        for size in (-1.,.25,1.):
            m.set(dict(masculinity=frame,link_chest=0,chest=size))
            assert abs(m.keys['BreastsSize'].value-size)<1e-5
    check_frames(m)
    check_skeleton(m)
    base=world(obj)
    for name,field in m.fields.items():
        if name in ('male_anatomy','show_nipples','show_genitals'):continue
        facial=name=='facial_structure' or field['group'] in ('Face shape','Eyes and brows','Nose and mouth','Expression')
        endpoints=[]
        for value in (field['min'],field['max']):
            spec={name:value}
            if name in ('link_face','link_chest'):spec['masculinity']=1.
            if name=='face_frame':spec['link_face']=0.
            m.set(spec)
            data=m.capture()
            assert seam_error(m,data)<1e-5,name
            part={'Skull':'Scalp','Ears':'HumanEars'}.get(field['group'],'Face' if facial or name=='link_face' else 'Body')
            v=data[part]
            assert np.isfinite(v).all()
            endpoints.append(v)
            if name in m.mapping:
                assert abs(m.keys[m.mapping[name]].value-value)<1e-5,name
            height,head,low=m.dimensions(m.capture())
            assert abs(height-m.ctrl['height']*.01)<.0001,(name,height)
            assert abs(height/head-m.resolved['heads'])<.001,(name,height/head)
        assert np.max(abs(endpoints[1]-endpoints[0]))>.0001,name
    m.set(m.default)
    assert np.max(abs(world(obj)-base))<.00001
    assert not any(not d.driver.is_valid for d in obj.data.shape_keys.animation_data.drivers)
    from mathutils import Quaternion
    from mathutils.bvhtree import BVHTree
    mesh=m.parts['Scalp'].data
    faces=[tuple(p.vertices) for p in mesh.polygons]
    before=m.head.matrix_basis.copy()
    try:
        m.head.matrix_basis=before@Quaternion((0,1,0),.65).to_matrix().to_4x4()
        bpy.context.view_layer.update()
        data=m.capture()
        assert seam_error(m,data)<1e-5
        tree=BVHTree.FromPolygons(data['Scalp'],faces)
        assert not any(i<j and set(faces[i]).isdisjoint(faces[j]) for i,j in tree.overlap(tree))
    finally:
        m.head.matrix_basis=before
        bpy.context.view_layer.update()
    m.set({'masculinity':1,'link_face':0,'face_frame':0})
    separate=m.capture()
    m.set({'masculinity':0})
    assert np.max(abs(m.capture()['Face']-separate['Face']))<.00001
    m.set({'masculinity':1})
    assert np.max(abs(m.capture()['Face']-separate['Face']))>.001
    for i in range(1,len(m.bodies)):check_swap(m,i)
    m.set(m.default)
    print('Passed source, face linkage, presets, head turn and slider endpoints')

def check_swap(m,choice):
    from mathutils.kdtree import KDTree
    from mathutils.bvhtree import BVHTree
    from model import mesh
    alternate=m.bodies[choice]
    assert len(alternate.data.shape_keys.key_blocks)==len(m.keys)+(2 if choice==2 else 0)
    for frame in (0.,.5,1.):
        params=dict(m.source,masculinity=frame,eye_spacing=.35,jaw=-.25,hip=.15)
        m.set(params)
        v=world(m.body)
        tree=KDTree(len(v))
        for i,p in enumerate(v):tree.insert(p,i)
        tree.balance()
        m.set(dict(params,male_anatomy=choice))
        data=m.capture()
        assert alternate.visible_get() and not m.body.visible_get()
        assert seam_error(m,data)<1e-5
        alt=data['Body']
        assert np.isfinite(alt).all()
        assert max(tree.find(p)[2] for p in alt if abs(p[0])>.05 or p[2]>.83 or p[2]<.62)<.00001
        faces=[tuple(p.vertices) for p in mesh(alternate).data.polygons]
        bvh=BVHTree.FromPolygons(alt,faces)
        hits=[(i,j) for i,j in bvh.overlap(bvh) if i<j and not set(faces[i])&set(faces[j])
              and abs(alt[faces[i][0],0])<.04 and .66<alt[faces[i][0],2]<.81]
        assert not hits,(frame,len(hits))
        m.set(params)
        assert m.body.visible_get() and not alternate.visible_get()
        assert np.max(abs(world(m.body)-v))<1e-5
    print('Passed pelvic patch, frame independence and unchanged outer mesh')

def check_saved():
    from model import Model,PARTS
    ctrl=bpy.data.objects['Animatric Controls']
    rig=bpy.data.objects['Lucielle.Rig.Body']
    body=bpy.data.objects['Lucielle.Body']
    for name in ('Scalp','HumanEars'):
        part=bpy.data.objects['Lucielle.'+name]
        assert part.modifiers['Head rig'].object==rig
    if 'styling' in ctrl:
        resolved=bpy.data.objects['Animatric Resolved']
        ctrl['styling']=.6
        ctrl['heads']=5.75
        ctrl.update_tag()
        bpy.context.view_layer.update()
        assert abs(resolved['heads']-5.60)<1e-5
        ctrl['styling']=0.
    if 'skull_height' in ctrl:
        import json
        from pathlib import Path
        from face import GROUPS
        studies=json.loads(Path(__file__).with_name('identities.json').read_text())
        keys={key for group in GROUPS.values() for key in group}|{'face_frame'}
        previous={key:ctrl[key] for key in keys|{'link_face'}}
        ctrl['link_face']=0.
        for name,study in studies.items():
            assert study.keys()<=keys,name
            for key in keys:ctrl[key]=float(study.get(key,0))
            ctrl.update_tag()
            bpy.context.view_layer.update()
            data={k:world(bpy.data.objects['Lucielle.'+k]) for k in ('Body','Face','Scalp')}
            stature,length,_=Model.dimensions(data)
            assert abs(stature-ctrl['height']/100)<1e-5,name
            assert abs(stature/length-ctrl['heads'])<.0001,name
            for part in ('Face','Scalp','Hair','Bangs','HumanEars'):
                obj=bpy.data.objects['Lucielle.'+part]
                assert np.isfinite(world(obj)).all(),(part,name)
                assert all(d.driver.is_valid for d in obj.data.shape_keys.animation_data.drivers if d.data_path.startswith('key_blocks["Animatric.')),(part,name)
        for key,value in previous.items():ctrl[key]=value
        print('Passed saved head studies without hair in measurement inputs')
    alt=bpy.data.objects['Lucielle.Body.Male']
    graft=bpy.data.objects.get('Lucielle.Body.Saitama')
    smooth=bpy.data.objects.get('Lucielle.Body.Smooth')
    for choice in range(3 if graft and smooth else 2 if graft else 1,-1,-1):
        choice=float(choice)
        ctrl['male_anatomy']=choice
        ctrl['link_face']=0.
        ctrl['face_frame']=.4
        ctrl['jaw']=.2
        ctrl.update_tag()
        bpy.context.view_layer.update()
        assert alt.visible_get()==(choice==1) and body.visible_get()==(choice==0)
        if graft:assert graft.visible_get()==(choice==2)
        if smooth:assert smooth.visible_get()==(choice==3)
        jaw=bpy.data.objects['Lucielle.Face'].data.shape_keys.key_blocks['Animatric.jaw']
        assert abs(jaw.value-(.2+.74*.4))<1e-5
    for h,n,t in [(170,5.75,0),(185,5.85,.5)]:
        ctrl['height']=float(h)
        ctrl['heads']=float(n)
        ctrl['upper_arm']=float(t)
        ctrl.update_tag()
        bpy.context.view_layer.update()
        data={k:world(bpy.data.objects['Lucielle.'+k]) for k in (*PARTS,'Scalp')}
        a,b,z=Model.dimensions(data)
        assert abs(a-h/100)<1e-5 and abs(a/b-n)<.0001
        assert abs(body.data.shape_keys.key_blocks['Animatric.upper_arm'].value-t)<1e-5
    from skeleton import FIELDS,landmarks
    # Confirm each control survives serialization and the two limb solvers
    # produce the same segment lengths after a change in proportions.
    for extreme in (1,2):
        for key,limits in FIELDS.items():ctrl[key]=float(limits[extreme])
        ctrl.update_tag()
        for mode in (0.,1.):
            for side in ('.l','.r'):
                for end in ('hand','foot'):
                    rig.pose.bones['c_'+end+'_ik'+side]['ik_fk_switch']=mode
            rig.update_tag()
            bpy.context.view_layer.update()
            p=landmarks(rig)
            lengths=[(p[a]-p[b]).length for a,b in [(6,7),(7,8),(3,4),(4,5),(5,10),(8,9)]]
            if mode==0:ik=lengths
            else:assert np.allclose(ik,lengths,atol=.0001),(ik,lengths)
    for key in FIELDS:ctrl[key]=0.
    ctrl.update_tag()
    rig.pose.bones['c_hand_ik.l']['ik_fk_switch']=1.
    rig.update_tag()
    bpy.context.view_layer.update()
    bone=rig.pose.bones['c_arm_fk.l']
    bone.rotation_mode='XYZ'
    for amount in (0.,.5,1.):
        ctrl['masculinity']=amount
        ctrl.update_tag()
        bpy.context.view_layer.update()
        assert abs(body.data.shape_keys.key_blocks['Animatric.frame'].value-amount)<1e-5
        before=world(body)
        bone.rotation_euler.x+=.7
        bpy.context.view_layer.update()
        assert np.max(abs(world(body)-before))>.05
        bone.rotation_euler.x-=.7
        bpy.context.view_layer.update()
    print('Passed saved rig, drivers and arm pose')
