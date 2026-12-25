import {chromium} from 'playwright-core'
import {mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
const folder='.local/duo/'
mkdirSync(folder,{recursive:true})
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await b.newPage({viewport:{width:1260,height:850}})
 const errors=[]
 p.on('pageerror',e=>{errors.push(e.message);console.log(e.message)})
 p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('404')){errors.push(m.text());console.log(m.text().slice(-500))}})
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/duo')
 await p.waitForFunction(()=>document.querySelector('#status').innerText.includes('Drag'),null,{timeout:7000})
 await p.screenshot({path:folder+'pair.png'})
 const snap=async name=>p.locator('article').screenshot({path:folder+name+'.png'})
 for(const yaw of [0,38,90,180]){
   await p.click('[data-yaw="'+yaw+'"]')
   await snap('angle'+yaw)
 }
 await p.click('[data-yaw="0"]')
 for(const name of ['Half blink','Blink','Smile','Surprise','Concern','Focus','Neutral']){
   await p.getByRole('button',{name,exact:true}).click()
   await p.waitForFunction(n=>document.querySelector('#expressions [aria-pressed=true]').textContent===n,name)
   await snap(name)
 }
 await p.uncheck('#hair')
 await p.check('#clay')
 await snap('clay')
 assert.deepEqual(errors,[])
 console.log('Both head previews passed')
}finally{await b.close()}
