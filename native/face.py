"""Identity controls layered on the native expression rig, in source metres."""
import numpy as np
import expression
from shapes import smooth,bell

CROWN=.010
CHIN=.005
GROUPS={
    'Skull':{'skull_width':'Skull width','skull_height':'Crown height','skull_depth':'Back of head','forehead':'Forehead slope'},
    'Ears':{'ear_size':'Ear size','ear_level':'Ear height','ear_flare':'Ear flare','ear_point':'Pointed tips'},
    'Face shape':{'face_length':'Eye to chin length','face_width':'Face width','face_level':'Feature height','jaw_angle':'Jaw angle',
                  'chin_length':'Chin length','cheek_height':'Cheekbone height','jaw':'Jaw width','chin':'Chin width','chin_depth':'Chin projection','cheeks':'Cheek fullness'},
    'Eyes and brows':{'lid_drop':'Resting lid shape','lash_length':'Outer lash length','lash_weight':'Lash weight','eye_spacing':'Eye spacing','eye_width':'Eye width','eye_height':'Eye height',
                      'eye_tilt':'Outer eye tilt','eye_level':'Eye placement','brow_height':'Brow height','brow_angle':'Brow angle','brow_arch':'Brow arch','eye_round':'Eye roundness','iris_size':'Iris size'},
    'Nose and mouth':{'nose_length':'Nose length','lip_span':'Mouth span','bridge':'Nose projection','nose_level':'Nose placement',
                      'mouth_width':'Mouth width','mouth_level':'Mouth placement','nose_width':'Nose width'}
}
# Combined at full face frame, with signed individual refinements.
FRAME={'jaw':.74,'chin':.58,'chin_depth':.32,'cheeks':-.18,'eye_height':-.55,
       'eye_width':-.21,'brow_height':-.44,'brow_angle':.32,'bridge':.45,'mouth_width':.24}

