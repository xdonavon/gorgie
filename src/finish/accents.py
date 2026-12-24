"""Accents after the 12-point Ronaldson accent cases (specimen p. 96), drawn as clean curves
and set on the existing roman and italic letters."""
import math, numpy as np, unicodedata, sys
from italic import pts, area, bbox, orient, tmap
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen

K=.5523
def oval(cx,cy,rx,ry):
    return ((cx-rx,cy),[('c',(cx-rx,cy+ry*K),(cx-rx*K,cy+ry),(cx,cy+ry)),('c',(cx+rx*K,cy+ry),(cx+rx,cy+ry*K),(cx+rx,cy)),
        ('c',(cx+rx,cy-ry*K),(cx+rx*K,cy-ry),(cx,cy-ry)),('c',(cx-rx*K,cy-ry),(cx-rx,cy-ry*K),(cx-rx,cy))])
# every mark is centred on x=0 with its foot on y=0 (cedilla hangs below)
def acute():
    return [((-52,6),[('c',(-20,48),(14,100),(30,134)),('c',(40,158),(88,152),(80,122)),('c',(72,96),(10,46),(-40,-2)),('c',(-48,-8),(-58,-2),(-52,6))])]
def mirror(cs): return [tmap([c],lambda p:(-p[0],p[1]))[0] for c in cs]
def grave(): return mirror(acute())
def circumflex():
    return [((-108,4),[('c',(-70,45),(-35,100),(-20,142)),('l',(20,142)),('c',(35,100),(70,45),(108,4)),('l',(98,-4)),
        ('c',(62,28),(26,66),(0,92)),('c',(-26,66),(-62,28),(-98,-4)),('l',(-108,4))])]
def dieresis(): return [oval(-66,52,36,38),oval(66,52,36,38)]
def macron():
    return [((-100,62),[('l',(100,62)),('c',(108,62),(108,34),(100,34)),('l',(-100,34)),('c',(-108,34),(-108,62),(-100,62))])]
def breve():
    return [((-96,128),[('c',(-96,40),(-52,4),(0,4)),('c',(52,4),(96,40),(96,128)),('l',(72,128)),('c',(68,70),(42,40),(0,40)),
        ('c',(-42,40),(-68,70),(-72,128)),('l',(-96,128))])]
def tilde():
    return [((-108,22),[('c',(-102,78),(-78,116),(-44,116)),('c',(-12,116),(18,74),(48,74)),('c',(70,74),(84,88),(92,112)),('l',(108,108)),
        ('c',(102,52),(78,18),(46,18)),('c',(14,18),(-16,60),(-46,60)),('c',(-68,60),(-84,46),(-92,20)),('l',(-108,22))])]
def ring(): return [oval(0,72,62,68),oval(0,72,32,40)]
def cedilla():
    return [((-6,6),[('l',(22,6)),('l',(4,-44)),('c',(52,-42),(82,-66),(80,-108)),('c',(78,-158),(24,-184),(-48,-172)),('l',(-46,-154)),
        ('c',(6,-156),(34,-140),(34,-112)),('c',(34,-84),(6,-72),(-30,-70)),('l',(-6,6))])]
MARK={'\u0301':acute,'\u0300':grave,'\u0302':circumflex,'\u0308':dieresis,'\u0304':macron,'\u0306':breve,'\u0303':tilde,'\u030a':ring,'\u0327':cedilla}
CAPS='ÁÀÂÄÃÅÉÈÊËÍÌÎÏÓÒÔÖÕÚÙÛÜÇÑ'
LOWER='áàâäāãåăéèêëēĕíìîïīĭóòôöōõŏúùûüūŭçñ'
ALL=CAPS+LOWER

def outline(font,ch):
    gs=font.getGlyphSet(); pen=RecordingPen(); gs[font.getBestCmap()[ord(ch)]].draw(pen); out=[]
    for op,a in pen.value:
        if op=='moveTo': s0=a[0]; segs=[]
        elif op=='lineTo': segs.append(('l',a[0]))
        elif op=='curveTo': segs.append(('c',*a))
        elif op in('closePath','endPath'): out.append((s0,segs))
    return out

def compose(font,ch,slant):
    base,mark=unicodedata.normalize('NFD',ch)
    cont=outline(font,base); adv=font['hmtx'][font.getBestCmap()[ord(base)]][0]
    if base=='i':   # drop the tittle
        cont=[c for c in cont if bbox([c])[1]<400]
    P=np.array([p for c in cont for p in pts([c])]); top=P[:,1].max()
    t=math.tan(math.radians(slant))
    if mark=='\u0327':
        low=P[(P[:,1]<40)]; cx=(low[:,0].min()+low[:,0].max())/2-(18 if slant else 0); y=0
        m=cedilla()
    else:
        cap=base.isupper()
        if base=='i': band=P[(P[:,1]>300)]
        elif cap: band=P[(P[:,1]>top*0.84)]
        else: band=P[(P[:,1]>330)&(P[:,1]<460)]
        # bring the top band back to a common height before centring, so the slant does not skew it
        ref=(655 if cap else 400)
        u=band[:,0]-(band[:,1]-ref)*t
        cx=(u.min()+u.max())/2
        y=(top+38) if cap else 478
        m=MARK[mark]()
        if cap: m=[tmap([c],lambda p:(p[0],p[1]*0.82))[0] for c in m]
        cx+=(y+60-ref)*t
    lean=t*0.45
    m=[tmap([c],lambda p:(cx+p[0]+p[1]*lean,y+p[1]))[0] for c in m]
    return cont+orient(m), adv

def add(path,out,slant):
    font=TTFont(path); new={}
    for ch in ALL:
        new[ch]=compose(TTFont(path),ch,slant)
    td=font['CFF '].cff[0]; order=font.getGlyphOrder()[:]
    for ch,(cont,adv) in new.items():
        name='uni%04X'%ord(ch)
        if ord(ch) in font.getBestCmap(): continue
        pen=T2CharStringPen(adv,None)
        for s0,segs in cont:
            pen.moveTo(s0)
            for s in segs:
                pen.lineTo(s[1]) if s[0]=='l' else pen.curveTo(*s[1:])
            pen.closePath()
        cs=pen.getCharString(td.Private,td.GlobalSubrs)
        td.CharStrings.charStringsIndex.append(cs)
        td.CharStrings.charStrings[name]=len(td.CharStrings.charStringsIndex)-1
        td.charset.append(name) if name not in td.charset else None
        order.append(name) if name not in order else None
        font['hmtx'][name]=(adv,int(bbox(cont)[0]))
        for tb in font['cmap'].tables:
            if tb.isUnicode(): tb.cmap[ord(ch)]=name
    font.setGlyphOrder(order)
    font.save(out)
