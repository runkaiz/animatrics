import {chromium} from 'playwright-core'
import {readFileSync,mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
mkdirSync('.local/traveler',{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1240,height:830}})
 const errors=[]
 p.on('console',msg=>{if(msg.type()==='error'&&!msg.text().includes('404'))errors.push(msg.text())})
 p.on('pageerror',e=>errors.push(e.message))
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/traveler')
 await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('Drag'),null,{timeout:7000})
 await p.screenshot({path:'.local/traveler/front.png'})
 for(const label of ['Smile','Surprise','Concern','Focus','Blink','Neutral']){
   const btn=p.getByRole('button',{name:label,exact:true})
   await btn.click()
   await p.waitForFunction(label=>document.querySelector('#expressions [aria-pressed=true]')?.textContent===label,label)
   await p.locator('canvas').screenshot({path:'.local/traveler/'+label+'.png'})
 }
 for(const [id,name] of [['[data-yaw="38"]','angle'],['[data-yaw="90"]','profile'],['[data-yaw="180"]','back'],['[data-yaw="0"]',null],['#hair','bald'],['#clay','clay']]){
   await p.click(id)
   if(name)await p.locator('canvas').screenshot({path:'.local/traveler/'+name+'.png'})
 }
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#traveler')
 await p.waitForLoadState('networkidle')
 assert.equal(await p.innerText('#moods .active'),'Neutral')
 await p.click('#facePanel summary')
 const download=async id=>{
   const file=p.waitForEvent('download')
   await p.click('#'+id)
   return JSON.parse(readFileSync(await (await file).path()))
 }
 const neutral=await download('neutralJSON')
 assert.equal(neutral.skull_width,-.27)
 await p.getByRole('button',{name:'Smile',exact:true}).click()
 const smile=await download('exprJSON')
 assert.ok(smile.mouth_curve>0)
 assert.equal(Object.keys(smile).length,8)
 assert.ok(Object.keys(smile).every(k=>!(k in neutral)))
 assert.deepEqual(await download('neutralJSON'),neutral)
 await p.click('#identities button:first-child')
 assert.deepEqual(await download('exprJSON'),smile)
 await p.click('#loadTraveler')
 await p.getByRole('button',{name:'Neutral',exact:true}).click()
 assert.deepEqual(await download('neutralJSON'),neutral)
 assert.ok(Object.values(await download('exprJSON')).every(v=>v===0))
 assert.deepEqual(errors,[])
 console.log('Traveler preview, expression switching, and separate exports passed')
}finally{await browser.close()}
