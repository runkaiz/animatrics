"""Alternate external pelvic surface on a copy of the native cage."""
import math
import bmesh,bpy
from mathutils import Vector
from mathutils.kdtree import KDTree

# Ordered loop on this version of Lucielle. Keep it shared with the torso.
RIM=(1439,1440,1443,1453,1455,1460,1450,1452,1456,2698,2697,4446,
     4362,4363,3147,3143,3141,3151,3146,3144,3134,3131)

def replace_region(obj,donor=False):
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    rim=[bm.verts[i] for i in RIM]
    boundary=set(rim)
    assert all(bm.edges.get((a,b)) for a,b in zip(rim,rim[1:]+rim[:1]))
    # Flood only the enclosed surface and the disconnected insert.
    remove=set()
    pending=[bm.verts[2790],bm.verts[890]]
    while pending:
        v=pending.pop()
        if v in remove or v in boundary:continue
        remove.add(v)
        if len(remove)>1200:raise ValueError('Incompatible anatomy boundary')
        pending.extend(e.other_vert(v) for e in v.link_edges)
    assert len(remove)==1135
    bmesh.ops.delete(bm,geom=list(remove),context='VERTS')
    assert all(len(bm.edges.get((a,b)).link_faces)==1 for a,b in zip(rim,rim[1:]+rim[:1]))
    keys=bm.verts.layers.shape
    basis=keys[obj.data.shape_keys.key_blocks[0].name]
    layers=[keys[k.name] for k in obj.data.shape_keys.key_blocks]
    # Carry the surrounding pelvis morphs into the patch. Exclude the
    # original opening controls from the closed replacement.
    def shifts(v):
        return [v[layer]-v[basis] for layer in layers]
    border_delta=[shifts(v) for v in rim]
    center=[sum((row[i] for row in border_delta),Vector())/len(rim) for i in range(len(layers))]
    group=obj.vertex_groups['root.x'].index
    deform=bm.verts.layers.deform.active
    created=[]
    if donor:
        import numpy as np
        rim_shifts=np.asarray(border_delta)
        shared=np.asarray(center)
    def vertex(x,y,z,edge=0,blend=0,weights=None):
        p=Vector((x,y,z))*.001
        v=bm.verts.new(p)
        v[deform][group]=1.
        if weights is not None and weights.any():
            mix=np.einsum('i,ijk->jk',weights,rim_shifts)+(1-weights.sum())*shared
            for layer,offset in zip(layers,mix):
                v[layer]=p+Vector(offset)
        else:
            for i,layer in enumerate(layers):
                v[layer]=p+center[i].lerp(border_delta[edge][i],blend)
        created.append(v)
        return v
    new_faces=[]
    def face(*vs):
        f=bm.faces.new(vs)
        f.smooth=True
        new_faces.append(f)
        return f
    if donor:
        import graft
        graft.join(bm,rim,vertex,face,smooth=donor=="smooth")
    else:
        # A single continuous neutral surface, with no internal opening.
        # Cross sections follow the midline from the pubis to the perineum.
        guides=[(-60,762),(-65,755),(-69,746),(-70,736),(-68,725),
                (-64,713),(-54,702),(-36,702),(-15,711),(1,718)]
        rows={}
        for j,(y,z) in enumerate(guides,1):
            row={-4:rim[-j],4:rim[j]}
            for c in range(-3,4):
                if 2<j<6 and -2<c<2:continue
                k=j if c>=0 else -j
                a,b,d=rim[k][basis]*1000
                t=abs(c)/4
                f=t*t
                # Slightly fuller paired lower contour.
                fullness=math.sin(t*math.pi)**2*math.exp(-((j-7.3)/1.6)**2)
                row[c]=vertex(a*t,b*f+y*(1-f)-2*fullness,d*f+z*(1-f)-4*fullness,k,f)
            rows[j]=row
        for j in range(1,10):
            lo,hi=rows[j],rows[j+1]
            for k in range(-4,4):
                if 2<=j<6 and -2<=k<2:continue
                face(lo[k],lo[k+1],hi[k+1],hi[k])
        for row,end in ((rows[1],rim[0]),(rows[10],rim[11])):
            for k in range(-4,4,2):face(end,row[k],row[k+1],row[k+2])
        prev=([rows[2][k] for k in range(-2,3)]+[rows[j][2] for j in range(3,6)]+
              [rows[6][k] for k in range(2,-3,-1)]+[rows[j][-2] for j in range(5,2,-1)])
        # Relaxed external form. Each section turns with the centerline.
        for y,z,rx,ry,tilt in [
            (-76,735,10,13,26),(-83,725,10.5,11,52),(-87,711,10,10.5,75),
            (-88,696,9.8,10,88),(-88,686,9.7,10,90),(-88,682,10.5,10.7,90),
            (-88,677,10,10.4,90),(-88,672,8,8.2,90),(-88,669,4,4,90)]:
            row=[]
            for k in range(16):
                a=(k-2)*math.pi/8
                c=math.cos(a)*ry
                row.append(vertex(rx*math.sin(a),y-c*math.sin(math.radians(tilt)),z+c*math.cos(math.radians(tilt))))
            for k in range(16):face(prev[k-1],prev[k],row[k],row[k-1])
            prev=row
        tip=vertex(0,-88,668)
        for k in range(16):face(prev[k-1],prev[k],tip)
    # Orient against the retained border without recalculating artist normals elsewhere.
    queue=[bm.edges.get((rim[0],rim[1]))]
    todo=set(new_faces)
    while queue:
        edge=queue.pop()
        fresh=[f for f in edge.link_faces if f in todo]
        if len(fresh)!=1:continue
        f=fresh[0]
        if not edge.is_contiguous:f.normal_flip()
        todo.remove(f)
        queue.extend(f.edges)
    assert not todo and all(e.is_manifold and e.is_contiguous for v in created for e in v.link_edges)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

