"""Build a local hairstyle catalog from user-supplied MakeHuman packs.

Read the meshes directly from each zip. No plugin or archive extraction needed.
The fit coordinates use the same head landmarks as bob.mjs.
"""
from pathlib import Path
import json, math, re
from zipfile import ZipFile

ROOT=Path(__file__).resolve().parents[1]/'.local'/'mh'
OUT=ROOT/'styles'
STYLES={
    'toigo_blunt_bob_with_bangs':'Blunt fringe',
    'toigo_inverted_bob_with_bangs':'Angled fringe',
    'toigo_curled_under_bob_with_bangs':'Curled fringe',
    'toigo_blunt_bob':'Blunt bob',
    'toigo_inverted_bob':'Inverted bob',
    'toigo_curled_under_bob':'Curled bob',
    'elvs_braid_bun':'Braided bun',
    'elvs_short_daisy_hair':'Short Daisy',
    'elvs_50s_updo':'Updo',
    'elvs_braided_rows':'Braided rows',
    'elvs_micky_afro':'Micky afro',
    'elvs_short_side_do':'Side sweep',
    'o4saken_chinesebob01':'Chinese bob',
}
def license_tag(data):
    match=re.search(r'^# license:? (.+)$',data[:1000],re.M|re.I)
    return match.group(1).strip().upper().replace('_','-').replace(' ','-') if match else ''

def parse(data):
    verts,faces=[],[]
    for line in data.splitlines():
        fields=line.split()
        if not fields:continue
        if fields[0]=='v':
            v=tuple(map(float,fields[1:4]))
            if len(v)!=3 or not all(map(math.isfinite,v)):raise ValueError('Bad coordinate')
            verts.append(v)
        elif fields[0]=='f':
            ids=[int(w.split('/')[0])-1 for w in fields[1:]]
            if min(ids)<0 or max(ids)>=len(verts):raise ValueError('Bad index')
            for j in range(1,len(ids)-1):faces.extend((ids[0],ids[j],ids[j+1]))
    if not verts or not faces:raise ValueError('Empty mesh')
    return verts,faces

def fit(vertices,key):
    # MakeHuman uses Y up, with ear height near 6.42. Align the crown and
    # temple width, then leave the extra length below the ears intact.
    top=max(v[1] for v in vertices)
    height=min(8.08,top)
    width=114
    depth=117
    center=.477
    if key=='elvs_braid_bun':height=7.94
    if key=='elvs_braided_rows':height=7.91
    if key=='elvs_micky_afro':height=7.95
    out=[]
    for x,y,z in vertices:
        # Preserve the silhouette behind the ears and move front locks off
        # the brow when the source style relies on transparent hair cards.
        front=min(1,max(0,(z-.65)*2.2))
        drop=min(1,max(0,(7.55-y)*1.5))
        spread=0
        if key in ('elvs_short_daisy_hair','o4saken_chinesebob01'):
            spread=front*drop*min(1,abs(x)*4)*.24
        lateral=x+math.copysign(spread,x)
        reach=(z-center)*depth-9
        if key in ('elvs_short_daisy_hair','o4saken_chinesebob01'):
            reach-=front*drop*min(1,abs(lateral))*39
        if key.startswith('toigo_'):
            reach-=front*drop*min(1,abs(lateral))*14
        v=(lateral*width,144+(y-height)*98+front*drop*4,reach)
        out.extend(round(f,4) for f in v)
    return out

def build():
    OUT.mkdir(parents=True,exist_ok=True)
    catalog={}
    for pack in ('hair01','hair02','hair03'):
        path=ROOT/(pack+'.zip')
        if not path.is_file():continue
        with ZipFile(path) as archive:
            for name in archive.namelist():
                if not name.endswith('.obj'):continue
                key=name.split('/')[-2]
                if key not in STYLES:continue
                data=archive.read(name).decode()
                info=archive.read(name.rsplit('/',1)[0]+'/'+key+'.mhclo').decode()
                tags={license_tag(item) for item in (data,info)}
                if pack=='hair01' and tags=={'CC0'}:license='CC0'
                elif pack!='hair01' and tags<={'CC-BY','CC-BY-4.0'}:
                    license='CC BY 4.0' if 'CC-BY-4.0' in tags else 'CC BY'
                else:raise ValueError((name,tags))
                vertices,faces=parse(data)
                author={'toigo':'Toigo / MRT','elvs':'Elvaerwyn','o4saken':'O4saken'}[key.split('_')[0]]
                catalog[key]=dict(label=STYLES[key],author=author,license=license,pack=pack,
                    source='https://static.makehumancommunity.org/assets/assetpacks/'+pack+'.html',
                    original=name,triangles=len(faces)//3)
                (OUT/(key+'.json')).write_text(json.dumps(dict(vertices=fit(vertices,key),indices=faces),separators=(',',':')))
    ordered={k:catalog[k] for k in STYLES if k in catalog}
    (OUT/'catalog.json').write_text(json.dumps(ordered,indent=2))
    print('Fitted',len(ordered),'hairstyles')
if __name__=='__main__':build()
