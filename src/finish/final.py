"""Light, Regular, Bold, Italic. OTFs in out/final; woff2 only with --woff2."""
import os, sys, subprocess, align, space, fixes, dollar
os.makedirs('out/final',exist_ok=True)
align.align('/home/claude/work/s45/GorgieOldStyle-Regular.otf','out/final/base-r.otf',0)
align.align('out/GorgieOldStyle-Italic.otf','out/final/base-i.otf',24.5)
s=open('export.py').read()
s=s.replace("OUT='/home/claude/work/out/'","OUT='out/final/'")
s=s.replace("'/home/claude/work/s45/GorgieOldStyle-Regular.otf'","'out/final/base-r.otf'").replace("'out/GorgieOldStyle-Italic.otf'","'out/final/base-i.otf'")
s=s.replace("('Regular',","('Light',").replace("; f.flavor='woff2'; f.save(OUT+f'GorgieOldStyle-{style}.woff2')","")
exec(compile(s,'export','exec'),{})
import amp; amp.add('out/final/GorgieOldStyle-Light.otf')
h=open('heavy.py').read()
for style,dx,dy,w in (('Regular',9,6,400),('Bold',20,9,700)):
    t=h.replace("DX,DY=9,6",f"DX,DY={dx},{dy}").replace("'/home/claude/work/out/GorgieOldStyle-Regular.otf'","'out/final/GorgieOldStyle-Light.otf'").replace("font.save('heavy.otf')",f"font.save('out/final/GorgieOldStyle-{style}.otf')")
    exec(compile(t,'heavy','exec'),{})
for style in ('Regular','Bold'): amp.add(f'out/final/GorgieOldStyle-{style}.otf',style)
from fontTools.ttLib import TTFont
for style,w in (('Light',300),('Regular',400),('Bold',700),('Italic',400)):
    p=f'out/final/GorgieOldStyle-{style}.otf'
    align.winding(p)
    f=TTFont(p); f['OS/2'].usWeightClass=w
    for r in f['name'].names:
        if r.nameID==1: r.string='Gorgie Old Style'
        if r.nameID==2: r.string=style
        if r.nameID==4: r.string=f'Gorgie Old Style {style}'
        if r.nameID==6: r.string=f'GorgieOldStyle-{style}'
    f.save(p)
    if style=='Italic': fixes.apply(p)
    fixes.tails(p,style)
    dollar.add(p,style)
    space.space(p,p); f=TTFont(p)
    if '--woff2' in sys.argv: f.flavor='woff2'; f.save(f'/home/claude/work/out/GorgieOldStyle-{style}.woff2')
    print('ok',style)
