"""Local Lucielle adapter. Run inside Blender with the original packed file."""
from pathlib import Path
import bpy, math
from shapes import GROUPS,offsets
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.local/native'
CACHE.mkdir(exist_ok=True,parents=True)
PARTS=('Body','Face','Bangs','Hair')
# Original names and values stay in the file. Public names map to a curated subset.
NATIVE={
    'chest':('Breast size','BreastsSize'),
    'diameter':('Breast diameter','BreastsDiameter'),
    'cleavage':('Cleavage','BreastsCleavage'),
    'nipple':('Nipple size','Rutou_fangda'),
    'nipple_projection':('Nipple projection','Rutou_tu01'),
    'nipple_angle':('Nipple rotation','Rutou_zhuandong'),
    'hip':('Hip width','HipSize'),
    'glutes':('Glute volume','GlutesSize'),
    'thighs':('Thigh fullness','ThighsSize'),
    'calf':('Calf fullness','ShinsSize'),
    'abdomen':('Abdomen','belly-01'),
    'abs':('Abdominal definition','abs-a'),
    'tone':('Body tone','BodyTone'),
    'fitness':('Fitness','Fitness'),
    'volume':('Overall fullness','Voluptuous')
}
def coords(data):
    v=np.empty(3*len(data),dtype=np.float32)
    data.foreach_get('co',v)
    return v.reshape(-1,3)

def mesh(obj):
    return obj.evaluated_get(bpy.context.evaluated_depsgraph_get())

def world(obj):
    e=mesh(obj)
    m=np.array(e.matrix_world,dtype=np.float32)
    return coords(e.data.vertices)@m[:3,:3].T+m[:3,3]

