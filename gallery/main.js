import * as T from 'three'
import {OrbitControls} from '/orbit.js'
import {bob} from '/bob.mjs'
const canvas=document.querySelector('canvas')
const renderer=new T.WebGLRenderer({canvas,alpha:true,antialias:true})
renderer.setPixelRatio(Math.min(devicePixelRatio,2))
const camera=new T.OrthographicCamera(-200,200,200,-200,1,2000)
const scene=new T.Scene(),hair=new T.Group()
const draw=()=>renderer.render(scene,camera)
camera.position.set(0,0,620)
const orbit=new OrbitControls(camera,canvas)
orbit.minZoom=.5;orbit.maxZoom=5
orbit.addEventListener('change',draw)
scene.add(hair,new T.HemisphereLight(0xfffafa,0xb3bbc7,1.9))
for(const [x,y,z,power] of [[-3,5,5,2.2],[4,2,-3,2.5]]){
 const light=new T.DirectionalLight(0xffefdf,power)
 light.position.set(x,y,z);scene.add(light)
}
// Original display form, independent of Blender or any character asset.
const porcelain=new T.MeshStandardMaterial({color:0xf7eade,roughness:.76})
function form(g,x,y,z,scale){
 const mesh=new T.Mesh(g,porcelain)
 mesh.scale.set(...scale);mesh.position.set(x,y,z);scene.add(mesh)
}
const head=new T.SphereGeometry(1,72,56),v=head.attributes.position
for(let i=0;i<v.count;i++){
 const x=v.getX(i),y=v.getY(i),z=v.getZ(i)
 const jaw=Math.max(0,-y)
 v.setXYZ(i,75*x*(1-.24*jaw),103*y+18,81*z-8+24*jaw)
}
head.computeVertexNormals()
form(head,0,0,0,[1,1,1])
form(new T.CylinderGeometry(25,30,110,48),0,-112,-9,[1,1,1])
form(new T.CylinderGeometry(47,52,10,64),0,-169,-9,[1,1,1])
const style=document.querySelector('#style'),wire=document.querySelector('#wire')
const palette=document.querySelector('#palette'),source=document.querySelector('#source')
const catalog=await (await fetch('/catalog.json')).json()
for(const [key,item] of Object.entries(catalog))style.add(new Option(item.label,key))
let color='#86523a',request=0
function recolor(){
 for(const layer of hair.children){
   const shade=layer.userData.shade
   layer.material.color.set(shade===2?'#ecc068':color).multiplyScalar(1+.18*shade)
   layer.material.wireframe=wire.checked
 }
 for(const button of palette.children)button.setAttribute('aria-pressed',String(button.value===color))
 draw()
}
for(const [label,value] of Object.entries({Chestnut:'#86523a',Indigo:'#383858',Honey:'#d79c4e',Ash:'#9396a2',Ink:'#282833'})){
 const button=document.createElement('button')
 button.title=label;button.setAttribute('aria-label',label)
 button.value=value;button.style.background=value
 button.onclick=()=>{color=value;recolor()}
 palette.append(button)
}
async function load(){
 const seq=++request,key=style.value,info=catalog[key]
 let pieces
 if(info){
   const data=await (await fetch('/styles/'+key+'.json')).json()
   if(request!==seq)return
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.Float32BufferAttribute(data.vertices,3))
   geo.setIndex(data.indices);geo.computeVertexNormals()
   pieces=[{geo,shade:0}]
   const link=document.createElement('a')
   link.textContent='MakeHuman '+info.pack;link.href='https://static.makehumancommunity.org/assets/assetpacks/'+encodeURIComponent(info.pack)+'.html'
   source.replaceChildren(link,' · '+info.author+' · '+info.license+'. Fitted to the display head.')
 }else{
   pieces=bob(key==='cartographer')
   source.textContent='Original Animatrics hairstyle. Each lock is a tapered mesh following a 3D curve.'
   color=key==='traveler'?'#86523a':'#383858'
 }
 hair.children.forEach(m=>{m.geometry.dispose();m.material.dispose()})
 hair.clear()
 let total=0
 for(const {geo,shade} of pieces){
   const mesh=new T.Mesh(geo,new T.MeshStandardMaterial({side:T.DoubleSide,roughness:.58}))
   mesh.userData.shade=shade;hair.add(mesh);total+=geo.index.count/3
 }
 document.querySelector('output').textContent=total.toLocaleString()+' hair triangles'
 recolor()
}
style.onchange=load;wire.onchange=recolor
for(const button of document.querySelectorAll('nav button'))button.onclick=()=>{
 const angle=T.MathUtils.degToRad(Number(button.dataset.angle))
 camera.position.set(620*Math.sin(angle),0,620*Math.cos(angle))
 orbit.target.set(0,0,0);camera.zoom=1;camera.updateProjectionMatrix();orbit.update()
 for(const b of document.querySelectorAll('nav button'))b.setAttribute('aria-pressed',String(b===button))
 draw()
}
new ResizeObserver(()=>{
 const w=canvas.clientWidth,h=canvas.clientHeight
 renderer.setSize(w,h,false)
 camera.right=Math.max(190,202*w/h);camera.left=-camera.right
 camera.top=camera.right*h/w;camera.bottom=-camera.top
 camera.updateProjectionMatrix();draw()
}).observe(canvas)
await load()
