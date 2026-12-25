// Capture the actual editor with the two supported face examples.
import {chromium} from 'playwright-core'
import {mkdirSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
import assert from 'node:assert/strict'
const path=fileURLToPath(new URL('./images/',import.meta.url))
mkdirSync(path,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1234,height:900}})
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#traveler')
 await p.waitForLoadState('networkidle')
 const board=await browser.newPage({viewport:{width:1500,height:600}})
 const render=async()=> (await p.screenshot({clip:{x:165,y:153,width:570,height:570}})).toString('base64')
 async function sheet(name,cards,width){
   await board.setContent(`<style>
   *{box-sizing:border-box}body{margin:0}main{display:flex;background:#edf4f1;width:max-content}
   figure{margin:0;width:${width}px;overflow:hidden}img{display:block;width:100%}
   figcaption{padding:14px 18px;background:#fcfcf9;color:#265047;font:600 16px system-ui}
   figure+figure{border-left:2px solid #dee6e1}
   </style><main>${cards.map(([label,data])=>`<figure><img src="data:image/png;base64,${data}"><figcaption>${label}</figcaption></figure>`).join('')}</main>`)
   await board.locator('main').screenshot({path:path+name+'.png'})
 }
 async function change(button){
   const ready=p.waitForResponse(r=>r.url().endsWith('/evaluate'))
   await button.click()
   const response=await ready
   assert.ok(response.ok())
   await response.finished()
   await p.waitForTimeout(160)
 }
 const button=name=>p.getByRole('button',{name,exact:true})
 const first=await render()
 await button('Profile').click()
 const profile=await render()
 await change(p.locator('#loadCartographer'))
 await sheet('characters',[['Traveler',first],['Traveler · profile',profile],['Cartographer',await render()]],450)
 await change(p.locator('#loadTraveler'))
 const cards=[['Neutral',first]]
 for(const name of ['Smile','Concern','Surprise','Blink']){
   await change(button(name))
   cards.push([name,await render()])
 }
 await sheet('expressions',cards,286)
}finally{await browser.close()}
