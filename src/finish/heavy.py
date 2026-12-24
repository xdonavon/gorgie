"""Heavier Regular from the approved roman: offset the outlines (dx on stems, dy on hairlines)."""
import pathops, sys
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.qu2cuPen import Qu2CuPen
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.boundsPen import BoundsPen
DX,DY=9,6; S=DX/DY; H=660
def fat(gs,name):
    rec=RecordingPen(); gs[name].draw(rec)
    if not rec.value: return None
    def path():
        p=pathops.Path(); pen=p.getPen()
        for op,a in rec.value: getattr(pen,op)(*[(x,y*S) for x,y in a])
        return p
    st=path(); st.stroke(2*DX,pathops.LineCap.BUTT_CAP,pathops.LineJoin.MITER_JOIN,2.4); st.convertConicsToQuads()
    u=pathops.op(path(),st,pathops.PathOp.UNION); u.simplify()
    out=RecordingPen(); u.draw(Qu2CuPen(out,max_err=1.0,all_cubic=True))
    clean=[]; cur=None
    for op,a in out.value:      # drop the tiny steps the offset leaves at serif tips
        if a and op!='moveTo' and cur and abs(a[-1][0]-cur[0])+abs(a[-1][1]/S-cur[1]/S)<7: continue
        clean.append((op,a)); cur=a[-1] if a else None
    out.value=clean
    f=lambda p:(p[0]+DX-1,(p[1]/S+DY)*H/(H+2*DY))
    return [(op,[f(p) for p in a]) for op,a in out.value]
font=TTFont('/home/claude/work/out/GorgieOldStyle-Regular.otf'); gs=font.getGlyphSet(); td=font['CFF '].cff[0]
new={}
for n in font.getGlyphOrder():
    v=fat(gs,n); adv=font['hmtx'][n][0]
    if v is None: continue
    new[n]=(v,adv+2*DX-2)
for n,(v,adv) in new.items():
    pen=T2CharStringPen(adv,None); b=BoundsPen(None)
    for op,a in v: getattr(pen,op)(*a); getattr(b,op)(*a)
    td.CharStrings[n]=pen.getCharString(td.Private,td.GlobalSubrs)
    font['hmtx'][n]=(adv,int(b.bounds[0]))
font.save('heavy.otf')
