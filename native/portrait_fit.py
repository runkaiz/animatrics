"""Fit static head studies from manually marked frontal reference portraits."""
import sys,json
from pathlib import Path
import numpy as np
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here))
from model import Model,world,CACHE
from face import details
from verify import seam_error
model=Model()
targets=json.loads((here/'portrait-targets.json').read_text())
style=np.array(details(model)['style'])
xyz=model.original['Face']
x,y,z=xyz.T
# Track stable landmarks on the native mesh. The lower nose landmark is
# nearer the ink mark than the most forward point of the nose in profile.
def point(p):
    return np.argmin(np.linalg.norm(xyz-p,axis=1))
nose=point((0,-.060,1.189))
lip=style==4
iris=(style==3)&(x>0)
# Center lid landmarks in the source topology. Exclude decorative spikes.
upper,lower=details(model)['upper'],details(model)['lower']
assert abs(x[upper]-x[lower])<.002 and z[upper]>z[lower]
chin=z.argmin()
def measure(p):
    eye=p[iris,2].mean()
    height=eye-p[chin,2]
    return np.array([2*p[iris,0].mean(),eye-p[nose,2],eye-p[lip,2].mean(),
                     np.ptp(p[lip,0]),p[upper,2]-p[lower,2]])/height
def sample(values):
    model.set(dict(values,link_face=0))
    return world(model.parts['Face']).astype(float)
keys=['face_length','face_width','face_level','eye_spacing','eye_height','nose_length','nose_level','mouth_level','mouth_width','lip_span','lid_drop']
# Penalize global width changes and avoid extreme simultaneous deformations.
limits=np.array([[-.45,1],[-.35,.32],[-.5,.55],[-1,1],[-.5,.8],[-.65,.95],[-.8,.8],[-1,1],[-.8,.85],[-.85,.92],[-.6,.85]])
base=sample({})
basis=np.array([sample({k:1})-base for k in keys])
regularizer=np.array([.015,.023,.019,.012,.012,.012,.012,.011,.013,.013,.013])
def fit(start,target):
    # Projected ridge least squares in the linear shape-key basis.
    # Cross multiply by eye-to-chin height before solving.
    def residual(p):
        return (measure(p)-target)*(p[iris,2].mean()-p[chin,2])/.11
    error=residual(start)
    matrix=np.array([residual(start+d)-error for d in basis]).T
    values=np.zeros(len(keys))
    for _ in range(120):
        for i,col in enumerate(matrix.T):
            step=col@(matrix@values+error)+regularizer[i]**2*values[i]
            values[i]=np.clip(values[i]-step/(col@col+regularizer[i]**2),*limits[i])
    return {k:round(float(v),2) for k,v in zip(keys,values) if abs(v)>.005}
results={}
# Source pixels: center X, eye line, chin, pupil distance, nose, mouth,
# mouth width, opening. Last four values guide frame, lid, brow and smile.
for name,(file,cx,eye,bottom,space,n,lip_y,width,gap,frame,drop,angle,curve) in targets.items():
    target=np.array([space,n-eye,lip_y-eye,width,gap])/(bottom-eye)
    # Hand-authored contour and expression priors, independent of the
    # five fitted distances. Keep crown, jaw and cheek adjustments modest.
    jaw,cheeks,tilt,roundness,brow,iris_size={
      '03':(-.2,.2,-.1,.42,.35,.08),
      '20':(-.4,.24,.07,-.75,-.28,.12),
      '71':(.06,.32,-.25,.46,.1,.05),
      '76':(-.52,.32,.45,-.32,-.38,-.18),
      '01':(-.48,.12,.75,-.15,-.65,-.48),
      '11':(-.78,-.08,-.05,-.32,-.65,-.58),
      '39':(-.34,.15,-.14,.18,-.14,-.32),
      'c7':(-.25,.25,-.22,.48,-.15,-.55)
    }[file]
    seed=dict(jaw=jaw,cheeks=cheeks+.3,eye_tilt=tilt,eye_round=roundness,brow_arch=brow,
              face_frame=frame,brow_drop=drop,brow_angle=angle,mouth_curve=round(curve+.13,2),
              mouth_open=.96 if file=='c7' else 0,bridge=.55 if frame>.5 else -.1,
              jaw_angle=-.34 if frame>.5 else -.28,chin=-.25 if frame>.5 else .06,
              skull_width=-.64 if frame>.5 else -.52,skull_height=-.36,ear_size=-.49,ear_level=-.57,eye_width=-.78,
              lash_weight=-.8,lash_length=-.96,iris_size=max(-1,iris_size-.34),chin_length=round(frame*.6,2))
    seed.update(fit(sample(seed),target))
    p=sample(seed)
    assert seam_error(model,model.capture())<1e-5
    def score(val):return round(100*float(np.mean(abs(val-target))),2)
    results[name]=dict(settings=seed,target=target.round(4).tolist(),actual=measure(p).round(4).tolist(),
                       before=score(measure(base)),after=score(measure(p)))
    if results[name]['after']>=results[name]['before'] or results[name]['after']>2:
        raise RuntimeError('Review portrait fit for '+name)
    print(name,results[name]['before'],results[name]['after'],measure(p).round(2),target.round(2))
(CACHE/'portrait-fits.json').write_text(json.dumps(results,indent=2))
