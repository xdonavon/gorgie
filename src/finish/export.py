"""Final woff2s: roman from s45, italic from out/, accents added, accented letters kern like their bases."""
import unicodedata, accents
from fontTools.pens.recordingPen import RecordingPen
from fontTools.ttLib import TTFont
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
OUT='/home/claude/work/out/'
for style,src,slant in (('Regular','/home/claude/work/s45/GorgieOldStyle-Regular.otf',0),('Italic','out/GorgieOldStyle-Italic.otf',24.5)):
    otf=OUT+f'GorgieOldStyle-{style}.otf'
    accents.add(src,otf,slant)
    f=TTFont(otf); cm=f.getBestCmap()
    alts={}
    for ch in accents.ALL:
        if ord(ch) in cm: alts.setdefault(cm[ord(unicodedata.normalize('NFD',ch)[0])],[]).append(cm[ord(ch)])
    pairs={}
    for lk in f['GPOS'].table.LookupList.Lookup:
        for st in lk.SubTable:
            for first,ps in zip(st.Coverage.glyphs,st.PairSet):
                for r in ps.PairValueRecord: pairs[first,r.SecondGlyph]=r.Value1.XAdvance
    full={(a2,b2):v for (a,b),v in pairs.items() for a2 in [a]+alts.get(a,[]) for b2 in [b]+alts.get(b,[])}
    # accents must clear the letter before and after them
    import numpy as np
    from italic import pts
    ys=np.arange(-260,900,4)
    def prof(g,side):
        pen=RecordingPen(); f.getGlyphSet()[g].draw(pen); polys=[]; cur=[]
        c=[]
        for op,a in pen.value:
            if op=='moveTo': st_=a[0]; sg=[]
            elif op=='lineTo': sg.append(('l',a[0]))
            elif op=='curveTo': sg.append(('c',*a))
            else: c.append((st_,sg))
        out=np.full(len(ys),np.nan)
        polys=[np.array(list(pts([k]))) for k in c]
        for i,y in enumerate(ys):
            xs=[]
            for q in polys:
                a=q; b=np.roll(q,-1,0); m=((a[:,1]-y)*(b[:,1]-y)<=0)&(a[:,1]!=b[:,1])
                xs+=list(a[m,0]+(y-a[m,1])*(b[m,0]-a[m,0])/(b[m,1]-a[m,1]))
            if xs: out[i]=max(xs) if side=='r' else min(xs)
        return out
    marked={cm[ord(c)] for c in accents.ALL if ord(c) in cm}
    plain_=[cm[ord(c)] for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz' if ord(c) in cm]
    if slant: plain_+=[cm[ord(c)] for c in '0123456789.,:;!?$&\'"\u2018\u2019\u201c\u201d-\u2013\u2014()' if ord(c) in cm]
    R={g:prof(g,'r') for g in set(plain_)|marked}; L={g:prof(g,'l') for g in set(plain_)|marked}
    moved=0
    for a in R:
        for b in L:
            if not slant and a not in marked and b not in marked: continue
            rr=R[a]; ll=L[b]
            near=[np.nan_to_num(np.roll(ll,k),nan=1e6) for k in range(-5,6)]
            gap=np.min(np.minimum.reduce(near)+f['hmtx'][a][0]-np.nan_to_num(rr,nan=-1e6))+full.get((a,b),0)
            if gap<22 and gap<1e5: full[a,b]=int(round(full.get((a,b),0)+22-gap)); moved+=1
    print('accent pairs opened',moved)
    del f['GPOS']
    addOpenTypeFeaturesFromString(f,'languagesystem DFLT dflt; languagesystem latn dflt;\nfeature kern {\n'+''.join(f'pos \\{a} \\{b} {v};\n' for (a,b),v in full.items())+'} kern;\n')
    for r in f['name'].names:
        if r.nameID==5: r.string='Version 1.000'
    f['head'].fontRevision=1.0
    f.save(otf); f.flavor='woff2'; f.save(OUT+f'GorgieOldStyle-{style}.woff2')
    print(style,len(f.getBestCmap()),'chars',len(pairs),'->',len(full),'pairs')
