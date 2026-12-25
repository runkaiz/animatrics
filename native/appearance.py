"""Shared face paint and portable linear vertex colors."""
import bpy
import numpy as np


def rgb(hexcolor):
    c=np.array(list(bytes.fromhex(hexcolor[1:])))/255
    return np.where(c<=.04045,c/12.92,((c+.055)/1.055)**2.4)

def paint(m):
    f=m.original['Face']
    x,y,z=f.T
    height=z.max()-z.min()
    u=(z-z.min())/height
    mask=np.exp(-((np.abs(x)/height-.19)/.083)**2-((u-.275)/.059)**2)
    mask*=np.clip(-y/height*6,0,1)
    return dict(brow=(np.asarray(m.face_info["style"])==5).astype(int).tolist(),
                flush=mask.round(5).tolist(),irisUV=m.face_info['uv'])

def colors(m,name,count,palette):
    clay=palette['finish']=='clay'
    base=rgb('#61afa3' if clay else palette['skin'])
    result=np.tile(base,(count,1))
    if name=='Face' and not clay:
        masks=paint(m)
        style=np.array(m.face_info['style'])
        f=np.asarray(masks['flush'])[:,None]*palette['blushAmount']
        result+=(rgb(palette['blush'])-base)*f
        result[style==1]=rgb(palette['ink'])
        result[np.asarray(masks['brow'],bool)]=rgb(palette['brows'])
        result[style==2]=rgb('#fffcf9')
        result[style==4]=rgb(palette['ink'])
        result[style==6]=rgb(palette['blush'])
        iris=style==3
        result[iris]=rgb(palette['iris'])
    return np.column_stack([np.clip(result,0,1),np.ones(count)]).astype('f')

def iris_material(palette):
    size=128
    y,x=np.mgrid[0:size,0:size]/(size-1)*2-1
    radius=np.hypot(x,y)
    tint=rgb(palette['iris'])[None,None,:]
    pixels=np.clip(.95-.72*y,0,1.65)[:,:,None]*tint
    pixels[(radius>.84)|(np.hypot(x/.32,y/.45)<1)]=rgb(palette['ink'])*.52
    pixels[np.hypot(x+.34,y-.32)<.18]=1
    image=bpy.data.images.new('Animatrics Iris',width=size,height=size,alpha=True)
    rgba=np.ones((size,size,4),dtype='f')
    rgba[:,:,:3]=np.clip(pixels,0,1)
    image.pixels.foreach_set(rgba.ravel())
    image.pack()
    mat=bpy.data.materials.new('Animatrics Iris')
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    texture=nodes.new('ShaderNodeTexImage')
    texture.image=image
    texture.extension='EXTEND'
    shader=nodes.get('Principled BSDF')
    links.new(texture.outputs[0],shader.inputs['Base Color'])
    shader.inputs['Roughness'].default_value=.83
    return mat,image

def apply_iris(m,obj,iris):
    if not iris:return
    obj.data.materials.append(iris)
    uv=obj.data.uv_layers.active
    if not uv:uv=obj.data.uv_layers.new()
    tex=np.array(paint(m)['irisUV']).reshape(-1,2)
    eyes=np.array(m.face_info['style'])==3
    for poly in obj.data.polygons:
        if eyes[poly.vertices[0]]:
            poly.material_index=1
            for i in poly.loop_indices:uv.data[i].uv=tex[obj.data.loops[i].vertex_index]
    obj.data.update()

def assign(obj,values,material):
    layer=obj.data.color_attributes.new(name='AnimatricsPaint',type='FLOAT_COLOR',domain='POINT')
    layer.data.foreach_set('color',values.ravel())
    obj.data.color_attributes.active_color=layer
    obj.data.materials.clear()
    obj.data.materials.append(material)
    obj.data.polygons.foreach_set('material_index',np.zeros(len(obj.data.polygons),np.int32))
    obj.data.update()

def material(cel=False):
    mat=bpy.data.materials.new('Animatrics Skin')
    mat.use_nodes=True
    nodes,links=mat.node_tree.nodes,mat.node_tree.links
    nodes.clear()
    color=nodes.new('ShaderNodeVertexColor')
    color.layer_name='AnimatricsPaint'
    out=nodes.new('ShaderNodeOutputMaterial')
    if cel:
        normal=nodes.new('ShaderNodeNewGeometry')
        dot=nodes.new('ShaderNodeVectorMath')
        dot.operation='DOT_PRODUCT'
        dot.inputs[1].default_value=(-.36,-.55,.75)
        links.new(normal.outputs['Normal'],dot.inputs[0])
        ramp=nodes.new('ShaderNodeValToRGB')
        ramp.color_ramp.interpolation='CONSTANT'
        ramp.color_ramp.elements[0].color=(.69,.55,.56,1)
        ramp.color_ramp.elements[1].position=.12
        links.new(dot.outputs['Value'],ramp.inputs[0])
        mix=nodes.new('ShaderNodeMixRGB')
        mix.blend_type='MULTIPLY'
        mix.inputs[0].default_value=1
        links.new(color.outputs[0],mix.inputs[1]);links.new(ramp.outputs[0],mix.inputs[2])
        shader=nodes.new('ShaderNodeEmission')
        links.new(mix.outputs[0],shader.inputs[0])
    else:
        shader=nodes.new('ShaderNodeBsdfPrincipled')
        shader.inputs['Roughness'].default_value=.85
        links.new(color.outputs[0],shader.inputs['Base Color'])
    links.new(shader.outputs[0],out.inputs['Surface'])
    for i,node in enumerate(nodes):node.location=(i*210,0)
    out.location=(len(nodes)*210,0)
    return mat
