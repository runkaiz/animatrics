// Run with the gallery and native preview running. Capture public-facing
// renders only, never the local reference image or editor file paths.
import {chromium} from 'playwright-core'
import {mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
const output=new URL('./images/',import.meta.url)
mkdirSync(output,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1240,height:920}})
 await p.goto('http://127.0.0.1:8766/duo')
 await p.waitForFunction(()=>document.querySelector('#status').textContent.includes('Drag'))
 assert.equal(await p.locator('article canvas').count(),2)
 assert.equal(await p.locator('article img').count(),0)
 const render=async selector=>(await p.locator(selector).screenshot()).toString('base64')
 const board=await browser.newPage({viewport:{width:1440,height:940}})
 async function sheet(name,cards,width,height){
   await board.setContent(`<style>
   *{box-sizing:border-box}body{margin:0}main{display:flex;background:#f6f8f5;width:max-content}
   figure{margin:0;position:relative;width:${width}px;height:${height+35}px;overflow:hidden}
   img{display:block;margin-top:35px;width:100%;height:${height}px;object-fit:contain;background:#fcfcf9}
   figcaption{position:absolute;top:0;left:0;right:0;height:35px;padding:14px 18px;background:#fcfcf9;color:#265047;font:600 16px system-ui}
   figure+figure{border-left:2px solid #dee6e1}
   </style><main>${cards.map(([label,data])=>`<figure><img src="data:image/png;base64,${data}"><figcaption>${label}</figcaption></figure>`).join('')}</main>`)
   await board.locator('main').screenshot({path:new URL(name+'.png',output).pathname})
 }
 await p.addStyleTag({content:'figcaption{display:none}'})
 const face=i=>'article figure:nth-child('+i+') canvas'
 const first=await render(face(1))
 await p.click('[data-yaw="38"]')
 const second=await render(face(2))
 await p.check('#clay')
 const clay=await render(face(1))
 await sheet('characters',[['Traveler',first],['Clay study',clay],['Cartographer',second]],460,460)
 await p.uncheck('#clay')
 await p.click('[data-yaw="0"]')
 const cards=[]
 for(const name of ['Neutral','Smile','Concern','Surprise','Blink']){
   await p.getByRole('button',{name,exact:true}).click()
   await p.waitForFunction(name=>document.querySelector('#expressions [aria-pressed=true]').textContent===name,name)
   cards.push([name,await render(face(1))])
 }
 await sheet('expressions',cards,280,312)
 await p.setViewportSize({width:1160,height:730})
 await p.goto('http://127.0.0.1:8770/')
 await p.waitForFunction(()=>document.querySelector('output').textContent.includes('triangles'))
 await p.selectOption('#style','cartographer')
 await p.click('[data-angle="38"]')
 await p.mouse.move(0,0)
 await p.screenshot({path:new URL('gallery.png',output).pathname})
}finally{await browser.close()}
