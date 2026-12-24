import json, pickle, numpy as np
from PIL import Image
from scipy import ndimage as ndi

U = '/mnt/user-data/uploads/'
W = '/home/claude/work/'
SRC = {
 'p6': (W+'p-06.png', 'ATF specimen (Ronaldson Series) p.78'),
 'p5': (W+'p-05.png', 'ATF specimen (Ronaldson Series) p.77'),
 'p4': (W+'p-04.png', 'ATF specimen (Ronaldson Series) p.76'),
 'd0': (W+'d-000.jpg', 'ATF Desk Book p.488'),
 'd1': (W+'d-001.jpg', 'ATF Desk Book p.489'),
 'lard': (U+'tumblr_bed4c3185f3bf8691454b9e7f50424a4_b0c248e6_2048.jpg', 'Lard Machinery page, 1907'),
 'msj': (U+'tumblr_83ad459b97d1f392e0b50144a566e4da_5dc06009_1280.jpg', 'MacKellar, Smiths & Jordan specimen p.93'),
}
# (source, size group, box, text). Order = priority.
def L(s, g, box, t): return (s, g, box, t)
X0, X1 = 95, 1385
lines = [
 L('p6','48',(X0,1440,X1,1610),'ESTABLISHED'),
 L('p6','48',(X0,1660,X1,1850),'JamesRonaldson'),
 L('p6','48',(X0,1855,X1,2045),'ofScotland,came'),
 L('p6','36',(X0,845,X1,978),'KINDREDFATHER'),
 L('p6','36',(X0,1005,X1,1150),'JamesRonaldsonwas'),
 L('p6','36',(X0,1150,X1,1300),'bornin1768,anddied'),
 L('p6','30',(X0,190,X1,295),'FACINGWESTWARD'),
 L('p6','30',(X0,335,X1,455),'JamesRonaldsoncameto'),
 L('p6','30',(X0,455,X1,578),'thiscountryinthesailing-'),
 L('p6','30',(X0,578,X1,702),'vesselProvidence,in1794.'),
 L('d0','d48',(105,245,985,382),'EQUESTRIAN'),
 L('d0','d48',(105,385,985,515),'Rodethroughthe'),
 L('d0','d48',(105,518,985,648),'naturaltunnel76'),
 L('d0','d36',(105,750,985,838),'ROMEOANDIAGO'),
 L('d0','d36',(105,850,985,950),'DramaticSocietywas'),
 L('d0','d36',(105,955,985,1052),'startedbyyouths3164'),
 L('d0','d30',(105,1155,985,1225),'FEMININEALARMED'),
 L('d0','d30',(105,1245,975,1325),'Greatexcitementprevailed'),
 L('d0','d30',(105,1328,985,1405),'inthevillageonaccountof'),
 L('p5','24',(X0,1262,X1,1352),'UNWEARIEDMERCHANT'),
 L('p5','24',(X0,1380,X1,1480),'JamesRonaldsonarrivedinthis'),
 L('p5','24',(X0,1678,X1,1775),'withArchibaldBinny,whomhe'),
 L('p5','24',(X0,1580,X1,1678),'thisherenewedhisacquaintance'),
 L('p5','24',(X0,1975,X1,2068),'Ronaldsoncarriedonabakery.'),
 L('d1','d24',(25,245,895,307),'EXHIBITATOURSTORE'),
 L('d1','d24',(25,515,895,580),'manifestdestiny,andthat2364'),
 L('p4','a12',(1052,950,1275,1008),'VWXYZ'),
 L('p4','a12',(225,1032,385,1082),'12345'),
 L('p4','a12',(1180,1032,1345,1085),'67890'),
 L('p4','a12',(455,642,580,692),'1796;'),
 L('lard','lz',(66,1438,150,1464),'frozen'),
 L('lard','lj',(292,1530,427,1566),'judgement'),
 L('lard','l$',(486,1152,582,1182),'$400.00'),
 L('lard','lc',(404,1811,468,1842),'side:'),
]

pages = {}
def page(k):
    if k not in pages: pages[k] = np.asarray(Image.open(SRC[k][0]).convert('L'), float)
    return pages[k]

