// Original clothed trial geometry, expressed in meters. No external character data.
import * as T from 'three'
import {bob} from '../native/bob.mjs'

export const presets={
  traveler:{height:170,heads:5.75,build:0,legs:0,reach:0,waist:0,eyeSize:0,eyeTilt:0,faceWidth:0,hair:'bob',
    skin:'#ffdbbe',hairColor:'#77472f',eyes:'#884528',coat:'#304877',pants:'#65574e',leather:'#6c3c30',trim:'#ffda89'},
  cartographer:{height:181,heads:6,build:.34,legs:.3,reach:.18,waist:.26,eyeSize:-.25,eyeTilt:.6,faceWidth:.24,hair:'knot',
    skin:'#df9d74',hairColor:'#393654',eyes:'#158b85',coat:'#156462',pants:'#303749',leather:'#3f2b35',trim:'#f8c16e'}
}
export const ranges={height:[145,205,1],heads:[5.5,6,.05],build:[-1,1,.05],waist:[-1,1,.05],legs:[-1,1,.05],reach:[-1,1,.05],faceWidth:[-1,1,.05],eyeSize:[-1,1,.05],eyeTilt:[-1,1,.05]}
export function settings(input={}){
  if(!input||typeof input!=='object'||Array.isArray(input))throw Error('Expected a settings object')
  for(const [k,v] of Object.entries(input)){
    if(!Object.hasOwn(presets.traveler,k))throw Error('Unknown setting '+k)
    if(Object.hasOwn(ranges,k)){
      const [min,max]=ranges[k]
      if(!Number.isFinite(v)||v<min||v>max)throw Error(k+' must be in ['+min+', '+max+']')
    }else if(k==='hair'){
      if(!['bob','knot','none'].includes(v))throw Error('Unknown hairstyle')
    }else if(typeof v!=='string'||!/^#[0-9a-f]{6}$/i.test(v))throw Error('Expected hex color for '+k)
  }
  return {...presets.traveler,...input}
}

export function createCharacter(input={}){
 const c=settings(input)
 const height=c.height/100,scale=height/1.7,unit=height/c.heads
 const chin=height-unit,shoulder=chin-.093*scale
 const pelvis=height*(.517+.025*c.legs),knee=pelvis*.525
 const width=scale*(1+.135*c.build),hip=.092*width,arm=.166*width
 const reach=.516*scale*(1+.095*c.reach),elbow=arm+.52*reach,hand=arm+reach
 const bones=[],ids=new Map(),rest={}
 function joint(name,parent,x,y,z=0){
   const b=new T.Bone()
   b.name=name;rest[name]=new T.Vector3(x,y,z)
   b.position.copy(rest[name])
   if(parent){b.position.sub(rest[parent]);bones[ids.get(parent)].add(b)}
   ids.set(name,bones.length);bones.push(b)
 }
 joint('Root',null,0,0)
 joint('Hips','Root',0,pelvis)
 const level=t=>T.MathUtils.lerp(pelvis,shoulder,t)
 joint('Spine','Hips',0,level(.23))
 joint('Chest','Spine',0,level(.52))
 joint('UpperChest','Chest',0,level(.78))
 joint('Neck','UpperChest',0,shoulder+.03*scale)
 joint('Head','Neck',0,chin+.038*scale)
 const positions=[],colors=[],joints=[],weights=[],indices=[],uv=[]
 // Fixed palette slots survive customization, even when colors are identical.
 const palette={skin:c.skin,coat:c.coat,pants:c.pants,leather:c.leather,trim:c.trim,eyes:c.eyes,
   ink:'#281c29',white:'#fffaf5',pupil:'#211924',glint:'#ffffff',nose:'#d4856d',mouth:'#643644',
   hairDark:c.hairColor,hair:c.hairColor,hairLight:c.hairColor}
 for(const [role,factor] of [['hairDark',.81],['hairLight',1.19]]){
   palette[role]='#'+new T.Color(c.hairColor).multiplyScalar(factor).getHexString()
 }
 const slots=Object.keys(palette)
 function add(geo,color,bind){
   const pos=geo.attributes.position,base=positions.length/3
   const slot=slots.indexOf(color)
   if(slot<0)throw Error('Unknown palette slot '+color)
   const rgb=new T.Color(palette[color])
   for(let i=0;i<pos.count;i++){
     const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i)
     positions.push(x,y,z)
     colors.push(rgb.r,rgb.g,rgb.b);uv.push((slot+.5)/16,.5)
     const [a,b=a,t=0]=typeof bind==='string'?[bind]:bind(x,y,z)
     if(!ids.has(a)||!ids.has(b))throw Error('Unknown joint '+a+' / '+b)
     joints.push(ids.get(a),ids.get(b),0,0);weights.push(1-t,t,0,0)
   }
   for(const i of geo.index.array)indices.push(base+i)
   geo.dispose()
 }
 function oval(color,bind,x,y,z,w,h,d,n=18){
   add(new T.SphereGeometry(1,n,12).scale(w,h,d).translate(x,y,z),color,bind)
 }
 // Each section is [height, lateral center, depth center, half width, half depth].
 function loft(color,bind,rows,n=24,across=0){
   const p=[],f=[]
   for(const [y,x,z,w,d] of rows){
     for(let i=0;i<n;i++){
       const a=i*2*Math.PI/n,u=x+w*Math.sin(a)
       p.push(...(across?[across*y,shoulder+u,z+d*Math.cos(a)]:[u,y,z+d*Math.cos(a)]))
       const k=p.length/3-1,j=i?k-1:k+n-1
       if(k>=n)f.push(j-n,k-n,k,j-n,k,j)
     }
   }
   for(let i=1,j=p.length/3-n;i<n-1;i++)f.push(0,i+1,i,j,j+i,j+i+1)
   if(across===1)f.reverse()
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(f)
   add(g,color,bind)
 }
 const mix=(v,at,r)=>T.MathUtils.smoothstep(v,at-r,at+r)
 const spine=(_,y)=>y<level(.36)?['Hips','Spine',mix(y,level(.2),.092*scale)]:
   y<level(.65)?['Spine','Chest',mix(y,level(.5),.064*scale)]:['Chest','UpperChest',mix(y,level(.8),.06*scale)]
 const waist=(.124+.019*c.waist+.015*c.build)*scale
 loft('coat',spine,[
  [pelvis-.081*scale,0,0,.205*width,.157*scale],
  [pelvis,0,0,.18*width,.12*scale],[level(.19),0,0,.15*width,.105*scale],
  [level(.33),0,0,waist,.087*scale],[level(.44),0,0,waist+.007*scale,.096*scale],
  [level(.68),0,.009*scale,.166*width,.119*scale],[level(.83),0,.007*scale,.179*width,.115*scale],
  [level(.96),0,0,.19*width,.09*scale],[shoulder+.038*scale,0,0,.161*width,.08*scale],
  [shoulder+.061*scale,0,0,.062*scale,.068*scale]],32)
 const band=(color,b,y,w,d,h,x=0)=>loft(color,b,[[y-h/2,x,0,w,d],[y+h/2,x,0,w,d]])
 band('leather',spine,level(.32),waist+.01*scale,.096*scale,.044*scale)
 band('trim','Hips',pelvis-.064*scale,.207*width,.155*scale,.008*scale)
 oval('trim',spine,0,level(.32),.097*scale,.026*scale,.022*scale,.009*scale)
 oval('eyes',spine,0,level(.32),.104*scale,.012*scale,.013*scale,.005*scale)
 band('skin','Neck',shoulder+.07*scale,.049*scale,.049*scale,.14*scale)
 band('coat','UpperChest',shoulder+.055*scale,.07*scale,.075*scale,.06*scale)
 band('trim','UpperChest',shoulder+.078*scale,.071*scale,.076*scale,.006*scale)
 for(const t of [.64,.75,.86,.96])oval('trim',spine,0,level(t),(.136-Math.max(t-.8,0)*.265)*scale,.008*scale,.008*scale,.007*scale,12)
 for(const side of [1,-1]){
   const s=side>0?'Left':'Right'
   const X=hip*side
   joint(s+'UpperLeg','Hips',X,pelvis)
   joint(s+'LowerLeg',s+'UpperLeg',X,knee,.014*scale)
   joint(s+'Foot',s+'LowerLeg',X,.093*scale)
   joint(s+'Toes',s+'Foot',X,.042*scale,.121*scale)
   joint(s+'Shoulder','UpperChest',side*.052*width,shoulder)
   joint(s+'UpperArm',s+'Shoulder',side*arm,shoulder)
   joint(s+'LowerArm',s+'UpperArm',side*elbow,shoulder)
   joint(s+'Hand',s+'LowerArm',side*hand,shoulder)
   const leg=(_,y)=>[s+'LowerLeg',s+'UpperLeg',mix(y,knee,.075*scale)]
   loft('pants',leg,[[knee*.62,X,0,.056*width,.06*scale],[knee-.055*scale,X,0,.056*width,.06*scale],
    [knee,X,.012*scale,.055*width,.058*scale],[knee+.056*scale,X,.009*scale,.066*width,.073*scale],
    [pelvis-.17*scale,X,0,.084*width,.09*scale],[pelvis-.058*scale,X,0,.087*width,.096*scale]])
   const boot=(_,y)=>[s+'Foot',s+'LowerLeg',mix(y,.093*scale,.04*scale)]
   loft('leather',boot,[[.05*scale,X,.033*scale,.055*width,.083*scale],[.116*scale,X,0,.044*width,.055*scale],
    [knee*.56,X,0,.061*width,.069*scale],[knee*.82,X,.005*scale,.065*width,.07*scale]])
   band('trim',s+'LowerLeg',knee*.79,.067*width,.077*scale,.012*scale,X)
   const foot=(_,y,z)=>[s+'Foot',s+'Toes',mix(z,.13*scale,.05*scale)]
   loft('leather',foot,[[0,X,.068*scale,.06*width,.139*scale],[.024*scale,X,.068*scale,.061*width,.14*scale],
    [.061*scale,X,.064*scale,.06*width,.137*scale],[.1*scale,X,.009*scale,.045*width,.07*scale]])
   const sleeve=x=>Math.abs(x)<arm+.074*scale?[s+'Shoulder',s+'UpperArm',mix(Math.abs(x),arm,.069*scale)]:
    [s+'UpperArm',s+'LowerArm',mix(Math.abs(x),elbow,.073*scale)]
   oval('coat',s+'UpperArm',arm*side,shoulder,0,.067*width,.066*width,.068*width)
   loft('coat',sleeve,[[arm-.044*width,0,0,.055*width,.069*width],[arm+.03*width,0,0,.068*width,.068*width],
    [arm+.12*scale,0,0,.06*width,.057*width],[elbow-.04*scale,0,0,.047*width,.048*width],
    [elbow,0,0,.045*width,.045*width],[elbow+.06*scale,0,0,.051*width,.048*width],
    [hand,0,0,.036*width,.037*width]],20,side)
   for(const [at,radius,length,color] of [[hand-.04*scale,.045,.09,'leather'],[hand-.078*scale,.047,.009,'trim'],[hand-.006*scale,.046,.008,'trim']]){
     loft(color,sleeve,[-1,1].map(k=>[at+k*length*scale/2,0,0,radius*width,radius*width]),20,side)
   }
   oval('skin',s+'Hand',side*(hand+.043*scale),shoulder,0,.061*scale,.022*scale,.044*scale)
   for(const [i,finger] of ['Thumb','Index','Middle','Ring','Little'].entries()){
     const start=i===0?.036:.078,dz=i===0?.032:(2.5-i)*.019
     const segment=[.022,.025,.028,.026,.021][i]
     let parent=s+'Hand'
     for(const [j,jointName] of ['Proximal','Intermediate','Distal'].entries()){
       const id=s+finger+jointName
       const at=t=>new T.Vector3(side*(hand+(start+segment*t*(i===0?.73:1))*scale),shoulder-.006*scale,(dz+(i===0?.015*t:0))*scale)
       const a=at(j),end=at(j+1),mid=at(j+.5)
       joint(id,parent,...a);parent=id
       const g=new T.SphereGeometry(1,8,6).scale(.009*scale,a.distanceTo(end)*.71,.009*scale)
       g.applyQuaternion(new T.Quaternion().setFromUnitVectors(new T.Vector3(0,1,0),end.sub(a).normalize()))
       add(g.translate(...mid),'skin',id)
     }
   }
 }
 const u=unit/220,wide=1+.08*c.faceWidth
 const toHead=(x,y,z)=>new T.Vector3(x*u*wide,chin+y*u,z*u)
 const profile=y=>Math.sqrt(Math.max(0,1-((y-110)/110)**2))
 const lateral=y=>78*profile(y)*(1-.26*Math.max(0,1-y/96))
 const front=(x,y)=>-9+79*profile(y)*Math.sqrt(Math.max(0,1-(x/lateral(y))**2))+44*Math.max(0,1-y/110)
 // Rings give the lower face a tapered chin and a flat frontal plane.
 const rows=[]
 for(let i=0;i<=40;i++){
   const y=110*(1-Math.cos(i*Math.PI/40)),z=-9+44*Math.max(0,1-y/110)
   rows.push([chin+y*u,0,z*u,Math.max(.001,lateral(y))*wide*u,Math.max(.001,79*profile(y))*u])
 }
 loft('skin','Head',rows,48)
 const lidStart=positions.length/3
 const ink='ink'
 const size=1+.2*c.eyeSize
 const eyeY=86
 function patch(color,bind,x,y,w,h,z,tilt=0,curve=0){
   const p=[],f=[]
   function vertex(dx,dy){
     const a=x+dx,b=y+dy+tilt*dx+curve*(dx/w)**2
     p.push(...toHead(a,b,front(a,b)+z))
   }
   vertex(0,0)
   for(let i=0;i<32;i++){
     const angle=i*Math.PI/16
     vertex(w*Math.cos(angle),h*Math.sin(angle))
     f.push(0,i+1,(i+1)%32+1)
   }
   const g=new T.BufferGeometry()
   g.setAttribute('position',new T.Float32BufferAttribute(p,3));g.setIndex(f)
   add(g,color,bind)
 }
 for(const side of [-1,1]){
   const x=side*33,tilt=c.eyeTilt*.19*side
   const eye=(side>0?'Left':'Right')+'Eye'
   joint(eye,'Head',...toHead(x,eyeY,front(x,eyeY)-8))
   patch(ink,'Head',x,eyeY+1,20*size,13*size,2,tilt)
   patch('white','Head',x,eyeY,18*size,11.5*size,3,tilt)
   patch(ink,eye,x,eyeY,9*size,11.7*size,4)
   patch('eyes',eye,x,eyeY-1,8.4*size,10.1*size,5)
   patch('pupil',eye,x,eyeY+.8,4*size,6.3*size,6)
   patch('glint',eye,x-3.6*size,eyeY+4*size,2.1*size,2.8*size,7)
 }
 const lidEnd=positions.length/3
 for(const side of [-1,1]){
   patch(ink,'Head',side*34,110,17,1.5,.95,side*(.01+.13*c.eyeTilt),-4)
   oval('skin','Head',...toHead(side*72,79,1),12*u,20*u,10*u)
 }
 patch('nose','Head',0,65,2.5,2.8,1)
 const mouthStart=positions.length/3
 patch('mouth','Head',0,42,13,.86,1.8,0,1.2)
 const mouthEnd=positions.length/3
 if(c.hair!=='none'){
   const knot=c.hair==='knot'
   for(const {geo,shade} of bob(knot,true)){
     const tint=['hairDark','hair','hairLight','trim'][shade+1]
     const v=geo.attributes.position
     for(let i=0;i<v.count;i++){
       const extra=knot?1.07:1
       v.setXYZ(i,...toHead(v.getX(i)*1.02,86+(v.getY(i)+3)*extra+Math.max(0,-v.getY(i)-92)*.43,v.getZ(i)*extra))
     }
     add(geo,tint,'Head')
   }
 }
 const g=new T.BufferGeometry()
 g.setIndex(indices)
 g.setAttribute('position',new T.Float32BufferAttribute(positions,3))
 g.setAttribute('uv',new T.Float32BufferAttribute(uv,2))
 g.setAttribute('color',new T.Float32BufferAttribute(colors,3))
 g.setAttribute('skinIndex',new T.Uint16BufferAttribute(joints,4))
 g.setAttribute('skinWeight',new T.Float32BufferAttribute(weights,4))
 g.computeVertexNormals()
 // Give collapsed hair tips a finite unit normal for portable export.
 const normal=g.attributes.normal
 for(let i=0;i<normal.count;i++){
   if(Math.hypot(normal.getX(i),normal.getY(i),normal.getZ(i))<.5)normal.setXYZ(i,0,1,0)
 }
 const blink=new T.Float32BufferAttribute(new Float32Array(positions.length),3)
 blink.name='Blink'
 for(let i=lidStart;i<lidEnd;i++){
   const target=chin+u*(eyeY-3+2*((Math.abs(positions[i*3])/u/wide-33)/18)**2)
   blink.setY(i,.94*(target-positions[i*3+1]))
 }
 const smile=new T.Float32BufferAttribute(new Float32Array(positions.length),3)
 smile.name='Smile'
 for(let i=mouthStart;i<mouthEnd;i++)smile.setY(i,4*u*(positions[i*3]/(13*u*wide))**2)
 g.morphTargetsRelative=true
 g.morphAttributes.position=[blink,smile]
 const mesh=new T.SkinnedMesh(g,new T.MeshStandardMaterial({vertexColors:true,side:T.DoubleSide,roughness:.84}))
 mesh.name='Character'
 const model=new T.Group()
 model.name='Animatrics'
 model.add(bones[0],mesh)
 model.updateMatrixWorld(true)
 mesh.bind(new T.Skeleton(bones))
 mesh.frustumCulled=false
 const clips=createClips()
 return {model,mesh,clips,settings:c,palette}
}

