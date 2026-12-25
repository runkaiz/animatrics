"""Proportions for Lucielle's native IK/FK chains, before stature normalization."""
import bpy
from mathutils import Vector

# Values are signed percentages of rest lengths, except joint spacing (mm).
FIELDS={
    'leg_length':('Leg length',-7,7),
    'torso_length':('Torso length',-10,10),
    'arm_reach':('Arm reach',-10,10),
    'shoulder_width':('Shoulder joint spacing',-18,30),
    'pelvis_width':('Hip joint spacing',-12,18),
    'hand_size':('Hand size',-12,14),
    'foot_size':('Foot size',-12,14),
}
def helper(model,name):
    obj=bpy.data.objects.new('Animatric '+name,None)
    model.ctrl.users_collection[0].objects.link(obj)
    obj.empty_display_size=.004
    obj.hide_render=obj.hide_select=True
    return obj

def offset(model,bone,terms):
    # Translation in the bone's parent frame leaves animation channels intact.
    ref=helper(model,bone.name)
    basis=bone.bone.matrix_local.to_quaternion().inverted()
    vectors=[basis@Vector(v) for _,v in terms]
    for i in range(3):
        params={f'k{j}':key for j,(key,_) in enumerate(terms) if abs(vectors[j][i])>1e-10}
        if params:
            expr='+'.join(f'{vectors[int(k[1:])][i]:.12g}*{k}' for k in params)
            model.drive(ref.driver_add('location',i),expr,**params)
    con=bone.constraints.new('COPY_LOCATION')
    con.name='Animatric proportions'
    con.target=ref
    con.target_space=con.owner_space='LOCAL'
    con.use_offset=True
    inputs={f'a{j}':name for j,(name,_) in enumerate(terms)}
    model.drive(con.driver_add('influence'),'+'.join(f'abs({k})' for k in inputs)+'>0',**inputs)

def install(model):
    rig=model.rig
    bones=rig.pose.bones
    for name,(label,lo,hi) in FIELDS.items():
        model.prop(name,label,lo,hi,0.,'Skeleton',1)
    model.ctrl.update_tag()
    bpy.context.view_layer.update()
    def head(name):return rig.data.bones[name].head_local
    scale=rig.matrix_world.to_scale().z
    leg=(head('thigh.l')-head('foot.l')).z*.01
    torso=(head('c_neck.x')-head('c_spine_01.x')).z*.01
    offset(model,bones['c_root_master.x'],[('leg_length',(0,0,leg))])
    for j,fraction in enumerate((.36,.39,.25),2):
        offset(model,bones[f'c_spine_0{j}.x'],[('torso_length',(0,0,torso*fraction))])
    for suffix,sign in (('.l',1),('.r',-1)):
        arm=(head('hand'+suffix)-head('arm'+suffix))*.01
        foot=(head('foot'+suffix)-head('thigh'+suffix))*.01
        hip=('pelvis_width',(sign*.0005/scale,0,0))
        shoulder=('shoulder_width',(sign*.0005/scale,0,0))
        offset(model,bones['c_thigh_b'+suffix],[hip])
        offset(model,bones['c_foot_ik'+suffix],[hip,('leg_length',(foot.x,foot.y,0))])
        offset(model,bones['c_shoulder'+suffix],[shoulder])
        offset(model,bones['c_hand_ik'+suffix],[shoulder,('leg_length',(0,0,leg)),
                ('torso_length',(0,0,torso)),('arm_reach',arm)])
        for end,key in [('hand','arm_reach'),('foot','leg_length')]:
            ref=helper(model,end+' size'+suffix)
            for i in range(3):
                model.drive(ref.driver_add('scale',i),'1+v*.01',v=end+'_size')
            for mode in ('fk','ik'):
                control=bones[f'c_{end}_{mode}'+suffix]
                model.drive(control.driver_add('["stretch_length"]'),'1+v*.01',v=key)
                con=control.constraints.new('COPY_SCALE')
                con.name='Animatric extremity size'
                con.target=ref
                con.target_space='WORLD'
                con.owner_space='LOCAL'
                con.use_offset=True
                model.drive(con.driver_add('influence'),'abs(v)>0',v=end+'_size')
    bpy.context.view_layer.update()
    return leg*scale,torso*scale

def height_drivers(m,h0,span0,z0,zflat,dh,ds):
    from model import world
    leg,torso=install(m)
    # Measure actual sole travel on both shoe and barefoot poses. The lowest
    # point changes from the toes to the heel as the pitch changes.
    slopes=[]
    for stance,floor in enumerate((z0,zflat)):
        m.ctrl['barefoot']=float(stance)
        m.ctrl['foot_size']=10.
        m.ctrl.update_tag()
        bpy.context.view_layer.update()
        slopes.append((float(world(m.body)[:,2].min())-floor)/10)
    m.ctrl['barefoot']=m.ctrl['foot_size']=0.
    m.ctrl.update_tag()
    bpy.context.view_layer.update()
    metrics=helper(m,'height calibration')
    # Store short intermediate expressions on separate channels so Blender's
    # driver expression length limit cannot truncate the height calculation.
    for name in ('sole','stature','head_factor','unit'):
        metrics[name]=1.
    bpy.context.view_layer.update()
    def drive(curve,expr,**variables):
        d=curve.driver
        d.type='SCRIPTED'
        for name,prop in variables.items():
            v=d.variables.new()
            v.name=name
            v.type='SINGLE_PROP'
            v.targets[0].id=metrics if prop in metrics else m.ctrl
            v.targets[0].data_path=f'["{prop}"]'
        d.expression=expr
    drive(metrics.driver_add('["sole"]'),f'({zflat:.11f}+{slopes[1]:.12f}*v) if p>=0.5 else ({z0:.11f}+{slopes[0]:.12f}*v)',p='barefoot',v='foot_size')
    drive(metrics.driver_add('["stature"]'),f'{h0+z0:.11f}+{leg:.11f}*l+{torso:.11f}*t-z',l='leg_length',t='torso_length',z='sole')
    # Crown and chin offsets scale with the head bone. Solve for the new
    # uniform head scale before fitting the whole rig to the requested height.
    from face import CROWN,CHIN
    drive(metrics.driver_add('["head_factor"]'),
          f'(s-{dh:.11f}+n*({ds-span0:.11f}))/(n*({ds:.11f}+{CROWN}*c+{CHIN}*j)-{dh:.11f}-{CROWN}*c)',
          s='stature',n='heads',c='skull_height',j='chin_length')
    drive(metrics.driver_add('["unit"]'),f'.01*h/(s+{dh:.11f}*(f-1)+{CROWN}*c*f)',h='height',s='stature',f='head_factor',c='skull_height')
    for i in range(3):
        drive(m.head.driver_add('scale',i),'f',f='head_factor')
        drive(m.root.driver_add('scale',i),'u',u='unit')
    drive(m.root.driver_add('location',2),'-z*u',z='sole',u='unit')

def landmarks(rig):
    """World-space joint centers, matching the viewer's left/right order."""
    bones=rig.pose.bones
    def head(name):
        return rig.matrix_world@bones[name].head
    points=[head('root.x'),head('c_neck.x'),head('head.x')]
    for side in ('.l','.r'):
        for joint in ('arm','forearm','hand','thigh','leg','foot'):
            points.append(head(joint+side))
        points.append(rig.matrix_world@bones['foot'+side].tail)
        points.append(rig.matrix_world@bones['hand'+side].tail)
    return points
