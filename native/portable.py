"""Export the selected evaluated surfaces with an independent deformation rig."""
from collections import defaultdict
import json,re
from pathlib import Path
import bpy,numpy as np
from mathutils import Matrix,Vector
from model import mesh,world,coords
from controls import FIELDS
from model import CREDIT
from appearance import colors,material,assign,iris_material,apply_iris
from spec import report

def joints(model):
    rig=model.rig
    bones=rig.pose.bones
    def loc(name,tail=False):
        b=bones[name]
        return rig.matrix_world@(b.tail if tail else b.head)
    hips=(loc('thigh.l')+loc('thigh.r'))*.5
    yield 'Root',None,Vector((0,0,0)),Vector((0,0,.08))
    yield 'Hips','Root',hips,loc('spine_01.x')
    parent='Hips'
    for label,src in zip(('Spine','Spine2','Chest','UpperChest','Neck','Head'),
                         ('spine_01','spine_02','spine_03','spine_04','neck','head')):
        yield label,parent,loc(src+'.x'),loc(src+'.x',True)
        parent=label
    for side,s in (('Left','.l'),('Right','.r')):
        for start,chain in [('UpperChest',[('Shoulder','shoulder'),('UpperArm','arm'),('LowerArm','forearm'),('Hand','hand')]),
                            ('Hips',[('UpperLeg','thigh'),('LowerLeg','leg'),('Foot','foot'),('Toes','toes_01')])]:
            parent=start
            for label,src in chain:
                yield side+label,parent,loc(src+s),loc(src+s,True)
                parent=side+label
        for digit in ('thumb','index','middle','ring','pinky'):
            parent=side+'Hand'
            for i,label in enumerate(('Proximal','Intermediate','Distal'),1):
                src=('' if i==1 else 'c_')+digit+str(i)+s
                name=side+digit.title()+label
                yield name,parent,loc(src),loc(src,True)
                parent=name

def mapped(name):
    mid={'root.x':'Hips','neck.x':'Neck','head.x':'Head','duzi':'Spine',
         'spine_01.x':'Spine','spine_02.x':'Spine2','spine_03.x':'Chest','spine_04.x':'UpperChest'}
    if name in mid:return mid[name]
    if name.startswith('Breast'):return 'Chest'
    if name.startswith(('Anus','Butt','Vagina','vag')):return 'Hips'
    base,_,suffix=name.lower().rpartition('.')
    if suffix not in ('l','r'):return None
    side='Left' if suffix=='l' else 'Right'
    for prefix,label in [('arm_','UpperArm'),('c_arm_','UpperArm'),('forearm_','LowerArm'),
                         ('leg_','LowerLeg'),('thigh_','UpperLeg'),('hand','Hand'),
                         ('foot','Foot'),('shoulder','Shoulder')]:
        if base.startswith(prefix):return side+label
    if 'toe' in base:return side+'Toes'
    if base.endswith('_base'):return side+'Hand'
    match=re.fullmatch(r'(?:c_)?(index|middle|ring|pinky|thumb)([123])',base)
    if match:return side+match[1].title()+('Proximal','Intermediate','Distal')[int(match[2])-1]
    return None

def skin_weights(model,o,geo):
    defs=model.rig.data.bones
    ids={g.index:mapped(g.name) for g in o.vertex_groups if g.name in defs and defs[g.name].use_deform}
    unknown=set()
    weights=[]
    for v in geo.vertices:
        total=defaultdict(float)
        for g in v.groups:
            if g.group not in ids or not g.weight:continue
            target=ids[g.group]
            if not target:
                unknown.add(o.vertex_groups[g.group].name)
                target='Hips'
            total[target]+=g.weight
        top=sorted(total.items(),key=lambda item:-item[1])[:4]
        denominator=sum(w for _,w in top)
        if not denominator:raise ValueError('Unweighted body vertex '+str(v.index))
        weights.append({k:w/denominator for k,w in top})
    if unknown:raise ValueError('Unmapped bones '+str(sorted(unknown)))
    return weights

