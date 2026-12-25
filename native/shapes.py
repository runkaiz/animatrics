"""Local, additive shape keys for the unscaled Lucielle body."""
import numpy as np

GROUPS={
    'Shoulders and arms':{
        'shoulder_span':'Shoulder span','slope':'Shoulder slope','deltoid':'Deltoid fullness',
        'upper_arm':'Upper arm fullness','definition':'Upper arm muscle','elbow':'Elbow width',
        'forearm':'Forearm fullness','wrist':'Wrist width'},
    'Torso and seat':{
        'neck':'Neck thickness','ribs':'Rib width','waist':'Waist width','waist_depth':'Waist depth',
        'waist_fill':'Waist fullness',
        'seat_width':'Glute width','seat_height':'Glute height','lift':'Glute lift'},
    'Legs':{'thigh_taper':'Thigh taper','knee':'Knee width','calf_taper':'Calf taper','ankle':'Ankle width'}
}
def smooth(x):
    x=np.clip(x,0,1)
    return x*x*(3-2*x)

def bell(x,center,width):
    return np.exp(-((x-center)/width)**2)

def offsets(body,rig,rest):
    mat=body.matrix_world.inverted()@rig.matrix_world
    xyz=np.asarray(rest,dtype=float)
    x,y,z=xyz.T
    ax=np.abs(x)
    keys={name:np.zeros_like(xyz) for group in GROUPS.values() for name in group}
    def segment(name):
        head=rig.data.bones[name]
        a,b=(np.array(mat@v) for v in (head.head_local,head.tail_local))
        axis=b-a
        t=(xyz-a)@axis/(axis@axis)
        radial=xyz-a-t[:,None]*axis
        return a,b,t,radial
    def mask(*names):
        ids={body.vertex_groups[n].index for n in names}
        return np.array([sum(g.weight for g in v.groups if g.group in ids) for v in body.data.vertices])
    def joint(point,start,end,zone,reach,amount):
        axis=end-start
        axis/=np.linalg.norm(axis)
        rel=xyz-point
        perp=rel-(rel@axis)[:,None]*axis
        dist=np.linalg.norm(rel,axis=1)
        # Use a local envelope at hinges so the bone pivot never moves.
        return perp*(amount*zone*bell(dist,0,reach))[:,None]
    for side,sign in (('.l',1),('.r',-1)):
        a,e,t,rad=segment('arm'+side)
        _,hand,u,fr=segment('forearm'+side)
        arm=mask('arm_stretch'+side,'c_arm_twist_offset'+side)
        fore=mask('forearm_stretch'+side,'forearm_twist'+side)
        shoulder=mask('shoulder'+side)
        upper_zone=smooth(arm)*smooth((t-.25)/.22)*smooth((.96-t)/.25)
        keys['upper_arm']+=rad*(.21*upper_zone[:,None])
        keys['forearm']+=fr*(.21*smooth(fore)*smooth((u-.06)/.22)*smooth((.96-u)/.25))[:,None]
        # The flexor belly sits nearer the elbow than the triceps.
        front=smooth((.01-rad[:,1])/.022)
        keys['definition'][:,1]+=upper_zone*(.008*(1-front)*bell(t,.47,.21)-.011*front*bell(t,.66,.18))
        keys['elbow']+=joint(e,a,hand,smooth(arm+fore),.048,.19)
        keys['wrist']+=joint(hand,e,hand,smooth(fore+mask('hand'+side)),.031,.23)
        cap=smooth(arm+shoulder)*bell(t,.12,.195)
        keys['deltoid']+=rad*(.17*cap[:,None])
        # Shift the shoulder surface only, keeping clear of the neck and chest.
        cover=smooth((sign*x-.025)/.071)*smooth((1.152-z)/.035)*smooth((z-.985)/.075)
        keys['shoulder_span'][:,0]+=sign*.010*cover
        keys['slope'][:,2]-=.009*cover*smooth((z-1.037)/.062)
        hip,knee,v,thigh=segment('thigh'+side)
        _,ankle,d,calf=segment('leg'+side)
        upper_leg=mask('thigh_stretch'+side,'thigh_twist'+side)
        lower_leg=mask('leg_stretch'+side,'leg_twist'+side)
        keys['thigh_taper']-=thigh*(.14*smooth(upper_leg)*smooth((v-.12)/.23)*smooth((.95-v)/.29))[:,None]
        keys['calf_taper']-=calf*(.17*smooth(lower_leg)*smooth((d-.045)/.23)*smooth((.86-d)/.32))[:,None]
        keys['knee']+=joint(knee,hip,ankle,smooth(upper_leg+lower_leg),.071,.18)
        keys['ankle']+=joint(ankle,knee,ankle,smooth(lower_leg+mask('foot'+side)),.042,.17)*smooth((z-.014)/.024)[:,None]
    # The inner upper arm crosses the waist's spatial envelope. Fade out
    # through the torso side of the axilla, before subdivision blends the rim.
    limb=mask(*(g.name for g in body.vertex_groups if 'arm' in g.name or 'shoulder' in g.name))
    waist_mask=1-smooth(limb/.18)
    waist=bell(z,.855,.071)*smooth((.18-ax)/.042)*waist_mask
    keys['waist'][:,0]=.17*x*waist
    keys['waist'][:,1]=.08*(y-.006)*waist
    keys['waist_depth'][:,1]=.18*(y+.019)*waist
    keys['neck'][:,:2]=(xyz[:,:2]-[0,.019])*(.17*smooth((.058-ax)/.031)*smooth((z-1.086)/.045)*smooth((1.151-z)/.018))[:,None]
    trunk=smooth(mask('spine_01.x','spine_02.x','spine_03.x','spine_04.x'))
    # Fill the higher pinch between the iliac crest and lower ribs. Limit
    # lateral displacement on the front of the chest and exclude the arms.
    band=bell(z,.927,np.where(z<.927,.064,.095))*smooth((.15-ax)/.048)
    band*=smooth((1.075-z)/.065)*waist_mask
    side=x/np.sqrt(x*x+(y+.01)**2+.0004)
    band*=1-smooth((z-.947)/.055)*smooth((-y-.035)/.048)
    keys['waist_fill'][:,0]=.030*side*band
    keys['waist_fill'][:,1]=.16*(y+.01)*band
    keys['ribs'][:,0]=.105*x*bell(z,.951,.075)*trunk
    seat=bell(z,.746,.08)*smooth((y+.002)/.051)*smooth((.17-ax)/.042)*smooth((ax-.002)/.032)
    keys['seat_width'][:,0]=.012*np.sign(x)*seat
    keys['seat_height'][:,2]=.29*(z-.746)*seat
    keys['lift'][:,2]=.018*seat
    return keys
