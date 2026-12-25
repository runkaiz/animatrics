"""Open the assembled Animatrics package with embedded scripts disabled."""
from pathlib import Path
import sys,json,argparse,bpy
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import Model,BASE
import spec,portable,appearance

parser=argparse.ArgumentParser()
parser.add_argument('--preset',type=Path)
parser.add_argument('--serve',action='store_true')
parser.add_argument('--save',type=Path)
parser.add_argument('--glb',type=Path)
parser.add_argument('--lod',type=int,choices=(0,1,2),default=0)
parser.add_argument('--report',type=Path)
parser.add_argument('--test',action='store_true')
parser.add_argument('--port',type=int,default=8766)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
if not bpy.app.background or bpy.data.filepath or '--factory-startup' not in sys.argv:
    raise RuntimeError('Run in background with --factory-startup and no input file')
if not BASE.is_file():raise FileNotFoundError(BASE)
bpy.ops.wm.open_mainfile(filepath=str(BASE),load_ui=False,use_scripts=False)
model=Model()
if args.test:
    from verify import check
    check(model)
doc=spec.parse(model,json.loads(args.preset.read_text()) if args.preset else {})
model.set(doc['controls'])
if args.report:args.report.write_text(json.dumps(spec.report(model),indent=2))
if args.save:
    with appearance.authoring(model,doc['appearance']):
        model.save(args.save,**doc['visibility'])
if args.glb:portable.export(model,doc,args.glb,args.lod)
if args.serve:
    from server import serve
    serve(model,args.port)