def expressions(model,settings):
    # Sample signed channels in both directions at the selected identity.
    neutral=dict(settings,**{k:0. for k in FIELDS})
    model.set(neutral)
    base=world(model.parts['Face'])
    targets={}
    for k,(_,minimum,maximum) in FIELDS.items():
        for direction in ((-1,1) if minimum<0 else (1,)):
            model.set(dict(neutral,**{k:direction}))
            name=k+('_negative' if direction<0 else '')
            targets[name]=(world(model.parts['Face']),max(0.,settings[k]*direction))
    model.set(neutral)
    return base,targets

def export(model,doc,path,lod=0):
    if type(lod)!=int or lod not in (0,1,2):raise ValueError('Expected LOD 0, 1 or 2')
    path=Path(path)
    if path.suffix.lower()!='.glb':raise ValueError('Expected .glb output')
    settings=doc['controls']
    model.set(settings)
    checks=report(model)
    if not checks['ok']:raise ValueError('Invalid character '+str(checks['errors']))
    context=bpy.context
    active=context.view_layer.objects.active
    previous=list(context.selected_objects)
    generated=[]
    data_blocks=[]
    mat=iris=image=None
    try:
        face,targets=expressions(model,settings)
        bones=list(joints(model))
        bpy.ops.object.select_all(action='DESELECT')
        arm=bpy.data.armatures.new('Animatrics')
        rig=bpy.data.objects.new('Animatrics',arm)
        generated.append(rig)
        context.scene.collection.objects.link(rig)
        context.view_layer.objects.active=rig
        rig.select_set(True)
        bpy.ops.object.mode_set(mode='EDIT')
        for name,parent,start,end in bones:
            b=arm.edit_bones.new(name)
            b.head=start;b.tail=end
            if parent:b.parent=arm.edit_bones[parent]
            axis=(end-start).normalized()
            b.align_roll(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,-1,0)))
        bpy.ops.object.mode_set(mode='OBJECT')
        mat=material()
        if doc['appearance']['finish']=='cel':iris,image=iris_material(doc['appearance'])
        counts={}
        poses={}
        for name,obj in model.parts.items():
            if name=='HumanEars' and not doc['visibility']['ears']:continue
            evaluated=mesh(obj)
            weights=skin_weights(model,obj,evaluated.data) if name=='Body' else None
            geo=bpy.data.meshes.new_from_object(evaluated,preserve_all_data_layers=True,depsgraph=context.evaluated_depsgraph_get())
            data_blocks.append(geo)
            geo.transform(evaluated.matrix_world)
            geo.name='Export '+name
            # Never carry the author's material slots, shape keys or driver data.
            out=bpy.data.objects.new(name,geo)
            generated.append(out)
            context.scene.collection.objects.link(out)
            out.parent=rig
            out.matrix_world=Matrix.Identity(4)
            out.select_set(True)
            for attr in list(geo.color_attributes):geo.color_attributes.remove(attr)
            values=colors(model,name,len(geo.vertices),doc['appearance'])
            assign(out,values,mat)
            if name=='Face' and geo.uv_layers.get('UV_Edit'):
                for layer in list(geo.uv_layers):
                    if layer.name!='UV_Edit':geo.uv_layers.remove(layer)
            while len(geo.uv_layers)>1:geo.uv_layers.remove(geo.uv_layers[-1])
            if name=='Face':apply_iris(model,out,iris)
            # Evaluate so material and UV changes are reflected in the export.
            out.vertex_groups.clear()
            if weights is not None:
                for key,_,_,_ in bones:out.vertex_groups.new(name=key)
                for _,part,i in model.seams:
                    if part=='Body':weights[i]={'Head':1.}
                for i,row in enumerate(weights):
                    for key,value in row.items():out.vertex_groups[key].add([i],value,'REPLACE')
            else:
                out.vertex_groups.new(name='Head').add(list(range(len(geo.vertices))),1.,'REPLACE')
            if name=='Face':
                assert np.max(abs(coords(geo.vertices)-face))<1e-5
                out.shape_key_add(name='Basis',from_mix=False)
                for key,(points,value) in targets.items():
                    morph=out.shape_key_add(name=key,from_mix=False)
                    morph.data.foreach_set('co',points.astype('f').ravel())
                    morph.value=value
            if lod and name=='Body':
                context.view_layer.objects.active=out
                dec=out.modifiers.new('Reduction','DECIMATE')
                dec.ratio=(1.,.68,.30)[lod]
                # Protect the neck rim and finger tips.
                group=out.vertex_groups.new(name='Reduction')
                group.add([v.index for v in geo.vertices if .018<v.co.z<settings['height']*.008 and abs(v.co.x)<settings['height']*.0017],1.,'REPLACE')
                dec.vertex_group=group.name
                dec.vertex_group_factor=1.
                bpy.ops.object.modifier_apply(modifier=dec.name)
                out.vertex_groups.remove(out.vertex_groups['Reduction'])
                for v in list(geo.vertices):
                    values=sorted([(g.group,g.weight) for g in v.groups if g.weight>0],key=lambda t:-t[1])
                    total=sum(w for _,w in values[:4])
                    if not total:raise ValueError('Lost weight on reduction')
                    for j,(index,value) in enumerate(values):
                        if j<4:out.vertex_groups[index].add([v.index],value/total,'REPLACE')
                        else:out.vertex_groups[index].remove([v.index])
            out.modifiers.new('Skin','ARMATURE').object=rig
            counts[name]=len(geo.loop_triangles)
            if name=='Body':body=out
            if name=='Scalp':cap=out
        context.view_layer.update()
        rest=world(body)
        from mathutils.kdtree import KDTree
        kd=KDTree(len(rest))
        for i,p in enumerate(rest):kd.insert(p,i)
        kd.balance()
        scalp=world(model.parts['Scalp'])
        seam_pairs=[(i,kd.find(scalp[i])[1]) for i,n,j in model.seams if n=='Body']
        def seam(points,cap):
            return float(max(np.linalg.norm(points[j]-cap[i]) for i,j in seam_pairs))
        checks['exportGroundMm']=float(rest[:,2].min())*1000
        checks['exportSeamMm']=seam(rest,scalp)*1000
        if abs(checks['exportGroundMm'])>.25 or checks['exportSeamMm']>.25:
            raise ValueError(('LOD drift',checks['exportGroundMm'],checks['exportSeamMm']))
        for bone,axis,angle in [('LeftLowerArm',0,.95),('RightLowerLeg',0,1.15),('LeftUpperArm',2,.75),('Head',1,.45)]:
            b=rig.pose.bones[bone]
            b.rotation_mode='XYZ'
            b.rotation_euler[axis]=angle
            context.view_layer.update()
            delta=np.linalg.norm(world(body)-rest,axis=1)
            if not np.isfinite(delta).all() or delta.max()<.001:raise ValueError('Pose failed '+bone)
            if bone=='Head':
                checks['turnedSeamMm']=seam(world(body),world(cap))*1000
                if checks['turnedSeamMm']>.25:raise ValueError(('Turned seam',checks['turnedSeamMm']))
            poses[bone]=round(float(delta.max()*1000),2)
            b.rotation_euler[axis]=0
            context.view_layer.update()
        if np.max(abs(world(body)-rest))>1e-5:raise ValueError('Rest pose did not recover')
        context.view_layer.objects.active=rig
        result=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
            export_animations=False,export_skins=True,export_influence_nb=4,export_all_influences=False,
            export_morph=True,export_morph_normal=False,export_morph_tangent=False,
            export_yup=True,export_copyright=CREDIT,export_cameras=False,export_lights=False,export_extras=False)
        if 'FINISHED' not in result:raise RuntimeError('GLB export failed')
        checks.update(attribution=CREDIT,lod=lod,bytes=path.stat().st_size,triangles=counts,bones=len(bones),
                      poseDisplacementMm=poses,morphs=list(targets),parents={k:p for k,p,_,_ in bones})
        path.with_suffix('.report.json').write_text(json.dumps(checks,indent=2))
        return checks
    finally:
        if context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
        for o in reversed(generated):bpy.data.objects.remove(o,do_unlink=True)
        for data in data_blocks:
            if data.users==0:bpy.data.meshes.remove(data)
        if mat:bpy.data.materials.remove(mat)
        if iris:bpy.data.materials.remove(iris);bpy.data.images.remove(image)
        if 'arm' in locals():bpy.data.armatures.remove(arm)
        for obj in previous:obj.select_set(True)
        context.view_layer.objects.active=active
        model.set(settings)
