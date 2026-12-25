"""Compile the original parametric surfaces into a clean Blender scene."""
from pathlib import Path
import json
import bmesh,bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from controls import FIELDS
from appearance import colors,material,assign,iris_material,apply_iris
from spec import report
from base.head import head
from base.geometry import make_body

CREDIT='Animatrics Base by Animatrics | https://github.com/runkaiz/animatrics | CC BY 4.0 | https://creativecommons.org/licenses/by/4.0/'

def world(obj):
    e=obj.evaluated_get(bpy.context.evaluated_depsgraph_get())
    v=np.empty(len(e.data.vertices)*3,'f')
    e.data.vertices.foreach_get('co',v)
    m=np.asarray(e.matrix_world)
    return v.reshape(-1,3)@m[:3,:3].T+m[:3,3]

def expression_shapes(c):
    rest=dict(c,**dict.fromkeys(FIELDS,0.))
    for name,(_,lo,hi) in FIELDS.items():
        for sign in ((-1,1) if lo<0 else (1,)):
            face,_=head(dict(rest,**{name:sign}))
            yield name+('_negative' if sign<0 else ''),face.verts,max(0.,c[name]*sign)

def sculpt_keys(model,obj,c):
    # Local shape edits with fixed bone pivots. A pair of relative keys per
    # slider reaches the actual authored endpoints around this character.
    if obj.name=='Body':
        keys=('waist','waist_depth','waist_fill','ribs','neck','upper_arm','definition',
              'forearm','calf','thighs','glutes','seat_width','abdomen','chest','diameter')
        make=lambda values:make_body(values)[0]
        obj.shape_key_add(name='Basis',from_mix=False)
    else:
        keys=('skull_width','skull_height','skull_depth','jaw','chin','cheeks','bridge',
              'eye_spacing','eye_width','eye_height','eye_tilt','mouth_width')
        c=dict(c,**dict.fromkeys(FIELDS,0.))
        make=lambda values:head(values)[0]
    reference=np.asarray([v.co for v in obj.data.vertices])
    for key in keys:
        for end in ('min','max'):
            if c[key]==model.fields[key][end]:continue
            part=make(dict(c,**{key:model.fields[key][end]}))
            if np.max(abs(part.verts-reference))<1e-6:continue
            shape=obj.shape_key_add(name=key+'.'+end,from_mix=False)
            shape.data.foreach_set('co',part.verts.ravel())

def build_rig(model):
    arm=bpy.data.armatures.new('Animatrics Base')
    rig=bpy.data.objects.new('Animatrics',arm)
    bpy.context.scene.collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True)
    rig['Attribution']=CREDIT
    bpy.ops.object.mode_set(mode='EDIT')
    for name,parent,start,end in model.bones:
        bone=arm.edit_bones.new(name)
        bone.head=Vector(start);bone.tail=Vector(end)
        if parent:bone.parent=arm.edit_bones[parent]
        axis=(bone.tail-bone.head).normalized()
        bone.align_roll(Vector((0,0,1)) if abs(axis.z)<.9 else Vector((0,-1,0)))
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig

def construct(name,part,rig):
    geo=bpy.data.meshes.new(name)
    geo.from_pydata(part.verts.tolist(),[],part.faces)
    geo.update()
    if name!='Face':
        bm=bmesh.new()
        bm.from_mesh(geo)
        if any(not e.is_manifold for e in bm.edges):raise ValueError(name+' has open edges')
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(geo);bm.free()
    for face in geo.polygons:face.use_smooth=True
    uv=geo.uv_layers.new(name='UVMap')
    points=part.verts
    # Cylindrical layout with a per-loop wrap seam. Eye ink has local UVs.
    u=np.arctan2(points[:,0],-points[:,1])/(2*np.pi)+.5
    v=(points[:,2]-points[:,2].min())/max(.001,float(np.ptp(points[:,2])))
    for poly in geo.polygons:
        wrap=np.ptp(u[list(poly.vertices)])>.5
        for loop in poly.loop_indices:
            i=geo.loops[loop].vertex_index
            uv.data[loop].uv=part.uv[i] if part.style[i] else (u[i]+(wrap and u[i]<.5),v[i])
    obj=bpy.data.objects.new(name,geo)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=rig
    obj.select_set(True)
    groups={k:obj.vertex_groups.new(name=k) for k in sorted({k for row in part.weights for k in row})}
    for i,row in enumerate(part.weights):
        total=sum(row.values())
        if total<=0 or len(row)>4:raise ValueError('Invalid skin weights')
        for key,w in row.items():
            if w:groups[key].add([i],w/total,'REPLACE')
    return obj

def quality(body,split_uv=False):
    points=world(body)
    geo=body.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    faces=[tuple(p.vertices) for p in geo.polygons]
    tree=BVHTree.FromPolygons(points,faces)
    # glTF duplicates vertices at UV seams. Compare exact coordinates for
    # shared corners on import without welding nearby distinct surfaces.
    corners=[set(f) for f in faces] if not split_uv else [{tuple(points[v]) for v in f} for f in faces]
    hits=sum(i<j and corners[i].isdisjoint(corners[j]) for i,j in tree.overlap(tree))
    return dict(bodySelfIntersections=hits,exportGroundMm=round(float(points[:,2].min())*1000,5))

