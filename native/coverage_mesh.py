"""Smooth chest variants for the Lucielle cage. Retain every outer key and weight."""
import bmesh,bpy,numpy as np
from mathutils import Vector
from mathutils.kdtree import KDTree

def loops(model):
    from model import coords
    body=model.body
    sample=body.shape_key_add(name='Coverage sample',from_mix=True)
    rest=coords(sample.data)
    body.shape_key_remove(sample)
    result=[]
    for sign in (-1,1):
        ids=np.where(np.linalg.norm(rest-[sign*.056,-.104,1.032],axis=1)<.012)[0]
        if len(ids)!=313:raise ValueError('Unexpected chest topology')
        result.append(ids)
    return result

def plain(model,original,border,regions):
    from model import world,coords
    obj=original.copy()
    obj.data=original.data.copy()
    obj.name=original.name+'.Plain'
    original.users_collection[0].objects.link(obj)
    # Match the original cage in Basis space even after a pelvic replacement.
    tree=KDTree(len(obj.data.vertices))
    for v in obj.data.vertices:tree.insert(v.co,v.index)
    tree.balance()
    bm=bmesh.new()
    bm.from_mesh(obj.data)
    bm.verts.ensure_lookup_table()
    basis=coords(model.keys[0].data)
    cuts=[]
    for region in regions:
        ids=set()
        for i in region:
            _,idx,d=tree.find(basis[i])
            if d>1e-6:raise ValueError('Chest mapping failed')
            ids.add(bm.verts[idx])
        if len(ids)!=len(region):raise ValueError('Ambiguous chest mapping')
        cuts.append(ids)
    layers=list(bm.verts.layers.shape.values())
    deform=bm.verts.layers.deform.active
    for cut in cuts:
        boundary={e.other_vert(v) for v in cut for e in v.link_edges}-cut
        if len(boundary)!=24:raise ValueError('Unexpected chest rim')
        bmesh.ops.delete(bm,geom=list(cut),context='VERTS')
        links={e.link_loops[0].link_loop_next.vert:e.link_loops[0].vert
               for v in boundary for e in v.link_edges if e.is_boundary and e.other_vert(v) in boundary}
        ring=[min(boundary,key=lambda v:v.index)]
        for _ in range(23):ring.append(links[ring[-1]])
        assert set(ring)==boundary and links[ring[-1]]==ring[0]
        # Interpolate a shallow cap from the rim and its next outside loop.
        outside=[next(e.other_vert(v) for e in v.link_edges if e.other_vert(v) not in boundary) for v in ring]
        rim=np.array([[v[k] for k in layers] for v in ring])
        ext=np.array([[v[k] for k in layers] for v in outside])
        center=rim.mean(0)
        lift=.66*(center-ext.mean(0))
        weights=[dict(v[deform]) for v in ring]
        mean={k:sum(w.get(k,0) for w in weights)/24 for k in set().union(*weights)}
        made=[]
        def vertex(i,t):
            points=center+t*(rim[i]-center)+(1-t*t)*lift
            v=bm.verts.new(Vector(points[0]))
            for k,p in zip(layers,points):v[k]=Vector(p)
            for k,val in mean.items():v[deform][k]=val*(1-t)+weights[i].get(k,0)*t
            made.append(v)
            return v
        prev=ring
        for t in (.7,.36):
            row=[vertex(i,t) for i in range(24)]
            for i in range(24):bm.faces.new((prev[i-1],prev[i],row[i],row[i-1])).smooth=True
            prev=row
        pole=vertex(0,0)
        for i in range(24):bm.faces.new((prev[i-1],prev[i],pole)).smooth=True
        assert all(e.is_manifold and e.is_contiguous for v in made+ring for e in v.link_edges)
    bm.normal_update()
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()
    # Use a solid material so the packed skin texture cannot draw the detail back.
    obj.data.materials.clear()
    obj.data.materials.append(bpy.data.materials.get('Animatric clay') or bpy.data.materials.new('Animatric clay'))
    for p in obj.data.polygons:p.material_index=0
    bpy.context.view_layer.update()
    src=world(original)
    verts=world(obj)
    tree=KDTree(len(verts))
    for i,p in enumerate(verts):tree.insert(p,i)
    tree.balance()
    seams=[]
    for i,part,j in border:
        if part=='Body':
            _,j,d=tree.find(src[j])
            assert d<1e-5
        seams.append((i,part,j))
    return obj,seams