class Model:
    def __init__(self):
        self.parts={n:bpy.data.objects['Lucielle.'+n] for n in PARTS}
        self.body=o=self.parts['Body']
        self.rig=r=bpy.data.objects['Lucielle.Rig.Body']
        self.root=r.parent
        self.head=r.pose.bones['c_head.x']
        self.keys=o.data.shape_keys.key_blocks
        if 'Animatric Controls' in bpy.data.objects:
            raise ValueError('Start with the original Lucielle packed file.')
        bpy.context.scene.render.simplify_subdivision=1
        # Preserve accessory objects and their dependencies, hide them in the inspection copy.
        for item in bpy.data.objects:
            if item.type=='MESH' and item.name.startswith('Lucielle.') and item not in self.parts.values():
                item.hide_set(True)
                item.hide_render=True
        for item in self.parts.values():
            for m in item.modifiers:
                if m.type in ('NODES','SOLIDIFY'):
                    m.show_viewport=m.show_render=False
        bpy.context.view_layer.update()
        from scalp import build,ears
        self.parts['Scalp'],self.seams=build(self.parts,self.capture(),r)
        self.parts['HumanEars']=ears(r)
        self.original=self.capture()
        h0,span0,z0=self.dimensions(self.original)
        self.head.scale=(1.15,)*3
        bpy.context.view_layer.update()
        h1,span1,_=self.dimensions(self.capture())
        self.head.scale=(1,)*3
        bpy.context.view_layer.update()
        # Head scaling moves the chin and the crown independently. Solve the
        # measured ratio before applying the uniform, rig-wide world scale.
        dh=(h1-h0)/.15
        ds=(span1-span0)/.15
        self.ctrl=c=bpy.data.objects.new('Animatric Controls',None)
        bpy.context.scene.collection.objects.link(c)
        c.empty_display_type='PLAIN_AXES'
        c.empty_display_size=.08
        self.fields={}
        self.prop('height','Stature · cm',135,205,h0*100,'Proportions',.1)
        self.prop('heads','Height in heads',5.5,7.5,h0/span0,'Proportions',.01)
        # The source pose has both feet pitched for shoes. Apply the inverse
        # rotation as a switchable offset so the FK/IK channels stay editable.
        self.prop('barefoot','Barefoot stance',0,1,0.,'Pose',1)
        for suffix in ('.l','.r'):
            foot=r.pose.bones['c_foot_ik'+suffix]
            empty=bpy.data.objects.new('Animatric sole '+suffix,None)
            c.users_collection[0].objects.link(empty)
            empty.empty_display_size=.008
            empty.hide_render=empty.hide_select=True
            empty.rotation_mode='QUATERNION'
            empty.rotation_quaternion=foot.rotation_euler.to_quaternion().inverted()
            constraint=foot.constraints.new('COPY_ROTATION')
            constraint.name='Animatric barefoot'
            constraint.target=empty
            constraint.target_space='WORLD'
            constraint.owner_space='LOCAL'
            constraint.mix_mode='BEFORE'
            self.drive(constraint.driver_add('influence'),'floor_pose>=0.5',floor_pose='barefoot')
        c['barefoot']=1.
        c.update_tag()
        bpy.context.view_layer.update()
        zflat=float(world(o)[:,2].min())
        c['barefoot']=0.
        c.update_tag()
        bpy.context.view_layer.update()
        self.prop('masculinity','Feminine ↔ Masculine',0.,1.,0.,'Proportions')
        self.prop('link_chest','Breast size follows frame',0,1,1.,'Pose',1)
        self.mapping={}
        for name,(label,key) in NATIVE.items():
            k=self.keys[key]
            group='Breasts' if name in ('chest','diameter','cleavage') or name.startswith('nipple') else 'Lucielle shape keys'
            self.prop(name,label,k.slider_min,k.slider_max,k.value,group)
            self.mapping[name]=key
        self.add_shapes()
        c.update_tag()
        bpy.context.view_layer.update()
        for name,key in self.mapping.items():
            driver=self.keys[key].driver_add('value')
            if name=='chest':
                self.drive(driver,'max(-1,v-1.45*m*(2-m)*follow)',v=name,m='masculinity',follow='link_chest')
            elif name=='waist_fill':
                # The frame sculpt already straightens the flanks.
                self.drive(driver,'v*(1-.66*m)',v=name,m='masculinity')
            else:
                self.drive(driver,'v',v=name)
        from frame import shoulder_motion
        shoulder_motion(self)
        # Fit the seams in the unscaled rest frame, before proportion drivers.
        import face
        face.install(self,coords)
        from skeleton import height_drivers
        height_drivers(self,h0,span0,z0,zflat,dh,ds)
        import anatomy
        anatomy.install(self)
        import linked
        linked.install(self)
        self.source={k:field['default'] for k,field in self.fields.items()}
        self.default=dict(self.source,height=170.,heads=5.75,barefoot=1.)
        # The original character has a slight smile. Preserve it only when
        # explicitly loading the authored settings.
        self.source['mouth_curve']=-face.expression.REST_CURVE
        bpy.ops.object.select_all(action='DESELECT')
        c.select_set(True)
        bpy.context.view_layer.objects.active=c
        for screen in bpy.data.screens:
            for area in screen.areas:
                if area.type=='PROPERTIES':
                    try:area.spaces.active.context='OBJECT'
                    except TypeError:pass
                if area.type=='VIEW_3D':
                    space=area.spaces.active
                    space.shading.type='SOLID'
                    space.shading.color_type='SINGLE'
                    space.overlay.show_overlays=False
                    space.region_3d.view_distance=2.8
                    space.region_3d.view_location=(0,0,.85)
                    space.region_3d.view_perspective='ORTHO'
        self.set(self.default)
    def prop(self,key,label,lo,hi,value,group,step=.01):
        self.ctrl[key]=float(value)
        self.ctrl.id_properties_ui(key).update(min=float(lo),max=float(hi),default=float(value),description=label,precision=3)
        self.fields[key]=dict(label=label,min=lo,max=hi,default=value,group=group,step=step)
    def drive(self,curve,expression,**params):
        d=curve.driver
        d.type='SCRIPTED'
        for var,prop in params.items():
            v=d.variables.new()
            v.name=var
            v.type='SINGLE_PROP'
            v.targets[0].id=self.ctrl
            v.targets[0].data_path=f'["{prop}"]'
        d.expression=expression
    def add_shapes(self):
        o=self.body
        base=coords(self.keys[0].data)
        # Evaluate the saved unposed key mix once, in body coordinates.
        temp=o.shape_key_add(name='Animatric sample',from_mix=True)
        rest=coords(temp.data)
        o.shape_key_remove(temp)
        deltas=offsets(o,self.rig,rest)
        from frame import frame_delta
        correction=frame_delta(self,rest,base,deltas,coords)
        frame=o.shape_key_add(name='Animatric.frame',from_mix=False)
        frame.data.foreach_set('co',(base+correction).astype('f').ravel())
        self.mapping['masculinity']=frame.name
        for group,fields in GROUPS.items():
            for name,label in fields.items():
                key=o.shape_key_add(name='Animatric.'+name,from_mix=False)
                key.data.foreach_set('co',(base+deltas[name]).astype('f').ravel())
                key.slider_min=0 if name=='waist_fill' else -1
                key.slider_max=1
                self.prop(name,label,key.slider_min,1.,0.,group)
                self.mapping[name]=key.name
    def capture(self):
        return {n:world(o) for n,o in self.parts.items()}
    @staticmethod
    def dimensions(data):
        floor=float(data['Body'][:,2].min())
        chin=float(data['Face'][:,2].min())
        crown=float(data['Scalp'][:,2].max())
        return crown-floor,crown-chin,floor
    def set(self,spec):
        for name,v in spec.items():
            field=self.fields[name]
            if type(v) not in (float,int) or not math.isfinite(v) or not field['min']-1e-6<=v<=field['max']+1e-6:
                raise ValueError(name)
        for name,value in (self.default|spec).items():self.ctrl[name]=float(value)
        selected=int(self.ctrl['male_anatomy']+.5)
        if self.ctrl['show_genitals']<.5:selected=self.base_count-1
        if self.ctrl['show_nipples']<.5:selected+=self.base_count
        self.parts['Body']=self.surfaces[selected]
        self.seams=self.surface_seams[selected]
        self.ctrl.update_tag()
        bpy.context.view_layer.update()
    def save(self,path,hair=True,ears=True):
        if path.resolve()==Path(bpy.data.filepath).resolve():raise ValueError('Source and output coincide')
        # Visibility is local to this export. The live server still needs
        # the hair geometry to evaluate its height reference on every frame.
        visibility={'Hair':hair,'Bangs':hair,'HumanEars':ears}
        previous={k:(self.parts[k].hide_get(),self.parts[k].hide_render) for k in visibility}
        try:
            for k,show in visibility.items():
                self.parts[k].hide_set(not show)
                self.parts[k].hide_render=not show
            bpy.context.view_layer.update()
            bpy.ops.wm.save_as_mainfile(filepath=str(path),copy=True,compress=True)
        finally:
            for k,(hidden,render) in previous.items():
                self.parts[k].hide_set(hidden)
                self.parts[k].hide_render=render
            bpy.context.view_layer.update()