def otsu(a):
    h = np.histogram(a, 256, (0,256))[0].astype(float); p = h/h.sum()
    w = np.cumsum(p); m = np.cumsum(p*np.arange(256))
    v = (m[-1]*w-m)**2/np.maximum(w*(1-w), 1e-9)
    return np.argmax(v)+0.5

def binarize(k, box):
    x0,y0,x1,y1 = box
    c = page(k)[y0:y1, x0:x1]
    c = np.asarray(Image.fromarray(c.astype(np.uint8)).resize((c.shape[1]*4, c.shape[0]*4), Image.LANCZOS), float)
    sig = {'p6':2.6,'p5':2.6,'p4':2.6,'d0':1.6,'d1':1.6}.get(k, 2.2)
    c = ndi.gaussian_filter(c, sig)
    t = otsu(c)
    if k in ('d0','d1'):
        lo, hi = np.percentile(c, 3), np.percentile(c, 80); t = lo + 0.68*(hi-lo)
    if k in ('p5','p6'): t = 135
    if k == 'p4': t = 178
    if k == 'lard':
        lo, hi = np.percentile(c, 3), np.percentile(c, 80); t = lo + 0.62*(hi-lo)
    return c < t

def clusters(mask, text):
    lab, n = ndi.label(mask)
    obj = ndi.find_objects(lab)
    H = mask.shape[0]
    items = []
    for i,sl in enumerate(obj):
        ys, xs = sl
        area = (lab[sl]==i+1).sum()
        if area < 120: continue
        # slivers bleeding in from neighbouring lines
        if (ys.start == 0 or ys.stop == H) and (ys.stop-ys.start) < H*0.2: continue
        items.append(dict(ids=[i+1], x0=xs.start, x1=xs.stop, y0=ys.start, y1=ys.stop, area=area))
    items.sort(key=lambda d: d['x0'])
    out = []
    for it in items:
        merged = False
        for o in out[-3:]:
            ov = min(o['x1'], it['x1']) - max(o['x0'], it['x0'])
            minw = min(o['x1']-o['x0'], it['x1']-it['x0'])
            vov = min(o['y1'], it['y1']) - max(o['y0'], it['y0'])
            if ov > 0.35*minw and vov <= 6:
                o['ids'] += it['ids']; o['area'] += it['area']
                for a in ('x0','y0'): o[a] = min(o[a], it[a])
                for a in ('x1','y1'): o[a] = max(o[a], it[a])
                merged = True; break
        if not merged: out.append(it)
    out.sort(key=lambda d: d['x0']+d['x1'])
    while len(out) > len(text):
        g = [(out[i+1]['x0']-out[i]['x1'], max(out[i+1]['x1'],out[i]['x1'])-out[i]['x0'], i) for i in range(len(out)-1)]
        i = min(g)[2]; a, b = out[i], out.pop(i+1)
        a['ids'] += b['ids']
        for k in ('x0','y0'): a[k] = min(a[k], b[k])
        for k in ('x1','y1'): a[k] = max(a[k], b[k])
    return lab, out

if __name__ == '__main__':
    res = []
    for n,(s,g,box,text) in enumerate(lines):
        lab, cl = clusters(binarize(s, box), text)
        ok = len(cl) == len(text)
        print(n, s, g, len(text), len(cl), 'OK' if ok else 'MISMATCH '+text)
        glyphs = []
        for d,ch in zip(cl, text):
            m = np.isin(lab[d['y0']:d['y1'], d['x0']:d['x1']], d['ids'])
            glyphs.append(dict(ch=ch, mask=m, y0=d['y0'], y1=d['y1'], x0=d['x0'], x1=d['x1']))
        res.append(dict(n=n, src=s, group=g, box=box, text=text, ok=ok, glyphs=glyphs))
        # debug strip
        mk = binarize(s, box)
        from PIL import ImageDraw
        im = Image.fromarray((~mk*255).astype(np.uint8)).convert('RGB'); dr = ImageDraw.Draw(im)
        for i,d in enumerate(cl):
            dr.rectangle([d['x0'],d['y0'],d['x1'],d['y1']], outline=(255,0,0), width=2)
            dr.text((d['x0']+2, 2), text[i] if i < len(text) and ord(text[i])<128 else '?', fill=(0,0,255))
        im.thumbnail((1600,400)); im.save(W+'crops/l%02d.png'%n)
    pickle.dump(res, open(W+'lines.pkl','wb'))
