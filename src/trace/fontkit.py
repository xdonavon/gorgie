#!/usr/bin/env python3
"""Scanned specimen pages -> OTF, WOFF2 and a character map.

    python3 -I fontkit.py project.json [--out out] [--cut-only]

Needs: numpy pillow scipy fonttools brotli potracer playwright (+ Chromium).
Always look at out/debug/*.png before trusting a build. A matching count
does not prove that each cut carries the right letter.
"""
import argparse, base64, html, io, json, pathlib, string
import numpy as np
import potrace
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
try:
    import refine as rf
except ImportError:
    rf = None
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
from fontTools.agl import UV2AGL
from fontTools.feaLib.builder import addOpenTypeFeaturesFromString
from fontTools.fontBuilder import FontBuilder
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.ttLib import TTFont

CAP = 660                                  # cap height, units per 1000 em
XH_SET, CAP_SET = 'unmvwxzr', 'EHIFDBLTNMKPRXZ'
# Characters that do not sit on the baseline. Assumes old-style figures.
OFF_BASE = 'gjpqyQJ,;34579$\u2014\u2019-:'
DESCENDERS = 'gjpqyQJ34579'
OVERSHOOT = 'oOcCeGSsbdU0268'
med = lambda v: float(np.median(v))


def otsu(a):
    h = np.histogram(a, 256, (0, 256))[0].astype(float)
    p = h / h.sum()
    w, m = np.cumsum(p), np.cumsum(p * np.arange(256))
    return np.argmax((m[-1] * w - m) ** 2 / np.maximum(w * (1 - w), 1e-9)) + 0.5


def binarize(page, src, box, blur_scale=1.0):
    """4x upscale, blur, threshold. 'threshold' is a grey level;
    'threshold_ratio' places it between ink (0) and paper (1)."""
    x0, y0, x1, y1 = box
    c = Image.fromarray(page[y0:y1, x0:x1])
    c = np.asarray(c.resize((c.width * 4, c.height * 4), Image.LANCZOS), float)
    c = ndi.gaussian_filter(c, src.get('blur', 2.2) * blur_scale)
    if 'threshold' in src:
        t = src['threshold']
    elif 'threshold_ratio' in src:
        lo, hi = np.percentile(c, 3), np.percentile(c, 80)
        t = lo + src['threshold_ratio'] * (hi - lo)
    else:
        t = otsu(c)
    return c < t


def clusters(mask, count, min_area=120):
    """Connected shapes, left to right, joined until there are `count`."""
    lab, _ = ndi.label(mask)
    H = mask.shape[0]
    items = []
    for i, (ys, xs) in enumerate(ndi.find_objects(lab)):
        if (lab[ys, xs] == i + 1).sum() < min_area:
            continue                                   # dust
        if (ys.start == 0 or ys.stop == H) and ys.stop - ys.start < H * 0.2:
            continue                                   # neighbouring line
        items.append(dict(ids=[i + 1], x0=xs.start, x1=xs.stop, y0=ys.start, y1=ys.stop))

    def join(a, b):
        a['ids'] += b['ids']
        for k in ('x0', 'y0'):
            a[k] = min(a[k], b[k])
        for k in ('x1', 'y1'):
            a[k] = max(a[k], b[k])

    out = []
    for it in sorted(items, key=lambda d: d['x0']):
        for o in out[-3:]:                             # dots of i j : ;
            ov = min(o['x1'], it['x1']) - max(o['x0'], it['x0'])
            minw = min(o['x1'] - o['x0'], it['x1'] - it['x0'])
            vov = min(o['y1'], it['y1']) - max(o['y0'], it['y0'])
            if ov > 0.35 * minw and vov <= 6:
                join(o, it)
                break
        else:
            out.append(it)
    out.sort(key=lambda d: d['x0'] + d['x1'])
    while len(out) > count:                            # broken hairlines
        i = min((out[i + 1]['x0'] - out[i]['x1'],
                 max(out[i + 1]['x1'], out[i]['x1']) - out[i]['x0'], i)
                for i in range(len(out) - 1))[2]
        join(out[i], out.pop(i + 1))
    return lab, out


