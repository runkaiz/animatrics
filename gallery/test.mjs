import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
import {spawn} from 'node:child_process'
import {once} from 'node:events'
import {bob} from '../native/bob.mjs'
for(const variant of [true,false]){
 const locks=bob(variant)
 assert.ok(locks.length>10)
 for(const {geo} of locks){
   const {position,normal}=geo.attributes
   assert.ok(position.array.every(Number.isFinite)&&normal.array.every(Number.isFinite))
   assert.ok(geo.index.array.every(i=>i<position.count))
 }
}
const port=process.env.GALLERY_TEST_PORT||'8789'
const server=spawn(process.execPath,['gallery/serve.mjs',port])
let browser
try{
 await Promise.race([once(server.stdout,'data'),once(server,'exit').then(()=>{throw Error('Server exited')})])
 browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
 const page=await browser.newPage({viewport:{width:1200,height:850}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 page.on('console',e=>{if(e.type()==='error'&&!e.text().includes('404'))errors.push(e.text())})
 const url='http://127.0.0.1:'+port
 await page.goto(url)
 await page.waitForFunction(()=>document.querySelector('output').textContent.includes('triangles'))
 assert.equal((await page.request.get(url+'/.local/native/source.blend')).status(),404)
 mkdirSync('.local/checks',{recursive:true})
 for(const id of ['traveler','cartographer']){
   await page.selectOption('#style',id)
   await page.screenshot({path:'.local/checks/'+id+'.png'})
 }
 assert.notDeepEqual(await page.locator('output').innerText(),'Loading geometry…')
 await page.check('#wire')
 await page.click('[data-angle="90"]')
 assert.deepEqual(errors,[])
 console.log('Gallery smoke test passed')
}finally{
 await browser?.close()
 server.kill()
}
