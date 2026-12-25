"""Serve the live, evaluated Blender geometry only on localhost."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import spec,appearance,portable
import json,traceback,secrets,datetime,numpy as np
from model import ROOT,CACHE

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
    static={'/':directory/'index.html','/app.js':directory/'app.js','/finish.js':directory/'finish.js',
            '/three.js':three/'build/three.module.js','/three.core.js':three/'build/three.core.js',
            '/orbit.js':three/'examples/jsm/controls/OrbitControls.js'}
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
    import bmesh
    for name,part in model.parts.items():
        bm=bmesh.new()
        points=[bm.verts.new(v) for v in part.verts]
        for f in part.faces:bm.faces.new([points[i] for i in f])
        if name!='Face':bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.verts.index_update()
        # Fixed topology for all parameter values.
        faces=[[v.index for v in f.verts] for f in bm.faces]
        indices=np.array([i for f in faces for j in range(1,len(f)-1) for i in (f[0],f[j],f[j+1])],dtype='<u4')
        bm.free()
        triangles.append(indices.tobytes())
        schema.append(dict(name=name,count=len(points),indices=len(indices)))
    from controls import PRESETS,LINKS
    meta=json.dumps(dict(version=spec.VERSION,appearance=spec.DEFAULTS,paint=appearance.paint(model),
        styles=catalog,pearls=pearls.is_file(),expressions=PRESETS,
        cartographer=json.loads((directory/'cartographer.json').read_text()),
        traveler=json.loads((directory/'traveler.json').read_text()),reference=reference.is_file(),
        identities=json.loads((directory/'identities.json').read_text()),face=model.face_info,
        links=LINKS,fields=model.fields,default=model.default,source=model.source,
        jointCount=len(model.landmarks()),parts=schema,token=token)).encode()
    topology=b''.join(triangles)
    class Handler(BaseHTTPRequestHandler):
        def reply(self,content,mime,status=200):
            self.send_response(status)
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
                return self.reply(static[path].read_bytes(),'text/html; charset=utf-8' if path in ('/','/traveler','/duo') else 'text/javascript')
            if path=='/meta':return self.reply(meta,'application/json')
            if path=='/topology':return self.reply(topology,'application/octet-stream')
            self.send_error(404)
        def do_POST(self):
            if (self.headers.get('Host')!=host or self.headers.get('Origin')!='http://'+host or
                self.headers.get('X-Preview')!=token):return self.send_error(403)
            if self.path not in ('/evaluate','/save','/measure','/export','/validate'):return self.send_error(404)
            try:
                length=int(self.headers['Content-Length'])
                if not 0<length<=8192:raise ValueError()
                raw=json.loads(self.rfile.read(length))
                doc=spec.parse(model,raw)
                if 'version' not in raw:
                    doc['visibility']=dict(ears=self.headers.get('X-Ears')!='false')
                if self.path=='/validate':
                    return self.reply(json.dumps(doc).encode(),'application/json')
                model.set(doc['controls'])
                if self.path=='/measure':
                    return self.reply(json.dumps(spec.report(model)).encode(),'application/json')
                if self.path in ('/save','/export'):
                    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
                    path=CACHE/('Animatrics-'+stamp+('.blend' if self.path=='/save' else '.glb'))
                    info={'file':str(path)}
                    if self.path=='/save':
                        info['report']=model.save(path,doc)
                    else:
                        info['report']=portable.export(model,doc,path,int(self.headers.get('X-Lod','0')))
                    path.with_suffix('.json').write_text(json.dumps(doc,indent=2))
                    return self.reply(json.dumps(info).encode(),'application/json')
                data=model.capture()
                h,span,z=model.dimensions(data)
                payload=[np.array([h,span,z],dtype='<f4').tobytes()]
                for part in schema:
                    v=data[part['name']]
                    assert len(v)==part['count']
                    payload.append(v.astype('<f4',copy=False).tobytes())
                payload.append(np.array(model.landmarks(),dtype='<f4').tobytes())
                self.reply(b''.join(payload),'application/octet-stream')
            except (KeyError,ValueError,TypeError) as error:self.reply(json.dumps({'error':str(error)}).encode(),'application/json',400)
            except (ConnectionResetError,BrokenPipeError):pass
            except Exception:
                traceback.print_exc()
                self.send_error(500)
        def log_message(self,*args):pass
    print('Animatric native viewer at http://'+host,flush=True)
    LocalServer(('127.0.0.1',port),Handler).serve_forever()