// Rotation tracks only so clips remain usable across proportion changes.
export function createClips(){
 const clip=(name,duration,walking)=>{
   const times=[],samples={}
   for(let i=0;i<=32;i++){
     const t=i/32,a=2*Math.PI*t
     times.push(t*duration)
     const pose=(joint,x,y,z)=>{
       const track=samples[joint]??=[]
       track.push(...new T.Quaternion().setFromEuler(new T.Euler(x,y,z)))
     }
     const stride=walking?Math.sin(a):0
     pose('Hips',0,.055*stride,.017*stride)
     pose('Chest',.025*Math.sin(a),-.09*stride,0)
     pose('Head',.025*Math.cos(a),.045*Math.sin(a),0)
     for(const side of [1,-1]){
       const prefix=side>0?'Left':'Right'
       const swing=stride*side,knee=walking ? .54*Math.max(0,side*Math.cos(a))**2:0
       pose(prefix+'UpperLeg',-.37*swing-.45*knee,0,0)
       pose(prefix+'LowerLeg',knee,0,0)
       pose(prefix+'Foot',.37*swing-.75*knee,0,0)
       pose(prefix+'UpperArm',.30*swing,0,-side*(1.32+.02*Math.sin(a)))
       pose(prefix+'LowerArm',-.21+.09*swing,0,0)
     }
   }
   return new T.AnimationClip(name,duration,Object.entries(samples).map(([bone,frames])=>new T.QuaternionKeyframeTrack(bone+'.quaternion',times,frames)))
 }
 return [clip('Idle',3,false),clip('Walk',1,true)]
}
