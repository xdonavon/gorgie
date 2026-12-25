from fontTools.ttLib import TTFont
V='1.001'
for s in ('Light','Regular','Bold','Italic'):
    old=TTFont(f'/home/claude/gorgie/fonts/GorgieOldStyle-{s}.otf'); f=TTFont(f'out/final/GorgieOldStyle-{s}.otf')
    for i in (0,5,10,13,14):
        v=old['name'].getDebugName(i)
        if i==5: v=f'Version {V}'
        if v: f['name'].setName(v,i,3,1,0x409); f['name'].setName(v,i,1,0,0)
    f['head'].fontRevision=float(V)
    f.save(f'/home/claude/gorgie/fonts/GorgieOldStyle-{s}.otf'); f.flavor='woff2'; f.save(f'/home/claude/gorgie/fonts/GorgieOldStyle-{s}.woff2')
