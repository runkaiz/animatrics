import {bob} from './bob.mjs'
import {writeFileSync,mkdirSync} from 'node:fs'
for(const name of ['traveler','cartographer']){
 const folder='.local/'+name
 mkdirSync(folder,{recursive:true})
 const locks=bob(name==='cartographer').map(({name,geo,shade})=>({
   name,shade,vertices:Array.from(geo.attributes.position.array),indices:Array.from(geo.index.array)
 }))
 writeFileSync(folder+'/locks.json',JSON.stringify(locks))
}
