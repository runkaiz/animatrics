"""Open the assembled Animatrics package with embedded scripts disabled."""
from pathlib import Path
import sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
import editor,spec,portable

parser=argparse.ArgumentParser()
parser.add_argument('--preset',type=Path)
parts={name:values for group in editor.FACE_PARTS.values() for name,values in group.items()}
parser.add_argument('--face-part',choices=list(parts),action='append',default=[])
parser.add_argument('--json-out',type=Path)
parser.add_argument('--serve',action='store_true')
parser.add_argument('--save',type=Path)
parser.add_argument('--glb',type=Path)
parser.add_argument('--lod',type=int,choices=(0,1,2),default=0)
parser.add_argument('--report',type=Path)
parser.add_argument('--test',action='store_true')
parser.add_argument('--port',type=int,default=8766)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
model=editor.open_model()
if args.test:
    from verify import check
    check(model)
doc=spec.parse(model,json.loads(args.preset.read_text())) if args.preset else editor.new_character(model)
for name in args.face_part:
    doc['controls'].update(parts[name])
if args.json_out:args.json_out.write_text(json.dumps(doc,indent=2)+'\n')
model.set(doc['controls'])
if args.report:args.report.write_text(json.dumps(spec.report(model),indent=2))
if args.save:editor.save_blend(model,doc,args.save)
if args.glb:portable.export(model,doc,args.glb,args.lod)
if args.serve:
    from server import serve
    serve(model,args.port)