def pose_check(rig,body):
    rest=world(body)
    poses={}
    for name,axis,angle in [('LeftLowerArm',0,1.05),('RightLowerLeg',0,1.25),('LeftUpperArm',2,.9),
                             ('RightUpperLeg',0,.82),('LeftIndexProximal',0,.7),('Chest',1,.45)]:
        b=rig.pose.bones[name]
        b.rotation_mode='XYZ'
        b.rotation_euler[axis]=angle
        bpy.context.view_layer.update()
        delta=np.linalg.norm(world(body)-rest,axis=1)
        if not np.isfinite(delta).all() or delta.max()<.001:raise ValueError('Pose failed '+name)
        poses[name]=round(float(delta.max()*1000),3)
        b.rotation_euler[axis]=0
        bpy.context.view_layer.update()
    if np.max(abs(world(body)-rest))>1e-5:raise ValueError('Rest pose did not recover')
    return poses

def export(model,doc,path,lod=0,blend=False):
    path=Path(path).resolve()
    if type(lod)!=int or lod not in (0,1,2):raise ValueError('Invalid detail level')
    if path.suffix.lower()!=('.blend' if blend else '.glb'):raise ValueError('Unexpected output extension')
    if bpy.data.filepath or bpy.data.objects:raise RuntimeError('Export requires the empty builder scene')
    model.set(doc['controls'])
    checks=report(model)
    if not checks['ok']:raise ValueError(checks['errors'])
    settings=model.resolved
    palette=doc['appearance']
    try:
        rig=build_rig(model)
        mat=material(blend and palette['finish']=='cel')
        iris,image=iris_material(palette) if palette['finish']=='cel' else (None,None)
        counts={}
        morphs=[]
        for name,part in model.parts.items():
            if name=='HumanEars' and not doc['visibility']['ears']:continue
            if name=='Face':part=head(dict(settings,**dict.fromkeys(FIELDS,0.)))[0]
            obj=construct(name,part,rig)
            geo=obj.data
            assign(obj,colors(model,name,len(geo.vertices),palette),mat)
            if name=='Face':
                apply_iris(model,obj,iris)
                obj.shape_key_add(name='Basis',from_mix=False)
                for label,points,value in expression_shapes(settings):
                    shape=obj.shape_key_add(name=label,from_mix=False)
                    shape.data.foreach_set('co',points.astype('f').ravel())
                    shape.value=value
                    morphs.append(label)
            if name=='Body':
                body=obj
                if lod==0:
                    sub=obj.modifiers.new('Silhouette','SUBSURF')
                    sub.levels=sub.render_levels=1
                if lod==2:
                    dec=obj.modifiers.new('Low detail','DECIMATE')
                    dec.ratio=.62
                    group=obj.vertex_groups.new(name='Reduction')
                    group.add([v.index for v in geo.vertices if v.co.z>.02 and abs(v.co.x)<settings['height']*.002],1.,'REPLACE')
                    dec.vertex_group=group.name
                    dec.vertex_group_factor=1.
                if not blend and lod!=1:
                    bpy.context.view_layer.objects.active=obj
                    bpy.ops.object.modifier_apply(modifier=obj.modifiers[0].name)
                    if lod==2:obj.vertex_groups.remove(obj.vertex_groups['Reduction'])
                    for v in geo.vertices:
                        row=sorted([(g.group,g.weight) for g in v.groups if g.weight>0],key=lambda a:-a[1])
                        total=sum(w for _,w in row[:4])
                        if not total:raise ValueError('Unbound surface')
                        for j,(idx,val) in enumerate(row):
                            if j<4:obj.vertex_groups[idx].add([v.index],val/total,'REPLACE')
                            else:obj.vertex_groups[idx].remove([v.index])
            if blend and name in ('Face','Body'):sculpt_keys(model,obj,settings)
            obj.modifiers.new('Deform','ARMATURE').object=rig
            bpy.context.view_layer.update()
            counts[name]=len(obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data.loop_triangles)
        checks.update(quality(body))
        checks['poseDisplacementMm']=pose_check(rig,body)
        checks.update(lod=lod,triangles=counts,bones=len(model.bones),morphs=morphs,
                      parents={k:p for k,p,_,_ in model.bones},attribution=CREDIT)
        if checks['bodySelfIntersections']:checks['errors'].append('body intersections')
        if abs(checks['exportGroundMm'])>.3:checks['errors'].append('ground drift')
        checks['ok']=not checks['errors']
        bpy.context.view_layer.objects.active=rig
        if blend:
            for o in bpy.context.selected_objects:o.select_set(False)
            body.select_set(True)
            bpy.context.view_layer.objects.active=body
            for screen in bpy.data.screens:
                for area in screen.areas:
                    if area.type=='VIEW_3D':
                        space=area.spaces.active
                        space.region_3d.view_location=(0,0,settings['height']*.005)
                        space.region_3d.view_distance=2.65
                        space.region_3d.view_rotation=(.707107,.707107,0,0)
                        space.region_3d.view_perspective='ORTHO'
                        space.shading.color_type='VERTEX'
                        space.overlay.show_overlays=False
            bpy.context.scene['Character']=json.dumps(doc)
            bpy.context.scene['Attribution']=CREDIT
            bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True)
        else:
            result=bpy.ops.export_scene.gltf(filepath=str(path),export_format='GLB',use_selection=True,
                export_animations=False,export_skins=True,export_influence_nb=4,export_all_influences=False,
                export_morph=True,export_morph_normal=False,export_morph_tangent=False,
                export_yup=True,export_cameras=False,export_lights=False,export_extras=True,export_copyright=CREDIT)
            if 'FINISHED' not in result:raise RuntimeError('GLB export failed')
        checks['bytes']=path.stat().st_size
        path.with_suffix('.report.json').write_text(json.dumps(checks,indent=2))
        return checks
    finally:
        if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
        for obj in list(bpy.data.objects):bpy.data.objects.remove(obj,do_unlink=True)
        bpy.data.orphans_purge(do_recursive=True)
