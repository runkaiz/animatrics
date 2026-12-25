// Node-only compiler for self-contained, uncompressed glTF character chunks.
import {mkdirSync,readFileSync,writeFileSync} from 'node:fs'
import {deflateSync} from 'node:zlib'
import {join} from 'node:path'
import {GLTFExporter} from 'three/examples/jsm/exporters/GLTFExporter.js'
import {createCharacter,presets} from './character.mjs'

if(!globalThis.FileReader){
  globalThis.FileReader=class {
    async readAsArrayBuffer(blob){this.result=await blob.arrayBuffer();this.onloadend()}
  }
}
function u32(n){
  const b=Buffer.alloc(4)
  b.writeUInt32BE(n>>>0)
  return b
}
function chunk(name,bytes){
  const data=Buffer.concat([Buffer.from(name),bytes])
  let c=0xffffffff
  for(const byte of data){
    c^=byte
    for(let i=0;i<8;i++)c=(c>>>1)^((c&1)?0xedb88320:0)
  }
  return Buffer.concat([u32(bytes.length),data,u32(~c)])
}
function paintMap(palette){
  // A 256 x 16 sRGB strip with sixteen equal cells and center-sampled UVs.
  const row=Buffer.alloc(1+256*3)
  Object.values(palette).forEach((hex,i)=>{
    for(let j=0;j<16;j++)row.write(hex.slice(1),1+(16*i+j)*3,3,'hex')
  })
  return Buffer.concat([Buffer.from('89504e470d0a1a0a','hex'),
    chunk('IHDR',Buffer.concat([u32(256),u32(16),Buffer.from([8,2,0,0,0])])),
    chunk('IDAT',deflateSync(Buffer.concat(Array(16).fill(row)))),chunk('IEND',Buffer.alloc(0))])
}
const folder=process.argv[2]??'.local/rpg'
const jobs=process.argv[3]?{custom:JSON.parse(readFileSync(process.argv[3],'utf8'))}:presets
mkdirSync(folder,{recursive:true})
for(const [name,options] of Object.entries(jobs)){
  const {model,mesh,settings,clips,palette}=createCharacter(options)
  const buffer=await new GLTFExporter().parseAsync(model,{binary:true,animations:clips,trs:true})
  if(buffer.byteLength>=6*1024*1024)throw Error('Character exceeds 6 MiB budget')
  const rig={
    version:1,mesh:name+'.glb',paint:name+'.png',units:'meters',up:'+Y',forward:'+Z',
    settings,paintSlots:Object.keys(palette),palette,
    bones:mesh.skeleton.bones.map(b=>({name:b.name,parent:b.parent.isBone?b.parent.name:null,translation:b.position.toArray()})),
    clips:clips.map(c=>({name:c.name,seconds:c.duration})),expressions:mesh.morphTargetDictionary,
    triangles:mesh.geometry.index.count/3
  }
  writeFileSync(join(folder,rig.mesh),Buffer.from(buffer))
  writeFileSync(join(folder,rig.paint),paintMap(palette))
  writeFileSync(join(folder,name+'.json'),JSON.stringify(rig,null,2)+'\n')
  console.log(name,buffer.byteLength,'bytes',rig.bones.length,'bones',rig.triangles,'triangles')
}