def make_variant(model,donor):
    from model import world
    original=model.body
    alt=original.copy()
    alt.data=original.data.copy()
    alt.name={False:'Lucielle.Body.Male',True:'Lucielle.Body.Saitama','smooth':'Lucielle.Body.Smooth'}[donor]
    original.users_collection[0].objects.link(alt)
    replace_region(alt,donor)
    bpy.context.view_layer.update()
    assert alt.data.shape_keys!=original.data.shape_keys
    # Subdivision reorders the vertex indices. Match the untouched neck
    # boundary in the source pose once, independently of slider values.
    vertices=world(alt)
    source=world(original)
    kd=KDTree(len(vertices))
    for i,p in enumerate(vertices):kd.insert(p,i)
    kd.balance()
    seams=[]
    for i,n,j in model.seams:
        if n=='Body':
            _,j,dist=kd.find(source[j])
            assert dist<1e-5,dist
        seams.append((i,n,j))
    return alt,seams

def install(model):
    import graft
    model.alternate,seams=make_variant(model,False)
    model.bodies=[model.body,model.alternate]
    model.seam_sets=[model.seams,seams]
    donor_available=graft.CACHE.is_file()
    if donor_available:
        donor,seams=make_variant(model,True)
        graft.clearance(donor,model.rig)
        model.bodies.append(donor)
        model.seam_sets.append(seams)
    model.prop('male_anatomy','External anatomy (0 original, 1 procedural, 2 donor, 3 smooth)',0,3 if donor_available else 1,0.,'Anatomy',1)
    model.prop('show_genitals','Show genital detail',0,1,1.,'Visibility',1)
    model.prop('show_nipples','Show nipple detail',0,1,1.,'Visibility',1)
    model.ctrl.update_tag()
    bpy.context.view_layer.update()
    neutral,seams=make_variant(model,'smooth')
    model.base_count=len(model.bodies)+1
    import coverage_mesh
    regions=coverage_mesh.loops(model)
    model.surfaces=model.bodies+[neutral]
    model.surface_seams=model.seam_sets+[seams]
    for i in range(model.base_count):
        plain,seams=coverage_mesh.plain(model,model.surfaces[i],model.surface_seams[i],regions)
        model.surfaces.append(plain)
        model.surface_seams.append(seams)
    if donor_available:
        model.bodies.append(neutral)
        model.seam_sets.append(model.surface_seams[model.base_count-1])
    for i,obj in enumerate(model.surfaces):
        for prop in ('hide_viewport','hide_render'):
            expr=f'((floor(v+0.5) if g>=0.5 else {model.base_count-1})+({model.base_count} if n<0.5 else 0))!={i}'
            model.drive(obj.driver_add(prop),expr,v='male_anatomy',g='show_genitals',n='show_nipples')
