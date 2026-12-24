from italic import *
import compose, math, base64
from fontTools.ttLib import TTFont

def body(cont):
    P=np.array([p for c in cont for p in pts([c])]); band=P[(P[:,1]>=-20)&(P[:,1]<=400)]
    if len(band)<8: band=P
    return band[:,0].min(),band[:,0].max()

# ---- spacing: solve sidebearings from the gaps in the specimen
def src_body(name,ids):
    src=LINES[name][0]; base,x=M[name]; m=mask_of(src,ids)
    cx=S[src]['st'][ids[0]][0]; base=localbase(name,cx)
    band=m[int(base-x):int(base)+2]; xs=np.where(band.any(0))[0]
    if len(xs)==0: xs=np.where(m.any(0))[0]
    return xs.min(), xs.max()+1
pairs=[]; wordgaps=[]
for name,(src,items) in LINES.items():
    if name in('m7','m8','m12','j9'): continue
    base,x=M[name]; s=XH/x
    prev=None; spaced=False
    for it in items:
        if it is None: spaced=True; continue
        ch,ids=it; L_,R_=src_body(name,ids)
        if prev:
            g=(L_-prev[2])*s
            if spaced: wordgaps.append(g)
            elif -120<g<220: pairs.append((prev[0],ch,g,3.0 if src=='u' else 1.0))
        prev=(ch,L_,R_); spaced=False
med=float(np.median([p[2] for p in pairs]))
chars=list(G)
ROUND=set('ceodqOCGQ0')
def prior(c,side):
    if c.isupper(): return 28
    if c.isdigit(): return 18
    v=med/2
    if c in ',.;:': return 30 if side==0 else 40
    if c=="'": return 30
    return v*(0.8 if c in ROUND else 1.0)
n=len(chars); ix={c:i for i,c in enumerate(chars)}
A=[];y=[]
for a,b,g,w in pairs:
    if a in ix and b in ix and not any(k.isupper() and k!='J' for k in (a,b)):
        row=np.zeros(2*n); row[n+ix[a]]=w**.5; row[ix[b]]=w**.5; A.append(row); y.append(g*w**.5)
for c in chars:
    for side in (0,1):
        row=np.zeros(2*n); lam=1.6; row[side*n+ix[c]]=lam; A.append(row); y.append(lam*prior(c,side))
sol=np.linalg.lstsq(np.array(A),np.array(y),rcond=None)[0]
space=int(np.clip(np.median(wordgaps)-med,200,270))
F={}
for c in chars:
    l,r=np.clip(sol[ix[c]],-40,70),np.clip(sol[n+ix[c]],-40,70)
    bl,br=body(G[c]); bb=bbox(G[c])
    F[c]=dict(cont=[(tuple(map(float,a)),[(s[0],)+tuple(tuple(map(float,p)) for p in s[1:]) for s in ss]) for a,ss in G[c]],
              lsb=l-(bl-bb[0]), rsb=r-(bb[2]-br))
F={c:F[c] for c in F}
# z: set by eye so it sits evenly between its neighbours
_b=bbox(F['z']['cont']); F['z']['lsb']=-60; F['z']['rsb']=400-(-60+_b[2]-_b[0])
# ---- keep slanted capitals clear of the letter that follows
def profile(v,edge):
    cont=v['cont']; x0=bbox(cont)[0]; dx=v['lsb']-x0
    P=np.array([p for c in cont for p in pts([c])])
    ys=np.arange(-300,840,4); out=np.full(len(ys),np.nan)
    polys=[np.array(list(pts([c]))) for c in cont]
    for i,y in enumerate(ys):
        xs=[]
        for q in polys:
            a=q; b=np.roll(q,-1,0); m=(a[:,1]-y)*(b[:,1]-y)<=0
            d=b[m,1]-a[m,1]; ok=d!=0
            xs+=list(a[m,0][ok]+(y-a[m,1][ok])*(b[m,0][ok]-a[m,0][ok])/d[ok])
        if xs: out[i]=(max(xs) if edge=='r' else min(xs))+dx
    return out,int(bbox(cont)[2]+dx+v['rsb'])
kern={}
left={c:profile(F[c],'l')[0] for c in F if c.islower()}
for C in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ':
    r,adv=profile(F[C],'r')
    for c,l in left.items():
        near=[np.nan_to_num(np.roll(l,k),nan=1e6) for k in range(-4,5)]
        g=np.min(np.minimum.reduce(near)+adv-np.nan_to_num(r,nan=-1e6))
        if g<30: kern[f'{C} {c}']=int(round(30-g))
        elif g>75: kern[f'{C} {c}']=-int(min(round(g-75),90))
# ---- compile
out=Path('out')
cfg=dict(name='Gorgie Old Style Italic',file='GorgieOldStyle-Italic',kern=kern,description='Italic. Traced from historical printed specimens.')
fontkit.compile_font(cfg,F,XH,out)
f=TTFont(out/'GorgieOldStyle-Italic.otf')
for r in f['name'].names:
    if r.nameID==1: r.string='Gorgie Old Style'
    if r.nameID==2: r.string='Italic'
f['post'].italicAngle=-24.5; f['OS/2'].fsSelection=1|(1<<7); f['head'].macStyle=2
f['hmtx']['space']=(space,0)
f.save(out/'GorgieOldStyle-Italic.otf')
print('pairs',len(pairs),'median gap',round(med),'space',space,'glyphs',len(F))
