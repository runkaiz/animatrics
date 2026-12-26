import {createFinish} from '/finish.js'
import * as T from 'three'
import {OrbitControls} from '/orbit.js'
const $=id=>document.getElementById(id)
const main=document.querySelector('main')
const renderer=new T.WebGLRenderer({alpha:true,antialias:true})
renderer.setPixelRatio(Math.min(2,devicePixelRatio))
main.prepend(renderer.domElement)
const scene=new T.Scene(),camera=new T.OrthographicCamera(-1,1,1,-1,.01,20)
camera.position.set(0,1,4)
const orbit=new OrbitControls(camera,renderer.domElement)
orbit.minZoom=.35;orbit.maxZoom=15
scene.add(new T.HemisphereLight(0xfaffff,0xc2c9cc,1.68))
for(const [x,y,z,color,power] of [[-3,5,4,0xfff8ed,2.1],[2,3,-3,0xc2c9ff,1.6]]){
 const light=new T.DirectionalLight(color,power);light.position.set(x,y,z);scene.add(light)
}
let linkedValues={}
const parts={},inputs={},state={},endpoints=[{},{}]
let cached=''
let faceMaterials
let meta,h=1.7,span=h/5.75,view='Front',busy=false,pending=false
const views={Front:[0,0],Side:[90,0],Back:[180,0],Head:[0,0],Profile:[90,0],Nape:[180,0],'Shoulder':[30,0],Rear:[180,0],Top:[180,78],Below:[32,-65]}
function blendRimNormals(parts,seams){
 const a=new T.Vector3(),b=new T.Vector3()
 const scalp=parts.Scalp.geometry.attributes.normal
 for(const [i,name,j] of seams){
   const rim=parts[name].geometry.attributes.normal
   a.fromBufferAttribute(rim,j)
   b.fromBufferAttribute(scalp,i)
   a.add(b).normalize()
   scalp.setXYZ(i,a.x,a.y,a.z)
   rim.setXYZ(j,a.x,a.y,a.z)
   rim.needsUpdate=true
 }
 scalp.needsUpdate=true
}
const jointSets=new Map()
const chains=[[0,1,2],[3,1,11],[3,4,5,10],[11,12,13,18],[6,0,14],[6,7,8,9],[14,15,16,17]]
function guides(collection,cam,start,width,height){
 const joints=jointSets.get(collection)
 if(!joints||!$('showRig').checked||$('rigPanel').hidden||$('advancedPanel').hidden)return
 const pts=joints.map(j=>{
   const p=j.clone().project(cam)
   return [(p.x+1)*width/2,(1-p.y)*height/2]
 })
 const lines=chains.map(ids=>'<polyline fill="none" stroke="#143831" stroke-width="2" points="'+ids.map(i=>pts[i].join(',')).join(' ')+'"/>').join('')
 const dots=pts.map(([x,y])=>'<circle r="3.3" cx="'+x+'" cy="'+y+'" fill="#ffdb83" stroke="#143831"/>').join('')
 $('bones').insertAdjacentHTML('beforeend','<svg x="'+start+'" width="'+width+'" height="'+height+'">'+lines+dots+'</svg>')
}
function measures(p){
 const d=(a,b)=>p[a].distanceTo(p[b])
 const values={'Hip to ankle':d(6,7)+d(7,8),'Root to neck':d(0,1),'Arm to wrist':d(3,4)+d(4,5),'Hip height':p[6].y,'Shoulder span':d(3,11),'Hip span':d(6,14)}
 $('lengths').innerHTML=Object.entries(values).map(([label,v])=>'<span>'+label+'<b>'+(v*100).toFixed(1)+' cm</b></span>').join('')
}
function draw(){
 $('bones').replaceChildren()
 const comparison=$('compare').checked
 const sets=comparison?[endpoints[0],parts,endpoints[1]]:[parts]
 const w=main.clientWidth,viewportHeight=main.clientHeight
 camera.updateMatrixWorld()
 const panel=camera.clone()
 panel.left/=sets.length;panel.right/=sets.length
 $('frameLabels').hidden=!comparison
 renderer.setScissorTest(true)
 for(let j=0;j<sets.length;j++){
   for(const collection of [parts,...endpoints]){
     for(const [name,mesh] of Object.entries(collection)){
       mesh.visible=sets[j]===collection&&(name!=='HumanEars'||$('ears').checked)
     }
   }
   const start=Math.round(j*w/sets.length),width=Math.round((j+1)*w/sets.length)-start
   renderer.setScissor(start,0,width,viewportHeight)
   renderer.setViewport(start,0,width,viewportHeight)
   panel.updateProjectionMatrix()
   renderer.render(scene,panel)
   guides(sets[j],panel,start,width,viewportHeight)
 }
 renderer.setScissorTest(false)
 $('ticks').replaceChildren()
 $('centimeters').replaceChildren()
 if(comparison)return
 if(!$('ruler').checked||!['Front','Side','Back'].includes(view)||Math.abs(camera.position.y-orbit.target.y)>.05)return
 for(let cm=0;cm<=200;cm+=25){
   const y=new T.Vector3(0,cm/100,0).project(camera).y
   if(y>1||y< -1)continue
   const line=document.createElement('i')
   line.style.top=(1-y)*50+'%'
   line.textContent=cm+' cm'
   $('centimeters').append(line)
 }
 for(let n=0;n<=Math.ceil(h/span);n++){
   const y=new T.Vector3(0,Math.max(0,h-n*span),0).project(camera).y
   if(y>1||y< -1)continue
   const line=document.createElement('i')
   line.style.top=(1-y)*50+'%'
   line.textContent=n>=h/span?(h/span).toFixed(2):n
   $('ticks').append(line)
 }
}
function resize(){
 const w=main.clientWidth,b=main.clientHeight
 renderer.setSize(w,b)
 camera.left=-w/b;camera.right=w/b
 camera.updateProjectionMatrix();draw()
}
function focus(name){
 view=name
 const [yaw,pitch]=views[name],full=['Front','Side','Back'].includes(name)
 const ratio=main.clientWidth/main.clientHeight/($('compare').checked?3:1)
 const size=h/1.7
 const head=["Head","Profile","Nape"].includes(name)
 if(head)orbit.target.set(0,h-span*.47,-.016*size)
 else if(full)orbit.target.set(0,1.045,0)
 else orbit.target.set(.157*size,1.24*size,-.044*size)
 // Full-body shots share a fixed metric frame and floor across all heights.
 camera.zoom=full?2/Math.max(2.54,1.26/ratio):2/Math.max(.45*size,.4*size/ratio)
 if(head)camera.zoom=2/Math.max(.56,.38/ratio)
 camera.position.copy(orbit.target).add(new T.Vector3().setFromSphericalCoords(4,(90-pitch)*Math.PI/180,yaw*Math.PI/180))
 camera.updateProjectionMatrix()
 for(const b of $('views').children)b.classList.toggle('active',b.textContent===view)
 orbit.update();draw()
}
function post(url,spec=state){
 return fetch(url,{method:'POST',headers:{'Content-Type':'application/json','X-Preview':meta.token,'X-Lod':$('level').value,'X-Ears':String($('ears').checked)},body:JSON.stringify(spec)}).then(async r=>{
  if(!r.ok){
    const message=await r.json().catch(()=>null)
    throw Error(message?.error||'Blender request failed ('+r.status+')')
  }
  return r
 })
}
async function evaluate(spec){
 const response=await post('/evaluate',spec)
 return {data:new Float32Array(await response.arrayBuffer()),linked:JSON.parse(response.headers.get('X-Linked'))}
}
function updateMeshes(collection,data,spec){
 const alt=(spec.show_genitals===0?meta.baseCount-1:Math.round(spec.male_anatomy))+
   (spec.show_nipples===0?meta.baseCount:0)
 collection.Body.geometry=collection.Body.variants[Number(alt)]
 let offset=3
 for(const part of meta.parts){
   const geo=collection[part.name].geometry
   const n=geo.attributes.position.array.length
   geo.attributes.position.array.set(data.subarray(offset,offset+n))
   offset+=n
   geo.attributes.position.needsUpdate=true
   geo.computeVertexNormals();geo.computeBoundingSphere()
 }
 if(meta.jointCount){
   const points=Array.from({length:meta.jointCount},(_,i)=>{
     const [x,y,z]=data.subarray(offset+3*i,offset+3*i+3)
     return new T.Vector3(x,z,-y)
   })
   jointSets.set(collection,points)
   if(collection===parts)measures(points)
 }
 blendRimNormals(collection,alt?(meta.variants?.[alt-1]??meta.alternate).seams:meta.seams)
}
function updateLinked(){
 for(const button of $('moods').children){
   const preset=meta.expressions[button.textContent]
   button.classList.toggle('active',Object.keys(meta.fields).filter(k=>meta.fields[k].group==='Expression').every(k=>state[k]===(preset[k]??0)))
 }
 if(!meta.links)return
 const count=Object.keys(meta.links).filter(key=>state[key]).length
 $('linkCount').textContent=count?count+' of 6 active':'All neutral'
 $('clearLinks').disabled=!count
 $('linkedNote').hidden=!count
 for(const [key,value] of Object.entries(linkedValues)){
   const changed=Math.abs(value-state[key])>.000001
   const units=meta.fields[key].group==='Skeleton'?(key.endsWith('_width')?' mm':'%'):''
   const fmt=v=>Number(v.toFixed(3))+units
   $(key+'Out').value=fmt(state[key])+(changed?' → '+fmt(value):'')
 }
}
// Move the actual controls so both modes share values, events and reset behavior.
const partControls=[]
function setupParts(){
 const sections=[
   ['Breasts',['chest','diameter','link_chest']],
   ['Breast and nipple details',['cleavage','nipple','nipple_projection','nipple_angle'],true],
   ['Waist and abdomen',['waist_fill','abdomen']],
   ['Hips and seat',['hip','glutes']],
   ['Shoulders and ribs',['shoulder_width','ribs']],
   ['Arms',['upper_arm','forearm']],
   ['Legs',['thighs','calf']],
   ['Hands and feet',['hand_size','foot_size']],
   ['Height proportions',['heads','leg_length']],
   ['Skull',['skull_width','skull_height']],
   ['Face',['face_width','jaw']],
   ['Ears and neck',['ear_size','neck']],
   ['Eyes',['eye_width','eye_height']],
   ['Nose and mouth',['bridge','mouth_width']]
 ]
 for(const [title,keys,fold] of sections){
   const holder=fold?document.createElement('details'):$('partFields')
   if(fold)$('partFields').append(holder)
   const heading=document.createElement(fold?'summary':'h2')
   heading.textContent=title;holder.append(heading)
   for(const key of keys){
     const label=$(key).closest('label')
     const origin=document.createComment(key),slot=document.createComment(key)
     label.before(origin);holder.append(slot)
     partControls.push({label,origin,slot})
   }
 }
}
function mode(advanced){
 for(const {label,origin,slot} of partControls)(advanced?origin:slot).after(label)
 if(!meta.links)advanced=true
 $('advancedPanel').hidden=!advanced
 $('linkedPanel').hidden=advanced
 for(const id of ['simple','advanced']){
   const selected=(id==='advanced')===advanced
   $(id).classList.toggle('active',selected)
   $(id).setAttribute('aria-pressed',String(selected))
 }
 draw()
}
async function refresh(){
 $('bake').disabled=true
 if(busy){pending=true;return}
 busy=true
 try{
   const spec={...state}
   const {data,linked}=await evaluate(spec)
   if(!pending){
     linkedValues=linked
     updateLinked()
     $('bake').disabled=false
   }
   const previous=h,priorSpan=span
   h=data[0];span=data[1]
   updateMeshes(parts,data,spec)
   const signature=JSON.stringify({...spec,masculinity:null})
   if($('compare').checked&&cached!==signature){
     for(let i=0;i<2;i++){
       const fixed=spec.masculinity===i?data:(await evaluate({...spec,masculinity:i})).data
       updateMeshes(endpoints[i],fixed,spec)
     }
     cached=signature
   }
   $('mid').textContent='Live · '+Math.round(spec.masculinity*100)+'%'
   if(['Head','Profile','Nape'].includes(view)&&(Math.abs(span-priorSpan)>1e-6||Math.abs(h-previous)>1e-6)){
     const oldCenter=orbit.target.clone()
     orbit.target.y=h-span*.47
     orbit.target.z=-.016*h/1.7
     camera.position.add(orbit.target).sub(oldCenter)
     orbit.update()
   }
   const cm=v=>(100*v).toFixed(1)+' cm'
   $('bodyHeight').textContent=$('measure').textContent=cm(h)
   $('headLength').textContent=cm(span)
   $('ratio').textContent=(h/span).toFixed(2)+' heads'
   $('status').textContent='● Live · Native Blender rig'
   if(!['Head','Profile','Nape','Front','Side','Back'].includes(view)&&Math.abs(h-previous)>1e-6){
     const original=orbit.target.clone()
     orbit.target.multiplyScalar(h/previous);camera.position.add(orbit.target).sub(original);orbit.update()
   }
   draw()
 }catch(e){console.error(e);$('status').textContent=e.message}
 finally{busy=false;if(pending){pending=false;refresh()}}
}
function display(key,value){
 state[key]=value
 if(meta.links?.[key]){
   inputs[key].value=value
   $(key+'Out').value=(value>0?'+':'')+Math.round(value*100)+'%'
   return
 }
 if(key==='link_chest'){
   $('link_chest').checked=!!value
   if(state.chest!==undefined)display('chest',state.chest)
   return
 }
 if(key==='link_face'){
   $('link_face').checked=!!value
   if(state.face_frame!==undefined)display('face_frame',state.face_frame)
   return
 }
 if(key==='face_frame'&&state.link_face)value=state.masculinity
 if(key==='masculinity'&&state.link_face)display('face_frame',state.face_frame)
 if(key==='show_genitals'||key==='show_nipples'){
   $(key).checked=!!value
   const sfw=!state.show_nipples&&!state.show_genitals
   $('sfw').setAttribute('aria-pressed',String(sfw))
   $('sfw').classList.toggle('active',sfw)
   for(const b of document.querySelectorAll('[data-anatomy]'))b.disabled=!state.show_genitals
   for(const k of ['nipple','nipple_angle','nipple_projection'])if(inputs[k])inputs[k].disabled=!state.show_nipples
   return
 }
 if(key==='male_anatomy'){
   for(const b of document.querySelectorAll('[data-anatomy]'))b.classList.toggle('active',Number(b.dataset.anatomy)===value)
   return
 }
 if(key==='barefoot'){$('barefoot').checked=!!value;return}
 inputs[key].value=value
 $(key+'Out').value=key==='masculinity'?Math.round(value*100)+'%':value.toFixed(key==='height'?1:2)
 if(meta.fields[key].group==='Skeleton')$(key+'Out').value=(value>0?'+':'')+value+(key.endsWith('_width')?' mm':'%')
 if((key==='masculinity'||key==='chest')&&state.chest!==undefined){
   const m=state.masculinity
   const actual=Math.max(-1,state.chest-1.45*m*(2-m)*(state.link_chest??1))
   inputs.chest.value=actual
   $('chestOut').value=m&&state.link_chest?state.chest.toFixed(2)+' → '+actual.toFixed(2):state.chest.toFixed(2)
 }
 if(key==='masculinity')for(const b of document.querySelectorAll('[data-frame]'))b.classList.toggle('active',Number(b.dataset.frame)===value)
}
function load(settings){
 for(const [k,v] of Object.entries(settings))display(k,v)
 refresh()
}
async function start(){
 meta=await (await fetch('/meta')).json()
 const {faceGroups}=meta
 const indices=new Uint32Array(await (await fetch('/topology')).arrayBuffer())
 let start=0
 for(const {name,count,indices:n} of meta.parts){
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.BufferAttribute(new Float32Array(count*3),3))
   geo.setIndex(new T.BufferAttribute(indices.slice(start,start+n),1));start+=n
   geo.computeVertexNormals()
   const mesh=parts[name]=new T.Mesh(geo,new T.MeshStandardMaterial({color:0x61afa3,roughness:.8,side:T.DoubleSide}))
   if(name==='Face'){
     geo.setAttribute('uv',new T.Float32BufferAttribute(meta.face.uv,2))
     const style=meta.face.style
     let code=-1
     for(let i=0;i<n;i+=3){
       const id=geo.index.array[i]
       const k=meta.paint.brow[id]?5:style[id]
       if(k!==code)geo.addGroup(i,0,k)
       geo.groups.at(-1).count+=3
       code=k
     }
     const material=(color,map=null)=>new T.MeshBasicMaterial({color,map,side:T.DoubleSide})
     faceMaterials=[mesh.material,material(0x193539),material(0xe9f3ed),material(0x834628),material(0x315555)]
     mesh.material=faceMaterials
   }
   mesh.rotation.x=-Math.PI/2
   scene.add(mesh)
   for(const ref of endpoints){
     const copy=ref[name]=mesh.clone()
     copy.geometry=geo.clone();copy.visible=false;scene.add(copy)
   }
 }
 for(const ref of [parts,...endpoints])ref.Body.variants=[ref.Body.geometry]
 for(const variant of meta.variants??[meta.alternate]){
   const triangles=indices.slice(start,start+variant.indices)
   start+=variant.indices
   for(const ref of [parts,...endpoints]){
     const geo=new T.BufferGeometry()
     geo.setAttribute('position',new T.BufferAttribute(new Float32Array(variant.count*3),3))
     geo.setIndex(new T.BufferAttribute(triangles,1))
     geo.computeVertexNormals()
     ref.Body.variants.push(geo)
   }
 }
 $('smoothBase').hidden=meta.fields.male_anatomy.max<3
 $('alternateBody').hidden=meta.fields.male_anatomy.max<2
 for(const button of document.querySelectorAll('[data-anatomy]')){
   button.onclick=()=>{display('male_anatomy',Number(button.dataset.anatomy));refresh()}
 }
 for(const name of Object.keys(views)){
   const b=document.createElement('button');b.textContent=name;b.onclick=()=>focus(name);$('views').append(b)
 }
 for(const group of ['Linked','Proportions','Breasts','Skeleton','Neck and shoulders','Arms','Torso and seat','Legs','Body shape',...faceGroups,'Expression']){
   const facial=faceGroups.includes(group)
   const holder=group==='Expression'?'expressionFields':group==='Linked'?'linkFields':group==='Skeleton'?'rigFields':facial?'faceFields':'fields'
   const title=document.createElement('h2');title.textContent=group;if(group!=='Linked'&&group!=='Expression')$(holder).append(title)
   for(const [key,field] of Object.entries(meta.fields)){
     if(field.group!==group)continue
     const label=document.createElement('label')
     label.innerHTML=field.label+'<output id="'+key+'Out"></output><input type="range" id="'+key+'">'
     $(key==='masculinity'?'frameField':key==='height'?'heightField':holder).append(label)
     if(key==='waist_fill')label.title='Straighten the sides between the hips and lower ribs'
     if(group==='Linked'){
       const link=meta.links[key]
       const ends=document.createElement('span')
       for(const text of [link.left,link.right]){
         const part=document.createElement('i')
         part.style.fontStyle='normal';part.textContent=text;ends.append(part)
       }
       label.append(ends)
       label.title=Object.keys(link.changes).map(k=>meta.fields[k].label).join(', ')
     }
     const slider=inputs[key]=$(key)
     slider.min=field.min;slider.max=field.max;slider.step=field.step
     slider.oninput=()=>{
       const value=+slider.value
       if(key==='chest')display('link_chest',0)
       if(key==='face_frame')display('link_face',0)
       display(key,value);refresh()
     }
     slider.ondblclick=()=>{display(key,meta.default[key]);refresh()}
   }
 }
 if(meta.fields.link_chest){
   inputs.chest.parentElement.insertAdjacentHTML('afterend','<label id="chestFollow"><input id="link_chest" type="checkbox"> Follow body frame for breast size</label>')
   $('link_chest').onchange=()=>{
     const follow=$('link_chest').checked
     if(!follow)display('chest',Number(inputs.chest.value))
     display('link_chest',Number(follow));refresh()
   }
   setupParts()
 }
 if(meta.baseCount){
   $('coverage').hidden=false
   let previous={show_nipples:1,show_genitals:1}
   for(const id of Object.keys(previous))$(id).onchange=()=>{display(id,Number($(id).checked));refresh()}
   $('sfw').onclick=()=>{
     const restore=!state.show_nipples&&!state.show_genitals
     for(const k of Object.keys(previous)){
       if(!restore)previous[k]=state[k]
       display(k,restore?previous[k]:0)
     }
     refresh()
   }
 }
 $('mode').hidden=!meta.links
 $('simple').onclick=()=>mode(false)
 $('advanced').onclick=()=>mode(true)
 function resetLinks(){
   for(const key of Object.keys(meta.links))display(key,0)
   refresh()
 }
 $('clearLinks').onclick=resetLinks
 $('bake').onclick=()=>{
   for(const [key,value] of Object.entries(linkedValues))display(key,value)
   resetLinks()
 }
 for(const button of document.querySelectorAll('[data-frame]')){
   button.onclick=()=>{display('masculinity',Number(button.dataset.frame));refresh()}
 }
 $('compare').onchange=()=>{focus(view);refresh()}
 $('rigTab').hidden=!meta.jointCount
 function panel(face,rig=false){
   $('bodyPanel').hidden=face||rig
   $('rigPanel').hidden=!rig
   $('rigTab').classList.toggle('active',rig)
   $('facePanel').hidden=!face
   $('bodyTab').classList.toggle('active',!face&&!rig)
   $('faceTab').classList.toggle('active',face)
 }
 $('rigTab').onclick=()=>{panel(false,true);focus('Front')}
 for(const [id,direction] of [['longLegs',1],['longTorso',-1]]){
   $(id).onclick=()=>{
     display('leg_length',direction*7)
     display('torso_length',direction*-10)
     refresh()
   }
 }
 $('showRig').onchange=draw
 $('resetRig').onclick=()=>{
   for(const slider of $('rigFields').querySelectorAll('input'))display(slider.id,0)
   refresh()
 }
 $('faceTab').onclick=()=>{panel(true);focus('Head')}
 $('bodyTab').onclick=()=>{panel(false);focus('Front')}
 $('link_face').onchange=()=>{
   if(!$('link_face').checked)display('face_frame',state.masculinity)
   display('link_face',Number($('link_face').checked));refresh()
 }
 const finish=createFinish(meta,parts,endpoints,faceMaterials,draw)
 function character(){
   return {version:meta.version,controls:{...state},appearance:{...finish.appearance},
     visibility:{ears:$('ears').checked}}
 }
 async function applyCharacter(raw){
   const doc=await (await post('/validate',raw)).json()
   finish.load(doc.appearance)
   for(const key of ['ears'])$(key).checked=doc.visibility[key]
   for(const [k,v] of Object.entries(doc.controls))display(k,v)
   await refresh()
 }
 $('characterSave').onclick=()=>saveJSON('animatrics-character.json',character())
 $('characterLoad').onclick=()=>$('characterFile').click()
 $('characterFile').onchange=async e=>{
   try{
     await applyCharacter(JSON.parse(await e.target.files[0].text()))
     $('report').textContent='Character loaded'
   }catch(error){$('report').textContent=error.message}
   finally{e.target.value=''}
 }
 for(const id of ['glb','check']){
   $(id).onclick=async()=>{
     $(id).disabled=true
     $('report').textContent=id==='glb'?'Writing GLB…':'Checking geometry…'
     try{
       const response=await (await post(id==='glb'?'/export':'/measure',character())).json()
       const report=response.report??response
       const m=report.measurements
       $('report').textContent=response.file?
         report.bones+' bones · '+Object.values(report.triangles).reduce((a,b)=>a+b,0).toLocaleString()+' triangles':
         (report.ok?'Checks passed':report.errors.join(', '))+' · Head seam '+m.headSeamMm+' mm · Ground '+m.groundMm+' mm'
       if(response.file)$('file').textContent='Saved '+response.file
     }catch(error){$('report').textContent=error.message}
     finally{$(id).disabled=false}
   }
 }
 function setExpression(preset){
   for(const [k,field] of Object.entries(meta.fields))if(field.group==='Expression')display(k,preset[k]??0)
 }
 for(const [label,values] of Object.entries(meta.expressions??{})){
   const button=document.createElement('button')
   button.textContent=label
   button.onclick=()=>{setExpression(values);refresh()}
   $('moods').append(button)
 }
 $('loadCartographer').hidden=!meta.faces.Cartographer
 $('loadCartographer').onclick=()=>{load(meta.faces.Cartographer);focus('Head')}
 $('loadTraveler').hidden=!meta.faces.Traveler
 $('loadTraveler').onclick=()=>{load(meta.faces.Traveler);focus('Head')}
 for(const [group,choices] of Object.entries(meta.faceParts)){
   const title=document.createElement('h2')
   title.textContent=group
   const row=document.createElement('section')
   for(const [name,values] of Object.entries(choices)){
     const button=document.createElement('button')
     button.textContent=name
     button.onclick=()=>load(values)
     row.append(button)
   }
   $('faceParts').append(title,row)
 }
 $('faceReset').onclick=()=>{
   display('link_face',meta.default.link_face)
   display('facial_structure',0)
   for(const [key,field] of Object.entries(meta.fields)){
     if(faceGroups.includes(field.group))display(key,field.default)
   }
   refresh()
 }
 const resetShape=spec=>load({...spec,...(meta.baseCount?{show_genitals:state.show_genitals,show_nipples:state.show_nipples}:{})})
 $('reset').onclick=()=>resetShape(meta.default)
 $('barefoot').onchange=()=>{display('barefoot',Number($('barefoot').checked));refresh()}
 $('ears').onchange=()=>{parts.HumanEars.visible=$('ears').checked;draw()}
 $('wire').onchange=()=>{
   for(const mat of [...faceMaterials,...Object.values(parts).flatMap(p=>p.material)])mat.wireframe=$('wire').checked
   draw()
 }
 $('ruler').onchange=draw
 $('save').onclick=async()=>{
   $('save').disabled=true;$('file').textContent='Saving…'
   try{$('file').textContent='Saved '+(await (await post('/save',character())).json()).file}
   catch(e){$('file').textContent=e.message}
   finally{$('save').disabled=false}
 }
 function saveJSON(name,settings){
   const a=document.createElement('a')
   a.href=URL.createObjectURL(new Blob([JSON.stringify(settings,null,2)],{type:'application/json'}))
   a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),1000)
 }
 $('preset').onclick=()=>saveJSON('animatric-native.json',state)
 function layer(expression){
   return Object.fromEntries(Object.entries(state).filter(([key])=>(meta.fields[key].group==='Expression')===expression))
 }
 $('neutralJSON').onclick=()=>saveJSON('animatric-neutral.json',layer(false))
 $('exprJSON').onclick=()=>saveJSON('animatric-expression.json',layer(true))
 orbit.addEventListener('change',draw)
 new ResizeObserver(resize).observe(main)
 resize();focus('Front');load(location.hash==='#sfw'&&meta.baseCount?{...meta.default,show_nipples:0,show_genitals:0}:meta.default)
 function link(){
   if(location.hash==='#sfw'&&meta.baseCount){display('show_nipples',0);display('show_genitals',0);refresh()}
   mode(['#advanced','#cartographer','#traveler','#skeleton','#face','#faces','#anatomy','#alternate','#smooth','#head','#profile','#nape','#rear'].includes(location.hash))
   if(location.hash==='#skeleton'&&meta.jointCount){
     $('showRig').checked=true
     panel(false,true);focus('Front');return
   }
   if(location.hash==='#cartographer'&&meta.faces.Cartographer){
     panel(true);setExpression({});$('loadCartographer').click();$('tabs').scrollIntoView({block:'start'});return
   }
   if(location.hash==='#traveler'&&meta.faces.Traveler){
     panel(true);setExpression({});$('loadTraveler').click();$('tabs').scrollIntoView({block:'start'});return
   }
   if(['#face','#faces'].includes(location.hash)){
     $('compare').checked=location.hash==='#faces'
     if($('compare').checked)display('masculinity',.5)
     panel(true);focus('Head');refresh();$('tabs').scrollIntoView({block:'start'});return
   }
   if(['#frames','#masculine','#midpoint','#anatomy','#alternate','#smooth'].includes(location.hash)){
     panel(false)
     $('compare').checked=location.hash==='#frames'
     if(location.hash==='#smooth'&&!$('smoothBase').hidden)display('male_anatomy',3)
     if(location.hash==='#alternate'){display('male_anatomy',2);display('show_genitals',1)}
     if(location.hash!=='#anatomy')display('masculinity',['#masculine','#alternate','#smooth'].includes(location.hash)?1:.5)
     focus('Front');refresh();return
   }
   const section={'#rear':'Rear','#head':'Head','#profile':'Profile','#nape':'Nape'}[location.hash]
   if(section){focus(section)}
 }
 window.addEventListener('hashchange',link);link()
}
start().catch(e=>$('status').textContent=e.message)
