"""Serve the live, evaluated Blender geometry only on localhost."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import json,traceback,secrets,datetime,numpy as np
from model import ROOT,CACHE,mesh

class LocalServer(HTTPServer):
    allow_reuse_address=True
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(5)
        return sock,addr

def serve(model,port=8766):
    host=f'127.0.0.1:{port}'
    three=ROOT/'node_modules/three'
    directory=Path(__file__).parent
    static={'/':directory/'index.html','/app.js':directory/'app.js',
            '/three.js':three/'build/three.module.js','/three.core.js':three/'build/three.core.js',
            '/orbit.js':three/'examples/jsm/controls/OrbitControls.js'}
    board=CACHE.parent/'portraits'/'comparison.html'
    if board.is_file():static['/portraits']=board
    reference=CACHE.parent/'traveler'/'reference.png'
    static.update({'/duo':directory/'traveler.html','/traveler.js':directory/'traveler.js',
                   '/bob.js':directory/'bob.mjs'})
    if reference.is_file():
        static.update({'/traveler':directory/'traveler.html','/traveler.png':reference})
    pearls=CACHE.parent/'cartographer'/'pearls.json'
    if pearls.is_file():static['/pearls.json']=pearls
    catalog_path=CACHE.parent/'mh'/'styles'/'catalog.json'
    catalog=json.loads(catalog_path.read_text()) if catalog_path.is_file() else {}
    for key in catalog:
        if not key.replace('_','').isalnum():raise ValueError('Invalid hairstyle ID')
        static['/styles/'+key+'.json']=catalog_path.parent/(key+'.json')
    schema=[]
    triangles=[]
    token=secrets.token_urlsafe()
    selected={k:model.ctrl[k] for k in model.fields}
    model.set(model.default)
    for name,part in model.parts.items():
        data=mesh(part).data
        data.calc_loop_triangles()
        indices=np.empty(len(data.loop_triangles)*3,dtype='<u4')
        data.loop_triangles.foreach_get('vertices',indices)
        triangles.append(indices.tobytes())
        schema.append(dict(name=name,count=len(data.vertices),indices=len(indices)))
    variants=[]
    for i,body in enumerate(model.surfaces[1:],1):
        k=i%model.base_count
        model.set(dict(male_anatomy=k if k<len(model.bodies) else 0,
                       show_genitals=int(k!=model.base_count-1),show_nipples=int(i<model.base_count)))
        alt=mesh(body).data
        alt.calc_loop_triangles()
        indices=np.empty(len(alt.loop_triangles)*3,dtype='<u4')
        alt.loop_triangles.foreach_get('vertices',indices)
        triangles.append(indices.tobytes())
        variants.append(dict(count=len(alt.vertices),indices=len(indices),seams=model.seams))
    model.set(selected)
    from expression import PRESETS
    from face import details
    from linked import LINKS
    from skeleton import landmarks
    import bpy
    eye=bpy.data.images['T_R2T1LuxierMd10011Eye_D.png'].packed_file.data
    meta=json.dumps(dict(baseCount=model.base_count,styles=catalog,pearls=pearls.is_file(),expressions=PRESETS,cartographer=json.loads((directory/"cartographer.json").read_text()),traveler=json.loads((directory/"traveler.json").read_text()),reference=reference.is_file(),portraits=board.is_file(),identities=json.loads((directory/'identities.json').read_text()),face=details(model),links=LINKS,fields=model.fields,default=model.default,source=model.source,
                         jointCount=len(landmarks(model.rig)),parts=schema,seams=model.seam_sets[0],variants=variants,token=token)).encode()
    topology=b''.join(triangles)
    class Handler(BaseHTTPRequestHandler):
        def reply(self,content,mime):
            self.send_response(200)
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(content)))
            self.send_header('Cache-Control','no-store')
            self.send_header('Cross-Origin-Resource-Policy','same-origin')
            self.send_header('X-Frame-Options','DENY')
            self.end_headers()
            self.wfile.write(content)
        def do_GET(self):
            if self.headers.get('Host')!=host:return self.send_error(403)
            path=urlsplit(self.path).path
            if path.endswith('.json') and path in static:return self.reply(static[path].read_bytes(),'application/json')
            if path=='/traveler.png' and path in static:return self.reply(reference.read_bytes(),'image/png')
            if path in static:
                return self.reply(static[path].read_bytes(),'text/html; charset=utf-8' if path in ('/','/portraits','/traveler','/duo') else 'text/javascript')
            if path=='/eye.png':return self.reply(eye,'image/png')
            if path=='/meta':return self.reply(meta,'application/json')
            if path=='/topology':return self.reply(topology,'application/octet-stream')
            self.send_error(404)
        def do_POST(self):
            if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                self.headers.get('X-Preview')!=token):return self.send_error(403)
            if self.path not in ('/evaluate','/save'):return self.send_error(404)
            try:
                length=int(self.headers['Content-Length'])
                if not 0<length<=8192:raise ValueError()
                settings=json.loads(self.rfile.read(length))
                if not isinstance(settings,dict):raise ValueError()
                model.set(settings)
                if self.path=='/save':
                    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                    path=CACHE/('Lucielle-'+stamp+'.blend')
                    model.save(path,hair=self.headers.get('X-Hair')!='false',
                               ears=self.headers.get('X-Ears')!='false')
                    path.with_suffix('.json').write_text(json.dumps(model.default|settings,indent=2))
                    return self.reply(json.dumps({'file':str(path)}).encode(),'application/json')
                data=model.capture()
                h,span,z=model.dimensions(data)
                payload=[np.array([h,span,z],dtype='<f4').tobytes()]
                for part in schema:
                    v=data[part['name']]
                    active=model.surfaces.index(model.parts['Body'])
                    expected=variants[active-1] if part['name']=='Body' and active else part
                    assert len(v)==expected['count']
                    payload.append(v.astype('<f4',copy=False).tobytes())
                payload.append(np.array(landmarks(model.rig),dtype='<f4').tobytes())
                self.reply(b''.join(payload),'application/octet-stream')
            except (KeyError,ValueError,TypeError):self.send_error(400)
            except (ConnectionResetError,BrokenPipeError):pass
            except Exception:
                traceback.print_exc()
                self.send_error(500)
        def log_message(self,*args):pass
    print('Animatric native viewer at http://'+host,flush=True)
    LocalServer(('127.0.0.1',port),Handler).serve_forever()
