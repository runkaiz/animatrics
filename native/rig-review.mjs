import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const dir='.local/native/checks/'
mkdirSync(dir,{recursive:true})
try{
 const p=await browser.newPage({viewport:{width:1400,height:1000}})
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#skeleton')
 await p.waitForSelector('#bones circle',{state:'attached',timeout:6000})
 const measurements=async()=>p.locator('#lengths b').allTextContents()
 const snap=async name=>{
   await p.waitForTimeout(180)
   await p.screenshot({path:dir+'rig-'+name+'.png'})
 }
 const original=await measurements()
 console.log('base',original)
 await snap('base')
 for(const [label,values] of [['long',[7,-10,10,30,18,14,14]],['short',[-7,10,-10,-18,-12,-12,-12]]]){
   const ready=p.waitForResponse(r=>r.url().endsWith('/evaluate')&&JSON.parse(r.request().postData()).foot_size===values[6])
   await p.evaluate(vals=>{
     document.querySelectorAll('#rigFields input').forEach((s,i)=>{s.value=vals[i];s.dispatchEvent(new Event('input'))})
   },values)
   await (await ready).finished()
   await snap(label)
   console.log(label,await measurements())
   assert.equal(await p.innerText('#measure'),'170.0 cm')
   assert.equal(await p.innerText('#ratio'),'5.75 heads')
   assert.equal(await p.locator('#bones circle').count(),19)
   await p.uncheck('#showRig');await snap(label+'-clay')
   await p.check('#showRig')
 }
 await p.click('#resetRig')
 await p.waitForFunction(value=>document.querySelector('#lengths b').innerText===value,original[0])
 assert.deepEqual(await measurements(),original)
 for(const button of ['longLegs','longTorso']){
   await p.click('#'+button)
   await p.waitForFunction(([id,defaultHeight])=>{
     const actual=parseFloat(document.querySelectorAll('#lengths b')[3].innerText)
     return id==='longLegs'?actual>defaultHeight:actual<defaultHeight
   },[button,parseFloat(original[3])])
   await snap(button)
 }
 assert.deepEqual(errors,[])
}finally{await browser.close()}
