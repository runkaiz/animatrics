"""Headless import test. Run in a fresh factory-startup Blender process."""
from pathlib import Path
import bpy,json,sys
folder=Path(__file__).resolve().parents[1]/'.local/rpg'
if '--' in sys.argv:folder=Path(sys.argv[sys.argv.index('--')+1]).resolve()
if not bpy.app.background or bpy.data.filepath:raise RuntimeError('Use a fresh background Blender session')
files=sorted(folder.glob('*.glb'))
if not files:raise FileNotFoundError('Build the trial or specify a folder of GLBs')
for path in files:
    bpy.ops.wm.read_factory_settings(use_empty=True)
    info=json.loads(path.with_suffix('.json').read_text())
    bpy.ops.import_scene.gltf(filepath=str(path))
    mesh=bpy.data.objects['Character']
    armature=mesh.find_armature()
    assert armature and len(armature.data.bones)==len(info['bones'])==55
    assert set(armature.data.bones.keys())=={b['name'] for b in info['bones']}
    assert {'Idle','Walk'}=={a.name for a in bpy.data.actions}
    assert set(mesh.data.shape_keys.key_blocks.keys())=={'Basis','Blink','Smile'}
    assert mesh.data.uv_layers and mesh.data.color_attributes
    print('Blender import passed',path.name)
