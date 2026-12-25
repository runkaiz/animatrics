import {chromium} from 'playwright-core'
const b=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
const p=await b.newPage({viewport:{width:1780,height:1000}})
p.on('pageerror',console.error)
await p.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/#frames')
await p.waitForFunction(()=>document.querySelector('#mid').textContent.includes('50%'),null,{timeout:6000})
for(const name of ['Front','Side','Back']){
 await p.getByText(name,{exact:true}).click()
 await p.waitForTimeout(300)
 await p.locator('main').screenshot({path:'.local/native/checks/lineup-'+name+'.png'})
}
}finally{await b.close()}
