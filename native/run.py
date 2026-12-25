"""Blender entry point for the local native topology study."""
from pathlib import Path
import sys,json,argparse
sys.path.insert(0,str(Path(__file__).resolve().parent))
from model import Model,CACHE
parser=argparse.ArgumentParser()
parser.add_argument('--preset',type=Path)
parser.add_argument('--serve',action='store_true')
parser.add_argument('--save',type=Path)
parser.add_argument('--test',action='store_true')
parser.add_argument('--port',type=int,default=8766)
args=parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
model=Model()
if args.test:
    from verify import check
    check(model)
if args.preset:model.set(json.loads(args.preset.read_text()))
if args.save:model.save(args.save)
if args.serve:
    from server import serve
    serve(model,args.port)
