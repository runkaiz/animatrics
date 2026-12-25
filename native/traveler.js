import * as T from 'three'
import {bob} from './bob.js'
const $=id=>document.getElementById(id)
const pair=location.pathname==='/duo'
let angle=0
const portraits=[]
function paint(){
 for(const view of portraits)view.paint()
 for(const b of document.querySelectorAll('[data-yaw]'))b.setAttribute('aria-pressed',Number(b.dataset.yaw)===angle)
}
async function portrait(canvas,cartographer,meta,tri){
const identity=cartographer?meta.cartographer:meta.traveler
const lid={value:0},irisX={value:36}

const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
renderer.setSize(1080,1080,false)
const camera=new T.OrthographicCamera(-180,180,180,-180,1,1800)
camera.position.z=700
const scene=new T.Scene(),root=new T.Group()
scene.add(root,new T.HemisphereLight(0xfffafa,0xb1bbcc,1.85))
const key=new T.DirectionalLight(0xfffaf5,2.1)
key.position.set(-4,6,5);scene.add(key)
function render(){
 root.rotation.y=angle*Math.PI/180
 root.traverse(o=>{
   if(!o.isMesh)return
   o.material=$('clay').checked?o.userData.clay:o.userData.color
   o.visible=!o.userData.hair||$('hair').checked
 })

 renderer.render(scene,camera)
}
function shader(body){
 return new T.ShaderMaterial({side:T.DoubleSide,uniforms:{lid,irisX},vertexShader:`
 varying vec3 p,n; varying vec2 strand;
 attribute vec2 flow;
 void main(){strand=flow;p=position;n=normal;gl_Position=projectionMatrix*modelViewMatrix*vec4(p,1.);}
 `,fragmentShader:`
 varying vec3 p,n; varying vec2 strand;
 uniform float lid,irisX;
 float spot(vec2 d,vec2 size){return 1.-smoothstep(.8,1.,length(d/size));}
 void main(){
   vec2 xy=vec2(p.x,190.-p.y);
   vec2 q=vec2(abs(p.x),xy.y);
   vec3 N=normalize(n);
   vec3 c=vec3(1.);
   ${body}
   gl_FragColor=vec4(c,1.);
 }`})
}
const skin=shader(`
 c=${cartographer?'vec3(.872,.636,.484)':'vec3(1.,.860,.782)'};
 float shade=smoothstep(.28,.65,-N.y*.76-N.z*.33);
 c=mix(c,${cartographer?'vec3(.62,.32,.27)':'vec3(.846,.532,.463)'},shade*.68);
 if(p.z>23.){
   float flush=length((q-vec2(41.,221.))/vec2(23.,18.));
   c=mix(c,vec3(1.,.53,.52),.33*exp(-flush*flush));
   float stroke=abs(fract((q.x+.38*q.y)/6.)-.5);
   if(stroke<.067&&abs(q.y-221.)<3.&&abs(q.x-41.)<10.)c*=vec3(1.,.86,.82);
   if(q.y>162.&&q.y<205.&&p.z>35.){
     vec2 b=q-vec2(irisX-4.,lid);
     c=mix(c,vec3(.8,.42,.36),.52*spot(vec2(b.x,b.y+.15*b.x),vec2(12.,4.)));
   }
   if(p.z>71.){
     c=mix(c,vec3(.88,.56,.48),spot(q-vec2(0.,216.),vec2(3.7,4.)));
     c=mix(c,vec3(.29,.16,.13),spot(q-vec2(0.,220.),vec2(.58,2.1)));
   }
 }
 if(q.y>260.&&p.z<43.)c=${cartographer?'vec3(.65,.36,.28)':'vec3(.83,.53,.46)'};
`)
const iris=shader(`
 vec2 d=xy-vec2(sign(p.x)*irisX,194.);
 float r=length(d/vec2(10.,14.));
 c=mix(${cartographer?'vec3(.023,.086,.135),vec3(.135,.67,.64)':'vec3(.105,.055,.04),vec3(.655,.34,.178)'},smoothstep(-6.,10.,d.y));
 c=mix(c,vec3(.073,.046,.051),smoothstep(.78,1.,r));
 c=mix(c,vec3(.037,.021,.018),spot(d,vec2(3.7,6.)));
 c=mix(c,vec3(.99,.97,.93),spot(d-vec2(-4.,-4.),vec2(2.2,2.8)));
`)
const ink=shader('c=vec3(.098,.064,.062);')

const mouth=shader('if(abs(p.x)<2.)discard;c=vec3(.23,.14,.115);')
const white=shader('c=mix(vec3(1.),vec3(.79,.785,.805),1.-smoothstep(185.,190.,q.y));')
const clay=new T.MeshStandardMaterial({color:0x69b3a8,side:T.DoubleSide})
function add(g,material,hair=false){
 const mesh=new T.Mesh(g,material)
 mesh.userData={color:material,clay,hair}
 root.add(mesh)
}
function hairMaterial(tone){
 if(tone===2)return shader('c=mix(vec3(.72,.41,.13),vec3(1.,.86,.54),smoothstep(-.2,.1,N.y+N.z*.45));')
 if(tone===3)return shader('c=mix(vec3(.62,.44,.32),vec3(1.,.96,.77),smoothstep(-.3,.5,N.y+N.z*.6));')
 return shader(`
   vec3 lightDir=normalize(vec3(-.23,.60,.8));
   float light=dot(N,lightDir);
   vec3 dark=${cartographer?'vec3(.105,.092,.19)':'vec3(.274,.153,.132)'};
   vec3 mid=${cartographer?'vec3(.229,.218,.367)':'vec3(.505,.325,.231)'};
   c=mix(dark,mid,smoothstep(-.15,.04,light));
   c+=float(${tone})*.023;
   // Map fine glints along each lock, with a broader break across the crown.
   float band=xy.y-(99.+.0023*q.x*q.x);
   float grain=sin(strand.y*8.+.9)*.55+.45*sin(.27*p.x+.05*p.y);
   float glint=1.-smoothstep(0.,1.6,abs(band+4.*grain)-max(0.,4.+2.*grain));
   c+=vec3(.16,.148,.15)*glint*smoothstep(.37,.66,light)*smoothstep(.11,.65,grain);
   c+=vec3(.05,.038,.035)*(1.-smoothstep(3.,20.,abs(band)))*smoothstep(.18,.78,light);
   c*=1.-.32*smoothstep(.88,.99,abs(strand.y))*smoothstep(.15,.35,strand.x);
   if(p.z>20.)c*=1.-.33*smoothstep(.42,.85,-N.z);
   else c+=.06*max(0.,-N.z);
 `)
}
 async function evaluate(preset){
 const r=await fetch('/evaluate',{method:'POST',headers:{'X-Preview':meta.token,'Content-Type':'application/json'},body:JSON.stringify({...identity,...preset})})
 if(!r.ok)throw Error(await r.text())
 return new Float32Array(await r.arrayBuffer())
 }
 const data=await evaluate({})

 const parts={}
 let vo=3,fo=0
 for(const {name,count,indices} of meta.parts){
   parts[name]={pos:data.slice(vo,vo+count*3),faces:tri.slice(fo,fo+indices)}
   vo+=count*3;fo+=indices
 }
 const f=parts.Face.pos
 let eye=0,chin=Infinity,count=0
 for(let i=0;i<f.length/3;i++){
   if(meta.face.style[i]===3){eye+=f[i*3+2];count++}
   chin=Math.min(chin,f[i*3+2])
 }
 eye/=count
 const scale=86/(eye-chin)
 irisX.value=meta.face.style.reduce((sum,v,i)=>sum+(v===3?Math.abs(f[3*i]):0),0)*scale/count
 const geometry={}
 for(const name of ['Face','Scalp','HumanEars','Body']){
   const {pos,faces}=parts[name]
   const geo=geometry[name]=new T.BufferGeometry()
   for(let i=0;i<pos.length;i+=3){
     const depth=-pos[i+1]*scale
     pos[i]*=scale;pos[i+1]=(pos[i+2]-eye)*scale-3;pos[i+2]=depth
   }
   geo.setAttribute('position',new T.BufferAttribute(pos,3))
   geo.setIndex(new T.BufferAttribute(faces,1));geo.computeVertexNormals()
   if(name==='Face'){
     let last=-1
     for(let i=0;i<faces.length;i+=3){
       const id=meta.face.style[faces[i]]
       if(id!==last)geo.addGroup(i,0,id)
       geo.groups.at(-1).count+=3;last=id
     }
     add(geo,[skin,ink,white,iris,mouth])
   }else add(geo,name==='Body'?shader(`
      float collar=mix(274.,317.,smoothstep(-40.,35.,p.z))-.011*min(1600.,q.x*q.x);
      c=${cartographer?'vec3(.65,.36,.28)':'vec3(.84,.54,.47)'};
      if(q.y>collar){
        c=${cartographer?'vec3(.08,.32,.33)':'vec3(.18,.28,.44)'};
        float dist=length(vec2(q.x-34.,q.y-316.));
        if(p.z>0.&&((q.y>313.&&abs(dist-32.)<1.)||(q.y>313.&&abs(dist-36.)<.65)||(q.y>349.&&abs(q.x-5.)<1.)))c=vec3(.96,.82,.54);
      }`):skin)
 }
 function normals(){
   // The lid tint follows the moving eyelid instead of staying on the brow.
   lid.value=190-geometry.Face.attributes.position.getY(meta.face.upper??819)-7
 for(const g of Object.values(geometry))g.computeVertexNormals()
 for(const [i,part,j] of meta.seams){
   const a=geometry.Scalp.attributes.normal,b=geometry[part].attributes.normal
   const v=new T.Vector3().fromBufferAttribute(a,i).add(new T.Vector3().fromBufferAttribute(b,j)).normalize()
   a.setXYZ(i,v.x,v.y,v.z);b.setXYZ(j,v.x,v.y,v.z)
 }
 }
 normals()
 function update(result){
   const face=geometry.Face
   const attr=face.attributes.position
   const first=3+parts.Body.pos.length
   for(let i=0;i<attr.count;i++){
     const j=first+3*i
     attr.setXYZ(i,result[j]*scale,(result[j+2]-eye)*scale-3,-result[j+1]*scale)
   }
   attr.needsUpdate=true;normals()
 }
 const builtIn=root.children.length
 const palette=[-1,0,1,2].map(hairMaterial)
 for(const {geo,shade} of bob(cartographer))add(geo,palette[shade+1],true)
 const originals=root.children.slice(builtIn)
 if(cartographer&&meta.pearls){
   const {vertices,indices}=await (await fetch('/pearls.json')).json()
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
   geo.setIndex(indices);geo.computeVertexNormals()
   add(geo,hairMaterial(3),true)
 }
 let alternate
 function changeStyle(data){
   if(alternate){
     root.remove(alternate)
     alternate.geometry.dispose()
     alternate.material.dispose()
     alternate=null
   }
   for(const m of originals){if(data)root.remove(m);else root.add(m)}
   if(!data)return
   const g=new T.BufferGeometry()
   const attr=new T.Float32BufferAttribute(data.vertices,3)
   // Scale from the scalp's actual extent, independent of hair and expression.
   const scalp=geometry.Scalp
   scalp.computeBoundingBox()
   const box=scalp.boundingBox
   const sx=box.max.x/79,sy=(box.max.y+9)/139,sz=-box.min.z/101
   for(let i=0;i<attr.count;i++){
     const y=attr.getY(i)
     attr.setXYZ(i,attr.getX(i)*sx,(y+9)*sy-9,attr.getZ(i)*sz)
   }
   g.setAttribute('position',attr)
   g.setIndex(data.indices)
   g.computeVertexNormals()
   g.setAttribute('flow',new T.BufferAttribute(new Float32Array(attr.count*2),2))
   add(g,hairMaterial(0),true)
   alternate=root.children.at(-1)
 }
 let down
 canvas.onpointerdown=e=>{canvas.setPointerCapture(e.pointerId);down=[e.clientX,angle]}
 canvas.onpointermove=e=>{if(down){angle=down[1]+(e.clientX-down[0])*.48;paint()}}
 canvas.onpointerup=canvas.onpointercancel=()=>down=null
 return {paint:render,evaluate,update,changeStyle}
}
async function start(){
 const meta=await (await fetch('/meta')).json()
 const tri=new Uint32Array(await (await fetch('/topology')).arrayBuffer())
 const canvases=document.querySelectorAll('canvas')
 portraits.push(...await Promise.all([...canvases].map((canvas,i)=>portrait(canvas,pair&&i===1,meta,tri))))
 const select=$('style')
 for(const [key,info] of Object.entries(meta.styles)){
   select.add(new Option(info.label,key))
 }
 $('selection').hidden=!select.length||select.length===1
 let load=0
 select.onchange=async()=>{
   const id=select.value,seq=++load
   const data=id?await (await fetch('/styles/'+id+'.json')).json():null
   if(seq!==load)return
   const credit=$('credit')
   credit.replaceChildren()
   if(id){
     const info=meta.styles[id],link=document.createElement('a')
     link.href=info.source;link.target='_blank';link.rel='noopener'
     link.textContent='MakeHuman '+info.pack
     credit.append(link,' · '+info.author+' · '+info.license+' · fitted mesh · '+info.triangles.toLocaleString()+' triangles')
   }
   $('hair').checked=true
   for(const view of portraits)view.changeStyle(data)
   paint()
   select.dataset.loaded=id
 }
 let token=0
 for(const [name,preset] of Object.entries({...meta.expressions,'Half blink':{blink:.5}})){
   const button=document.createElement('button')
   button.textContent=name
   button.setAttribute('aria-pressed',name==='Neutral')
   $('expressions').append(button)
   button.onclick=async()=>{
     const request=++token
     const results=await Promise.all(portraits.map(p=>p.evaluate(preset)))
     if(request!==token)return
     portraits.forEach((p,i)=>p.update(results[i]))
     for(const b of $('expressions').children)b.setAttribute('aria-pressed',b===button)
     paint()
   }
 }
 for(const b of document.querySelectorAll('[data-yaw]'))b.onclick=()=>{angle=Number(b.dataset.yaw);paint()}
 for(const id of ['clay','hair'])$(id).onchange=paint
 $('guides').onchange=()=>{
   document.querySelectorAll('figure').forEach(el=>{
     el.querySelectorAll('i').forEach(i=>i.remove())
     if($('guides').checked)for(const y of [193,216,243,279]){
       const line=document.createElement('i')
       line.style.cssText='pointer-events:none;position:absolute;left:0;right:0;border-top:1px dashed #31857899;top:'+((y-10)/3.6)+'%'
       el.append(line)
     }
   })
 }
 paint()
 $('status').textContent='Drag the model to rotate'
}
start().catch(e=>{$('status').textContent=e.message;console.error(e)})