def field(xyz,name,iris=None):
    x,y,z=np.asarray(xyz,dtype=float).T
    ax=np.abs(x)
    side=np.sign(x)
    zero=x*0
    def delta(dx=zero,dy=zero,dz=zero):
        return np.column_stack((dx,dy,dz))
    # Changes in the lower face continue through the scalp and neck seam.
    front=smooth((.038-y)/.042)
    jaw=bell(z,1.177,.025)*smooth((1.219-z)/.025)*front
    cheeks=bell(z,1.198,.021)*front*smooth((1.242-z)/.022)
    chin=bell(z,1.150,.014)*smooth((.034-ax)/.017)*front
    eye=smooth((z-1.187)/.015)*smooth((1.249-z)/.022)*smooth((ax-.001)/.012)*smooth((.068-ax)/.014)*smooth((.003-y)/.023)
    brow=bell(z,1.238,.010)*smooth((ax-.004)/.014)*smooth((.066-ax)/.014)*smooth((-.004-y)/.024)
    nose=bell(x,0,.010)*bell(z,1.193,.014)*smooth((-.036-y)/.017)
    mouth=smooth((.029-ax)/.013)*smooth((z-1.162)/.009)*smooth((1.195-z)/.013)*smooth((-.013-y)/.018)
    upper=smooth((z-1.155)/.098)
    vault=smooth((z-1.234)/.086)
    temple=smooth((z-1.135)/.065)*smooth((1.286-z)/.078)
    cap={
        'skull_width':delta(dx=.115*x*upper*smooth((.17-ax)/.062)),
        'skull_height':delta(dz=CROWN*vault),
        'skull_depth':delta(dy=.013*upper*smooth((y+.008)/.083)*smooth((.17-y)/.06)),
        'forehead':delta(dy=.007*smooth((z-1.237)/.059)*smooth((.012-y)/.06)),
    }
    if name in ('Hair','Bangs'):return cap
    # Shift the whole eye socket, including the iris and ink islands. Spread
    # the transition above the brows so that the forehead stays continuous.
    length=smooth((z-1.15)/.055)*smooth((1.307-z)/.064)*smooth((.046-y)/.043)
    contour={
        'face_length':delta(dz=.017*length),
        'face_width':delta(dx=.105*x*temple),
        'jaw_angle':delta(dx=side*.006*bell(z,1.168,.021)*smooth((ax-.009)/.023)*front),
        'chin_length':delta(dz=-CHIN*smooth((1.181-z)/.027)*front),
        'cheek_height':delta(dz=.005*cheeks*smooth((ax-.012)/.028)),
        'face_level':delta(dz=.006*smooth((z-1.152)/.027)*smooth((1.277-z)/.031)*smooth((.008-y)/.034)),
        'jaw':delta(dx=x*.175*jaw),
        'chin':delta(dx=.39*x*chin),
        'chin_depth':delta(dy=-.004*chin),
        'cheeks':delta(dx=.085*x*cheeks,dy=-.002*cheeks*bell(ax,.031,.018)),
    }
    if name=='HumanEars':
        tip=smooth((z-1.212)/.018)
        cap.update({
            'ear_size':delta(dy=.27*(y-.014),dz=.27*(z-1.213)),
            'ear_level':delta(dz=zero+.007),
            'ear_flare':delta(dx=side*.006*smooth((ax-.05)/.017)),
            'ear_point':delta(dx=side*.013*tip,dy=.007*tip,dz=.009*tip)
        })
    if name!='Face':return cap|contour
    arch=bell(ax,.034,.013)
    # Keep the lid deformation out of the brows, and let the whites follow
    # the opening. The brow band fades to zero below the upper lash.
    lid=eye*smooth((1.237-z)/.009)
    tail=smooth((ax-.043)/.018)*lid
    # Fade lateral stretch over the cheeks. A short fade reverses the
    # corner loops on the wide end of the mouth slider.
    lips=bell(ax,0,.022)*smooth((z-1.154)/.016)*smooth((1.197-z)/.017)*smooth((-.017-y)/.022)
    return cap|contour|{
        'lid_drop':delta(dz=-.49*(z-1.214)*lid*(1-.78*iris)),
        'brow_drop':delta(dz=-.012*smooth((z-1.222)/.016)*smooth((1.276-z)/.032)*smooth((-.005-y)/.022)*smooth((ax-.002)/.019)),
        'lash_length':delta(dx=side*.007*tail*smooth((-.005-y)/.025)),
        'nose_length':delta(dz=-.007*bell(x,0,.012)*smooth((z-1.176)/.014)*smooth((1.214-z)/.016)*smooth((-.03-y)/.019)),
        'lip_span':delta(dx=.62*x*lips),
        'iris_size':delta(dx=.21*side*(ax-.031)*iris,dz=.21*(z-1.214)*iris),
        'brow_arch':delta(dz=.004*(arch-.42)*brow),
        'eye_round':delta(dz=.28*(z-1.215)*(arch-.38)*eye),
        'mouth_curve':delta(dz=.0035*smooth((ax-.002)/.011)*mouth),
        'nose_width':delta(dx=.26*x*nose),
        'eye_spacing':delta(dx=side*.003*eye),
        'eye_width':delta(dx=side*(ax-.032)*.125*eye),
        'eye_height':delta(dz=(z-1.215)*.19*eye),
        'eye_tilt':delta(dz=(ax-.027)*.14*eye),
        'eye_level':delta(dz=.003*eye),
        'brow_height':delta(dz=.0045*brow),
        'brow_angle':delta(dz=(ax-.033)*.19*brow),
        'bridge':delta(dy=-.004*nose),
        'nose_level':delta(dz=.0026*nose),
        'mouth_width':delta(dx=.23*x*mouth),
        'mouth_level':delta(dz=.0028*mouth)
    }