def cut(cfg, root, out):
    pages, res = {}, []
    (out / 'debug').mkdir(parents=True, exist_ok=True)
    for n, (s, group, box, text) in enumerate(cfg['lines']):
        src = cfg['sources'][s]
        if s not in pages:
            pages[s] = np.asarray(Image.open(root / src['path']).convert('L'))
        mask = binarize(pages[s], src, box, cfg.get('blur_scale', 1.0))
        lab, cl = clusters(mask, len(text), src.get('min_area', 120))
        if len(cl) != len(text):
            print(f'MISMATCH line {n}: {len(cl)} shapes for {text!r}')
        im = Image.fromarray((~mask * 255).astype(np.uint8)).convert('RGB')
        dr = ImageDraw.Draw(im)
        glyphs = []
        for d, ch in zip(cl, text):
            m = np.isin(lab[d['y0']:d['y1'], d['x0']:d['x1']], d['ids'])
            glyphs.append(dict(ch=ch, mask=m, **{k: d[k] for k in ('x0', 'x1', 'y0', 'y1')}))
            dr.rectangle([d['x0'], d['y0'], d['x1'], d['y1']], outline=(255, 0, 0), width=2)
            dr.text((d['x0'] + 2, 2), ch if ord(ch) < 128 else '?', fill=(0, 0, 255))
        im.thumbnail((1600, 400))
        im.save(out / 'debug' / f'line{n:02d}.png')
        res.append(dict(src=s, group=group, box=box, glyphs=glyphs))
    return res


def trace(mask, s, base_px, y0):
    pad = np.pad(mask, 4)
    # potracer fills False pixels, so the mask is inverted here
    path = potrace.Bitmap(~pad).trace(turdsize=60, alphamax=1.15, opticurve=True, opttolerance=1.0)

    def T(p):
        x = p.x if hasattr(p, 'x') else p[0]
        y = p.y if hasattr(p, 'y') else p[1]
        return (round((x - 4) * s), round((base_px - (y0 + y - 4)) * s))

    result = []
    for c in path:
        segs = []
        for g in c.segments:
            if g.is_corner:
                segs += [('l', T(g.c)), ('l', T(g.end_point))]
            else:
                segs.append(('c', T(g.c1), T(g.c2), T(g.end_point)))
        result.append((T(c.start_point), segs))
    return result


def shift(cont, dx=0, dy=0, fx=None):
    f = fx or (lambda p: (p[0] + dx, p[1] + dy))
    return [(f(a), [(s[0],) + tuple(f(p) for p in s[1:]) for s in segs]) for a, segs in cont]


def bounds(cont):
    pts = [a for a, _ in cont] + [p for _, sg in cont for s in sg for p in s[1:]]
    xs, ys = zip(*pts)
    return min(xs), min(ys), max(xs), max(ys)


def stem(mask):
    h, runs = mask.shape[0], []
    for row in mask[int(h * .45):int(h * .7)]:
        idx = np.flatnonzero(row)
        if len(idx):
            br = np.flatnonzero(np.diff(idx) > 1)
            runs.append(br[0] + 1 if len(br) else len(idx))
    return med(runs)


COUNTERS = {**{c: 1 for c in 'ADOPQRabdegopq046946'}, 'B': 2, '8': 2, '&': 1}


def counters(m):
    """Number of enclosed paper regions (counters) in a boolean mask."""
    lab, n = ndi.label(~np.pad(m, 1))
    return sum(1 for i in range(2, n + 1) if (lab == i).sum() > 0.002 * m.size)


