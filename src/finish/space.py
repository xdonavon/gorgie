"""Optical spacing. Each side of each letter is given the white that two well-spaced
text faces (Liberation Serif = Times metrics, Gelasio = Georgia metrics) give it,
measured on Gorgie's own shapes; pairs that still differ are kerned.
Only metrics are borrowed, never outlines."""
import sys, math, io, unicodedata, numpy as np, uharfbuzz as hb
from fontTools.ttLib import TTFont
from fontTools.pens.basePen import BasePen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
import ligature

L='/usr/share/fonts/truetype/liberation/LiberationSerif-%s.ttf'
G='/usr/share/fonts/truetype/google-fonts/ofl/gelasio/Gelasio%s[wght].ttf'
REFS={False:[L%'Regular',G%''],True:[L%'Italic',G%'-Italic']}
N=60; DEPTH=0.34          # rows sampled; deepest a counter counts, in x-heights
CHARS="abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789.,:;'-$&\u2018\u2019\u201c\u201d\u2013\u2014"
SAMPLE="the quick brown fox jumps over the lazy dog and then there is nothing of the one in her hand which might have been stated again"

class Flat(BasePen):
    def __init__(s,gs): super().__init__(gs); s.e=[]; s.p=s.a=None
    def _moveTo(s,p): s.p=s.a=p
    def _lineTo(s,p): s.e.append((*s.p,*p)); s.p=p
    def _curveToOne(s,a,b,c):
        o=s.p
        for t in np.linspace(0,1,17)[1:]:
            u=1-t; s._lineTo(tuple(u**3*o[i]+3*u*u*t*a[i]+3*u*t*t*b[i]+t**3*c[i] for i in (0,1)))
    def _qCurveToOne(s,a,b):
        o=s.p
        for t in np.linspace(0,1,13)[1:]:
            u=1-t; s._lineTo(tuple(u*u*o[i]+2*u*t*a[i]+t*t*b[i] for i in (0,1)))
    def _closePath(s):
        if s.p!=s.a: s._lineTo(s.a)
    _endPath=_closePath

def scan(e,ys):
    """leftmost and rightmost ink on each row (nan where the row is empty)"""
    l=np.full(len(ys),np.nan); r=l.copy()
    if not len(e): return l,r
    x0,y0,x1,y1=e.T
    for i,y in enumerate(ys):
        m=(y0<=y)!=(y1<=y)
        if m.any():
            x=x0[m]+(y-y0[m])*(x1[m]-x0[m])/(y1[m]-y0[m]); l[i]=x.min(); r[i]=x.max()
    return l,r

class Face:
    def __init__(s,path):
        s.f=TTFont(path); s.gs=s.f.getGlyphSet(); s.cmap=s.f.getBestCmap()
        s.tan=math.tan(math.radians(-s.f['post'].italicAngle)); s.cache={}; s.ed={}
        s.xh=s.top('x'); s.H={'x':s.xh,'c':s.top('H'),'d':s.top('0')}
    def edges(s,c):
        if c not in s.ed:
            p=Flat(s.gs); s.gs[s.cmap[ord(c)]].draw(p); s.ed[c]=np.array(p.e,float).reshape(-1,4)
        return s.ed[c]
    def top(s,c): e=s.edges(c); return max(e[:,1].max(),e[:,3].max())
    def adv(s,c): return s.f['hmtx'][s.cmap[ord(c)]][0]
    def prof(s,c,z,unit):
        """deskewed profiles over zone z: (ext_l, ext_r, depth_l, depth_r), x in 'unit's"""
        if (c,z) not in s.cache:
            ys=(np.arange(N)+0.5)/N*s.H[z]
            l,r=scan(s.edges(c),ys); l=l-ys*s.tan; r=r-ys*s.tan
            if np.isnan(l).all():                      # nothing in zone
                e=s.edges(c); xs=e[:,0]-e[:,1]*s.tan; lo,hi=xs.min(),xs.max()
            else: lo,hi=np.nanmin(l),np.nanmax(r)
            C=DEPTH*s.xh
            dl=np.where(np.isnan(l),C,np.minimum(l-lo,C)); dr=np.where(np.isnan(r),C,np.minimum(hi-r,C))
            s.cache[c,z]=(lo,hi,dl,dr)
        lo,hi,dl,dr=s.cache[c,z]
        return lo*unit,hi*unit,dl*unit,dr*unit

