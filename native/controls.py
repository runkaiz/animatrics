"""Editor ranges for the original Animatrics model."""
GROUPS={
    'Shoulders and arms':{
        'shoulder_span':'Shoulder span','slope':'Shoulder slope','deltoid':'Deltoid fullness',
        'upper_arm':'Upper arm fullness','definition':'Upper arm muscle','elbow':'Elbow width',
        'forearm':'Forearm fullness','wrist':'Wrist width'},
    'Torso and seat':{
        'neck_length':'Neck length','neck':'Neck thickness','ribs':'Rib width','waist':'Waist width','waist_depth':'Waist depth',
        'waist_fill':'Waist fullness',
        'seat_width':'Glute width','seat_height':'Glute height','lift':'Glute lift'},
    'Legs':{'thigh_taper':'Thigh taper','knee':'Knee width','calf_taper':'Calf taper','ankle':'Ankle width'}
}
SKELETON={
    'leg_length':('Leg length',-7,7),
    'torso_length':('Torso length',-10,10),
    'arm_reach':('Arm reach',-10,10),
    'shoulder_width':('Shoulder joint spacing',-18,30),
    'pelvis_width':('Hip joint spacing',-12,18),
    'hand_size':('Hand size',-12,14),
    'foot_size':('Foot size',-12,14),
}
FACE_GROUPS={
    'Skull':{'skull_width':'Skull width','skull_height':'Crown height','skull_depth':'Back of head','forehead':'Forehead slope'},
    'Ears':{'ear_size':'Ear size','ear_level':'Ear height','ear_flare':'Ear flare','ear_point':'Pointed tips'},
    'Face shape':{'face_length':'Eye to chin length','face_width':'Face width','face_level':'Feature height','jaw_angle':'Jaw angle',
                  'chin_length':'Chin length','cheek_height':'Cheekbone height','jaw':'Jaw width','chin':'Chin width','chin_depth':'Chin projection','cheeks':'Cheek fullness'},
    'Eyes and brows':{'lid_drop':'Resting lid shape','lash_length':'Outer lash length','lash_weight':'Lash weight','eye_spacing':'Eye spacing','eye_width':'Eye width','eye_height':'Eye height',
                      'eye_tilt':'Outer eye tilt','eye_level':'Eye placement','brow_height':'Brow height','brow_angle':'Brow angle','brow_arch':'Brow arch','eye_round':'Eye roundness','iris_size':'Iris size'},
    'Nose and mouth':{'nose_length':'Nose length','lip_span':'Mouth span','bridge':'Nose projection','nose_level':'Nose placement',
                      'mouth_width':'Mouth width','mouth_level':'Mouth placement','nose_width':'Nose width'}
}
FIELDS={
    'mouth_curve':('Frown / smile',-1.,1.),
    'mouth_open':('Mouth opening',0.,1.),
    'lip_round':('Round lips',0.,1.),
    'blink':('Close eyes',0.,1.),
    'eye_action':('Squint / widen',-1.,1.),
    'brow_drop':('Lower brows',0.,1.),
    'brow_raise':('Raise brows',0.,1.),
    'brow_knit':('Knit / worry',-1.,1.),
}
PRESETS={
    'Neutral':{},
    'Smile':dict(mouth_curve=.91,eye_action=-.38,brow_raise=.12),
    'Surprise':dict(mouth_open=.62,lip_round=.3,eye_action=.82,brow_raise=.9),
    'Concern':dict(mouth_curve=-.48,brow_knit=.76,brow_raise=.1,eye_action=-.12),
    'Focus':dict(brow_knit=-.65,mouth_curve=-.24,eye_action=-.45),
    'Blink':dict(blink=1.),
}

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

def fields():
    result={}
    def add(k,label,group,lo=-1,hi=1,default=0.,step=.01):
        result[k]=dict(label=label,min=lo,max=hi,default=default,step=step,group=group)
    add('height','Stature · cm','Proportions',135,205,170,.1)
    add('heads','Height in heads','Proportions',5.5,7.5,5.75)
    add('masculinity','Frame','Proportions',0,1,0)
    add('link_chest','Follow body frame','Pose',0,1,1,1)
    add('show_nipples','Nipple detail','Visibility',0,1,0,1)
    add('show_genitals','Pelvic detail','Visibility',0,1,0,1)
    add('male_anatomy','Surface','Anatomy',0,1,0,1)
    for k,label in [('nipple','Nipple size'),('nipple_projection','Nipple projection'),('nipple_angle','Nipple angle')]:
        add(k,label,'Breasts')
    add('link_face','Follow body frame','Pose',0,1,1,1)
    add('face_frame','Facial frame','Face shape',0,1)
    for k,(title,lo,hi) in SKELETON.items():add(k,title,'Skeleton',lo,hi,step=1)
    for group,entries in (GROUPS|FACE_GROUPS).items():
        for k,title in entries.items():add(k,title,group,0 if k=='waist_fill' else -1)
    for k,(name,lo,hi) in FIELDS.items():add(k,name,'Expression',lo,hi)
    for k,entry in LINKS.items():add(k,entry['label'],'Linked')
    for k,title in {'chest':'Chest volume','diameter':'Chest diameter','cleavage':'Chest spacing'}.items():
        add(k,title,'Breasts')
    for k,title in {'volume':'Overall fullness','hip':'Hip width','glutes':'Glute volume','thighs':'Thigh volume',
                    'calf':'Calf volume','abdomen':'Abdomen','abs':'Abdominal definition','fitness':'Fitness','tone':'Tone'}.items():
        add(k,title,'Body shape')
    return result

def resolve(settings,ranges):
    c=settings.copy()
    for name,link in LINKS.items():
        amount=settings[name]
        for k,limits in link['changes'].items():
            c[k]+=abs(amount)*limits[int(amount>0)]
    return {k:max(ranges[k]['min'],min(v,ranges[k]['max'])) for k,v in c.items()}
