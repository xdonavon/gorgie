"""Roman &: no roman one is verified yet, so the italic sort (MacKellar) stood
upright, a little narrowed, and lightened for the Light; heavy.py builds it up."""
import math, pathops
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
LEAN,NARROW,THIN=12,0.95,8

def outline():
    f=TTFont('out/final/base-i.otf'); r=RecordingPen(); f.getGlyphSet()[f.getBestCmap()[38]].draw(r)
    t=math.tan(math.radians(LEAN))
    low=min(y for _,a in r.value for _,y in a)
    up=lambda x,y:((x-y*t)*NARROW, y-low-8)
    v=[(op,[up(*p) for p in a]) for op,a in r.value]
    left=min(x for _,a in v for x,_ in a)
    return [(op,[(x-left+30,y) for x,y in a]) for op,a in v]

def thinned(v,d,s=1.5):          # s: stems give up more than hairlines
    def path():
        p=pathops.Path(); pen=p.getPen()
        for op,a in v: getattr(pen,op)(*[(x,y*s) for x,y in a])
        return p
    st=path(); st.stroke(2*d,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4); st.convertConicsToQuads()
    u=pathops.op(path(),st,pathops.PathOp.DIFFERENCE)
    q=RecordingPen(); u.draw(Qu2CuPen(q,max_err=0.6,all_cubic=True))
    return [(op,[(x,y/s) for x,y in a]) for op,a in q.value]

def fattened(v,d,s=1.5):
    def path():
        p=pathops.Path(); pen=p.getPen()
        for op,a in v: getattr(pen,op)(*[(x,y*s) for x,y in a])
        return p
    st=path(); st.stroke(2*d,pathops.LineCap.ROUND_CAP,pathops.LineJoin.ROUND_JOIN,4); st.convertConicsToQuads()
    u=pathops.op(path(),st,pathops.PathOp.UNION)
    q=RecordingPen(); u.draw(Qu2CuPen(q,max_err=0.6,all_cubic=True))
    return [(op,[(x,y/s) for x,y in a]) for op,a in q.value]

def add(path,style='Light'):
    """Regular is the upright outline itself; Light and Bold are one offset from it"""
    f=TTFont(path); n='ampersand'; top=f['CFF '].cff.topDictIndex[0]; priv=top.Private; cs=top.CharStrings
    v={'Light':lambda o:thinned(o,THIN),'Regular':lambda o:o,'Bold':lambda o:fattened(o,9)}[style](outline())
    adv=int(round(max(x for _,a in v for x,_ in a)+30))
    pen=T2CharStringPen(adv-getattr(priv,'nominalWidthX',0),None)
    for op,a in v: getattr(pen,op)(*a)
    code=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    f['hmtx']                       # read before the glyph count changes
    order=list(f.getGlyphOrder())
    if n in order: cs[n]=code
    else:
        cs.charStringsIndex.append(code); cs.charStrings[n]=len(cs.charStringsIndex)-1
        if top.charset is not f.glyphOrder: top.charset.append(n)
        f.setGlyphOrder(order+[n])
        if top.charset[-1]!=n: top.charset.append(n)
    f['maxp'].numGlyphs=len(f.getGlyphOrder())
    f['hmtx'][n]=(adv,int(round(min(x for _,a in v for x,_ in a))))
    for t in f['cmap'].tables:
        if t.isUnicode(): t.cmap[38]=n
    f.save(path)
