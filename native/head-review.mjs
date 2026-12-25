import {chromium} from 'playwright-core'
import {mkdirSync} from 'node:fs'
import assert from 'node:assert/strict'
const folder='.local/native/checks/'
mkdirSync(folder,{recursive:true})
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try {
 const page=await browser.newPage({viewport:{width:1160,height:800}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#face')
 await page.waitForFunction(()=>document.querySelector('#status').textContent.includes('Live'))
 await page.waitForLoadState('networkidle')
 const names=await page.locator('#identities button').allTextContents()
 assert.equal(names.length,10)
 const numbers=()=>page.locator('#headMetrics span').allTextContents()
 const initial=await numbers()
 assert.equal(initial[1],'170.0 cm')
 assert.equal(initial[2],'29.6 cm')
 assert.ok(parseFloat(initial[4])>170)
 await page.check('#hair')
 assert.deepEqual(await numbers(),initial)
 await page.uncheck('#hair')
 await page.locator('#tabs').evaluate(el=>el.scrollIntoView())
 await page.screenshot({path:folder+'head-editor.png'})
 if(!process.argv.includes('--ink'))await page.uncheck('#ink')
 const board=await browser.newPage({viewport:{width:1656,height:960}})
 for(const view of ['Head','Profile']){
   await page.getByRole('button',{name:view,exact:true}).click()
   let cards=''
   for(const name of names){
     const next=page.waitForResponse(r=>r.url().endsWith('/evaluate'))
     await page.getByRole('button',{name,exact:true}).click()
     const response=await next
     assert.ok(response.ok())
     const spec=response.request().postDataJSON()
     assert.equal(spec.masculinity,0)
     assert.equal(spec.link_face,0)
     assert.equal(spec.height,170)
     await response.finished()
     await page.waitForTimeout(170)
     assert.equal(await page.innerText('#ratio'),'5.75 heads')
     assert.deepEqual((await numbers()).slice(0,3),initial.slice(0,3))
     const img=await page.screenshot({clip:{x:153,y:116,width:520,height:564}})
     cards+='<figure><img src="data:image/png;base64,'+img.toString('base64')+'"><figcaption>'+name+'</figcaption></figure>'
   }
   await board.setContent(`<style>
   body{margin:0;padding:32px 40px;background:#f5f7f4;color:#153d37;font:18px -apple-system,sans-serif}
   header{display:flex;align-items:center;justify-content:space-between;margin-bottom:25px}
   b{font-size:30px;letter-spacing:-1px}main{display:grid;grid-template-columns:repeat(5,1fr);gap:18px}
   figure{margin:0;background:white;border:1px solid #d8e2dc;border-radius:12px;overflow:hidden}
   img{display:block;width:100%}figcaption{padding:13px 16px;font-weight:600}</style>
   <header><b>Animatric &nbsp; / &nbsp; ${view==='Head'?'Front':'Profile'} studies</b>170 cm &nbsp; · &nbsp; 5.75 heads &nbsp; · &nbsp; v13</header>
   <main>${cards}</main>`)
   await board.screenshot({path:folder+(process.argv.includes('--ink')?'ink-':'studies-')+view+'.png'})
 }
 await page.click('#faceReset')
 assert.equal(await page.inputValue('#skull_width'),'0')
 assert.ok(await page.isChecked('#link_face'))
 assert.deepEqual(errors,[])
 console.log('Ten front and profile studies passed',initial)
}finally{await browser.close()}
