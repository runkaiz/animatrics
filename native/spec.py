"""Engine-neutral versioned character documents. v1 wraps legacy flat controls."""
import math,re

VERSION=1
DEFAULTS={'skin':'#ffdbbf','iris':'#864421','brows':'#452d29','ink':'#221925',
          'blush':'#e98980','blushAmount':.32,'outline':.55,'finish':'cel'}

def parse(model,raw):
    if not isinstance(raw,dict):raise ValueError('Expected a character object')
    if 'version' not in raw:raw={'version':VERSION,'controls':raw}
    if type(raw['version']) is not int or raw['version']!=VERSION:raise ValueError('Unsupported character version')
    extra=set(raw)-{'version','controls','appearance','visibility'}
    if extra:raise ValueError('Unknown section '+sorted(extra)[0])
    controls=raw.get('controls',{})
    appearance=raw.get('appearance',{})
    visibility=raw.get('visibility',{})
    if not all(isinstance(d,dict) for d in (controls,appearance,visibility)):raise ValueError('Invalid section type')
    for k,v in controls.items():
        f=model.fields.get(k)
        if not f or type(v) not in (float,int) or not math.isfinite(v) or not f['min']-1e-6<=v<=f['max']+1e-6:
            raise ValueError('Invalid control '+k)
        if f['group'] in ('Anatomy','Pose','Visibility') and v!=int(v):raise ValueError('Expected integer '+k)
    for k,v in appearance.items():
        if k not in DEFAULTS:raise ValueError('Unknown appearance '+k)
        if k=='finish':valid=v in ('cel','clay')
        elif k in ('outline','blushAmount'):valid=type(v) in (int,float) and 0<=v<=1
        else:valid=isinstance(v,str) and re.fullmatch('#[a-fA-F0-9]{6}',v)
        if not valid:raise ValueError('Invalid appearance '+k)
    for k,v in visibility.items():
        if k!='ears' or type(v)!=bool:raise ValueError('Invalid visibility '+k)
    return dict(version=VERSION,controls=model.default|controls,appearance=DEFAULTS|appearance,
                visibility={'ears':True}|visibility)

def report(model,data=None):
    from model import landmarks
    import numpy as np
    if data is None:data=model.capture()
    h,head,floor=model.dimensions(data)
    p=landmarks(model.rig)
    def length(*ids):return round(sum((p[i]-p[j]).length for i,j in zip(ids,ids[1:]))*100,3)
    seam=max(np.linalg.norm(data['Scalp'][i]-data[name][j]) for i,name,j in model.seams)
    errors=[]
    if not all(np.isfinite(v).all() for v in data.values()):errors.append('nonfinite')
    if abs(h-model.ctrl['height']*.01)>.0002:errors.append('height')
    if abs(h/head-model.resolved['heads'])>.001:errors.append('head ratio')
    if abs(floor)>.0002:errors.append('ground')
    if seam>.00002:errors.append('head seam')
    return dict(ok=not errors,errors=errors,measurements=dict(heightCm=round(h*100,3),
        headCm=round(head*100,3),heads=round(h/head,4),groundMm=round(floor*1000,4),
        headSeamMm=round(float(seam)*1000,5),shoulderSpanCm=length(3,11),hipSpanCm=length(6,14),
        legCm=length(6,7,8),armCm=length(3,4,5),torsoCm=length(0,1)),
        resolved={k:round(float(v),6) for k,v in model.resolved.items()})
