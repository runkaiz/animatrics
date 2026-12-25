"""Parametric skull, ears, face and ink surfaces. CC BY 4.0 · Animatrics."""
from math import sin,cos,sqrt,pi
import numpy as np
from .geometry import Surface,bell,ease,sat

def head(c):
    f=Surface()
    ears=Surface()
    H=c['height']/100
    scale=H/(220*c['heads'])
    chin=H-220*scale
    def point(x,y,d):return x*scale,-d*scale,chin+y*scale
    frame=c['masculinity'] if c['link_face'] else c['face_frame']
    b='Head'
    # The silhouette and depth are independent. Interpolate each profile
    # at the feature position, so eyelids never float off a widened head.
    levels=[0,4,10,19,32,49,66,83,101,121,141,160,178,194,206,215,220]
    widths=[1,12,24,38,51,61,68,72,74,76,77,76,70,60,47,31,1]
    depths=[51,54,56,57,60,62,61,61,64,68,70,68,62,50,37,20,-5]
    back=[-50,-37,-22,8,41,65,82,93,98,99,96,90,80,66,49,32,9]
    def interpolate(y,values):
        for i in range(1,len(levels)):
            if y<=levels[i]:
                t=(y-levels[i-1])/(levels[i]-levels[i-1])
                a,b=values[i-1],values[i]
                w=levels[i]-levels[i-1]
                m=w*(b-values[max(0,i-2)])/(levels[i]-levels[max(0,i-2)])
                n=w*(values[min(len(values)-1,i+1)]-a)/(levels[min(len(values)-1,i+1)]-levels[i-1])
                return a+(b-a)*ease(t)+t*(1-t)*((1-t)*m-t*n)
        return values[-1]
    from functools import lru_cache
    @lru_cache(None)
    def profile(y):
        vault=ease((y-105)/75)
        w=interpolate(y,widths)
        w*=1+.103*c['face_width']*(1-vault)+.105*c['skull_width']*vault
        w*=1+.12*(c['jaw']+.48*frame)*bell((y-35)/27)+.18*c['chin']*bell(y/15)
        w+=3.2*c['cheek_height']*bell((y-76)/15)+4*c['jaw_angle']*bell((y-26)/14)+4*c['cheeks']*bell((y-60-10*c['cheek_height'])/21)
        w*=1-.07*c['chin_length']*bell((y-16)/13)
        d=interpolate(y,depths)+5*(c['chin_depth']+.35*frame)*bell(y/20)-6*c['forehead']*bell((y-165)/40)
        r=interpolate(y,back)+12*c['skull_depth']*bell((y-133)/48)
        return max(1,w),d,r
    level=6*c['face_level']+9*c['face_length']-6*c['skull_height']+3*c['chin_length']
    eye=86+level+4*c['eye_level']
    nose=64+.60*level+4*c['nose_level']-4*c['nose_length']
    def front(x,y):
        w,d,r=profile(y)
        a=min(1,abs(x)/w)
        surface=(d-r)/2+(d+r)/2*sqrt(max(0,1-a**2.45))
        surface+=(12+4*c['bridge']+2*frame)*bell(x/(6+2*c['nose_width']))*bell((y-nose)/(9+2*c['nose_length']))
        surface+=2*c['cheeks']*bell((abs(x)-40)/18)*bell((y-60)/16)
        return surface
    def skull(y,a):
        w,d,r=profile(y)
        x=w*sin(a)
        depth=front(x,y) if cos(a)>=0 else (d-r)/2+cos(a)*(r+d)/2
        return point(x,y,depth)
    rows=[]
    for j in range(49):
        y=110-110*cos(j*pi/48)
        row=f.ring(64,lambda a:skull(y,a),b)
        if rows:f.connect(rows[-1],row)
        rows.append(row)
    f.cap(rows[0],point(0,0,51),b)
    f.cap(rows[-1],point(0,220,-7),b)
    # Parameterized strips, wound toward the camera. Every expression uses
    # the identical vertex order, including the compressed blink state.
    def strip(kind,n,fn,steps=1,uv=None):
        prev=None
        for i in range(n+1):
            u=i*2/n-1
            col=[]
            for j in range(steps+1):
                t=j/steps
                x,y,offset=fn(u,t)
                tex=uv(u,t) if uv else (i/n,t)
                col.append(f.point(point(x,y,front(x,y)+offset),b,kind,tex))
            if prev:
                for j in range(steps):f.faces.append((prev[j],col[j],col[j+1],prev[j+1]))
            prev=col
    blink=c['blink']
    half=20*(1+.16*c['eye_width']-.05*frame)
    center=35+3.6*c['eye_spacing']+2*c['face_width']
    tall=(12.2+2*c['eye_height']-4*c['lid_drop']-2*frame+3*c['eye_action'])*(1-.985*blink)
    tilt=3*c['eye_tilt']
    def lids(t):
        arch=max(.0002,1-t*t)**(.60-.18*c['eye_round'])
        mid=eye+tilt*t-6*blink+1.4*t*t
        return mid-tall*arch**.66*.78,mid+tall*arch*1.04
    for side in (1,-1):
        def sclera(u,t):
            v=u*side
            lo,hi=lids(v)
            return side*center+u*half,lo+(hi-lo)*t,1.45
        strip(2,24,sclera,6)
        radius=min(half*.82,11.4*(1+.23*c['iris_size']))
        def iris_coords(u,t):
            lo,hi=lids(u*side*radius/half)
            dy=radius*1.26*sqrt(max(.0002,1-u*u))
            origin=eye-6*blink
            bot=max(origin-dy,lo)
            top=min(origin+dy,hi)
            return bot+(max(top,bot+.002)-bot)*t
        def iris(u,t):return side*center+u*radius,iris_coords(u,t),2.45
        def texture(u,t):return .5+.5*u,.5+(iris_coords(u,t)-eye)/(2.52*radius)
        strip(3,24,iris,6,texture)
        def upper(u,t):
            v=u*side
            thickness=(4+.96*c['lash_weight'])*(.87+.26*v)
            return side*center+u*half,lids(v)[1]-.42+t*thickness,3.05
        strip(1,24,upper)
        def flick(u,t):
            k=.5+.5*u*side
            return side*(center+half*(.87+.13*k)+k*(6+3*c['lash_length'])),lids(.87)[1]-2*k+3*(t-.5)*(1-k),3.5
        strip(1,8,flick)
        def lower(u,t):
            v=side*u
            return side*center+u*half,lids(v)[0]+(t-.5)*.90,2.9
        strip(1,24,lower)
        def brow(u,t):
            v=u*side
            y=eye+26+5*c['brow_height']-2*frame+6*c['brow_raise']-7*c['brow_drop']
            y+= (1-v*v)*(3.4+2.6*c['brow_arch'])+v*(4*c['brow_angle']-7*c['brow_knit'])
            return side*center+u*19,y+t*(2.35-1.7*v*v),1.35
        strip(5,20,brow)
        rings=[]
        for r,d in [(.07,-4),(.64,-2),(.92,1),(1,6),(.89,10),(.75,9),(.6,5),(.39,5),(.08,3)]:
            def pinna(a):
                h=sin(a)*r
                size=1+.25*c['ear_size']
                tip=ease((h-.2)/.8)*c['ear_point']
                return point(side*(70+7*c['face_width']+d+5*h+6*c['ear_flare']*r+15*tip),
                             81+size*18*h+7*c['ear_level']+8*tip,
                             -8+cos(a)*r*size*12-5*h)
            row=ears.ring(32,pinna,b)
            if rings:ears.connect(rings[-1],row)
            rings.append(row)
        ears.cap(rings[0],point(side*(66+7*c['face_width']),81+7*c['ear_level'],-8),b)
        ears.cap(rings[-1],point(side*(73+7*c['face_width']),81+7*c['ear_level'],-8),b)
    # A single color accent follows the nose ridge in all views.
    def nose_mark(u,t):
        return u*3.1,nose+3.2*(2*t-1)*sqrt(max(.01,1-u*u)),.85
    strip(6,12,nose_mark,4)
    mouth=37+.43*level+5*c['mouth_level']
    wide=14*(1+.22*c['mouth_width']+.24*c['lip_span']-.36*c['lip_round']+.1*frame)
    def lips(u,t):
        y=mouth+c['mouth_curve']*4.8*u*u
        gape=(1.1+12*c['mouth_open']+8*c['lip_round'])*max(.01,1-u*u)**.63
        return u*wide,y+gape*(t-.55),1.1
    strip(4,24,lips,3)
    return f.finish(),ears.finish()
