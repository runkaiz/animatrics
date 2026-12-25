import {chromium} from 'playwright-core'
import assert from 'node:assert/strict'
import {mkdirSync} from 'node:fs'
const folder='.local/native/checks/'
mkdirSync(folder,{recursive:true})
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const p=await b.newPage({viewport:{width:1220,height:950}})
 const errors=[]
 p.on('pageerror',e=>errors.push(e.message))
 const url='http://127.0.0.1:'+(process.argv[2]||8766)
 await p.goto(url+'/#sfw')
 await p.waitForLoadState('networkidle')
 const edit=async id=>{
  const pending=p.waitForResponse(r=>r.url().endsWith('/evaluate'))
  await p.click(id)
  const r=await pending
  assert.ok(r.ok());await r.finished()
  await p.waitForTimeout(160)
  return r.request().postDataJSON()
 }
 assert.ok(!await p.isChecked('#show_genitals')&&!await p.isChecked('#show_nipples'))
 await p.uncheck('#hair')
 await p.screenshot({path:folder+'mannequin.png'})
 await edit('#sfw')
 await p.click('#advanced')
 const id=await p.isVisible('#donor')?2:1
 await edit('[data-anatomy="'+id+'"]')
 await edit('#show_nipples')
 const hidden=await edit('#sfw')
 assert.equal(hidden.show_genitals+hidden.show_nipples,0)
 assert.equal(hidden.male_anatomy,id)
 assert.ok(await p.isDisabled('#nipple'))
 const restored=await edit('#sfw')
 assert.equal(restored.show_genitals,1)
 assert.equal(restored.show_nipples,0)
 assert.equal(restored.male_anatomy,id)
 await edit('#sfw')
 const reset=await edit('#reset')
 assert.equal(reset.show_genitals+reset.show_nipples,0)
 assert.deepEqual(errors,[])
 console.log('SFW and independent detail switches passed')
}finally{await b.close()}
