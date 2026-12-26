// Exercise a character round trip from a clean, asset-free server.
import {chromium} from 'playwright-core'
import {readFileSync,existsSync} from 'node:fs'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1280,height:940}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('404'))errors.push(m.text())})
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#sfw')
 await p.waitForLoadState('networkidle')
 await p.click('#tools summary')
 await p.locator('#tools').evaluate(el=>el.scrollIntoView())
 async function doc(){
   const next=p.waitForEvent('download')
   await p.click('#characterSave')
   return JSON.parse(readFileSync(await (await next).path()))
 }
 const spec=await doc()
 assert.equal(spec.version,1)
 assert.equal(spec.controls.show_genitals+spec.controls.show_nipples,0)
 spec.controls.height=182
 spec.controls.blink=.3
 spec.controls.lash_wing=-1
 spec.appearance.iris='#2a6357'
 spec.appearance.blushAmount=.59
 spec.visibility.ears=false
 await p.setInputFiles('#characterFile',{name:'example.json',mimeType:'application/json',buffer:Buffer.from(JSON.stringify(spec))})
 await p.waitForFunction(()=>document.querySelector('#report').textContent==='Character loaded')
 assert.deepEqual(await doc(),spec)
 for(const [id,path] of [['check','measure'],['glb','export'],['save','save']]){
   const next=p.waitForResponse(r=>r.url().endsWith('/'+path))
   await p.click('#'+id)
   const response=await next
   assert.ok(response.ok(),path)
   const result=await response.json()
   assert.ok((result.report??result).ok)
   if(result.file){
     assert.ok(existsSync(result.file))
     if(id==='glb'){
       assert.equal(result.report.bones,54)
       assert.equal(result.report.triangles.HumanEars,undefined)
     }
     assert.deepEqual(JSON.parse(readFileSync(result.file.replace(/\.(blend|glb)$/,'.json'))),spec)
   }
 }
 assert.deepEqual(errors,[])
 console.log('Character import, appearance, visibility, measurement, GLB and Blender save passed')
}finally{await browser.close()}
