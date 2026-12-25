import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const folder='.local/duo/'
mkdirSync(folder,{recursive:true})
try{
 const p=await b.newPage({viewport:{width:960,height:830}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 p.on('console',m=>{if(m.type()==='error'&&!m.text().includes('404'))errors.push(m.text())})
 await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/duo')
 await p.waitForFunction(()=>document.querySelector('#status').innerText.includes('Drag'))
 const styles=await p.locator('#style option').evaluateAll(opts=>opts.map(o=>[o.value,o.text]))
 const board=await b.newPage({viewport:{width:1320,height:500}})
 for(const yaw of [0,90]){
   let cards=''
   await p.click('[data-yaw="'+yaw+'"]')
   for(const [key,name] of styles){
     await p.selectOption('#style',key)
     await p.waitForFunction(k=>document.querySelector('#style').dataset.loaded===k,key)
     const pair=await p.locator('article').screenshot()
     if(!yaw||key)cards+='<figure><img src="data:image/png;base64,'+pair.toString('base64')+'"><figcaption>'+name+'</figcaption></figure>'
   }
   await board.setContent(`<style>body{background:#e8efec;font:16px -apple-system,sans-serif;color:#23443c;padding:20px;margin:0}
   main{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}figure{margin:0;background:white;border-radius:10px;overflow:hidden}img{width:100%}figcaption{padding:7px 12px 11px}</style>
   <h2>Animatric　/　${yaw?'Profile':'Front'}　·　Traveler & Cartographer</h2><main>${cards}</main>`)
   await board.screenshot({path:folder+'hair-'+yaw+'.png',fullPage:true})
 }
 assert.deepEqual(errors,[])
 console.log(styles.length-1,'alternate hairstyles checked on each head')
}finally{await b.close()}
