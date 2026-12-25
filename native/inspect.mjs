import {chromium} from 'playwright-core'
import {readFileSync,mkdtempSync} from 'node:fs'
import {fileURLToPath} from 'node:url'
const spec=readFileSync(0,'utf8')
const folder=mkdtempSync(fileURLToPath(new URL('../.local/native/inspection-',import.meta.url)))
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await browser.newPage({viewport:{width:1310,height:960}})
 await p.goto('http://127.0.0.1:'+Number(process.argv[2])+'/#sfw')
 await p.waitForLoadState('networkidle')
 const loaded=p.waitForResponse(r=>r.url().endsWith('/evaluate'))
 await p.setInputFiles('#characterFile',{name:'character.json',mimeType:'application/json',buffer:Buffer.from(spec)})
 const response=await loaded
 if(!response.ok())throw Error('Evaluation failed')
 await response.finished()
 await p.waitForFunction(()=>document.querySelector('#report').textContent==='Character loaded')
 const files=[]
 for(const view of ['Front','Side','Back','Head','Profile']){
   await p.getByRole('button',{name:view,exact:true}).click()
   const path=folder+'/'+view+'.png'
   await p.locator('main').screenshot({path})
   files.push(path)
 }
 console.log(JSON.stringify({files}))
}finally{await browser.close()}
