// Renderer-free adapter. Pass the application's own THREE module and GLTFLoader.
export async function loadFigure(THREE,loader,manifestURL){
  const url=new URL(manifestURL,location.href)
  const local=file=>{
    const result=new URL(file,url)
    if(result.origin!==location.origin)throw Error('Expected same-origin figure')
    return result.href
  }
  const response=await fetch(local(url.href))
  if(!response.ok)throw Error('Rig request failed '+response.status)
  const rig=await response.json()
  if(rig.version!==1)throw Error('Unsupported Animatrics rig')
  const asset=await loader.loadAsync(local(rig.mesh))
  const mesh=asset.scene.getObjectByName('Character')
  if(!mesh?.isSkinnedMesh||!rig.bones.every(({name},i)=>mesh.skeleton.bones[i]?.name===name)){
    throw Error('Skeleton does not match the manifest')
  }
  mesh.frustumCulled=false
  return {model:asset.scene,mesh,clips:asset.animations,rig,paintURL:local(rig.paint)}
}

export function repaint(THREE,figure,slot,hex){
  const {mesh,rig}=figure
  const index=rig.paintSlots.indexOf(slot)
  if(index<0)throw Error('Unknown paint slot '+slot)
  const rgb=new THREE.Color(hex)
  const {color,uv}=mesh.geometry.attributes
  for(let i=0;i<color.count;i++){
    if(Math.floor(uv.getX(i)*16)===index)color.setXYZ(i,rgb.r,rgb.g,rgb.b)
  }
  color.needsUpdate=true
}

export function disposeFigure({mesh}){
  mesh.geometry.dispose()
  mesh.material.dispose()
  mesh.skeleton.dispose()
}