def idealize(m, s, add, cut_r, close_u, smooth_u, hair_u=0):
    """Print is not perfect: close ink breaks, round off pixel wobble, then
    apply the weight.  All distances are in font units (s = units per pixel)."""
    rc, sg = close_u / s, smooth_u / s
    pad = int(max(rc, add / s, 0)) + int(3 * sg) + 6
    p = np.pad(m, pad)
    if rc >= 1:                                        # close gaps: dilate, then erode
        grown = ndi.distance_transform_edt(~p) <= rc
        p = ndi.distance_transform_edt(grown) > rc
        holes, n = ndi.label(~p)                       # specks of paper inside the ink
        for i, o in enumerate(ndi.find_objects(holes)):
            a = (holes[o] == i + 1).sum()
            if a < 0.0015 * p.shape[0] * p.shape[1] and not (o[0].start == 0 or o[1].start == 0):
                p[o] |= holes[o] == i + 1
    if hair_u:                                         # hairlines never thin below the floor
        from skimage.morphology import skeletonize
        sk = skeletonize(p)
        e = ndi.distance_transform_edt(p)
        r = hair_u / 2 / s
        thin = sk & (e < r)
        lab, n = ndi.label(thin, structure=np.ones((3, 3)))
        for i in range(1, n + 1):
            if (lab == i).sum() * s < 28:              # ignore skeleton stubs near tips
                thin[lab == i] = False
        if thin.any():
            p = p | (ndi.distance_transform_edt(~thin) <= r)
    sd = ndi.distance_transform_edt(p) - ndi.distance_transform_edt(~p)
    return ndi.gaussian_filter(sd, max(sg, 1.0)) > cut_r - add / s, pad