def zone(c):
    if c in "'\u2018\u2019\u201c\u201d$&": return 'c'
    if c.isupper(): return 'c'
    if c.isdigit(): return 'd'
    return 'x'
def pairzone(a,b):
    za,zb=zone(a),zone(b)
    return za if za==zb else 'x'

# measured against the 10 and 11 pt Ronaldson settings, then judged by eye
RIGHT={'a':17,'d':12,'f':-28,'h':16,'n':20,'o':-8,'r':-24,'s':-14}
LEFT={'a':-8,'d':-8,'e':-10,'i':-8,'o':-13,'s':-15,'t':24,'y':18}
PAIR={('g','i'):18,('r','t'):16}

class Ref:
    def __init__(s,path,xh):
        s.F=Face(path); s.u=xh/s.F.xh
        s.hb=hb.Font(hb.Face(hb.Blob.from_file_path(path)))
    def side(s,c):
        lo,hi,dl,dr=s.F.prof(c,zone(c),s.u)
        return lo+dl.mean(), s.F.adv(c)*s.u-hi+dr.mean()
    def kern(s,a,b):
        buf=hb.Buffer(); buf.add_str(a+b); buf.guess_segment_properties()
        hb.shape(s.hb,buf,{'kern':True,'liga':False})
        if len(buf.glyph_positions)!=2: return 0
        return (buf.glyph_positions[0].x_advance-s.F.adv(a))*s.u
    def white(s,a,b):
        z=pairzone(a,b)
        al,ah,_,adr=s.F.prof(a,z,s.u); bl,bh,bdl,_=s.F.prof(b,z,s.u)
        return s.F.adv(a)*s.u-ah+bl+(adr+bdl).mean()+s.kern(a,b)

