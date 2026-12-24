"""One cap height, one x-height, one ascender; round tops overshoot alike. Also winding for CFF."""
import math, numpy as np, pathops
import accents
from italic import pts, area, orient, reverse, bbox
from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
T=math.tan(math.radians(24.5))
TARGET={}
for s,t in (('ABDEFHIJKLMNPRTUVWXYZ',660),('CGOQS',670),('uvwxyz',400),('acegmnopqrs',409),('bdfhkl',675),
            ('1457',400),('0239',409),('68',675)):
    for c in s: TARGET[c]=t

def write(font,ch,cont):
    name=font.getBestCmap()[ord(ch)] if len(ch)==1 else ch
    td=font['CFF '].cff[0]; adv=font['hmtx'][name][0]
    pen=T2CharStringPen(adv,None)
    for a,segs in cont:
        pen.moveTo(a)
        for s in segs: pen.lineTo(s[1]) if s[0]=='l' else pen.curveTo(*s[1:])
        pen.closePath()
    td.CharStrings[name]=pen.getCharString(td.Private,td.GlobalSubrs)
    font['hmtx'][name]=(adv,int(bbox(cont)[0]) if cont else 0)

def top(c): return max(p[1] for p in pts(c))

def align(src,dst,slant):
    font=TTFont(src); k=T if slant else 0; orig=TTFont(src)
    def warp(c,ref,t,over=0.2):
        def f(p):
            x,y=p
            if y<=0: return (x,y)
            n=y*t/ref if y<=ref else t+(y-ref)*over
            return (x+(n-y)*k,n)
        return [(f(a),[(s[0],)+tuple(f(q) for q in s[1:]) for s in segs]) for a,segs in c]
    for ch,t in TARGET.items():
        if ord(ch) not in font.getBestCmap() or (slant and ch=='J'): continue
        c=accents.outline(orig,ch)
        if ch in 'ij': continue
        ref=top(c)
        if ch in 'EFT':   # the bar, not the beak
            ref=max(s[1][1] for a,segs in c for s in segs if s[0]=='l' and 600<s[1][1]<680)
        if not slant and ch=='d': ref=673
        if not slant and ch=='q': ref=405
        if not slant and ch=='5': ref=451
        if slant and ch=='p':    # the loop sits on the x-height; the tip rises over it, to the t's height
            write(font,ch,warp(c,398,t,(514-t)/(ref-398))); continue
        write(font,ch,warp(c,ref,t))
    for ch in 'ij':       # stem to x-height, dot stays
        c=accents.outline(orig,ch)
        low=[x for x in c if bbox([x])[1]<400]; dot=[x for x in c if bbox([x])[1]>=400]
        write(font,ch,warp(low,top(low),400)+dot)
    font.save(dst)

def winding(path):
    """CFF wants outer contours anticlockwise, with no overlaps."""
    font=TTFont(path); orig=TTFont(path); gs=orig.getGlyphSet()
    from fontTools.pens.recordingPen import RecordingPen
    for name in font.getGlyphOrder():
        p=pathops.Path(); gs[name].draw(p.getPen()); p.simplify(); p.convertConicsToQuads()
        r=RecordingPen(); p.draw(r); out=[]
        for op,a in r.value:
            if op=='moveTo': s0=a[0]; segs=[]
            elif op=='lineTo': segs.append(('l',a[0]))
            elif op=='curveTo': segs.append(('c',*a))
            elif op=='qCurveTo':
                prev=segs[-1][-1] if segs else s0
                for i,q in enumerate(a[:-1]):
                    end=a[-1] if i==len(a)-2 else tuple((q[j]+a[i+1][j])/2 for j in (0,1))
                    segs.append(('c',tuple(prev[j]+2/3*(q[j]-prev[j]) for j in (0,1)),tuple(end[j]+2/3*(q[j]-end[j]) for j in (0,1)),end))
                    prev=end
            elif segs:
                if segs[-1][-1]!=s0: segs.append(('l',s0))
                if len(segs)>1: out.append((s0,segs))
        if out: write(font,name,[reverse(c) for c in orient(out)])
    font.save(path)
