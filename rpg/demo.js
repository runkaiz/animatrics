import * as T from './three.module.js'
import {GLTFLoader} from './GLTFLoader.js'
import {createCharacter,presets,ranges} from './character.mjs'
import {loadFigure,disposeFigure} from './runtime.mjs'
const $=id=>document.getElementById(id)
const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
renderer.setSize(540,870,false)
const camera=new T.OrthographicCamera(-.715,.715,1.152,-1.152,.01,12)
camera.position.set(0,1,4)
const scene=new T.Scene()
scene.add(new T.HemisphereLight(0xfff8f1,0xe9e8ff,1.94))
const sun=new T.DirectionalLight(0xfff5e1,1.94)
sun.position.set(3,5,6);scene.add(sun)
const cells=Array.from(document.querySelectorAll('canvas'),c=>c.getContext('2d'))
const glb=await loadFigure(T,new GLTFLoader(),'./cartographer.json')
const motions=glb.clips
const team=[]
let clip='Idle',params={...presets.traveler},dirty=false
function applyClip(actor){
  actor.mixer.stopAllAction()
  const motion=motions.find(c=>c.name===clip)
  if(motion)actor.mixer.clipAction(motion).play()
}
function setCell(i,figure){
  const old=team[i]
  if(old){
    old.mixer.stopAllAction();old.mixer.uncacheRoot(old.model)
    old.guide.dispose();disposeFigure(old)
  }
  const guide=new T.SkeletonHelper(figure.model)
  guide.material.depthTest=false;guide.renderOrder=2
  const actor=team[i]={...figure,guide,mixer:new T.AnimationMixer(figure.model)}
  applyClip(actor)
}
setCell(0,createCharacter(params))
setCell(1,glb)
const labels=['Stature · cm','Height in heads','Build','Waist fullness','Leg length','Arm reach','Face width','Eye size','Eye tilt']
for(const [i,[key,[min,max,step]]] of Object.entries(ranges).entries()){
 const label=document.createElement('label')
 label.innerHTML=labels[i]+'<output></output><input type="range" id="'+key+'">'
 $('fields').append(label)
 const input=$(key)
 Object.assign(input,{min,max,step})
 input.oninput=()=>{params[key]=+input.value;label.querySelector('output').textContent=input.value;dirty=true}
}
for(const key of ['coat','hairColor','eyes']){
 const label=document.createElement('label')
 label.innerHTML=({coat:'Coat',hairColor:'Hair',eyes:'Eyes'})[key]+'<input type="color" id="'+key+'">'
 $('paints').append(label)
 $(key).oninput=()=>{params[key]=$(key).value;dirty=true}
}
$('hair').onchange=()=>{params.hair=$('hair').value;dirty=true}
function reset(){
 params={...presets.traveler}
 for(const [key,v] of Object.entries(params)){
   if(!$(key))continue
   $(key).value=v
   if(ranges[key])$(key).parentElement.querySelector('output').textContent=v
 }
 dirty=true
}
reset()
$('reset').onclick=reset
$('save').onclick=()=>{
 const a=document.createElement('a')
 a.href=URL.createObjectURL(new Blob([JSON.stringify(params,null,2)],{type:'application/json'}))
 a.download='character.json';a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
}
for(const b of document.querySelectorAll('nav button')){
 b.setAttribute('aria-pressed',b.textContent===clip)
 b.onclick=()=>{
   clip=b.textContent
   for(const button of document.querySelectorAll('nav button'))button.setAttribute('aria-pressed',b===button)
   team.forEach(applyClip)
 }
}
$('status').textContent='Three r'+T.REVISION+' · 55 bones · one WebGL2 canvas'
function frame(ms){
 if(dirty){setCell(0,createCharacter(params));dirty=false}
 // Keep a common scale in both cells, with enough room for full reach.
 const zoom=clip==='Rest pose' ? .55 : .94
 if(camera.zoom!==zoom){camera.zoom=zoom;camera.updateProjectionMatrix()}
 const t=ms/1000
 for(const [i,actor] of team.entries()){
   const {model,mixer,mesh,guide}=actor
   model.rotation.y=T.MathUtils.degToRad(+$('turn').value)
   mixer.setTime(t)
   mesh.morphTargetInfluences[mesh.morphTargetDictionary.Smile]=Number($('smile').checked)
   mesh.morphTargetInfluences[mesh.morphTargetDictionary.Blink]=Math.max(0,1-Math.abs((t+i)%4-2)*12)
   guide.visible=$('skeleton').checked
   scene.add(model,guide)
   renderer.render(scene,camera)
   cells[i].clearRect(0,0,540,870)
   cells[i].drawImage(renderer.domElement,0,0)
   scene.remove(model,guide)
 }
 requestAnimationFrame(frame)
}
requestAnimationFrame(frame)
