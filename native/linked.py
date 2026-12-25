"""Art-directed offsets. Each pair is the change at -1 and +1 respectively."""
import bpy

def control(label,left,right,**changes):
    return dict(label=label,left=left,right=right,changes=changes)

LINKS={
    'build':control('Build','Slender','Broad',
        shoulder_width=(-10,17),shoulder_span=(-.25,.36),ribs=(-.46,.52),
        waist=(-.39,.43),waist_fill=(0,1),pelvis_width=(-5,8),hip=(-.18,.21),neck=(-.2,.28)),
    'muscularity':control('Muscularity','Light','Athletic',
        definition=(-.32,.66),upper_arm=(-.34,.54),forearm=(-.32,.46),
        deltoid=(-.22,.49),fitness=(0,.4),tone=(0,.25),abs=(0,.34),
        thigh_taper=(.24,-.28),calf_taper=(.18,-.2),calf=(0,.18)),
    'softness':control('Softness','Lean','Full',
        volume=(0,.28),abdomen=(0,.48),waist_depth=(-.32,.26),
        glutes=(0,.28),seat_width=(-.21,.13),hip=(-.12,.13),thighs=(0,.29),
        thigh_taper=(.24,0),cheeks=(-.18,.25),definition=(.12,-.22)),
    'proportions':control('Proportions','Long torso','Long legs',
        leg_length=(-6,6),torso_length=(8,-8),arm_reach=(-4,5),
        hand_size=(-4,4),foot_size=(-4,5)),
    'facial_structure':control('Facial structure','Rounded','Angular',
        jaw=(-.36,.46),chin=(-.29,.42),chin_depth=(-.14,.29),cheeks=(.46,-.4),
        eye_height=(.24,-.29),eye_tilt=(-.22,.30),
        brow_angle=(-.33,.42),brow_height=(.22,-.21),bridge=(-.28,.31)),
    'styling':control('Styling','Elongated','Exaggerated',
        heads=(.25,-.25),eye_width=(-.25,.38),eye_height=(-.24,.36),
        mouth_width=(.14,-.25),bridge=(.22,-.32),chin=(.15,-.22),
        hand_size=(3,-4),foot_size=(3,-4))
}

def install(model):
    # Route all copies of the native keys, rig drivers and IK helpers through
    # a single resolved layer. Raw custom properties remain freely editable.
    controls=model.ctrl
    result=bpy.data.objects.new('Animatric Resolved',None)
    controls.users_collection[0].objects.link(result)
    result.hide_select=result.hide_render=True
    result.empty_display_size=.001
    model.resolved=result
    mapping={}
    for name,link in LINKS.items():
        model.prop(name,link['label'],-1.,1.,0.,'Linked')
        for key,limits in link['changes'].items():
            mapping.setdefault(key,{})[name]=limits
    for key in mapping:
        result[key]=float(controls[key])
    controls.update_tag()
    result.update_tag()
    bpy.context.view_layer.update()
    paths={f'["{k}"]' for k in mapping}
    for obj in [*bpy.data.objects,*bpy.data.shape_keys]:
        if obj==result or not obj.animation_data:continue
        for curve in obj.animation_data.drivers:
            for var in curve.driver.variables:
                if var.type!='SINGLE_PROP':continue
                target=var.targets[0]
                if target.id==controls and target.data_path in paths:
                    target.id=result
    for key,changes in mapping.items():
        field=model.fields[key]
        variables={'v':key}
        terms=['v']
        for j,(name,(lo,hi)) in enumerate(changes.items()):
            var=f'u{j}'
            variables[var]=name
            terms.append(f'({lo}*max(0,-{var})+{hi}*max(0,{var}))')
        expr=f"min({field['max']},max({field['min']},{'+'.join(terms)}))"
        assert len(expr)<256
        model.drive(result.driver_add(f'["{key}"]'),expr,**variables)
    bpy.context.view_layer.update()
