"""Serve the live, evaluated Blender geometry only on localhost."""
from http.server import BaseHTTPRequestHandler,HTTPServer
from pathlib import Path
from urllib.parse import urlsplit
import spec,appearance,portable
import json,traceback,secrets,datetime,numpy as np
from model import ROOT,CACHE,mesh

class LocalServer(HTTPServer):
    allow_reuse_address=True
    def get_request(self):
        sock,addr=super().get_request()
        sock.settimeout(5)
        return sock,addr

def serve(model,port=8766):
    CACHE.mkdir(exist_ok=True,parents=True)
    host=f'127.0.0.1:{port}'
    three=ROOT/'node_modules/three'
    directory=Path(__file__).parent
    static={'/':directory/'index.html','/app.js':directory/'app.js','/finish.js':directory/'finish.js',
            '/three.js':three/'build/three.module.js','/three.core.js':three/'build/three.core.js',
            '/orbit.js':three/'examples/jsm/controls/OrbitControls.js'}
    schema=[]
    triangles=[]
    token=secrets.token_urlsafe()
    selected={k:model.ctrl[k] for k in model.fields}
    model.set(dict(male_anatomy=0,show_genitals=1,show_nipples=1))
    for name,part in model.parts.items():
        data=mesh(part).data
        data.calc_loop_triangles()
        indices=np.empty(len(data.loop_triangles)*3,dtype='<u4')
        data.loop_triangles.foreach_get('vertices',indices)
        triangles.append(indices.tobytes())
        schema.append(dict(name=name,count=len(data.vertices),indices=len(indices)))
    variants=[]
    for i in range(1,len(model.surfaces)):
        k=i%model.base_count
        model.set(dict(male_anatomy=k,
                       show_genitals=int(k!=model.base_count-1),show_nipples=int(i<model.base_count)))
        alt=mesh(model.surfaces[i]).data
        alt.calc_loop_triangles()
        indices=np.empty(len(alt.loop_triangles)*3,dtype='<u4')
        alt.loop_triangles.foreach_get('vertices',indices)
        triangles.append(indices.tobytes())
        variants.append(dict(count=len(alt.vertices),indices=len(indices),seams=model.seams))
    model.set(selected)
    from controls import PRESETS,LINKS
    from model import landmarks
    meta=json.dumps(dict(
        version=spec.VERSION,appearance=spec.DEFAULTS,paint=model.paint,
        baseCount=model.base_count,expressions=PRESETS,
        cartographer=json.loads((directory/'cartographer.json').read_text()),
        traveler=json.loads((directory/'traveler.json').read_text()),
        face=model.face_info,links=LINKS,fields=model.fields,default=model.default,
        jointCount=len(landmarks(model.rig)),parts=schema,
        seams=model.surface_seams[0],variants=variants,token=token
    )).encode()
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
            if path in static:
                return self.reply(static[path].read_bytes(),'text/html; charset=utf-8' if path=='/' else 'text/javascript')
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
                        info['report']=spec.report(model)
                        with appearance.authoring(model,doc['appearance']):
                            model.save(path,**doc['visibility'])
                    else:
                        info['report']=portable.export(model,doc,path,int(self.headers.get('X-Lod','0')))
                    path.with_suffix('.json').write_text(json.dumps(doc,indent=2))
                    return self.reply(json.dumps(info).encode(),'application/json')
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
            except (KeyError,ValueError,TypeError) as error:self.reply(json.dumps({'error':str(error)}).encode(),'application/json',400)
            except (ConnectionResetError,BrokenPipeError):pass
            except Exception:
                traceback.print_exc()
                self.send_error(500)
        def log_message(self,*args):pass
    print('Animatrics editor at http://'+host,flush=True)
    LocalServer(('127.0.0.1',port),Handler).serve_forever()
