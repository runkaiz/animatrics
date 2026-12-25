import * as T from 'three'

// A separate shell and tapered locks in the portrait's landmark coordinates.
// Input points are lateral offset, height from the page top, forward depth.
export function bob(cartographer=false,compact=false){
 const pieces=[]
 function surface(name,rows,sides,point,shade){
   if(compact){rows=Math.ceil(rows*0.5);sides=Math.max(8,Math.ceil(sides*0.5))}
   const vertices=[],faces=[],flow=[]
   for(let i=0;i<=rows;i++){
     for(let j=0;j<sides;j++){
       const [x,y,z]=point(i/rows,j*2*Math.PI/sides)
       vertices.push(x,190-y,z)
       flow.push(i/rows,Math.cos(j*2*Math.PI/sides))
       if(!i)continue
       const a=(i-1)*sides+j,b=(i-1)*sides+(j+1)%sides
       faces.push(a,b,b+sides,a,b+sides,a+sides)
     }
   }
   const geo=new T.BufferGeometry()
   geo.setAttribute('position',new T.Float32BufferAttribute(vertices,3))
   geo.setAttribute('flow',new T.Float32BufferAttribute(flow,2))
   geo.setIndex(faces.reverse());geo.computeVertexNormals()
   pieces.push({name,geo,shade})
 }
 const ease=t=>t*t*(3-2*t)
 const ramp=t=>ease(Math.min(1,Math.max(0,t)))
 if(cartographer){
   surface('Swept cap',58,128,(t,a)=>{
     const side=Math.sin(a),front=Math.cos(a)
     const edge=125-13*side+13*side*side+115*ramp((.81-front)/.87)
     const y=55.5+(edge-55.5)*t
     const radius=Math.sqrt(1-Math.pow(Math.min(0,(y-156)/101),2))
     const back=ramp((y-155)/104)
     return [side*radius*(95-19*back),y,-13+front*radius*(104-30*back)]
   },0)
   for(const s of [-1,1]){
     const add=(name,p,...opts)=>lock(name+s,p.map(([x,y,z])=>[s*x,y,z]),...opts)
     add('Nape',[[67,113,-31],[84,155,-49],[79,205,-50],[61,246,-38],[39,264,-26]],[.3,14,12,9,.1],1.35,-1)
     add('Feather',[[73,146,-46],[80,196,-58],[82,222,-51],[93,235,-36]],[.3,10,6,.1],1,-1)
     add('Sideburn',[[48,88,56],[71,124,63],[76,162,56],[71,198,44],[62,227,39]],[.3,13,10,6,.1],1.1,0)
     add('Temple sweep',[[49,92,68],[76,119,57],[89,148,30],[87,166,6],[73,179,-24]],[.4,12,10,6,.1],1.1,1)
   }
   lock('Heavy fringe',[[42,82,61],[15,90,81],[-15,114,89],[-46,140,86],[-68,151,71],[-88,151,55]],[3,21,23,19,11,.1],.52,0)
   lock('Crossing fringe',[[35,80,57],[10,108,89],[-10,136,90],[-39,158,84],[-63,162,75]],[.25,14,11,6,.1],.6,1)
   lock('Forelock',[[30,97,77],[21,120,86],[7,142,88],[-14,154,83]],[.2,7,5,.1],.55,0)
   lock('Right fringe',[[31,74,40],[45,104,67],[64,130,61],[79,141,49],[90,151,19]],[1,13,11,7,.12],.71,0)
   lock('Loose lock',[[-56,99,58],[-78,137,60],[-88,183,47],[-86,220,43],[-70,249,53],[-73,267,54]],[.2,13,14,10,4,.1],1,0)
   lock('Fine lock',[[-65,120,68],[-86,164,61],[-92,203,53],[-88,234,59],[-80,251,57]],[.15,2,1.6,1,.1],1,-1)
   // Off-center tied knot and overlaid wrapped strands.
   surface('Knot',32,64,(t,a)=>{
     const r=Math.sin(t*Math.PI)
     return [59+39*Math.cos(a)*r,84-43*Math.cos(t*Math.PI),-78+40*Math.sin(a)*r]
   },-1)
   for(let i=0;i<3;i++){
     const z=-73-i*10
     lock('Twist '+i,[[25,80,z],[43+i*4,54,z],[71,55+i*3,z],[95,69+i*5,z],[84,109,z]],[1,7,8,7,.2],1,i-1)
   }
   for(const i of [0,1]){
     lock('Brass pin '+i,[[61,151+i*6,68],[73,139+i*7,79],[85,128+i*8,60]],[.7,2.2,1.1],1,2)
   }
   return pieces
 }
 surface('Bob shell',54,128,(t,a)=>{
   const side=Math.sin(a),front=Math.cos(a)
   const edge=106+12*side+18*side*side+(180-20*side)*ramp((.72-front)/.37)
   const y=42.2+(edge-42.2)*t
   const radius=Math.sqrt(1-Math.pow(Math.min(0,(y-167)/125),2))
   const curl=ramp((y-232)/68)
   const w=radius*(99+10*ramp((y-138)/93)-34*curl)
   const d=radius*(112-12*curl)
   return [w*side,y,-10+front*d-14*curl]
 },0)
 function lock(name,points,widths,depth,shade=0){
   const path=new T.CatmullRomCurve3(points.map(p=>new T.Vector3(...p)))
   const widthsPath=new T.CatmullRomCurve3(widths.map((w,i)=>new T.Vector3(i,w,0)),false,'catmullrom')
   surface(name,36,16,(t,a)=>{
     const c=path.getPoint(t),v=path.getTangent(t)
     const normal=new T.Vector3(-v.y,v.x,0).normalize()
     // Prevent cubic overshoot and ease the final taper into a fine point.
     const w=Math.max(.08,widthsPath.getPoint(t).y)*(1-.24*ramp((t-.7)/.3))
     const binormal=new T.Vector3().crossVectors(v,normal).normalize()
     return c.addScaledVector(normal,w*Math.cos(a)).addScaledVector(binormal,w*depth*Math.sin(a)).toArray()
   },shade)
 }
 for(const s of [-1,1]){
   const add=(name,p,...opts)=>lock(name+s,p.map(([x,y,z])=>[s*x,y,z]),...opts)
   add('Flyaway',[[81,110,42],[104,160,39],[114,206,29],[120,250,24],[105,282,26],[74,294,20]],[.18,2.1,1.2,1.35,.9,.1],.84,0)
   add('Lower curl',[[82,186,0],[91,239,7],[62,290,18],[58,320,35],[78,342,54],[102,340,62]],[1,22,12,7,4,.16],1.2,-1)
   add('Outer layer',[[52,65,17],[87,119,29],[100,185,27],[103,246,18],[85,279,23],[46,289,23]],[.3,10,12,15,10,.18],1.45,-1)
   add('Framing lock',[[32,58,43],[65,104,68],[77,154,62],[78,218,43],[66,253,26],[49,269,43]],[.3,12,17,15,11,.14],1.05,0)
   add('Side sweep',[[78,105,38],[94,166,43],[96,224,47],[78,263,47],[44,278,52]],[.3,13,14,13,.14],1.28,0)
   add('Cheek curl',[[97,184,42],[92,227,49],[77,251,58],[57,258,63],[38,251,68]],[.3,13,11,6,.12],1,1)
   add('Temple',[[25,52,30],[59,83,76],[74,129,73],[76,192,53],[71,232,32],[59,250,31]],[.35,10,14,10,5,.12],.83,0)
 }
 lock('Fine fringe',[[-19,69,74],[-16,96,103],[-8,121,107],[11,140,98]],[.18,2,1.6,.12],.7,-1)
 lock('Fine fringe right',[[16,70,72],[28,99,102],[38,131,101],[56,157,86]],[.15,1.8,1.4,.1],.7,-1)
 lock('Part', [[-13,45,15],[-44,68,61],[-64,111,81],[-68,161,75],[-62,193,68]],[.25,15,14,7,.12],.65,0)
 lock('Fringe A',[[-29,62,54],[-36,81,82],[-36,104,93],[-27,123,93],[-15,131,91]],[.2,9,9,4,.12],.62,1)
 lock('Fringe B',[[-20,52,35],[-25,77,82],[-19,111,100],[-8,129,101],[3,136,96]],[.3,14,12,6,.15],.54,0)
 lock('Fringe C',[[-8,49,29],[-10,77,83],[-1,111,100],[12,132,101],[23,143,94]],[.25,16,16,7,.1],.52,0)
 lock('Fringe D',[[5,48,27],[10,76,83],[21,110,100],[36,139,94],[46,155,89]],[.3,16,15,9,.13],.53,1)
 lock('Fringe E',[[13,48,25],[29,72,77],[44,104,93],[52,140,85],[64,169,79]],[.2,15,17,11,.14],.58,0)
 return pieces
}
