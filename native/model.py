"""Load an already assembled Animatrics rig. No model construction at startup."""
from pathlib import Path
import json,math
import bpy,numpy as np
from controls import fields

ROOT=Path(__file__).resolve().parents[1]
CACHE=ROOT/'.local/native'
CACHE.mkdir(exist_ok=True,parents=True)
BASE=ROOT/'base'/'Animatrics-Base.blend'
CREDIT='Animatrics Base · adapted from Lucielle V1.2 by Animatrics · https://github.com/runkaiz/animatrics · CC BY 4.0 https://creativecommons.org/licenses/by/4.0/'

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


class Model:
    def __init__(self):
        scene=bpy.context.scene
        if 'AnimatricsPackage' not in scene:
            raise ValueError('Expected the assembled Animatrics base package')
        package=json.loads(scene['AnimatricsPackage'])
        if package['version']!=1:raise ValueError('Unsupported base package')
        objects=bpy.data.objects
        self.ctrl=objects['Animatric Controls']
        self.resolved=objects['Animatric Resolved']
        self.rig=objects[package['rig']]
        self.parts={'Body':objects[package['surfaces'][0]],**{k:objects[v] for k,v in package['parts'].items()}}
        self.surfaces=[objects[v] for v in package['surfaces']]
        self.surface_seams=package['seams']
        self.base_count=len(self.surfaces)//2
        self.face_info=package['face']
        self.paint=package['paint']
        self.fields=fields(self.ctrl)
        self.default=package['defaults']
        if set(self.fields)!=set(self.default) or self.base_count!=4 or len(self.surfaces)!=len(self.surface_seams):
            raise ValueError('Incomplete package')
        self.set(self.default)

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
    def save(self,path,ears=True):
        if path.resolve()==Path(bpy.data.filepath).resolve():raise ValueError('Source and output coincide')
        visibility={'HumanEars':ears}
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
