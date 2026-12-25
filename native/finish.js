import * as T from 'three'

// The face uses softer shadow thresholds than the rest of the head.
// Match the scalp at the join, then fade back over three face edge loops.
function rimWeights(geometry,seams){
 const weights=new Float32Array(geometry.attributes.position.count)
 for(const [,name,j] of seams)if(name==='Face')weights[j]=1
 const ix=geometry.index.array
 for(let step=1;step<=2;step++){
   const prior=weights.slice()
   for(let i=0;i<ix.length;i+=3){
     const a=ix[i],b=ix[i+1],c=ix[i+2]
     if(!prior[a]&&!prior[b]&&!prior[c])continue
     for(const v of [a,b,c])if(!weights[v])weights[v]=1-step/3
   }
 }
 return new T.BufferAttribute(weights,1)
}

// Per-vertex cheek masks follow the expression and identity warps.
export function createFinish(meta,parts,endpoints,clay,draw){
 const $=id=>document.getElementById(id)
 const appearance={...meta.appearance}
 const color=k=>new T.Color(appearance[k])
 const uniforms=Object.fromEntries(['skin','iris','blush','brows','ink'].map(k=>[k,{value:color(k)}]))
 uniforms.amount={value:appearance.blushAmount}
 uniforms.line={value:appearance.outline}
 const shader=(code,attributes='')=>new T.ShaderMaterial({
   side:T.DoubleSide,uniforms,
   vertexShader:`varying vec3 N; varying vec2 tex; varying float mask,joinWeight;
     ${attributes}
     void main(){N=normalize(normalMatrix*normal); tex=uv;
       mask=${attributes?'flush':'0.'};
       joinWeight=${attributes?'rim':'1.'};
       gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.);
     }`,
   fragmentShader:`varying vec3 N; varying vec2 tex; varying float mask,joinWeight;
     uniform vec3 skin,iris,blush,ink,brows;
     uniform float amount,line;
     void main(){
       vec3 n=normalize(N);
       vec3 c=skin;
       ${code}
       gl_FragColor=vec4(c,1.);
       #include <colorspace_fragment>
     }`
 })
 const light=`
   float diffuse=dot(n,normalize(vec3(-.4,.69,.73)));
   float threshold=mix(-.19,.08,smoothstep(0.,1.,joinWeight));
   float sun=smoothstep(threshold,threshold+.05,diffuse);
   c*=mix(vec3(.69,.55,.56),vec3(1.),sun);
   float edge=1.-smoothstep(.0,.04+.19*line,abs(n.z));
   c=mix(c,ink,edge*line);
 `
 const body=shader(light)
 const skin=shader('c=mix(skin,blush,mask*amount);'+light,'attribute float flush,rim;')
 const eye=shader(`
   vec2 d=tex*2.-1.;
   c=iris*clamp(.95-.72*d.y,0.,1.65);
   if(length(d)>.84||length(d/vec2(.32,.45))<1.)c=ink*.52;
   if(length(d+vec2(.34,-.32))<.18)c=vec3(1.);
 `)
 const painted=[skin,shader('c=ink;'),shader('c=vec3(.99,.977,.962);'),eye,shader('c=mix(ink,blush,.17);'),shader('c=brows;')]
 // Interior paint is attached to the moving mesh, including the tongue
 // and teeth. Keep it independent of the skin and eye color controls.
 const mouth=new T.MeshBasicMaterial({vertexColors:true,side:T.DoubleSide})
 painted.push(mouth)
 const faceClay=[...clay,clay[1],mouth]
 const rim=rimWeights(parts.Face.geometry,meta.seams)
 for(const ref of [parts,...endpoints]){
   const g=ref.Face.geometry
   g.setAttribute('rim',rim)
   g.setAttribute('color',new T.Float32BufferAttribute(meta.paint.mouth,3))
   g.setAttribute('flush',new T.Float32BufferAttribute(meta.paint.flush,1))

   for(const k of ['Body','Scalp','HumanEars'])ref[k].userData.clay=ref[k].material
 }
 function apply(){
   const cel=appearance.finish==='cel'
   for(const k of ['skin','iris','brows','blush','ink'])uniforms[k].value.set(appearance[k])
   uniforms.amount.value=appearance.blushAmount
   uniforms.line.value=appearance.outline
   for(const ref of [parts,...endpoints]){
     for(const k of ['Body','Scalp','HumanEars'])ref[k].material=cel?body:ref[k].userData.clay
     const list=cel?painted:faceClay
     const uv=ref.Face.geometry.attributes.uv
     uv.array.set(cel?meta.paint.irisUV:meta.face.uv)
     uv.needsUpdate=true
     ref.Face.material=$('ink').checked?list:list.map(mat=>mat===mouth?mouth:list[0])
     for(const mat of [...list,...Object.values(ref).flatMap(m=>m.material)])mat.wireframe=$('wire').checked
   }
   $('finish').value=appearance.finish
   for(const key of Object.keys(appearance))$('paint-'+key)?.parentElement.toggleAttribute('hidden',!cel)
   draw()
 }
 for(const [key,label] of Object.entries({skin:'Skin',iris:'Iris',brows:'Brows',ink:'Lashes',blush:'Blush',blushAmount:'Blush strength',outline:'Contour'})){
   const row=document.createElement('label')
   row.textContent=label
   const input=document.createElement('input')
   input.id='paint-'+key
   if(typeof appearance[key]==='number')Object.assign(input,{type:'range',min:0,max:1,step:.01})
   else input.type='color'
   input.value=appearance[key]
   input.oninput=()=>{
     appearance[key]=input.type==='range'?Number(input.value):input.value
     apply()
   }
   row.append(input);$('paints').append(row)
 }
 $('finish').onchange=()=>{appearance.finish=$('finish').value;apply()}
 $('ink').onchange=apply
 function load(values){
   Object.assign(appearance,values)
   for(const k of Object.keys(appearance))if($('paint-'+k))$('paint-'+k).value=appearance[k]
   apply()
 }
 apply()
 return {appearance,apply,load}
}
