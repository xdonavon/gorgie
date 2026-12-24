"""s44 -> s45: redrawn spots in roman 6, 8, Y (2026-12-23). s45 is the roman to export."""
import os, accents
from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
from beaut import P
src='/home/claude/work/s44/GorgieOldStyle-Regular.otf'; dst='/home/claude/work/s45/GorgieOldStyle-Regular.otf'
os.makedirs(os.path.dirname(dst),exist_ok=True)
font=TTFont(src); td=font['CFF '].cff[0]; cmap=font.getBestCmap()
new={}
# 6: smooth counter on the left, clean join of arm and bowl
new['6']=P("""M 253,-10 C 105,-10 34,141 34,271 C 34,452 153,572 316,627
C 336,634 373,652 390,639 C 390,621 379,623 364,618 C 268,586 196,557 147,460
C 141,447 127,428 127,414 C 162,427 204,432 253,432 C 375,432 456,334 456,215
C 456,99 376,-10 253,-10 Z
M 379,203 C 379,341 334,407 239,407 C 162,407 101,333 101,229
C 101,105 164,10 251,10 C 338,10 379,96 379,203 Z""")
# 8: clean left crotch, even bottom
new['8']=P("""M 248,-10 C 137,-10 31,73 31,183 C 31,262 92,329 169,369
C 105,406 65,455 65,523 C 65,604 162,660 240,660 C 322,660 421,591 421,516
C 421,424 332,422 318,392 C 329,376 356,348 371,337 C 420,299 459,237 459,174
C 459,70 359,-10 248,-10 Z
M 367,517 C 367,598 301,634 229,634 C 166,634 118,612 118,552
C 118,488 190,447 236,418 C 247,411 263,397 275,397 C 322,397 367,463 367,517 Z
M 407,146 C 407,228 332,282 269,321 C 249,334 229,349 209,349
C 144,349 87,260 87,185 C 87,90 155,16 250,16 C 344,16 407,66 407,146 Z""")
# Y: right side of the stem falls straight from the arm
y=accents.outline(TTFont(src),'Y'); a,segs=y[0]
i=next(k for k,s in enumerate(segs) if s[0]=='l' and abs(s[1][0]-356)<2 and abs(s[1][1]-211)<2)
segs[i]=('l',(363.,225.)); segs[i+1]=('c',(355.,208.),(353.,193.),(353.,170.))
segs[i+2]=('c',(353.,82.),(372.,28.),(442.,11.))
new['Y']=y
from compose import orient
for ch,cont in new.items():
    name=cmap[ord(ch)]; adv=font['hmtx'][name][0]; cont=orient(cont)
    pen=T2CharStringPen(adv,None)
    for a,segs in cont:
        pen.moveTo(a)
        for s in segs: pen.lineTo(s[1]) if s[0]=='l' else pen.curveTo(*s[1:])
        pen.closePath()
    td.CharStrings[name]=pen.getCharString(td.Private,td.GlobalSubrs)
font.save(dst)
