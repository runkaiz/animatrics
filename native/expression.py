"""Transient channels on the shared head. Zero is the resting expression."""
import numpy as np
from shapes import smooth

REST_CURVE=-.37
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

def install(model,obj,coords,basis,source,changes,iris,field):
    keys=obj.data.shape_keys.key_blocks
    def native(*names):
        return sum((coords(keys[n].data)-basis for n in names))
    def pair(name):
        return native(name+'_L',name+'_R')
    def drive(name,delta,expression,**params):
        delta[rim]=0
        key=obj.shape_key_add(name='Animatric.expr.'+name,from_mix=False)
        key.data.foreach_set('co',(basis+delta).astype('f').ravel())
        key.slider_min=-1.8
        key.slider_max=1.8
        model.drive(key.driver_add('value'),expression,**params)
    rim=[i for _,part,i in model.seams if part=='Face']
    x,y,z=source.T
    region=smooth((.035-abs(x))/.015)*smooth((1.205-z)/.021)*smooth((z-1.154)/.012)
    drive('round',native('M_O')*region[:,None],'v*.6',v='lip_round')
    drive('raise',pair('B_Up_Add'),'v',v='brow_raise')
    drive('knit',pair('B_Anger'),'max(-v,0)',v='brow_knit')
    drive('worry',pair('B_Sad'),'max(v,0)',v='brow_knit')
    drive('wide',native('E_Stare'),'max(v,0)*(1-b)',v='eye_action',b='blink')
    drive('squint',native('E_Insipid'),'max(-v,0)*(1-b)',v='eye_action',b='blink')
    close=pair('E_Close')
    drive('blink',close,'b',b='blink')
    # Evaluate each identity warp on the closed eyelids. Interpolate the
    # difference with blink so that large and narrow eyes both close.
    from face import FRAME
    closed=field(source+close,'Face',iris)
    for name,delta in changes.items():
        if name not in closed or name in FIELDS:continue
        diff=closed[name]-delta
        if np.max(abs(diff))<1e-6:continue
        if name in FRAME:
            drive('blink.'+name,diff,f'b*(v+{FRAME[name]}*(m if link>=0.5 else f))',
                  v=name,b='blink',m='masculinity',link='link_face',f='face_frame')
        else:drive('blink.'+name,diff,'v*b',v=name,b='blink')