def install(model,coords):
    model.prop('link_face','Follow body frame',0,1,1.,'Pose',1)
    model.prop('face_frame','Facial frame',0.,1.,0.,'Face shape')
    for group,entries in GROUPS.items():
        for name,label in entries.items():model.prop(name,label,-1.,1.,0.,group)
    for name,(label,lo,hi) in expression.FIELDS.items():
        model.prop(name,label,lo,hi,0.,'Expression')
    model.ctrl.update_tag()
    import bpy
    bpy.context.view_layer.update()
    face_info=details(model)
    style=np.array(face_info['style'])
    iris=style==3
    for name in ('Face','Body','Scalp','HumanEars','Bangs','Hair'):
        o=model.parts[name]
        if not o.data.shape_keys:o.shape_key_add(name='Basis',from_mix=False)
        basis=coords(o.data.shape_keys.key_blocks[0].data)
        if name=='Body':
            temp=o.shape_key_add(name='Sample original',from_mix=True)
            source=coords(temp.data)
            o.shape_key_remove(temp)
        else:source=model.original[name]
        changes=field(source,name,iris)
        if name=='Face':
            # Keep the native expression channel free for the source rig.
            # Restrict the added mouth opening to the front of the lips.
            x,y,z=source.T
            region=smooth((.034-abs(x))/.015)*smooth((1.205-z)/.021)*smooth((z-1.154)/.012)
            changes['mouth_open']=(coords(o.data.shape_keys.key_blocks['A'].data)-basis)*region[:,None]
            # Taper the separate upper ink strips toward the eyelid.
            # Keep the eyeball, lit facial surface and brows independent.
            ink=(style==1)&(z<1.23)
            edge=1.220-.006*((abs(x)-.031)/.019)**2
            changes['lash_weight']=np.zeros_like(source)
            changes['lash_weight'][:,2]=.60*np.maximum(z-edge,0)*ink*smooth((.054-abs(x))/.012)
            # Tuck the lower decorative spikes into the lower lid as the
            # line gets thinner. Leave the white and iris geometry intact.
            changes['lash_weight'][:,2]-=.76*np.maximum(1.2054-z,0)*ink
            # Local detail keys must leave the separate scalp rim fixed.
            rim=[i for _,part,i in model.seams if part=='Face']
            for k in ('mouth_open','lip_span','nose_length','brow_drop','lid_drop','lash_length'):
                changes[k][rim]=0
            expression.install(model,o,coords,basis,source,changes,iris,field)
        for key,change in changes.items():
            if name=='Body':change*=smooth((source[:,2]-1.125)/.042)[:,None]
            if np.max(abs(change))<1e-8:continue
            shape=o.shape_key_add(name='Animatric.'+key,from_mix=False)
            shape.data.foreach_set('co',(basis+change).astype('f').ravel())
            shape.slider_min=-1.8
            shape.slider_max=1.8
            fc=shape.driver_add('value')
            if key=='lash_weight':
                model.drive(fc,'v*(1-b)',v=key,b='blink')
            elif key=='mouth_curve':
                model.drive(fc,f'v+({expression.REST_CURVE})',v=key)
            elif key in FRAME:
                model.drive(fc,f'v+{FRAME[key]}*(m if link>=0.5 else f)',
                            v=key,m='masculinity',link='link_face',f='face_frame')
            else:model.drive(fc,'v',v=key)
    # Subdivision interpolates the neck rim differently from the face.
    # Sample its actual delta to keep the separate cap flush at every control.
    from model import world
    model.ctrl['link_face']=0.
    model.ctrl.update_tag()
    bpy.context.view_layer.update()
    parts=model.parts
    start={n:world(parts[n]) for n in ('Body','Face')}
    shell=parts['Scalp']
    basis=coords(shell.data.shape_keys.key_blocks[0].data)
    # The source belly key also shifts the subdivided neck rim by microns.
    rim=shell.shape_key_add(name='Animatric.abdomen',from_mix=False)
    model.drive(rim.driver_add('value'),'v',v='abdomen')
    for key in (*GROUPS['Face shape'],*GROUPS['Skull'],'abdomen'):
        model.ctrl[key]=1.
        model.ctrl.update_tag()
        bpy.context.view_layer.update()
        delta={n:world(parts[n])-v for n,v in start.items()}
        shape=shell.data.shape_keys.key_blocks['Animatric.'+key]
        points=coords(shape.data)
        for i,n,j in model.seams:points[i]=basis[i]+delta[n][j]
        shape.data.foreach_set('co',points.ravel())
        model.ctrl[key]=0.
    model.ctrl['link_face']=1.
    model.ctrl.update_tag()
    bpy.context.view_layer.update()

    # The source has a second ink arc and a raised accent on each upper
    # eyelid. Mask those disconnected islands after evaluating all keys.
    # The original vertex order and facial animation data stay editable.
    obj=parts['Face']
    excluded=face_info.pop('lashOverlay')
    group=obj.vertex_groups.new(name='Animatric.LashOverlay')
    group.add(excluded,1.,'REPLACE')
    modifier=obj.modifiers.new('Single upper lash','MASK')
    modifier.vertex_group=group.name
    modifier.invert_vertex_group=True
    keep=np.ones(len(style),dtype=bool)
    keep[excluded]=False
    remap=keep.cumsum()-1
    assert keep[[819,187,3982]].all()
    for i,n,j in model.seams:
        if n=='Face':assert keep[j]
    model.seams=[(i,n,int(remap[j]) if n=='Face' else j) for i,n,j in model.seams]
    model.original['Face']=rest_face=model.original['Face'][keep]
    model.face_info=dict(style=style[keep].tolist(),
                         uv=np.reshape(face_info['uv'],(-1,2))[keep].ravel().tolist(),
                         upper=int(remap[819]),lower=int(remap[187]))
    bpy.context.view_layer.update()
    assert len(world(obj))==len(rest_face)

