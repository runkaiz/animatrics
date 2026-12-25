"""Fit a separate head shell to Lucielle's existing face and neck boundaries."""
from collections import Counter,defaultdict
import math
import bpy
import numpy as np
from mathutils import Matrix

def boundary(obj,xyz,start,size):
    mesh=obj.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
    edges=Counter(k for f in mesh.polygons for k in f.edge_keys)
    adj=defaultdict(list)
    for (i,j),count in edges.items():
        if count==1:
            adj[i].append(j)
            adj[j].append(i)
    loop=[start]
    while True:
        i=loop[-1]
        if len(adj[i])!=2:raise ValueError('Unexpected rim on '+obj.name)
        candidates=[j for j in adj[i] if j not in loop]
        if not candidates:break
        loop.append(max(candidates,key=lambda k:xyz[k,0]))
    if len(loop)!=size or start not in adj[loop[-1]]:raise ValueError('Incompatible '+obj.name)
    return loop

def build(parts,data,rig):
    face=boundary(parts['Face'],data['Face'],2263,60)
    body=boundary(parts['Body'],data['Body'],12200,76)
    if face[14]!=2297 or body[12]!=12219:raise ValueError('Unexpected head landmarks')
    verts,polys,seams=[],[],[]
    def vertex(p):
        verts.append(p)
        return len(verts)-1
    def edge(name,idx):
        i=vertex(data[name][idx])
        seams.append((i,name,idx))
        return i
    # Follow the forehead clockwise through one temple, around the nape,
    # and back up the opposite side. The endpoints coincide at each temple.
    ring=[edge('Face',face[i]) for i in range(-14,15)]
    ring.extend(edge('Body',body[i]) for i in range(11,-12,-1))
    center=np.array([0.,.010,1.254])
    radius=np.array([.069,.077,.077])
    rim=(np.array(verts)-center)/radius
    lengths=np.linalg.norm(rim,axis=1)
    tilt=np.arccos(rim[:,1]/lengths)
    az=np.unwrap(np.arctan2(rim[:,0],rim[:,2]))
    n=len(ring)
    # Use twice as many samples around the crown. Keep every source
    # boundary edge intact and fan out inside the first row.
    def split(values,wrap=0):
        nxt=np.roll(values,-1)
        nxt[-1]+=wrap
        return np.column_stack((values,(values+nxt)/2)).ravel()
    lengths=split(lengths)
    tilt=split(tilt)
    az=split(az,2*math.pi)
    n*=2
    # Redistribute the arcs gradually toward a regular ring at the occiput.
    # Preserve the exact surface positions at both original rims.
    for step in range(1,19):
        t=step/19
        fade=t*t*(3-2*t)
        angle=az*(1-fade)+(np.arange(n)-28)*(2*math.pi/n)*fade
        phi=(1-t)*tilt
        unit=np.column_stack([np.sin(angle)*np.sin(phi),np.cos(phi),np.cos(angle)*np.sin(phi)])
        r=1+(lengths-1)*np.maximum(0,1-t*2.1)**2
        row=[vertex(p) for p in center+unit*radius*r[:,None]]
        if step==1:
            for k,i in enumerate(ring):
                polys.extend([(ring[k-1],row[2*k-2],row[2*k-1]),
                              (ring[k-1],row[2*k-1],i),(i,row[2*k-1],row[2*k])])
        else:
            for k in range(n):
                polys.append((ring[k-1],row[k-1],row[k],ring[k]))
        ring=row
    pole=vertex(center+[0,radius[1],0])
    for k in range(n):polys.append((ring[k-1],pole,ring[k]))

    # The chin and the neck separate below the jaw. Span this region on
    # both sides and share the points on the midline.
    middle={}
    for side in (1,-1):
        lower=[edge('Body',body[side*i]) for i in range(26,38)]
        jaw=[lower[0]]+[edge('Face',face[side*i]) for i in range(22,30)]
        if side>0:
            middle[0]=edge('Body',body[38])
            middle[3]=edge('Face',face[30])
        lower.append(middle[0])
        jaw.append(middle[3])
        rows=[lower]
        for step in (1,2):
            t=step/3
            row=[lower[0]]
            for i in range(1,13):
                if i==12 and side<0:
                    row.append(middle[step])
                    continue
                u=i*9/12
                j=min(8,int(u))
                p=np.array(verts[jaw[j]])*(1-(u-j))+np.array(verts[jaw[j+1]])*(u-j)
                point=(1-t)*np.array(verts[lower[i]])+t*p
                point[2]-=.0015*math.sin(math.pi*t)*i/12
                row.append(vertex(point))
            middle[step]=row[-1]
            rows.append(row)
        rows.append(jaw)
        for a,b in zip(rows,rows[1:]):
            i=j=0
            while i+1<len(a) or j+1<len(b):
                left=(i+1)*(len(b)-1)
                right=(j+1)*(len(a)-1)
                face_ids=[a[i]]
                if left<=right:
                    i+=1
                    face_ids.append(a[i])
                if right<=left:
                    face_ids.append(b[j+1])
                face_ids.append(b[j])
                if right<=left:j+=1
                ids=list(dict.fromkeys(face_ids))
                if len(ids)>2:polys.append(ids[::side])
    mesh=bpy.data.meshes.new('Animatric head shell')
    mesh.from_pydata(verts,[],[p[::-1] for p in polys])
    mesh.update()
    for p in mesh.polygons:p.use_smooth=True
    shell=bpy.data.objects.new('Lucielle.Scalp',mesh)
    bpy.context.scene.collection.objects.link(shell)
    shell.parent=rig
    shell.matrix_world=Matrix.Identity(4)
    shell.vertex_groups.new(name='head.x').add(list(range(len(verts))),1.,'REPLACE')
    shell.modifiers.new('Head rig','ARMATURE').object=rig
    bpy.context.view_layer.update()
    return shell,seams

def ears(rig):
    """Optional paired pinnae on the head bone, independent of Lucielle's cat ears."""
    verts,faces=[],[]
    n=40
    for side in (1,-1):
        rings=[]
        # From the embedded back through the helix and antihelix to the bowl.
        for radius,depth in ((.09,-10),(.63,-8),(.91,-4),(1,0),(.95,3.4),
                             (.84,4.4),(.75,2.6),(.66,.8),(.56,2.2),(.46,2.6),
                             (.33,.9),(.18,-.2),(.08,-.4)):
            row=[]
            for j in range(n):
                a=j*math.tau/n
                c,s=math.cos(a),math.sin(a)
                h=radius*s
                across=radius*c*(1+.24*h)
                # Tilt the long axis back slightly and taper into the lobe.
                z=1213+19*h
                y=14+11*across+4*h
                x=62+depth+6*h+5*across
                row.append(len(verts))
                verts.append((side*x*.001,y*.001,z*.001))
            if rings:
                prev=rings[-1]
                for j in range(n):
                    faces.append((prev[j-1],prev[j],row[j],row[j-1])[::side])
            rings.append(row)
        faces.extend((rings[0][::-side],rings[-1][::side]))
    mesh=bpy.data.meshes.new('Animatric ears')
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    for p in mesh.polygons:p.use_smooth=True
    obj=bpy.data.objects.new('Lucielle.HumanEars',mesh)
    bpy.context.scene.collection.objects.link(obj)
    obj.parent=rig
    obj.matrix_world=Matrix.Identity(4)
    obj.vertex_groups.new(name='head.x').add(list(range(len(verts))),1.,'REPLACE')
    obj.modifiers.new('Head rig','ARMATURE').object=rig
    bpy.context.view_layer.update()
    return obj
