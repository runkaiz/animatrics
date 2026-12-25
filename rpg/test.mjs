import assert from 'node:assert/strict'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {readFileSync,mkdirSync} from 'node:fs'
import {chromium} from 'playwright-core'
import {createCharacter,settings,ranges} from './character.mjs'
import './build.mjs'

for(const [key,[min,max]] of Object.entries(ranges)){
  for(const value of [min,max]){
    const {mesh}=createCharacter({[key]:value})
    assert.equal(mesh.skeleton.bones.length,55)
    const a=mesh.geometry.attributes
    for(const attr of Object.values(a))assert.ok(attr.array.every(Number.isFinite),key)
    for(let i=0;i<a.position.count;i++){
      assert.ok(a.skinIndex.getX(i)<55&&a.skinIndex.getY(i)<55)
      assert.ok(Math.abs(1-a.skinWeight.getX(i)-a.skinWeight.getY(i))<1e-6)
    }
    mesh.material.dispose();mesh.geometry.dispose();mesh.skeleton.dispose()
  }
  assert.throws(()=>settings({[key]:max+1}))
}
assert.throws(()=>settings({coat:'red'}))
assert.throws(()=>settings({unknown:3}))
const out='.local/rpg/'
for(const id of ['traveler','cartographer']){
  const bytes=readFileSync(out+id+'.glb')
  assert.equal(bytes.toString('utf8',0,4),'glTF')
  assert.equal(bytes.readUInt32LE(4),2)
  assert.equal(bytes.readUInt32LE(8),bytes.length)
  assert.ok(bytes.length<6*1024**2)
  const gltf=JSON.parse(bytes.toString('utf8',20,20+bytes.readUInt32LE(12)))
  assert.deepEqual(gltf.extensionsUsed??[],[])
  assert.equal(gltf.skins[0].joints.length,55)
  assert.equal(gltf.images,undefined)
  assert.ok(gltf.buffers.every(x=>!x.uri))
}
const port=process.env.RPG_TEST_PORT||'8791'
const server=spawn(process.execPath,[out+'serve.mjs',port])
let browser
try{
  await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Trial port unavailable')})])
  browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
  const p=await browser.newPage({viewport:{width:1280,height:825}})
  const errors=[]
  const origin='http://127.0.0.1:'+port
  p.on('pageerror',e=>errors.push(e.message))
  p.on('request',r=>{if(new URL(r.url()).origin!==origin||r.url().includes('.wasm'))errors.push(r.url())})
  await p.addInitScript(()=>{
    window.contexts=new Set()
    document.addEventListener('securitypolicyviolation',e=>window.violation=e.violatedDirective)
    const get=HTMLCanvasElement.prototype.getContext
    HTMLCanvasElement.prototype.getContext=function(kind,...args){
      const ctx=get.call(this,kind,...args)
      if(kind.startsWith('webgl')&&ctx)window.contexts.add(ctx)
      return ctx
    }
  })
  await p.goto(origin)
  await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('r180'),null,{timeout:10000})
  const report=await p.evaluate(async()=>{
    const T=await import('./three.module.js')
    const {loadFigure,repaint,disposeFigure}=await import('./runtime.mjs')
    const {GLTFLoader}=await import('./GLTFLoader.js')
    const list=[]
    for(const name of ['traveler','cartographer']){
      const asset=await loadFigure(T,new GLTFLoader(),name+'.json')
      const {model,mesh,clips,paintURL,rig}=asset
      const image=new Image()
      image.src=paintURL;await image.decode()
      if(image.width!==256||image.height!==16)throw Error('Bad paint strip')
      if(Object.keys(mesh.morphTargetDictionary).join()!=='Blink,Smile')throw Error('Expressions lost')
      if(mesh.geometry.index.count/3!==rig.triangles)throw Error('Index count mismatch')
      const mixer=new T.AnimationMixer(model)
      const bone=mesh.skeleton.getBoneByName('RightLowerLeg')
      const rest=bone.quaternion.clone()
      mixer.clipAction(clips.find(c=>c.name==='Walk')).play()
      mixer.setTime(.5)
      if(rest.angleTo(bone.quaternion)<.2)throw Error('Walk failed to bend knee')
      const colors=mesh.geometry.attributes.color
      repaint(T,asset,'coat','#ff0000')
      if(!colors.version)throw Error('Palette edit failed')
      list.push(rig.bones.map(b=>[b.name,b.parent]))
      disposeFigure(asset)
    }
    return list
  })
  assert.deepEqual(report[0],report[1])
  await p.click('nav button:nth-child(2)')
  await p.fill('#waist','0.45')
  await p.fill('#height','175')
  await p.check('#smile')
  await p.check('#skeleton')
  await p.waitForTimeout(320)
  assert.ok(await p.evaluate(()=>Array.from(document.querySelectorAll('canvas')).every(c=>
    c.getContext('2d').getImageData(0,0,c.width,c.height).data.some(x=>x>0))))
  const download=p.waitForEvent('download')
  await p.click('#save')
  const spec=JSON.parse(readFileSync(await (await download).path(),'utf8'))
  assert.equal(spec.height,175)
  assert.equal(spec.waist,.45)
  await p.click('#reset')
  await p.click('nav button:first-child')
  await p.mouse.move(0,0)
  await p.waitForTimeout(300)
  mkdirSync('.local/checks',{recursive:true})
  await p.locator('main').screenshot({path:'.local/checks/rpg.png'})
  assert.deepEqual(await p.evaluate(()=>[window.contexts.size,window.violation??'']),[1,''])
  assert.deepEqual(errors,[])
  console.log('Both GLBs, paint strips, shared clips and one-context r180 trial passed')
}finally{
  await browser?.close()
  server.kill()
}