def outlines(cfg, res):
    for l in res:
        on = [g['y1'] for g in l['glyphs'] if g['ch'] not in OFF_BASE]
        l['base'] = med(on or [g['y1'] for g in l['glyphs']])

    def height(group, chars):
        v = [g['y1'] - g['y0'] for l in res if l['group'] == group
             for g in l['glyphs'] if g['ch'] in chars]
        return med(v) if v else None

    ref = cfg['reference_group']
    XH = CAP * height(ref, XH_SET) / height(ref, CAP_SET)

    def scale(group, ch):
        xh = height(group, XH_SET) or height(group, 'seoac0')
        cap = height(group, CAP_SET)
        if (ch.isupper() or not xh) and cap:
            return CAP / cap
        if not xh:
            raise SystemExit(f'group {group!r} has no letter to take a size from')
        return XH / xh

    def stem_units(group, ch):
        v = [stem(g['mask']) * scale(group, ch) for l in res if l['group'] == group
             for g in l['glyphs'] if g['ch'] == ch]
        return med(v) if v else None

    excess = {}
    for name, grp in cfg['groups'].items():
        e = grp.get('excess', 0)
        if isinstance(e, dict):                        # measure it
            a, b = stem_units(name, e['stem']), stem_units(ref, e.get('ref', e['stem']))
            e = a - b if a and b else 0
        excess[name] = e

    chosen = {}                                        # first line listed wins
    for l in res:
        for g in l['glyphs']:
            want = cfg.get('prefer_src', {}).get(g['ch'])
            if want and l['src'] != want:
                continue
            chosen.setdefault(g['ch'], (l, g))

    G = {}
    for ch, (l, g) in chosen.items():
        s, m, thinned = scale(l['group'], ch), g['mask'], 0
        m0 = m
        ex = excess.get(l['group'], 0)
        cut_r = 0.7 * ex / 2 / s if ex > 6 else 0
        thinned = round(ex * 0.7) if cut_r else 0
        y0 = g['y0']
        add = cfg.get('source_weight', {}).get(l['src'], cfg.get('weight', 0)) - cfg.get('adjust', {}).get(ch, 0)
        refine_on = cfg.get('refine') and (not cfg.get('refine_only') or ch in cfg['refine_only'])
        want = COUNTERS.get(ch, 0) if refine_on else 0
        for close_u in [cfg.get('close_glyph', {}).get(ch, cfg.get('close', 14))] + ([22, 30, 40] if want else []):
            m, pad = idealize(m0, s, add, cut_r, close_u, 3 if refine_on else cfg.get('smooth', 9), cfg.get('hair', 0) if refine_on else 0)
            if not want or counters(m) >= want:
                break
        if refine_on:
            polys = rf.polylines(m, s, pad, l['base'], y0)
            if ch.isalnum() and ch not in DESCENDERS:
                allp = np.vstack(polys)
                foot = allp[:, 1].min()
                if ch in 'EL':                         # spur hangs below the foot
                    sel = allp[:, 0] < allp[:, 0].min() + .45 * np.ptp(allp[:, 0])
                    foot = allp[sel, 1].min()
                dy = -foot - (10 if ch in OVERSHOOT else 0)
                polys = [p + np.array([0, dy]) for p in polys]
            sp = cfg.get('spec', {}).get('cap' if ch.isupper() or ch.isdigit() else 'lc')
            opts = dict(cfg.get('refine_opts', {}))
            opts.update(cfg.get('glyph_opts', {}).get(ch, {}))
            if l['group'] in cfg.get('soft_groups', []):      # tiny print: trust the shape, not the edge
                polys = [ndi.gaussian_filter1d(p, 4, axis=0, mode='wrap') for p in polys]
                opts.update(tol=7.5, corner_deg=55.0)
            hf = cfg.get('hair_floor'); kind_ = 'cap' if ch.isupper() or ch.isdigit() else 'lc'
            cont = rf.refine(polys, [0, CAP, round(XH)], spec=(sp['stem'], sp['bar']) if sp else None, hair=(hf[kind_] if hf else None), hair_floor=((hf['cap'], hf['lc']) if hf else None), serif=((kind_ == 'cap') if ch in cfg.get('serif_std', '') else None), **opts)
            if ch in cfg.get('yscale', {}):                          # scan was cut short: stretch above the baseline only
                f_ = cfg['yscale'][ch]
                sc = lambda q: (q[0], int(round(q[1] * f_)) if q[1] > 0 else q[1])
                cont = [(sc(st_), [tuple([s_[0]] + [sc(q) for q in s_[1:]]) for s_ in sg_]) for st_, sg_ in cont]
            for pt in sorted(cfg.get('patch', {}).get(ch, []), key=lambda d: (d['c'], -d['a'])):   # hand corrections, by segment slice
                st_, sg_ = list(cont[pt['c']][0]), list(cont[pt['c']][1])
                if 'start' in pt:
                    st_ = tuple(pt['start'])
                    if sg_[-1][0] == 'l':
                        sg_[-1] = ('l', st_)
                new_ = [tuple([s_[0]] + [tuple(q) for q in s_[1:]]) for s_ in pt['segs']]
                cont[pt['c']] = (st_, sg_[:pt['a']] + new_ + sg_[pt['b']:])
            if ch in cfg.get('redraw', []):                          # drawn from the shared numbers (redraw.py)
                import redraw; cont = redraw.glyph(ch)
            if ch in cfg.get('post', {}):                           # final size correction: sy scales above the baseline, dy lifts the whole glyph
                po_ = cfg['post'][ch]; fy_ = po_.get('sy', 1.0); dy_ = po_.get('dy', 0)
                sc = lambda q: (q[0], int(round((q[1] * fy_ if q[1] > 0 else q[1]) + dy_)))
                cont = [(sc(st_), [tuple([s_[0]] + [sc(q) for q in s_[1:]]) for s_ in sg_]) for st_, sg_ in cont]
            if ch in cfg.get('debug_glyphs', ''):
                import pickle; pickle.dump((polys, cont, rf.DBG), open(f'/tmp/dbg_{ord(ch)}.pkl', 'wb'))
        else:
            cont = trace(m, s, l['base'] + pad, y0)
        if refine_on:
            pass
        elif ch.isalnum() and ch not in DESCENDERS:      # one shared baseline
            foot = bounds(cont)[1]
            if ch in 'EL':                             # spur hangs below the foot
                x0, _, x1, _ = bounds(cont)
                pts = [a for a, _ in cont] + [p for _, sg in cont for g in sg for p in g[1:]]
                foot = min(p[1] for p in pts if p[0] < x0 + .45 * (x1 - x0))
            cont = shift(cont, dy=-foot - (10 if ch in OVERSHOOT else 0))
        b = l['box']
        G[ch] = dict(cont=cont, w=round((m.shape[1] - 2 * pad) * s), src=l['src'], group=l['group'],
                     thinned=thinned, note=None,
                     crop=(b[0] + g['x0'] / 4, b[1] + g['y0'] / 4, b[0] + g['x1'] / 4, b[1] + g['y1'] / 4))
    assemble(G)
    drawn(cfg, G)
    return G, XH, scale


