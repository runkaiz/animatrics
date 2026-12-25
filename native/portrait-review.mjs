// Render just the actual head meshes against the measured reference crops.
import {chromium} from 'playwright-core'
import {readFileSync,writeFileSync} from 'node:fs'
const folder='.local/portraits/'
const read=f=>JSON.parse(readFileSync(f,'utf8'))
const targets=read('native/portrait-targets.json'),fits=read('.local/native/portrait-fits.json')
const browser=await chromium.launch({channel:'chrome',args:['--enable-unsafe-swiftshader']})
try{
 const page=await browser.newPage({viewport:{width:1440,height:1480}})
 await page.goto('http://127.0.0.1:'+(process.argv[2]||8766)+'/')
 await page.waitForLoadState('networkidle')
 const shots=await page.evaluate(async fits=>{
   const T=await import('/three.js')
   const meta=await (await fetch('/meta')).json()
   const tri=new Uint32Array(await (await fetch('/topology')).arrayBuffer())
   const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
   renderer.setSize(560,620)
   const cam=new T.OrthographicCamera(-1,1,1,-1,.01,6)
   const scene=new T.Scene()
   scene.add(new T.HemisphereLight(0xffffff,0xffece3,2.03))
   const key=new T.DirectionalLight(0xfff7ef,1.36)
   key.position.set(-3,5,4);scene.add(key)
   const fill=new T.DirectionalLight(0xd4ebff,.64)
   fill.position.set(3,1,2);scene.add(fill)
   const basic=(color,map=null)=>new T.MeshBasicMaterial({color,map,side:T.DoubleSide})
   const skin=new T.MeshStandardMaterial({color:0x67aca4,roughness:.95,side:T.DoubleSide})
   const atlas=await new T.TextureLoader().loadAsync('/eye.png')
   atlas.colorSpace=T.SRGBColorSpace
   const mats=[skin,basic(0x1e2b36),basic(0xf8f9f9),basic(0xffffff,atlas),basic(0x25323b)]
   const meshes={}
   let start=0
   for(const {name,count,indices} of meta.parts){
     const faces=tri.slice(start,start+indices);start+=indices
     if(!['Face','Scalp','HumanEars'].includes(name))continue
     const g=new T.BufferGeometry()
     g.setIndex(new T.BufferAttribute(faces,1))
     if(name==='Face'){
       g.setAttribute('uv',new T.Float32BufferAttribute(meta.face.uv,2))
       let last=-1
       for(let i=0;i<indices;i+=3){
         const id=meta.face.style[faces[i]]
         if(id!==last)g.addGroup(i,0,id)
         g.groups.at(-1).count+=3;last=id
       }
     }
     const obj=new T.Mesh(g,name==='Face'?mats:skin)
     obj.rotation.x=-Math.PI/2;scene.add(obj);meshes[name]=g
   }
   // Palette is for reviewing headshots only. Keep mesh and UVs unchanged.
   const iris=new T.Color()
   mats[3].onBeforeCompile=shader=>{
     shader.uniforms.irisTint={value:iris}
     shader.fragmentShader='uniform vec3 irisTint;\n'+shader.fragmentShader.replace('#include <map_fragment>',`
       #include <map_fragment>
       float lum=dot(diffuseColor.rgb,vec3(.2126,.7152,.0722));
       diffuseColor.rgb=mix(irisTint*(.12+lum*1.3),vec3(1.),smoothstep(.66,.96,lum));
     `)
   }
   const colors={'Orihime Inoue':0x855342,'Rukia Kuchiki':0x685778,'Momo Hinamori':0x84533b,
     'Yoruichi Shihoin':0xc68831,'Ichigo Kurosaki':0x87512c,'Byakuya Kuchiki':0x57516b,
     'Rangiku Matsumoto':0x3481a4,'Kobeni Higashiyama':0x66342e}
   async function shot(settings,name='',clay=false){
     skin.color.set(clay?0x67aca4:name==='Yoruichi Shihoin'?0xab7053:0xffdccb)
     iris.set(colors[name]??0x547969)
     mats[4].color.set(clay?0x25323b:0x643637)
     const r=await fetch('/evaluate',{method:'POST',headers:{'X-Preview':meta.token,'Content-Type':'application/json'},body:JSON.stringify({...settings,link_face:0})})
     if(!r.ok)throw Error(await r.text())
     const a=new Float32Array(await r.arrayBuffer())
     let offset=3
     for(const {name,count} of meta.parts){
       const g=meshes[name]
       if(g){
         g.setAttribute('position',new T.BufferAttribute(a.slice(offset,offset+3*count),3))
         g.computeVertexNormals();g.computeBoundingSphere()
       }
       offset+=3*count
     }
     for(const [i,part,j] of meta.seams){
       if(part!=='Face')continue
       const a=meshes.Scalp.attributes.normal,b=meshes.Face.attributes.normal
       const v=new T.Vector3().fromBufferAttribute(a,i).add(new T.Vector3().fromBufferAttribute(b,j)).normalize()
       a.setXYZ(i,v.x,v.y,v.z);b.setXYZ(j,v.x,v.y,v.z)
     }
     const v=meshes.Face.attributes.position
     let eye=0,n=0,chin=Infinity
     for(let i=0;i<v.count;i++){
       if(meta.face.style[i]===3){eye+=v.getZ(i);n++}
       chin=Math.min(chin,v.getZ(i))
     }
     eye/=n
     const unit=(eye-chin)/.42
     cam.top=unit*.5;cam.bottom=-cam.top;cam.right=unit*.5*560/620;cam.left=-cam.right
     cam.position.set(0,eye+.022*unit,2);cam.updateProjectionMatrix()
     renderer.render(scene,cam)
     return renderer.domElement.toDataURL()
   }
   const shots={neutral:await shot({})}
   for(const [name,fit] of Object.entries(fits)){
     shots[name]=await shot(fit.settings,name)
     shots[name+'Clay']=await shot(fit.settings,name,true)
   }
   renderer.dispose()
   return shots
 },fits)
 const url='https://bleach-anime.com/character/',csm='https://chainsawman.dog/tvseries/character/'
 let cards=''
 for(const [name,[file,x,y,bottom]] of Object.entries(targets)){
   const src=readFileSync(folder+(file==='c7'?file:'f'+file)+'.png')
   const scale=310*.42/(bottom-y)
   const fit=fits[name]
   cards+=`<article><div class="pair"><div><img src="data:image/png;base64,${src.toString('base64')}" style="left:${140-x*scale}px;top:${310*.522-y*scale}px;transform:scale(${scale})"></div><div><img class="model" data-clay="${shots[name+'Clay']}" src="${shots[name]}"></div></div><footer><b>${name}</b><a href="${file==='c7'?csm:url}">${file==='c7'?'Chainsaw Man':'Bleach'} ↗</a></footer></article>`
 }
 const html=`<!doctype html><meta charset="utf-8"><title>Animatric · Portrait comparisons</title>
 <style>*{box-sizing:border-box}body{background:#edf1ef;color:#183933;font:16px -apple-system,sans-serif;margin:0;padding:34px 20px}main{max-width:1140px;margin:auto}header,footer,.pair{display:flex;align-items:center;justify-content:space-between}h1{font-size:29px;letter-spacing:-1px;margin:0}p{margin:10px 0 22px;color:#42625e}section{display:grid;grid-template-columns:repeat(auto-fit,560px);gap:20px}article{overflow:hidden;background:white;border-radius:14px}.pair div{background:#dae5e3;width:280px;height:310px;position:relative;overflow:hidden}.pair div:first-child{background:#f9faf9}img{position:absolute;transform-origin:top left}.model{width:280px}footer{padding:13px 18px}a{color:#436962;text-decoration:none;font-size:14px}button{background:#15695a;color:white;font:inherit;padding:10px 16px;border:0;border-radius:8px;cursor:pointer}</style>
 <main><header><h1>Animatric &nbsp; / &nbsp; Portrait studies</h1><div><button id="clay">Clay</button> <button id="base">Neutral mesh</button></div></header>
 <p>Official artwork on the left, fitted head on the right. Aligned at the eyes and chin. Hair omitted to expose the facial structure.</p><section>${cards}</section></main>
 <script>const neutral='${shots.neutral}',btn=document.querySelector('#base'),tone=document.querySelector('#clay');let base=false,clay=false;
 btn.onclick=()=>{base=!base;clay=false;redraw()}
 tone.onclick=()=>{clay=!clay;base=false;redraw()}
 function redraw(){for(const image of document.querySelectorAll('.model')){image.dataset.fit??=image.src;image.src=base?neutral:clay?image.dataset.clay:image.dataset.fit}btn.innerText=base?'Fitted heads':'Neutral mesh';tone.innerText=clay?'Color':'Clay'}</script>`
 writeFileSync(folder+'comparison.html',html)
 const board=await browser.newPage({viewport:{width:1220,height:1630}})
 await board.setContent(html)
 await board.screenshot({path:folder+'comparison.png',fullPage:true})
 for(const id of ['clay','base','base']){
   await board.click('#'+id)
   await board.evaluate(async()=>Promise.all(Array.from(document.images,img=>img.decode())))
 }
 if(await board.locator('.model').count()!==Object.keys(targets).length)throw Error('Missing studies')
}finally{await browser.close()}
