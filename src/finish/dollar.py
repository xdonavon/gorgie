"""The $, after the 1907 machinery page: a small S with ball ends like the f's,
and two thin slanted strokes through it. Proportions are in units of the printed figures."""
import math, pathops
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
import amp

BOT,TOP,W=-22,438,335          # the small S
S0,S1=-122,526                 # foot and head of the strokes
# the S: its own spine, each end curled into a ball like the f's
TILT=0.12        # the S tips back to the left
ROT=6            # and is turned a little further, right side rising (degrees)
ESS="""175,460
250,460 318,436 318,400|318,380 303,365 282,365|262,365 251,377 246,394|240,416 214,432 174,432
122,432 88,412 88,378|88,338 118,314 190,287|275,256 315,222 315,156|315,68 252,3 162,3
82,3 -22,12 -22,54|-22,76 -3,94 22,92|60,89 100,44 164,44|214,44 256,82 256,140|256,194 222,198 146,222
61,253 20,290 20,353|20,416 88,460 175,460"""
T={'Light':22,'Regular':31,'Bold':44,'Italic':31}
GAP=84                         # centre to centre

def add(path,style):
    f=TTFont(path); cm=f.getBestCmap(); n=cm[ord('$')]
    lean=math.tan(math.radians(-f['post'].italicAngle)) if style=='Italic' else 0
    mv=lambda x,y:(60+10+x-(y-219)*TILT+(y+BOT)*lean, y+BOT)
    lines=ESS.split('\n')
    c,sn=math.cos(math.radians(ROT)),math.sin(math.radians(ROT))
    def pt(q):
        x,y=map(float,q.split(',')); x,y=x-160,y-230
        return (160+x*c-y*sn, 230+x*sn+y*c)
    v=[('moveTo',[mv(*pt(lines[0]))])]+[('curveTo',[mv(*pt(q)) for q in seg.split()]) for l in lines[1:] for seg in l.split('|')]+[('closePath',[])]
    if style=='Light': v=amp.thinned(v,7)
    if style=='Bold': v=amp.fattened(v,9)
    out=pathops.Path(); pen=out.getPen()
    for op,a in v: getattr(pen,op)(*a)
    slope=0.055+lean; mid=60+W/2; ym=(S0+S1)/2; t=T[style]/2
    for side in (-1,1):
        X=lambda y:mid+side*GAP/2+(y-(BOT+TOP)/2)*slope+(BOT+TOP)/2*lean
        q=pathops.Path(); p=q.getPen()
        p.moveTo((X(S0)-t,S0)); p.lineTo((X(S1)-t,S1)); p.lineTo((X(S1)+t,S1)); p.lineTo((X(S0)+t,S0)); p.closePath()
        out=pathops.op(out,q,pathops.PathOp.UNION)
    top=f['CFF '].cff.topDictIndex[0]; priv=top.Private
    adv=int(W+120)
    cs=T2CharStringPen(adv-getattr(priv,'nominalWidthX',0),None); out.draw(cs)
    top.CharStrings[n]=cs.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    f['hmtx'][n]=(adv,int(round(out.bounds[0])))
    f.save(path)
