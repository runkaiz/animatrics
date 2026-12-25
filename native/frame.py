"""Continuous body-frame changes in Lucielle's native, unscaled coordinates."""
import bpy
import numpy as np
from mathutils import Vector
from shapes import bell,smooth

def fair_chest(model,xyz,detail,amount):
    # Redistribute the compressed breast loops across the pectoral plane.
    # Treat the small central detail as a single translating patch.
    edges=np.empty(2*len(model.body.data.edges),dtype=np.int32)
    model.body.data.edges.foreach_get('vertices',edges)
    a,b=edges.reshape(-1,2).T
    src,dst=np.r_[a,b],np.r_[b,a]
    count=np.maximum(1,np.bincount(src,minlength=len(xyz)))
    out=xyz.copy()
    out[:,2]-=.018*amount*bell(xyz[:,2],1.026,.053)*bell(np.abs(xyz[:,0]),.055,.055)
    for _ in range(40):
        for j in (0,2):
            mean=np.bincount(src,weights=out[dst,j],minlength=len(xyz))/count
            out[:,j]+=(mean-out[:,j])*.44*amount*(1-detail)
    return out

def frame_delta(model,rest,base,offsets,coords):
    # Calculate in the low-volume chest state, then let Blender combine this
    # correction with the original keys and the independent sculpt controls.
    keys=model.keys
    def difference(key):
        return coords(keys[key].data).astype(float)-base
    flat=rest.astype(float)-1.45*difference('BreastsSize')
    x,y,z=flat.T
    ax=np.abs(x)
    # Limb weights keep the torso transformations away from the arms.
    ids={g.index for g in model.body.vertex_groups
         if any(n in g.name.lower() for n in ('arm','hand','finger','thumb','index','middle','pinky','ring','shoulder'))}
    arms=np.clip([sum(g.weight for g in v.groups if g.group in ids) for v in model.body.data.vertices],0,1)
    trunk=(1-arms)*smooth((1.136-z)/.054)*smooth((.19-ax)/.055)
    out=np.zeros_like(flat)
    # Broad, gently tapered rib cage, merging into a straighter waist.
    # Ratios at transverse sections of the saved body. Interpolate and
    # lightly filter the curve to avoid a second pinch above the pelvis.
    levels=np.array([.48,.57,.65,.72,.77,.80,.825,.845,.865,.88,.895,
                     .91,.925,.94,.96,.98,1.01,1.05,1.09,1.14])
    ratios=[0,-.026,-.09,-.13,-.137,-.118,-.075,-.035,.025,.14,.29,
            .425,.49,.48,.45,.393,.345,.285,.14,0]
    width=sum(np.interp(z+d,levels,ratios)*weight
              for d,weight in [(-.012,.22),(0,.56),(.012,.22)])
    out[:,0]+=x*trunk*width
    # Fill the lumbar arc and taper into a gently curved back.
    back=smooth((y+.026)/.062)
    out[:,1]+=trunk*(back*(.020*bell(z,.932,.102)-.015*bell(z,.758,.073))
                    -(1-back)*.006*bell(z,.881,.105))
    # Broad pectoral planes with a shallow vertical break at the sternum.
    xyz=flat+out
    zone=smooth((z-.941)/.04)*smooth((1.097-z)/.032)*smooth((-y+.003)/.036)*trunk
    core=smooth((.009-np.hypot(ax-.043,z-1.027))/.005)*zone
    shaped=fair_chest(model,xyz,core,zone)
    u=np.abs(shaped[:,0])
    h=shaped[:,2]
    ramp=smooth((h-.962)/.041)*smooth((1.091-h)/.071)
    plane=-.084+.034*(u/.102)**2+.051*smooth((h-1.004)/.114)
    plane-=ramp*(.005+.004*bell(u,.055,.044)-.006*bell(u,0,.014))
    plane+=.008*smooth((h-1.04)/.046)
    # Preserve a little local relief at the center without the old underfold.
    plane+=core*(y+.065-.45*(ax-.043))*.42
    out[:,0]+=shaped[:,0]-xyz[:,0]
    out[:,2]+=shaped[:,2]-xyz[:,2]
    out[:,1]+=(plane-xyz[:,1])*zone
    # Keep the ankle and sole fixed while tapering the top of each thigh.
    out+=0.74*offsets['thigh_taper']-.28*offsets['calf_taper']
    out+=1.33*offsets['neck']+.61*offsets['deltoid']
    out+=.35*offsets['upper_arm']+.25*offsets['definition']+.23*offsets['forearm']
    # Carry extra mass continuously across the elbow.
    for side in ('.l','.r'):
        for name in ('arm','forearm'):
            bone=model.rig.data.bones[name+side]
            mat=model.body.matrix_world.inverted()@model.rig.matrix_world
            a,b=[np.array(mat@k) for k in (bone.head_local,bone.tail_local)]
            t=(flat-a)@(b-a)/((b-a)@(b-a))
            distance=flat-a-t[:,None]*(b-a)
            mask=arms*smooth((.069-np.linalg.norm(distance,axis=1))/.024)
            if name=='arm':
                mask*=smooth((t-.08)/.28)*smooth((1.13-t)/.38)
            else:
                mask*=smooth((t+.12)/.38)*smooth((1.06-t)/.45)
            out+=distance*(.10*mask[:,None])
    out+=0.82*offsets['elbow']+.74*offsets['wrist']+.63*offsets['knee']+.65*offsets['ankle']
    # Smooth the changes along the surface at the rib margin, upper thigh
    # and elbow. Leave the original skin detail in the Basis untouched.
    edges=np.empty(2*len(model.body.data.edges),dtype=np.int32)
    model.body.data.edges.foreach_get('vertices',edges)
    a,b=edges.reshape(-1,2).T
    src,dst=np.r_[a,b],np.r_[b,a]
    count=np.maximum(1,np.bincount(src,minlength=len(x)))
    blend=.53*(arms*smooth((z-.82)/.07)+trunk*smooth((z-.58)/.12)*smooth((1.015-z)/.063))
    for _ in range(8):
        for j in range(3):
            mean=np.bincount(src,weights=out[dst,j],minlength=len(x))/count
            out[:,j]+=blend*(mean-out[:,j])
    # Keep the author's facial join, fingers, toes and central anatomy.
    out*=smooth((1.152-z)/.018)[:,None]*smooth((z-.012)/.026)[:,None]
    return out

def shoulder_motion(model):
    # Local additive constraints leave authored FK rotations and IK channels
    # editable. Match the hand target translation to the shoulder pivot.
    rig=model.rig
    for suffix,sign in (('.l',1),('.r',-1)):
        for joint in ('c_shoulder','c_hand_ik'):
            bone=rig.pose.bones[joint+suffix]
            helper=bpy.data.objects.new('Animatric offset '+bone.name,None)
            model.ctrl.users_collection[0].objects.link(helper)
            helper.empty_display_size=.008
            helper.hide_render=True
            helper.hide_select=True
            local=bone.bone.matrix_local.to_quaternion().inverted()@Vector((sign*.024,0,0))
            for i,value in enumerate(local):
                model.drive(helper.driver_add('location',i),f'{value:.10f}*m',m='masculinity')
            constraint=bone.constraints.new('COPY_LOCATION')
            constraint.name='Animatric frame'
            constraint.target=helper
            constraint.target_space='LOCAL'
            constraint.owner_space='LOCAL'
            constraint.use_offset=True