def _area(cont):
    pts = []
    for a, segs in cont:
        pts.append(a)
        pts += [s[-1] for s in segs]
    x, y = zip(*pts)
    return 0.5 * sum(x[i] * y[(i + 1) % len(x)] - x[(i + 1) % len(x)] * y[i] for i in range(len(x)))


def drawn(cfg, G):
    """Glyphs rebuilt from other glyphs where the print is too small to trace cleanly."""
    d = cfg.get('drawn', [])
    if 'z' in d and 'Z' in G:
        sx, sy = 0.64, 0.606
        z = G['Z']
        G['z'] = dict(z, cont=shift(z['cont'], fx=lambda p: (round(p[0] * sx), round(p[1] * sy))),
                      w=round(z['w'] * sx), note='drawn: capital Z, scaled to x-height', crop=None)
    if '$' in d and 'S' in G:
        S = G['S']
        sx, sy = 0.82, 0.86
        cont = shift(S['cont'], fx=lambda p: (round(p[0] * sx), round(p[1] * sy)))
        x0, y0, x1, y1 = bounds(cont)
        xm, t = (x0 + x1) // 2, 15
        rect = [((xm - t, y0 - 70), [('l', (xm - t, y1 + 70)), ('l', (xm + t, y1 + 70)), ('l', (xm + t, y0 - 70))])]
        if _area(rect) * _area(cont[:1]) < 0:           # same winding as the S
            rect = [(rect[0][0], list(reversed([('l', rect[0][0])] + rect[0][1][:-1])))]
            rect = [((xm - t, y0 - 70), [('l', (xm + t, y0 - 70)), ('l', (xm + t, y1 + 70)), ('l', (xm - t, y1 + 70))])]
        G['$'] = dict(S, cont=cont + rect, w=round(S['w'] * sx), note='drawn: S with a stroke through it', crop=None)


