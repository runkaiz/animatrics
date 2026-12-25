import {createServer} from 'node:http'
import {readFileSync,existsSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import {join} from 'node:path'
const root=fileURLToPath(new URL('../',import.meta.url))
const dir=join(root,'.local/mh/styles')
const catalog=existsSync(join(dir,'catalog.json'))?JSON.parse(readFileSync(join(dir,'catalog.json'))):{}
const files=new Map([
  ['/','gallery/index.html'],['/main.js','gallery/main.js'],['/bob.mjs','native/bob.mjs'],
  ['/three.js','node_modules/three/build/three.module.js'],['/three.core.js','node_modules/three/build/three.core.js'],
  ['/orbit.js','node_modules/three/examples/jsm/controls/OrbitControls.js']
])
for(const id of Object.keys(catalog)){
  if(!/^[a-z0-9_]+$/.test(id))throw Error('Invalid style ID')
  files.set('/styles/'+id+'.json','.local/mh/styles/'+id+'.json')
}
const port=Number(process.argv[2]||8770)
const server=createServer((req,res)=>{
  if(req.headers.host!=='127.0.0.1:'+port||req.method!=='GET'){res.writeHead(403);return res.end()}
  const path=req.url.split('?')[0]
  res.setHeader('Cross-Origin-Resource-Policy','same-origin')
  res.setHeader('Content-Type',path==='/'?'text/html; charset=utf-8':path.endsWith('.json')?'application/json':'text/javascript')
  if(path==='/catalog.json')return res.end(JSON.stringify(catalog))
  if(!files.has(path)){res.writeHead(404);return res.end()}
  try{res.end(readFileSync(join(root,files.get(path))))}
  catch{res.writeHead(404);res.end()}
})
server.listen(port,'127.0.0.1',()=>console.log('Hair gallery at http://127.0.0.1:'+port))