def space(path,out):
    g=Face(path); f=g.f; italic=g.tan>0.01
    refs=[Ref(p,g.xh) for p in REFS[italic]]
    chars=[c for c in CHARS if ord(c) in g.cmap]
    prof={c:{z:g.prof(c,z,1) for z in 'xcd'} for c in chars}
    def depthwhite(a,b):
        z=pairzone(a,b); return (prof[a][z][3]+prof[b][z][2]).mean()
    def oldwhite(a,b):
        z=pairzone(a,b); return g.adv(a)-prof[a][z][1]+prof[b][z][0]+depthwhite(a,b)
    rw={}
    def refwhite(a,b):
        if (a,b) not in rw: rw[a,b]=np.mean([r.white(a,b) for r in refs])
        return rw[a,b]
    # keep the overall colour of the current fit: one scale factor for the style
    pairs=[(a,b) for a,b in zip(SAMPLE,SAMPLE[1:]) if a!=' ' and b!=' ']
    k=sum(oldwhite(a,b) for a,b in pairs)/sum(refwhite(a,b) for a,b in pairs)
    new={}                                            # char -> (shift, advance)
    for c in chars:
        z=zone(c); lo,hi,dl,dr=prof[c][z]
        wl,wr=np.mean([r.side(c) for r in refs],axis=0)
        lsb=k*wl-dl.mean(); rsb=k*wr-dr.mean()
        if italic and c=='J': lsb-=30     # its hollow reads wider than it measures
        new[c]=(lsb-lo, int(round(lsb+(hi-lo)+rsb)))
    # accented letters ride on their base
    base={}
    for u,n in g.cmap.items():
        c=chr(u); d=unicodedata.normalize('NFD',c)
        if c in new: base[c]=c
        elif len(d)>1 and d[0] in new: base[c]=d[0]
    for c,b in base.items():
        if c!=b: new[c]=(new[b][0], g.adv(c)+new[b][1]-g.adv(b))
    # kern what is left, against the same references
    kern={}
    for a in chars:
        for b in chars:
            z=pairzone(a,b)
            al,ah=prof[a][z][:2]; bl=prof[b][z][0]
            white=new[a][1]-(ah+new[a][0])+(bl+new[b][0])+depthwhite(a,b)
            d=k*refwhite(a,b)-white
            if abs(d)>=12: kern[a,b]=float(np.clip(d,-110,90))
    if not italic:                    # letter-by-letter, as set by MacKellar, p. 112
        for c,b in base.items():
            l,r=LEFT.get(b,0),RIGHT.get(b,0)
            new[c]=(new[c][0]+l, new[c][1]+l+r)
    # nothing may touch: hold the true outlines apart, ascenders and descenders included
    ys=np.arange(-300,1000,6.0); raw={c:scan(g.edges(c),ys) for c in base}
    floor=30 if italic else 22
    def near(x,fn):
        y=x.copy()
        for s in (-1,1):
            t=np.roll(x,s); y=fn(y,t)
        return y
    Lm={c:near(raw[c][0],np.fmin) for c in base}; Rm={c:near(raw[c][1],np.fmax) for c in base}
    full={}
    for a in base:
        for b in base:
            v=kern.get((base[a],base[b]),0)
            gap=new[a][1]-(Rm[a]+new[a][0])+(Lm[b]+new[b][0])
            if not np.isnan(gap).all():
                m=np.nanmin(gap)+v
                if m<floor: v+=floor-m
            if not italic: v+=PAIR.get((base[a],base[b]),0)
            if round(v): full[g.cmap[ord(a)],g.cmap[ord(b)]]=int(round(v))
    # write outlines, advances, kerning
    top=f['CFF '].cff.topDictIndex[0]; cs=top.CharStrings; priv=top.Private
    for c,(dx,adv) in new.items():
        n=g.cmap[ord(c)]
        pen=T2CharStringPen(adv-getattr(priv,'nominalWidthX',0),g.gs)
        g.gs[n].draw(TransformPen(pen,(1,0,0,1,round(dx),0)))
        cs[n]=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    for c,(dx,adv) in new.items():
        n=g.cmap[ord(c)]; e=g.edges(c)
        f['hmtx'][n]=(adv,int(round(min(e[:,0].min(),e[:,2].min())+round(dx))))
    for c in (' ','\u00a0'):
        if ord(c) in g.cmap: f['hmtx'][g.cmap[ord(c)]]=(250,0)
    ct=add_ligature(g,new,full)
    if 'GPOS' in f: del f['GPOS']
    if 'GSUB' in f: del f['GSUB']
    fea="languagesystem DFLT dflt;\nlanguagesystem latn dflt;\nfeature kern {\n"+''.join(f"  pos {a} {b} {v};\n" for (a,b),v in sorted(full.items()))+"} kern;\n"+f"feature liga {{\n  sub {g.cmap[99]} {g.cmap[116]} by {ct};\n}} liga;\n"
    addOpenTypeFeaturesFromString(f,fea)
    f.save(out)
    print(out.split('/')[-1],'k=%.3f'%k,'pairs',len(full))

def add_ligature(g,new,full):
    f=g.f; n='c_t'; c,t=g.cmap[99],g.cmap[116]
    path,adv=ligature.build(g,new,full.get((c,t),0))
    top=f['CFF '].cff.topDictIndex[0]; priv=top.Private; cs=top.CharStrings
    pen=T2CharStringPen(adv-getattr(priv,'nominalWidthX',0),None); path.draw(pen)
    code=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    order=list(f.getGlyphOrder())
    if n in order: cs[n]=code
    else:
        cs.charStringsIndex.append(code); cs.charStrings[n]=len(cs.charStringsIndex)-1
        if top.charset is not f.glyphOrder: top.charset.append(n)
        f.setGlyphOrder(order+[n])
        if top.charset[-1]!=n: top.charset.append(n)
    f['maxp'].numGlyphs=len(f.getGlyphOrder())
    f['hmtx'][n]=(adv,int(round(path.bounds[0])))
    for (a,b),v in list(full.items()):
        if b==c: full[a,n]=v
        if a==t: full[n,b]=v
    return n

if __name__=='__main__':
    space(sys.argv[1],sys.argv[2])
