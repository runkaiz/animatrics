// Exercise the actual HTML range controls. Verify the POST, Blender geometry,
// and the position of the ground and head ruler in the rendered viewport.
import {chromium} from 'playwright-core'
import {mkdirSync,writeFileSync} from 'node:fs'
import assert from 'node:assert/strict'
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
const root='http://127.0.0.1:'+(process.argv[2]||8766)
const folder='.local/native/checks/'
mkdirSync(folder,{recursive:true})
try{
 const page=await browser.newPage({viewport:{width:1280,height:960}})
 const errors=[]
 page.on('pageerror',e=>errors.push(e.message))
 await page.goto(root+'/')
 await page.waitForLoadState('networkidle')
 const meta=await (await page.request.get(root+'/meta')).json()
 const sliders=await page.locator('input[type=range]:not([id^=paint-])').evaluateAll(nodes=>nodes.map(n=>n.id))
 assert.deepEqual([...sliders].sort(),Object.keys(meta.fields).filter(k=>!['Anatomy','Pose','Visibility'].includes(meta.fields[k].group)).sort())
 const change=async (key,requested)=>{
   const next=page.waitForResponse(r=>r.url().endsWith('/evaluate'))
   const actual=await page.evaluate(([key,value])=>{
     const input=document.getElementById(key)
     input.value=value
     input.dispatchEvent(new Event('input',{bubbles:true}))
     return Number(input.value)
   },[key,requested])
   const response=await next
   assert.equal(response.status(),200,key)
   assert.equal(response.request().postDataJSON()[key],actual,key)
   const bytes=await response.body()
   const data=new Float32Array(bytes.buffer.slice(bytes.byteOffset,bytes.byteOffset+bytes.byteLength))
   assert.ok(data.every(Number.isFinite),key)
   await page.evaluate(()=>new Promise(done=>requestAnimationFrame(()=>requestAnimationFrame(()=>done()))))
   return data
 }
 const above=async()=>page.locator('#ticks i').evaluateAll(t=>[t[0].offsetTop,t.at(-1).offsetTop])
 const heights=[]
 for(const h of [135,170,205]){
   await change('height',h)
   await page.waitForFunction(h=>document.getElementById('measure').textContent===h.toFixed(1)+' cm',h)
   heights.push(await above())
 }
 assert.ok(heights[0][0]-heights[2][0]>220,JSON.stringify(heights))
 assert.equal(heights[0][1],heights[2][1])
 console.log('Crown and ground in pixels',heights)
 await change('height',170)
 const rows=[]
 for(const key of sliders){
   if(key.startsWith('nipple')&&!await page.isChecked('#show_nipples')){
     const visible=page.waitForResponse(r=>r.url().endsWith('/evaluate'))
     await page.click('#show_nipples');await (await visible).finished()
   }
   const {min,max}=meta.fields[key]
   const low=await change(key,min)
   const mid=await change(key,(min+max)/2)
   const high=await change(key,max)
   function displacement(a,b){
     let peak=0
     assert.equal(a.length,b.length)
     for(let i=3;i<a.length-meta.jointCount*3;i+=3){
       const r=(a[i]-b[i])**2+(a[i+1]-b[i+1])**2+(a[i+2]-b[i+2])**2
       if(r>peak)peak=r
     }
     return Math.sqrt(peak)*1000
   }
   rows.push([key,displacement(low,mid),displacement(mid,high)])
   if(key==='face_frame'||key==='chest'){
     const reset=page.waitForResponse(r=>r.url().endsWith('/evaluate'))
     await page.click('#reset');await (await reset).finished()
   }else await change(key,meta.default[key])
 }
 writeFileSync(folder+'slider-check.csv','key,min_to_mid_mm,mid_to_max_mm\n'+rows.map(row=>row.join(',')).join('\n')+'\n')
 const inactive=rows.filter(([,a,b])=>Math.min(a,b)<.001)
 console.log('Range controls tested',rows.length,'inactive intervals',inactive)
 assert.deepEqual(inactive,[])
 assert.deepEqual(errors,[])
}finally{await browser.close()}
