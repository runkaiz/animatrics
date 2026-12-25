"""Local command line and MCP stdio adapter. Requires the native loopback server."""
import argparse,json,sys,subprocess
from pathlib import Path
from urllib.request import Request,urlopen
from urllib.error import HTTPError

HERE=Path(__file__).resolve().parent
OPS={
    'controls':'List controls, ranges, defaults and appearance fields.',
    'validate':'Check and normalize a v1 character or legacy slider object.',
    'modify':'Apply a partial v1 patch to a character and validate the result.',
    'measure':'Check stature, grounding and body intersections and return joint distances.',
    'compare':'Compare measurements of two character documents in the same units.',
    'inspect':'Save front, side, rear and head screenshots in a new local directory.',
    'save':'Save an editable local Blender copy and character document.',
    'export':'Write a GLB, character JSON and validation report in a new local path.'
}

class Client:
    def __init__(self,port):
        self.port=port
        self.origin='http://127.0.0.1:'+str(port)
        self.meta=None

    def call(self,name,character=None,patch=None,other=None,lod=0):
        if name not in OPS:raise ValueError('Unknown tool')
        if self.meta is None:
            with urlopen(self.origin+'/meta',timeout=30) as r:self.meta=json.load(r)
        if name=='controls':return {k:self.meta[k] for k in ('version','fields','appearance','links')}
        def post(path,value):
            if not isinstance(value,dict):raise ValueError('Expected a character object')
            request=Request(self.origin+'/'+path,json.dumps(value,allow_nan=False).encode(),
                {'Origin':self.origin,'X-Preview':self.meta['token'],'X-Lod':str(lod),'Content-Type':'application/json'})
            try:
                with urlopen(request,timeout=180) as response:return json.load(response)
            except HTTPError as error:
                if error.code==403:self.meta=None
                if error.code==400:raise ValueError(json.load(error).get('error','Invalid input')) from error
                raise
        if name=='modify':
            doc=post('validate',character)
            if not isinstance(patch,dict):raise ValueError('A patch is required')
            for section,values in patch.items():
                if section not in ('controls','appearance','visibility') or not isinstance(values,dict):
                    raise ValueError('Patch sections must be controls, appearance or visibility')
                doc[section].update(values)
            return post('validate',doc)
        if name=='compare':
            a,b=[post('measure',v) for v in [character,other]]
            return {'first':a,'second':b,'delta':{k:round(v-a['measurements'][k],5) for k,v in b['measurements'].items()}}
        if name=='inspect':
            doc=post('validate',character)
            result=subprocess.run(['node',str(HERE/'inspect.mjs'),str(self.port)],input=json.dumps(doc),
                text=True,capture_output=True,timeout=90)
            if result.returncode:raise RuntimeError(result.stderr[-1000:])
            return json.loads(result.stdout)
        if type(lod)!=int or lod not in (0,1,2):raise ValueError('Invalid LOD')
        return post(name,character)

def describe(name):
    props={} if name=='controls' else {'character':{'type':'object'}}
    if name=='modify':props['patch']={'type':'object'}
    if name=='compare':props['other']={'type':'object'}
    required=list(props)
    if name=='export':props['lod']={'type':'integer','enum':[0,1,2],'default':0}
    return dict(name=name,description=OPS[name],inputSchema={'type':'object','properties':props,
                'required':required,'additionalProperties':False})

def serve(client):
    for line in sys.stdin:
        key=None
        try:
            data=json.loads(line)
            if not isinstance(data,dict):raise ValueError('Invalid request')
            if 'id' not in data:continue
            key=data['id']
            method=data.get('method')
            params=data.get('params',{})
            if method=='initialize':
                result=dict(protocolVersion='2025-06-18',capabilities={'tools':{}},
                            serverInfo={'name':'animatrics','version':'0.17.0'})
            elif method=='ping':result={}
            elif method=='tools/list':result={'tools':[describe(k) for k in OPS]}
            elif method=='tools/call':
                try:
                    value=client.call(params['name'],**params.get('arguments',{}))
                    result={'content':[{'type':'text','text':json.dumps(value)}],'structuredContent':value}
                except Exception as error:result={'isError':True,'content':[{'type':'text','text':str(error)}]}
            else:raise LookupError('Unknown method')
            response={'result':result}
        except Exception as error:
            code=-32601 if isinstance(error,LookupError) else -32700 if isinstance(error,json.JSONDecodeError) else -32600
            response={'error':{'code':code,'message':str(error)}}
        print(json.dumps({'jsonrpc':'2.0','id':key,**response},allow_nan=False),flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('operation',choices=[*OPS,'mcp'])
    parser.add_argument('character',nargs='?',type=Path)
    parser.add_argument('--port',type=int,default=8766)
    parser.add_argument('--lod',type=int,choices=(0,1,2),default=0)
    parser.add_argument('--patch',type=Path)
    parser.add_argument('--other',type=Path)
    args=parser.parse_args()
    client=Client(args.port)
    if args.operation=='mcp':return serve(client)
    def load(path):return json.loads(path.read_text()) if path else None
    try:
        value=client.call(args.operation,load(args.character),load(args.patch),load(args.other),args.lod)
        print(json.dumps(value,indent=2,allow_nan=False))
        if value.get('ok') is False:sys.exit(1)
    except Exception as error:
        print(json.dumps({'error':str(error)}),file=sys.stderr)
        sys.exit(1)
if __name__=='__main__':main()
