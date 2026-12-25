"""Fit the cached Saitama patch to Lucielle's unscaled pelvis in millimetres."""
from pathlib import Path
import numpy as np

CACHE=Path(__file__).resolve().parents[1]/'.local/native/saitama.npz'

def fit(points):
    x,y,z=points.T
    u=-y
    # Rest landmarks in the donor's armature. Straighten the source axis
    # before bending sections along an arc, preserving their cross sections.
    origin=2.23
    t=np.maximum(u-origin,0)
    base=np.interp(u,[1.982,2.4022,2.8365,3.2778,3.7111,4.0617,4.3],
                     [11.0019,11.1137,11.2717,11.463,11.6791,11.8742,12.01])
    along=1.12
    turn=1.53
    angle=turn*np.minimum(t/along,1)
    r=36*along/turn
    end=np.maximum(t-along,0)*36
    normal=(z-base)*30
    front=65+44*(np.minimum(u,origin)-1.8)+r*np.sin(angle)+end*np.cos(turn)+normal*np.sin(angle)
    up=740+normal*np.cos(angle)-r*(1-np.cos(angle))-end*np.sin(turn)
    # Narrow only the perineal attachment as it enters the smaller pelvis.
    span=np.interp(u,[.60,1.1,1.65,1.90,2.15],[22,26,27,29,30])
    return np.column_stack((x*span,-front,up))

def load():
    with np.load(CACHE,allow_pickle=False) as d:
        pts=fit(d['points'])
        faces=np.split(d['indices'],np.cumsum(d['lengths'])[:-1])
        return pts,[tuple(map(int,f)) for f in faces],list(map(int,d['rim'])),d['uv']

def base_radius(x,theta):
    return 61.6-.013*x*x-6.7*(theta/1.65)**3

def join(bm,host,vertex,face,smooth=False):
    if smooth:
        return fill_base(host,vertex,face)
    # Landmark correspondence, starting on the upper midline. The small
    # posterior edges are retained instead of welding unrelated vertices.
    half=[0,.69,1.23,1.75,2.3,3.15,4.12,5.02,6.05,7.05,8.28,9,9.5,10,10.5,11]
    positions=half+[22-p for p in reversed(half[1:-1])]
    def anchor(u):
        a=int(u)
        return np.array(host[a].co.lerp(host[(a+1)%22].co,u-a))*1000
    # Build the receiving surface first. Its sagittal sections roll from
    # the lower abdomen across the underside, with no rectangular offset.
    targets=[]
    for u in positions:
        x,y,z=anchor(u)
        d=min(u,22-u)
        x*=.75
        theta=np.arctan2(772-z,-y)
        theta+=np.interp(d,[0,2,4,7,11],[.09,.07,.014,-.037,-.055])
        radius=base_radius(x,theta)
        targets.append([x,-radius*np.cos(theta),772-radius*np.sin(theta)])
    pts,faces,order,uv=load()
    # Harmonic falloff across the first few donor loops.
    edges=np.array([(a,b) for f in faces for a,b in zip(f,f[1:]+f[:1])],dtype=int)
    a,b=edges.T
    count=np.bincount(a,minlength=len(pts))
    delta=np.zeros_like(pts)
    fixed=targets-pts[order]
    # Diffuse host coordinates and morph weights together. Adjacent
    # vertices must not snap to different host keys at a nearest-point tie.
    weights=np.zeros((len(pts),len(host)))
    boundary=np.zeros((len(order),len(host)))
    for i,u in enumerate(positions):
        k=int(u)
        boundary[i,k]=1-(u-k)
        boundary[i,(k+1)%len(host)]=u-k
    for _ in range(15):
        delta[order]=fixed
        weights[order]=boundary
        delta=np.column_stack([np.bincount(a,weights=delta[b,k],minlength=len(pts))/count for k in range(3)])
        weights=np.column_stack([np.bincount(a,weights=weights[b,k],minlength=len(pts))/count for k in range(len(host))])
    delta[order]=fixed
    weights[order]=boundary
    pts+=delta
    graft=[vertex(*p,weights=wt) for p,wt in zip(pts,weights)]
    layer=bm.loops.layers.uv.new('Saitama')
    start=0
    for ids in faces:
        f=face(*(graft[i] for i in ids))
        for loop in f.loops:
            loop[layer].uv=uv[start]
            start+=1
    donor=[graft[i] for i in order]
    # Monotone zipper between the 30- and 22-edge loops.
    i=j=0
    positions.append(22)
    while i<22 or j<30:
        left=i+1 if i<22 else 100
        right=positions[j+1] if j<30 else 100
        vs=[host[i%22]]
        if left<=right+.34:
            i+=1
            vs.append(host[i%22])
        if right<=left+.34:
            vs.append(donor[(j+1)%30])
        vs.append(donor[j%30])
        if right<=left+.34:j+=1
        face(*vs)
    relax(bm,host,donor)