def assemble(G):
    """Punctuation a compositor could make from other sorts, when not scanned."""
    def add(ch, cont, w, frm, note):
        if ch not in G:
            G[ch] = dict(G[frm], cont=cont, w=w, note=note, crop=None)

    if ',' in G and 'l' in G:
        c = G[',']
        _, y0, _, y1 = bounds(c['cont'])
        top = bounds(G['l']['cont'])[3]
        add('\u2019', shift(c['cont'], dy=top - y1), c['w'], ',', 'comma, raised')
        turned = shift(c['cont'], fx=lambda p: (c['w'] - p[0], top - (p[1] - y0)))
        add('\u2018', turned, c['w'], ',', 'comma, turned')
        add('\u201c', turned + shift(turned, c['w'] + 25), c['w'] * 2 + 25, ',', 'two turned commas')
    if '\u2019' in G:
        a = G['\u2019']
        two = a['cont'] + shift(a['cont'], a['w'] + 25)
        add('\u201d', two, a['w'] * 2 + 25, '\u2019', 'two apostrophes')
        add("'", a['cont'], a['w'], '\u2019', 'same as apostrophe')
        add('"', two, a['w'] * 2 + 25, '\u2019', 'two apostrophes')
    if '-' in G:
        _, y0, _, y1 = bounds(G['-']['cont'])
        t, ym = round((y1 - y0) * 0.6), (y0 + y1) // 2
        rect = [((0, ym - t // 2), [('l', (800, ym - t // 2)), ('l', (800, ym + t - t // 2)),
                                    ('l', (0, ym + t - t // 2))])]
        add('\u2014', rect, 800, '-', 'drawn: plain rule')
        d = G['\u2014']
        add('\u2013', shift(d['cont'], fx=lambda p: (round(p[0] * .55), p[1])),
            round(d['w'] * .55), '\u2014', 'em dash, shortened')


def prior(ch, side):
    if ch in 'AVWXYvwxy': return 8
    if (side == 'l' and ch in 'oOcCeGQdq') or (side == 'r' and ch in 'oODbp'): return 28
    if ch in '.,:;\u2019\u2018\u201c\u201d\'"': return 45
    if ch in '-\u2013': return 40
    if ch == '\u2014': return 5
    if side == 'r' and ch in 'rfTLFPKRakct': return 12
    if side == 'l' and ch in 'TJ': return 12
    return 32


def space(cfg, res, G, scale):
    """Side bearings, tracking-by-size and kern pairs, all fitted from the gaps printed in the specimens.

    gap(a,b) in a line of type size g  =  rsb(a) + lsb(b) + track(g) + kern(a,b)
    Small sizes were spaced looser than display sizes, so the size term is fitted
    rather than letting small text bias every letter's bearings."""
    chs = list(G)
    ix, n = {c: i for i, c in enumerate(chs)}, len(chs)
    ref = cfg['reference_group']
    groups = sorted({l['group'] for l in res})
    gx = [g for g in groups if g != ref]
    manual = {''.join(k.split()) for k in cfg.get('kern', {})}
    soft = set(cfg.get('soft_groups', []))
    rows = []
    for l in res:
        for p, q in zip(l['glyphs'], l['glyphs'][1:]):
            gap = (q['x0'] - p['x1']) * scale(l['group'], 'n')
            if gap > 170 or gap < -60 or p['ch'] + q['ch'] in manual or p['ch'] not in ix or q['ch'] not in ix:
                continue                               # word space or hand-set kern pair
            rows.append((p['ch'], q['ch'], l['group'], gap))
    A, b = [], []
    for p, q, g, gap in rows:
        row = np.zeros(2 * n + len(gx))
        row[ix[p] + n] = row[ix[q]] = 1
        if g in gx:
            row[2 * n + gx.index(g)] = 1
        w = 0.5 if g in soft else 1.0
        A.append(row * w); b.append(gap * w)
    for c in chs:
        for side, off in (('l', 0), ('r', n)):
            row = np.zeros(2 * n + len(gx))
            row[ix[c] + off] = 1.0
            A.append(row); b.append(prior(c, side))
    sol = np.linalg.lstsq(np.array(A), np.array(b), rcond=None)[0]
    track = {g: (sol[2 * n + gx.index(g)] if g in gx else 0.0) for g in groups}
    bake = cfg.get('track_bake', 10) / 2
    for c in chs:
        G[c]['lsb'] = int(round(np.clip(sol[ix[c]] + bake, -10, 95)))
        G[c]['rsb'] = int(round(np.clip(sol[ix[c] + n] + bake, -20, 95)))
    # kern pairs: what the specimen shows beyond bearings + tracking
    resid = {}
    for p, q, g, gap in rows:
        pred = sol[ix[p] + n] + sol[ix[q]] + track[g]
        resid.setdefault(p + q, []).append((gap - pred, g))
    prone = set('AVWYTPFLRKJ' + 'vwyrf')
    auto = {}
    for pr, v in resid.items():
        sharp = [x for x, g in v if g not in soft] or [x for x, g in v]
        med = float(np.median(sharp))
        if abs(med) >= 18 and (len(v) >= 2 or pr[0] in prone or pr[1] in prone):
            auto[f'{pr[0]} {pr[1]}'] = int(round(max(-60, min(60, med))))
    kern = dict(auto)
    kern.update(cfg.get('kern', {}))                  # what was set by hand wins
    cfg['kern'] = kern
    cfg['_tracking'] = {g: round(float(t), 1) for g, t in track.items()}
    cfg['_kern_auto'] = auto


def glyph_name(ch):
    return UV2AGL.get(ord(ch), 'uni%04X' % ord(ch))


def compile_font(cfg, G, XH, out):
    order = ['.notdef', 'space'] + [glyph_name(c) for c in G]
    cmap, cs = {32: 'space', 160: 'space'}, {}
    metrics = {'.notdef': (500, 0), 'space': (250, 0)}
    cs['.notdef'] = T2CharStringPen(500, None).getCharString()
    cs['space'] = T2CharStringPen(250, None).getCharString()
    for ch, v in G.items():
        gn = glyph_name(ch)
        cmap[ord(ch)] = gn
        cont = shift(v['cont'], v['lsb'] - bounds(v['cont'])[0])
        bx = bounds(cont)
        adv = int(bx[2] + v['rsb'])
        pen = T2CharStringPen(adv, None)
        for start, segs in cont:
            pen.moveTo(start)
            for s in segs:
                pen.lineTo(s[1]) if s[0] == 'l' else pen.curveTo(*s[1:])
            pen.closePath()
        cs[gn], metrics[gn] = pen.getCharString(), (adv, int(bx[0]))
    name, file = cfg['name'], cfg['file']
    fb = FontBuilder(1000, isTTF=False)
    fb.setupGlyphOrder(order)
    fb.setupCharacterMap(cmap)
    fb.setupCFF(file, {'FullName': name}, cs, {})
    fb.setupHorizontalMetrics(metrics)
    fb.setupHorizontalHeader(ascent=880, descent=-270)
    names = dict(familyName=name, styleName='Regular', fullName=name, psName=file,
                 version='Version 0.100', description=cfg.get('description', ''))
    if cfg.get('license'):
        names['licenseDescription'] = cfg['license']
    fb.setupNameTable(names)
    fb.setupOS2(version=4, sTypoAscender=880, sTypoDescender=-270, sTypoLineGap=0, fsSelection=(1 << 6) | (1 << 7),
                usWinAscent=880, usWinDescent=270, sxHeight=int(XH), sCapHeight=CAP)
    fb.setupPost()
    rules = []
    for pair, value in cfg.get('kern', {}).items():
        a, b = pair.split()
        if a in G and b in G:
            rules.append(f'  pos {glyph_name(a)} {glyph_name(b)} {value};\n')
    if rules:
        addOpenTypeFeaturesFromString(fb.font, 'feature kern {\n' + ''.join(rules) + '} kern;\n')
    fb.save(out / f'{file}.otf')
    web = TTFont(out / f'{file}.otf')
    web.flavor = 'woff2'
    web.save(out / f'{file}.woff2')


def character_map(cfg, root, G, out):
    from playwright.sync_api import sync_playwright
    font = base64.b64encode((out / f"{cfg['file']}.woff2").read_bytes()).decode()
    colours = dict(a='#2f6b47', b='#5a7fa8', c='#c08a2e', d='#a8443a')

    def cell(ch):
        v = G[ch]
        if v['note']:
            tier, label, left = 'd', v['note'], '<i>no scan</i>'
        else:
            grp, src = cfg['groups'][v['group']], cfg['sources'][v['src']]
            tier, label = grp.get('tier', 'c'), f"{src['label']}, {grp['label']}"
            x0, y0, x1, y1 = v['crop']
            pad = (y1 - y0) * .08 + 1
            c = Image.open(root / src['path']).convert('L').crop(
                (int(x0), int(y0 - pad), int(round(x1 + .3)), int(y1 + pad + 1)))
            c = c.resize((max(1, int(c.width * 150 / c.height)), 150), Image.LANCZOS)
            buf = io.BytesIO()
            c.save(buf, 'PNG')
            left = f'<img src="data:image/png;base64,{base64.b64encode(buf.getvalue()).decode()}">'
        thin = ' · thinned' if v['thinned'] else ''
        return (f'<div class="c" style="border-top-color:{colours[tier]}"><div class="p">{left}'
                f'<span>{html.escape(ch)}</span></div><p><b>{html.escape(ch)}</b> {html.escape(label)}{thin}</p></div>')

    key = lambda c: (0 if c.isupper() else 1 if c.islower() else 2 if c.isdigit() else 3, c)
    missing = ''.join(c for c in string.ascii_letters + string.digits + '.,:;!?&()-$%@/*#' if c not in G)
    legend = ''.join(f'<b style="color:{colours[k]}">■</b> {t}&nbsp;&nbsp; ' for k, t in
                     zip('abcd', ('large specimen', 'medium', 'small print, check', 'assembled or drawn')))
    page = f'''<!doctype html><meta charset="utf-8"><style>
@font-face{{font-family:F;src:url(data:font/woff2;base64,{font})}}
body{{margin:0;font:12px sans-serif;-webkit-print-color-adjust:exact}} h1{{font:30px F;margin:0 0 6px}}
.g{{display:grid;grid-template-columns:repeat(4,1fr);gap:7px;margin-top:12px}}
.c{{border:1px solid #ddd;border-top:5px solid;padding:6px;break-inside:avoid}}
.p{{display:flex;justify-content:space-around;align-items:center;height:82px}}
.p img{{height:64px;max-width:48%;object-fit:contain}} .p span{{font:60px/1 F}} .c p{{margin:4px 0 0;font-size:9px}}
</style><h1>{html.escape(cfg['name'])}, character map</h1><div>Scan at left, trace at right. {legend}</div>
<div>Missing: {html.escape(missing)}</div><div class="g">{''.join(cell(c) for c in sorted(G, key=key))}</div>'''
    (out / 'map.html').write_text(page)
    with sync_playwright() as p:
        browser = p.chromium.launch()
        pg = browser.new_page()
        pg.goto((out / 'map.html').resolve().as_uri())
        pg.evaluate('document.fonts.ready')
        pg.pdf(path=str(out / f"{cfg['file']}-map.pdf"), format='Letter', print_background=True,
               margin=dict.fromkeys(('top', 'bottom', 'left', 'right'), '0.45in'))
        browser.close()
    return missing


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('project')
    ap.add_argument('--out', default='out')
    ap.add_argument('--cut-only', action='store_true')
    args = ap.parse_args()
    project = pathlib.Path(args.project).resolve()
    cfg, root, out = json.loads(project.read_text()), project.parent, pathlib.Path(args.out).resolve()
    res = cut(cfg, root, out)
    if args.cut_only:
        return
    G, XH, scale = outlines(cfg, res)
    space(cfg, res, G, scale)
    (out / 'spacing-report.json').write_text(json.dumps({'tracking_by_size_units': cfg['_tracking'], 'auto_kern': cfg['_kern_auto'], 'bearings': {c: [v['lsb'], v['rsb']] for c, v in G.items()}}, ensure_ascii=False, indent=1))
    compile_font(cfg, G, XH, out)
    (out / 'glyph-sources.json').write_text(json.dumps({c: [v['src'], v['group'], v['thinned'], v['note']] for c, v in G.items()}, ensure_ascii=False, indent=0))
    missing = character_map(cfg, root, G, out)
    print(f'{len(G)} glyphs. Missing: {missing}')


if __name__ == '__main__':
    main()
