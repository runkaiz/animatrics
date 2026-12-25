"""Animatrics Base 1.0. Original ring topology, coordinates in meters, Z up.
CC BY 4.0 · Animatrics · https://github.com/runkaiz/animatrics
"""
from math import sin,cos,sqrt,pi,exp
import numpy as np

def sat(t):return max(0.,min(1.,t))
def ease(t):
    t=sat(t)
    return t*t*(3-2*t)
def mix(a,b,t):
    t=sat(t)
    return {a:1-t,b:t}
def bell(t):return exp(-t*t)

class Surface:
    def __init__(self):
        self.verts=[];self.faces=[];self.weights=[];self.style=[];self.uv=[]
    def point(self,p,w,kind=0,uv=(0,0)):
        self.verts.append(tuple(p))
        self.weights.append({w:1.} if isinstance(w,str) else w)
        self.style.append(kind);self.uv.append(uv)
        return len(self.verts)-1
    def ring(self,n,fn,w,kind=0):
        return [self.point(fn(2*pi*j/n),w,kind) for j in range(n)]
    def connect(self,a,b,skip=()):
        assert len(a)==len(b)
        for j in range(len(a)):
            if j not in skip:
                k=(j+1)%len(a)
                self.faces.append((a[j],a[k],b[k],b[j]))
    def cap(self,row,p,w):
        end=self.point(p,w)
        for j in range(len(row)):self.faces.append((row[j-1],row[j],end))
    def contour(self,center,delta):
        # Add concentric rings within a regular grid cell. Zero relief is a
        # smooth interpolation, so toggles never change the vertex indices.
        patch=[f for f in self.faces if center in f]
        assert len(patch)==4
        perimeter={}
        for f in patch:
            self.faces.remove(f)
            for a,b in zip(f,f[1:]+f[:1]):
                if center not in (a,b):perimeter[a]=b
        row=[min(perimeter)]
        for _ in range(7):row.append(perimeter[row[-1]])
        base=np.array(self.verts[center])
        offsets=np.array([self.verts[i] for i in row])-base
        w=self.weights[center]
        for i,t in enumerate((.87,.66,.47,.33,.24,.16,.09)):
            points=base+t*offsets+delta(offsets,i)
            new=[self.point(pt,w) for pt in points]
            self.connect(row,new)
            row=new
        self.verts[center]=base+delta(np.zeros((1,3)),7)[0]
        for i in range(len(row)):self.faces.append((row[i-1],row[i],center))

    def relax(self,ids,steps=3,strength=.45):
        # Local surface fairing only at junctions. Index order is invariant.
        neighbors={i:set() for i in ids}
        for f in self.faces:
            for j,i in enumerate(f):
                if i in neighbors:neighbors[i].update((f[j-1],f[(j+1)%len(f)]))
        for _ in range(steps):
            new={}
            for i,row in neighbors.items():
                if not row:continue
                mean=[sum(self.verts[j][k] for j in row)/len(row) for k in range(3)]
                new[i]=tuple(a+(b-a)*strength for a,b in zip(self.verts[i],mean))
            for i,p in new.items():self.verts[i]=p
    def finish(self):
        # Remove unused interior grid samples at sockets in stable order.
        ids=sorted({v for row in self.faces for v in row})
        remap={i:j for j,i in enumerate(ids)}
        self.faces=[tuple(remap[i] for i in row) for row in self.faces]
        self.verts=np.array([self.verts[i] for i in ids],dtype='f')
        self.weights=[self.weights[i] for i in ids]
        self.style=np.array([self.style[i] for i in ids])
        self.uv=np.array([self.uv[i] for i in ids])
        return self

def socket(rows,start,end):
    n=len(rows[0])
    return ([rows[0][i%n] for i in range(start,end)]+
            [r[end%n] for r in rows[:-1]]+
            [rows[-1][i%n] for i in range(end,start,-1)]+
            [r[start%n] for r in rows[:0:-1]])

