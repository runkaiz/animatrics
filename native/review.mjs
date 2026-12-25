import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const url='http://127.0.0.1:'+(process.argv[2]||8766)
const folder='.local/native/checks/'
mkdirSync(folder,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1360,height:930}})
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 await p.goto(url+'/')
 await p.waitForFunction(()=>document.querySelector('#status').innerText.includes('Live'),null,{timeout:6000})
 const snap=async name=>{
   await p.waitForTimeout(250)
   await p.screenshot({path:folder+name+'.png'})
 }
 assert.equal(await p.innerText('#ratio'),'5.75 heads')
 assert.deepEqual(await p.locator('#ticks i').allTextContents(),['0','1','2','3','4','5','5.75'])
 assert.ok(await p.isChecked('#barefoot'))
 await snap('front')
 await p.click('#advanced')
 await p.uncheck('#hair')
 for(const view of ['Head','Profile','Nape']){
   await p.getByText(view,{exact:true}).click()
   await snap(view)
 }
 await p.getByText('Rear',{exact:true}).click()
 await snap('rear')
 await p.getByText('Shoulder',{exact:true}).click()
 await snap('shoulder')
 await p.getByText('Front',{exact:true}).click()
 await p.click('#source')
 await p.waitForFunction(()=>document.querySelector('#ratio').innerText==='7.40 heads')
 assert.equal(await p.isChecked('#barefoot'),false)
 await snap('source')
 await p.click('#reset')
 await p.waitForFunction(()=>document.querySelector('#ratio').innerText==='5.75 heads')
 for(const [key,value] of Object.entries({height:190,heads:6,upper_arm:.85,forearm:.5,waist:-.4,hip:.45,thighs:.2,calf:.5,chest:.55})){
   const ready=p.waitForResponse(r=>r.url().endsWith('/evaluate')&&JSON.parse(r.request().postData())[key]!==undefined&&Math.abs(JSON.parse(r.request().postData())[key]-value)<1e-5,{timeout:3000})
   await p.locator('#'+key).fill(String(value))
   assert.equal((await ready).status(),200)
 }
 await snap('edited')
 assert.equal(await p.innerText('#ratio'),'6.00 heads')
 assert.equal(await p.innerText('#measure'),'190.0 cm')
 await p.goto(url+'/?lineup=1#frames')
 await p.waitForFunction(()=>document.querySelector('#mid').textContent.includes('50%'))
 assert.equal(await p.isChecked('#compare'),true)
 assert.equal(await p.isChecked('#hair'),false)
 for(const [name,display] of [['Masculine','100%'],['Feminine','0%'],['Midpoint','50%']]){
   await p.getByRole('button',{name,exact:true}).click()
   await p.waitForFunction(display=>document.querySelector('#mid').textContent==='Live · '+display,display)
   assert.equal(await p.innerText('#ratio'),'5.75 heads')
 }
 await p.uncheck('#compare')
 await p.goto(url+'/#masculine')
 await p.waitForFunction(()=>document.querySelector('#mid').textContent.includes('100%'))
 assert.equal(await p.inputValue('#masculinity'),'1')
 await p.click('#advanced')
 await p.click('#faceTab')
 await p.locator('#face_frame').fill('0.25')
 assert.equal(await p.isChecked('#link_face'),false)
 assert.equal(await p.inputValue('#face_frame'),'0.25')
 for(const [key,value] of Object.entries({jaw:.45,chin_depth:.2,cheeks:.15,eye_height:.35,eye_tilt:.25,brow_angle:.2,mouth_width:.5})){
   const updated=p.waitForResponse(r=>r.url().endsWith('/evaluate')&&JSON.parse(r.request().postData())[key]===value)
   await p.locator('#'+key).fill(String(value))
   assert.equal((await updated).status(),200)
 }
 await snap('custom-face')
 await p.click('#faceReset')
 assert.equal(await p.inputValue('#jaw'),'0')
 assert.equal(await p.isChecked('#link_face'),true)
 await p.click('#bodyTab')
 for(const code of (await p.isVisible('#smoothBase')?[1,3,2,0]:[1,0])){
   const updated=p.waitForResponse(r=>r.url().endsWith('/evaluate')&&JSON.parse(r.request().postData()).male_anatomy===code)
   await p.click('[data-anatomy="'+code+'"]')
   assert.equal((await updated).status(),200)
   assert.equal(await p.inputValue('#masculinity'),'1')
   await snap(['body-original','body-alternate','body-graft','body-smooth'][code])
 }
 assert.deepEqual(errors,[])
 console.log('Browser preview and controls passed')
}finally{await browser.close()}