def clearance(obj,rig):
    """Clear the graft on the inside of each thigh as the hip flexes."""
    from model import coords
    from shapes import smooth
    data=obj.data
    layer=data.uv_layers['Saitama']
    donor={i for p in data.polygons if any(layer.data[k].uv.length>0 for k in p.loop_indices)
           for i in p.vertices}
    assert len(donor)==6412
    base=coords(data.shape_keys.key_blocks[0].data)
    x,y,z=base.T
    band=smooth((.075-abs(x))/.04)*smooth((.748-z)/.038)*smooth((z-.52)/.1)
    band[list(donor)]=0
    for suffix,sign in (('.l',1),('.r',-1)):
        key=obj.shape_key_add(name='Animatric thigh clearance'+suffix,from_mix=False)
        target=base.copy()
        target[:,0]+=.009*sign*band*smooth((sign*x-.001)/.008)
        key.data.foreach_set('co',target.ravel())
        driver=key.driver_add('value').driver
        driver.type='SCRIPTED'
        var=driver.variables.new()
        var.name='bend'
        var.type='TRANSFORMS'
        src=var.targets[0]
        src.id=rig
        src.bone_target='thigh'+suffix
        src.transform_type='ROT_Z'
        src.transform_space='LOCAL_SPACE'
        src.rotation_mode='SWING_TWIST_Z'
        driver.expression=f'min(1,max(0,({-sign}*bend-0.26)/0.54))'

def relax(bm,host,donor):
    from mathutils import Vector
    layers=list(bm.verts.layers.shape.values())
    core=set(donor)
    outer=set(host)
    gain={v:.68 for v in core}
    gain.update({v:.18 for v in outer})
    for factor in (.62,.55,.42,.3,.19,.10,.04):
        near={e.other_vert(v) for v in core for e in v.link_edges}-core-outer
        gain.update({v:factor for v in near})
        core.update(near)
    points=list(gain)
    coords={v:np.array(v.co)*1000 for v in points}
    for v in points:
        for e in v.link_edges:
            n=e.other_vert(v)
            if n not in coords:coords[n]=np.array(n.co)*1000
    allpoints=list(coords)
    ix={v:i for i,v in enumerate(allpoints)}
    p=np.array(list(coords.values()))
    edges=np.array([(ix[v],ix[e.other_vert(v)]) for v in points for e in v.link_edges])
    a,b=edges.T
    count=np.bincount(a)
    amount=np.array(list(gain.values()))[:,None]

    for _ in range(17):
        mean=np.column_stack([np.bincount(a,weights=p[b,k])/count for k in range(3)])
        p[:len(points)]+=amount*(mean-p[:len(points)])
    x,y,z=p[:len(points)].T
    theta=np.arctan2(772-z,-y)
    radius=np.hypot(772-z,y)
    # Blend out toward the attachment, retaining the donor's distal detail.
    influence=np.clip((72-radius)/12,0,1)
    influence=influence**2*(3-2*influence)
    correction=(base_radius(x,theta)-radius)*influence*.90
    y-=correction*np.cos(theta)
    z-=correction*np.sin(theta)
    # Spread the turn between the body and the denser donor loops.
    # Hold the outer silhouette and let the border move to the arc midpoint.
    for _ in range(5):
        length=np.linalg.norm(p[b]-p[a],axis=1)
        weights=np.clip(length,.3,6)**.90
        weights/=np.bincount(a,weights=weights)[a]
        mean=np.column_stack([np.bincount(a,weights=weights*p[b,k]) for k in range(3)])
        p[:len(points)]+=amount*(mean-p[:len(points)])
    for v in points:
        offset=Vector((p[ix[v]]-coords[v])*.001)
        v.co+=offset
        for layer in layers:v[layer]+=offset

def fill_base(host,vertex,face):
    """Evaluate the support surface alone on a regular symmetric quad grid."""
    rows=[]
    for j,theta in enumerate((.245,.338,.472,.621,.811,1.015,1.247,1.455,1.575,1.65),1):
        edge=host[j].co*1000
        row=[host[-j]]
        for k in (-1,0,1):
            x=edge.x*k*.5
            radius=base_radius(x,theta)
            wt=np.zeros(len(host))
            wt[j],wt[-j]=.5+.25*k,.5-.25*k
            row.append(vertex(x,-radius*np.cos(theta),772-radius*np.sin(theta),weights=wt))
        row.append(host[j])
        if rows:
            for k in range(4):face(rows[-1][k],rows[-1][k+1],row[k+1],row[k])
        rows.append(row)
    for end,row in ((host[0],rows[0]),(host[11],rows[-1])):
        for i in (0,2):face(end,row[i],row[i+1],row[i+2])