def make_body(c):
    o=Surface()
    bones=[]
    def bone(name,parent,a,b):
        bones.append((name,parent,a,b))
        return name
    # Work in a 170 cm design frame. Joint centers and surface use the same
    # lengths, so changes of build never cause the binding to lag the skin.
    H=c['height']/100
    scale=H/1.70
    chin=1.70-1.70/c['heads']
    shoulder=chin-.096-.012*c['neck_length']
    pelvis=.876+.006*c['leg_length']-.003*c['torso_length']
    knee=pelvis*.506
    frame=c['masculinity']
    sx=.155+.030*frame+.0005*c['shoulder_width']+.012*c['shoulder_span']
    hx=.092-.012*frame+.0005*c['pelvis_width']+.009*c['hip']
    mid=shoulder-pelvis
    def Z(t):return pelvis+t*mid
    bone('Root',None,(0,0,0),(0,0,.07))
    bone('Hips','Root',(0,.018,pelvis),(0,.004,Z(.19)))
    pivots=[(0,.004,Z(.19)),(0,-.004,Z(.41)),(0,.009,Z(.62)),(0,.022,Z(.81)),(0,.017,shoulder+.036)]
    spine=['Spine','Spine2','Chest','UpperChest']
    for j,n in enumerate(spine):bone(n,spine[j-1] if j else 'Hips',pivots[j],pivots[j+1])
    necktop=(0,.009,chin+.055)
    bone('Neck','UpperChest',pivots[-1],necktop)
    bone('Head','Neck',necktop,(0,.008,1.66))
    breadth=.012*c['volume']
    hip=hx+.088+.011*c['seat_width']+breadth
    waist=.113+.023*frame+.019*c['waist']+.022*c['waist_fill']+breadth
    ribs=.133+.022*frame+.011*c['ribs']+breadth
    thick=.087+.012*c['waist_depth']+.006*frame+.5*breadth
    neck=.049+.009*frame+.008*c['neck']
    # Section, lateral radius, depth, sagittal center.
    torso=[(-.115,hip*.97,.106,.016),(-.025,hip,.115,.018),
           (.105,hip*.95,.113,.018),(.22,.5*(hip+waist),.102,.009),
           (.31,waist+.011,.096,.001),(.405,waist,thick,-.005),
           (.495,waist*.63+ribs*.37,.093,.000),(.59,ribs,.100,.006),
           (.65,ribs+.004,.103,.01),(.704,ribs+.006,.105,.014),
           (.758,ribs+.006,.106,.016),(.81,ribs+.009,.108,.018),
           (.86,ribs+.016,.107,.019),(.91,sx+.006,.101,.019),
           (.955,sx+.014,.094,.019),(1.,sx+.016,.083,.018),
           (1.052,sx+.008,.074,.017),(1.105,sx-.012,.068,.016),
           (1.132,sx*.60,.061,.013),(1.157,neck*1.24,.056,.012),
           (1.205,neck,neck*.98,.011),(1.265,neck*.97,neck,.009),
           (1.335,neck,neck,.008)]
    grid=[]
    chest=sat((c['chest']+1)*.5)
    if c['link_chest']:chest*=1-frame
    for j,(t,r,d,cy) in enumerate(torso):
        i=max(0,min(4,int(t*5+.4)))
        chain=['Hips',*spine,'Neck']
        w=mix(chain[i],chain[i+1],ease((t-.19-i*.205)/.15+.5))
        if t>1.09:w=mix('UpperChest','Neck',ease((t-1.09)/.12))
        def at(a):
            x=r*sin(a);y=cy-d*cos(a);z=Z(t)
            if j==0:z-=.012*cos(a)**2
            front=max(0,cos(a))
            if t<.50:
                y+=(.023+.025*c['glutes'])*bell((t-.025-.07*c['lift'])/(.215+.04*c['seat_height']))*max(0,-cos(a))**2*bell((abs(x)-hx*.78)/.075)
            y-=.021*c['abdomen']*front**2*bell((t-.275)/.21)
            y-=.004*(c['abs']+c['tone'])*bell((t-.47)/.22)*front**3*bell((abs(x)-.037)/.026)
            if .46<t<1.06 and front>0:
                radius=.056+.018*chest+.008*c['diameter']
                u=(abs(x)-(.07-.009*c['cleavage']))/radius
                v=(t-.745)*mid/(radius*1.24)
                lift=exp(-(u*u+v*v)**1.36)*ease(front*1.85)
                y-=(.018+.108*chest)*lift
                z-=.035*chest*lift
            z-=.019*c['slope']*bell((t-1)/.12)*sin(a)**4
            return x,y,z
        grid.append(o.ring(48,at,w))
        if j:o.connect(grid[-2],grid[-1],set(range(7,17))|set(range(31,41)) if 11<=j<=16 else ())
    o.cap(grid[-1],(0,.008,Z(1.34)),'Neck')
    # Bifurcate a single pelvic rim along a shared four-edge saddle.
    saddle=[grid[0][24]]+[o.point((0,.018+.052*k,Z(-.167)+.011*k*k),'Hips') for k in (1,0,-1)]+[grid[0][0]]
    fair=set(grid[0]+saddle)
    for side,sign in [('Left',1),('Right',-1)]:
        foot=.08
        a,b,d=(sign*hx,.018,pelvis),(sign*hx,.0,knee),(sign*hx,.024,foot)
        length=1+c['foot_size']*.01
        toe=(sign*hx,-.111*length,.03)
        thigh=bone(side+'UpperLeg','Hips',a,b)
        calf=bone(side+'LowerLeg',thigh,b,d)
        ankle=bone(side+'Foot',calf,d,toe)
        toes=bone(side+'Toes',ankle,toe,(sign*hx,-.174*length,.019))
        prev=[grid[0][(k*sign)%48] for k in range(25)]+saddle[1:-1]
        top=.083+.011*c['thighs']-.007*c['thigh_taper']+.004*c['fitness']+.5*breadth
        shank=.055+.009*c['calf']-.006*c['calf_taper']
        joint=.052+.006*c['knee']
        slender=.034+.005*c['ankle']
        for j,(z,r,dep,dy) in enumerate([
            (Z(-.218),top,.098,.014),(Z(-.31),top,.095,.014),
            (knee+.19,top*.88,.081,.01),(knee+.104,top*.76,.069,.006),
            (knee+.045,joint+.004,.059,.002),(knee+.018,joint,.056,-.004),
            (knee,joint*.98,.054,-.004),(knee-.026,joint*.94,.051,.0),
            (knee-.065,shank*.93,.055,.012),(knee-.132,shank,.064,.021),
            (knee-.197,shank*.89,.056,.026),(.167,slender+.003,.043,.026),
            (.105,slender,.039,.023),(.082,slender*1.08,.046,.018),
            (.057,.044,.078,-.001),(.039,.049*length,.124*length,-.052*length),
            (.019,.052*length,.132*length,-.057*length),(.004,.048*length,.122*length,-.052*length),
            (.0,.041*length,.105*length,-.047*length)]):
            row=[]
            for k in range(28):
                q=2*pi*(k-5)/28
                X=hx+min(r,hx-.004)*sin(q)
                y=dy-dep*cos(q)
                w=mix(calf,thigh,ease((z-knee+.055)/.11))
                if z>knee+.06:w=mix(thigh,'Hips',ease((z-pelvis+.15)/.13))
                if z<.14:w=mix(ankle,calf,ease((z-.047)/.085))
                if y<-.075 and z<.05:w=mix(ankle,toes,ease((-y-.075)/.065))
                row.append(o.point((sign*X,y,z),w))
            o.connect(prev,row);prev=row
            if not j:fair.update(row)
        o.cap(prev,(sign*hx,-.048,0),ankle)
        # Arm socket shared with six sections of the rib cage.
        shoulder_id=bone(side+'Shoulder','UpperChest',(sign*.045,.017,Z(.95)),(sign*sx,.014,shoulder))
        def center(t):
            return np.array((sign*(sx+t*.495),.014+.016*bell((t-.22)/.12)-max(0,t-.265)*.235,shoulder-t*.864))
        size=1+c['arm_reach']*.01
        el=.258*size;wr=.505*size
        arm=bone(side+'UpperArm',shoulder_id,center(0),center(el))
        fore=bone(side+'LowerArm',arm,center(el),center(wr))
        hand_scale=1+c['hand_size']*.01
        hand=bone(side+'Hand',fore,center(wr),center(wr+.08*hand_scale))
        prev=socket(grid[10:17],7 if sign==1 else 31,17 if sign==1 else 41)
        if sign<0:prev=[prev[(10-k)%32] for k in range(32)]
        fair.update(prev)
        for k,v in enumerate(prev):
            o.weights[v]=mix('UpperChest',shoulder_id,.38+.34*ease((k-6)/9)*ease((36-k)/10))
        upper=.05+.01*c['upper_arm']+.006*frame+.006*c['fitness']+breadth*.32
        lower=.045+.008*c['forearm']+.004*frame
        hinge=.039+.006*c['elbow']+.004*frame
        wrist=.026+.004*c['wrist']
        lateral=np.array((sign*.864,0,.495))
        palm=[]
        rotate_from=None
        for j,(t,r,dep) in enumerate([
            (.044,.065+.008*c['deltoid'],.065),(.087,upper+.008,upper+.01),
            (.14,upper,upper+.004+.006*c['definition']),(.196,upper*.93,upper),
            (.232,hinge+.003,hinge+.002),(.258,hinge,hinge),(.28,hinge+.002,hinge+.002),
            (.322,lower,lower),(.375,lower*.93,lower*.96),
            (.44,wrist+.005,wrist+.009),(.49,wrist,wrist+.002),(.505,wrist,wrist+.002),
            (.526,.024,.034),(.549,.023,.041),(.57,.021,.04),(.59,.017,.038)]):
            dist=t*size if t<=.505 else wr+(t-.505)*hand_scale
            w=mix(arm,fore,ease((t-.22)/.076))
            if t<.11:w=mix(shoulder_id,arm,ease((t+.01)/.12))
            if t>.44:w=mix(fore,hand,ease((t-.46)/.06))
            if j==10:rotate_from=len(o.verts)
            row=[]
            for k in range(32):
                a=pi-(k-5)*pi/16
                pt=center(dist)+lateral*(cos(a)*r*(hand_scale if j>=12 else 1))
                pt[1]+=sin(a)*dep*(hand_scale if j>=12 else 1)
                row.append(o.point(pt,w))
            o.connect(prev,row,range(27,31) if j in (13,14) else ())
            if j==0:fair.update(row)
            if j>=12:palm.append(row)
            prev=row
        def digit(name,start,axis,radius,border):
            parent=hand
            begin=np.array(start)
            unit=axis/np.linalg.norm(axis)
            fingers=[]
            for k,(a,b) in enumerate(((0,.43),(.43,.75),(.75,1.))):
                parent=bone(side+name+('Proximal','Intermediate','Distal')[k],parent,
                            begin+axis*a,begin+axis*b)
                fingers.append(parent)
            r0=np.array(o.verts[border[0]])-begin
            r0-=unit*(r0@unit)
            r0/=np.linalg.norm(r0)
            r1=np.cross(unit,r0)
            if np.dot(np.array(o.verts[border[1]])-begin,r1)<0:r1=-r1
            prev=border
            for t,width in [(.12,1),(.34,.95),(.46,.94),(.64,.85),(.76,.82),(.91,.72),(.982,.46)]:
                w=mix(fingers[0],fingers[1],ease((t-.32)/.2)) if t<.55 else mix(fingers[1],fingers[2],ease((t-.64)/.2))
                row=o.ring(len(border),lambda a:begin+axis*t+radius*width*(cos(a)*r0+sin(a)*r1),w)
                o.connect(prev,row);prev=row
            o.cap(prev,begin+axis,fingers[-1])
        border=socket(palm[:3],27,31)
        fair.update(border)
        digit('Thumb',center(wr+.041*hand_scale)+[0,-.046*hand_scale,0],
              np.array((sign*.048,-.064,-.026))*hand_scale,.010*hand_scale,border)
        # Four adjacent knuckle loops meet along three shared webs.
        def rim(k):return prev[(29+k)%32]
        webs={k:o.point((np.array(o.verts[rim(k)])+o.verts[rim(-k)])*.5,hand) for k in (4,8,12)}
        for j,(name,length) in enumerate(zip(('Index','Middle','Ring','Pinky'),(.071,.079,.073,.058))):
            a=j*4;b=a+4
            loop=[rim(k) for k in range(a,b+1)]
            if b in webs:loop+=[webs[b],rim(-b)]
            loop+=[rim(-k) for k in range(b-1,a,-1)]
            if a in webs:loop+=[rim(-a),webs[a]]
            offset=(j-1.5)*.020
            start=center(wr+.085*hand_scale)+[0,offset*hand_scale,0]
            digit(name,start,np.array((sign*.46,offset*3-.11,-.88))*length*hand_scale,.0087*hand_scale,loop)
        # Turn the palms out so all fingers are readable in the front view.
        pivot=center(wr)
        axis=center(wr)-center(wr-.05)
        axis/=np.linalg.norm(axis)
        def rotate(p):
            delta=p-pivot
            t=sign*.89*ease((delta@axis+.037)/.059)
            return pivot+delta*cos(t)+np.cross(axis,delta)*sin(t)+axis*(axis@delta)*(1-cos(t))
        pts=np.asarray(o.verts[rotate_from:])
        # Use one rigid rotation from the palm through the fingertips.
        t=sign*.89
        U=pts-pivot
        D=U@axis
        angles=t*np.clip((D+.04)/.06,0,1)[:,None]
        moved=pivot+U*np.cos(angles)+np.cross(axis,U)*np.sin(angles)+D[:,None]*axis*(1-np.cos(angles))
        o.verts[rotate_from:]=moved.tolist()
        for k in range(len(bones)-15,len(bones)):
            name,parent,start,end=bones[k]
            bones[k]=(name,parent,rotate(start),rotate(end))
        name,parent,start,end=bones[-16]
        bones[-16]=(name,parent,start,rotate(end))
    fair.update(grid[17]+grid[18]+grid[19])
    o.relax(fair,5,.51)
    o.relax(set(sum(grid[1:8],[])),2,.36)
    # Optional external relief is constructed in-place from the torso grid.
    for sign in (-1,1):
        def chest_detail(offsets,i):
            size=1+.38*c['nipple']
            angle=.25*sign+c['nipple_angle']*.19*sign
            normal=np.array((sin(angle),-cos(angle),.13))
            height=(0,.00015,.0005,.001,.002,.0048,.0058,.006)
            return c['show_nipples']*(normal*height[i]*(1+.65*c['nipple_projection'])
                +offsets*(size-1)*(.0,.0,.03,.11,.2,.19,.1,.0)[i])
        o.contour(grid[9][sign*4],chest_detail)
    def pelvis_detail(offsets,i):
        if not c['show_genitals']:return np.zeros_like(offsets)
        if not c['male_anatomy']:
            return np.array((0,-1,-.25))*np.array([.004*bell((abs(p[0])-.009)/.006)*sin(pi*i/7) for p in offsets])[:,None]
        depth=(0,.007,.025,.048,.069,.081,.087,.089)[i]
        fall=(0,.002,.007,.017,.035,.052,.061,.064)[i]
        return np.array((0,-depth,-fall))+offsets*np.array((.0,.0,.17,.30,.39,.44,.32,0)[i])
    o.contour(grid[1][0],pelvis_detail)
    o.finish()
    o.verts*=scale
    bones=[(n,p,np.asarray(a)*scale,np.asarray(b)*scale) for n,p,a,b in bones]
    return o,bones
