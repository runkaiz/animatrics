import {createServer} from 'node:http'
import {readFileSync} from 'node:fs'
const port=Number(process.argv[2]||8780)
const mime={html:'text/html',js:'text/javascript',mjs:'text/javascript',css:'text/css',json:'application/json',glb:'model/gltf-binary',png:'image/png'}
const policy="default-src 'none'; script-src 'self'; connect-src 'self'; img-src 'self'; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'"
createServer((req,res)=>{
  const path=req.url.split('?')[0]
  if(path==='/favicon.ico'){res.writeHead(204);return res.end()}
  const file=path==='/'?'index.html':path.slice(1)
  const type=mime[file.split('.').at(-1)]
  if(req.method!=='GET'||req.headers.host!=='127.0.0.1:'+port||!type||!/^[\w-]+(?:\.module|\.core)?\.\w+$/.test(file)){
    res.writeHead(404);return res.end()
  }
  try{
    const data=readFileSync(new URL(file,import.meta.url))
    res.writeHead(200,{'Content-Type':type,'Content-Security-Policy':policy,'X-Content-Type-Options':'nosniff'})
    res.end(data)
  }catch{res.writeHead(404);res.end()}
}).listen(port,'127.0.0.1',()=>console.log('RPG trial at http://127.0.0.1:'+port))
