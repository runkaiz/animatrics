// Assemble a static, same-origin trial. Keep the host's Three.js revision
// separate from the authoring tools. Only copy modules actually used.
import {readFileSync,writeFileSync,copyFileSync,mkdirSync} from 'node:fs'
import {execFileSync} from 'node:child_process'
const out='.local/rpg'
mkdirSync(out,{recursive:true})
execFileSync(process.execPath,['rpg/export.mjs',out],{stdio:'inherit'})
const three='node_modules/three-weave/'
const copy=(src,target,fix=s=>s)=>writeFileSync(out+'/'+target,fix(readFileSync(src,'utf8')))
const local=s=>s.replaceAll("from 'three'","from './three.module.js'").replaceAll("from '../utils/BufferGeometryUtils.js'","from './BufferGeometryUtils.js'")
for(const f of ['three.module.js','three.core.js'])copy(three+'build/'+f,f)
for(const file of ['loaders/GLTFLoader.js','utils/BufferGeometryUtils.js'])copy(three+'examples/jsm/'+file,file.split('/')[1],local)
copy(three+'LICENSE','THREE-LICENSE.txt')
copy('native/bob.mjs','bob.mjs',local)
copy('rpg/character.mjs','character.mjs',s=>local(s).replace('../native/bob.mjs','./bob.mjs'))
for(const name of ['demo.js','studio.css','index.html','runtime.mjs','serve.mjs'])copyFileSync('rpg/'+name,out+'/'+name)
copy('rpg/README.md','README.md')