def face_indices(obj):
    # Blender's mask retains the relative order of nonmasked points.
    group=obj.vertex_groups.get('Animatric.LashOverlay')
    if group is None:return 819,187,3982
    keep=np.array([not any(g.group==group.index for g in v.groups) for v in obj.data.vertices])
    return tuple(map(int,(keep.cumsum()-1)[[819,187,3982]]))

def details(model):
    """Classify separate ink, brow and eye islands in the packed face mesh."""
    if hasattr(model,"face_info"):return model.face_info
    mesh=model.parts['Face'].data
    from collections import defaultdict
    neighbors=defaultdict(set)
    for edge in mesh.edges:
        i,j=edge.vertices
        neighbors[i].add(j)
        neighbors[j].add(i)
    style=np.zeros(len(mesh.vertices),dtype=int)
    rest=model.original['Face']
    overlay=[]
    while neighbors:
        todo=[next(iter(neighbors))]
        seen=set()
        while todo:
            i=todo.pop()
            if i in seen:continue
            seen.add(i)
            todo.extend(neighbors.pop(i))
        ids=sorted(seen)
        first=ids[0]
        if first in (211,247,462,498,3690,3721):overlay.extend(ids)
        if first>=3982:style[ids]=3
        elif first in (3850,3853,3907,3912,3947) or (3800<first<3982 and rest[ids,2].mean()>1.195):
            style[ids]=2
        elif first==3622:style[ids]=4
        elif (len(ids)<180 and rest[ids,2].mean()>1.201 and rest[ids,1].mean() < -.019
              and first not in (800,769,1011)):style[ids]=1
    uv=np.zeros((len(mesh.vertices),2))
    for loop in mesh.loops:
        uv[loop.vertex_index]=mesh.uv_layers['UV_Edit'].data[loop.index].uv
    assert len(overlay)==178 and np.all(style[overlay]==1)
    return {'lashOverlay':overlay,'style':style.tolist(),'uv':uv.round(6).ravel().tolist()}
