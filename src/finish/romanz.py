"""s43 roman -> s44: longer bottom bar on Z and z (2026-12-23). Run before exporting."""
import os, accents, beaut
from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
from italic import bbox
src='/home/claude/work/s43/GorgieOldStyle-Regular.otf'; dst='/home/claude/work/s44/GorgieOldStyle-Regular.otf'
os.makedirs(os.path.dirname(dst),exist_ok=True)
font=TTFont(src); td=font['CFF '].cff[0]; cmap=font.getBestCmap()
for ch,(d,ymax,xmin) in {'Z':(30,230,250),'z':(20,135,160)}.items():
    name=cmap[ord(ch)]; cont=beaut.long_bar(accents.outline(TTFont(src),ch),d,ymax,xmin)
    adv=font['hmtx'][name][0]+d
    pen=T2CharStringPen(adv,None)
    for a,segs in cont:
        pen.moveTo(a)
        for s in segs: pen.lineTo(s[1]) if s[0]=='l' else pen.curveTo(*s[1:])
        pen.closePath()
    td.CharStrings[name]=pen.getCharString(td.Private,td.GlobalSubrs)
    font['hmtx'][name]=(adv,int(bbox(cont)[0]))
font.save(dst)
