"""refine.py - turn a (noisy) scanned letter shape into clean outline geometry.

A scan gives a wobbly boundary.  A punchcutter meant: straight stems, flat
serifs, sharp corners, a few smooth curves.  So instead of smoothing the scan,
this module *rebuilds* the outline from parts:

  1. take the boundary as a dense, evenly spaced polyline (font units)
  2. find corners            -> stay sharp (corners are recomputed as the
                                intersection of the two lines meeting there)
  3. find straight runs      -> exact lines; near-vertical / near-horizontal
                                lines are snapped to exactly vertical / horizontal;
                                flat edges snap to baseline / x-height / cap height
  4. everything else         -> cut at its extremes (so handles are horizontal or
                                vertical there) and fit with the fewest cubic curves
                                that stay within `tol` units of the scan

All distances are font units (1000/em).  Used by fontkit.py when the project
sets "refine": true.
"""
import numpy as np
from scipy import ndimage as ndi
from skimage import measure

STEP = 2.5          # polyline spacing, units


# ---------------------------------------------------------------- polylines
def polylines(mask, s, pad, base, y0, sigma=1.6):
    """Closed boundaries of a boolean mask as arrays of (x, y) in font units,
    y up, relative to the baseline row `base` (same frame fontkit.trace uses)."""
    p = np.pad(mask, 6).astype(float)
    g = ndi.gaussian_filter(p, sigma)
    out = []
    for c in measure.find_contours(g, 0.5):
        if len(c) < 24:
            continue
        row, col = c[:, 0] - 6 + .5, c[:, 1] - 6 + .5
        pts = np.c_[(col - pad) * s, (base - (y0 + row - pad)) * s]
        out.append(_resample(pts))
    return out


def _resample(pts):
    d = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    n = max(int(d[-1] / STEP), 16)
    t = np.linspace(0, d[-1], n, endpoint=False)
    P = np.c_[np.interp(t, d, pts[:, 0]), np.interp(t, d, pts[:, 1])]
    return ndi.gaussian_filter1d(P, 2.0, axis=0, mode='wrap')      # ~5 units


# ---------------------------------------------------------------- helpers
def _unit(v):
    n = np.hypot(*v)
    return v / n if n > 1e-9 else np.array([1., 0.])


def _turn(P, k):
    a = P - np.roll(P, k, 0)
    b = np.roll(P, -k, 0) - P
    return np.arctan2(a[:, 0] * b[:, 1] - a[:, 1] * b[:, 0], (a * b).sum(1))


def _span(i0, i1, N):
    if i1 <= i0:
        i1 += N
    return np.arange(i0, i1 + 1) % N


def _fit_line(Q):
    c = Q.mean(0)
    u, sv, vt = np.linalg.svd(Q - c)
    d = vt[0]
    dev = np.abs((Q - c) @ np.array([-d[1], d[0]])).max()
    return c, d, dev



def _drop_bowl_lines(lines, P, N, spec, cset, drop_slanted=False):
    """A long vertical/horizontal 'line' that has no parallel partner at stem/bar distance and
    does not end in a corner is the flat side of a bowl in a soft scan, not a stem: let it
    be a curve."""
    stem, bar = spec
    def near_corner(i):
        return any(min((k - i) % N, (i - k) % N) <= 4 for k in cset)
    keep = []
    for L in lines:
        kind = L.get('kind')
        if kind not in ('v', 'h'):
            if not drop_slanted:
                keep.append(L); continue
            # a slanted 'line' whose ends melt into gentle curves is a stretch of bowl, not a stroke
            if near_corner(L['a']) or near_corner(L['b']) or ((L['b'] - L['a']) % N) * STEP > 420:
                keep.append(L); continue
            def rad_(e, sgn):
                a, b, c = P[e % N], P[(e + sgn * 20) % N], P[(e + sgn * 40) % N]
                ab, bc, ca = np.hypot(*(a - b)), np.hypot(*(b - c)), np.hypot(*(c - a))
                ar = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
                return ab * bc * ca / (4 * ar) if ar > 1e-6 else 1e9
            if min(rad_(L['a'], -1), rad_(L['b'], +1)) < 150:
                keep.append(L)
            continue
        ax, width, lo, hi = (0, stem, 0.78, 1.3) if kind == 'v' else (1, bar, 0.7, 1.45)
        length = ((L['b'] - L['a']) % N) * STEP
        if length <= 160 or near_corner(L['a']) or near_corner(L['b']):
            keep.append(L); continue
        o = 1 - ax
        idx = _span(L['a'], L['b'], N)
        a0, a1 = P[idx][:, o].min(), P[idx][:, o].max()
        paired = False
        for B in lines:
            if B is L or B.get('kind') != kind:
                continue
            d = abs(B['c'][ax] - L['c'][ax])
            if not (lo * width <= d <= hi * width):
                continue
            jdx = _span(B['a'], B['b'], N)
            b0, b1 = P[jdx][:, o].min(), P[jdx][:, o].max()
            if min(a1, b1) - max(a0, b0) > 15:
                paired = True; break
        def radius_beyond(e, sgn):
            a, b, c = P[e % N], P[(e + sgn * 20) % N], P[(e + sgn * 40) % N]
            ab, bc, ca = np.hypot(*(a - b)), np.hypot(*(b - c)), np.hypot(*(c - a))
            ar = abs((b[0] - a[0]) * (c[1] - a[1]) - (b[1] - a[1]) * (c[0] - a[0])) / 2
            return ab * bc * ca / (4 * ar) if ar > 1e-6 else 1e9
        tight_end = min(radius_beyond(L['a'], -1), radius_beyond(L["b"], +1)) < 150  
        if paired or tight_end:
            keep.append(L)
    return keep


def _regularize(lines, P, N, spec, zones):
    """Snap paired parallel straight edges to the shared stem / bar widths.
    Vertical pairs (the two sides of a stem) -> stem; horizontal pairs (crossbars, arms) -> bar.
    The pair is centred where it was (an edge sitting on a zone stays on it)."""
    stem, bar = spec
    def span(L, ax):
        idx = _span(L['a'], L['b'], N)
        v = P[idx][:, ax]
        return v.min(), v.max()
    for kind, ax, width, lo, hi in (('v', 0, stem, 0.78, 1.3), ('h', 1, bar, 0.7, 1.45)):
        ls = sorted([L for L in lines if L.get('kind') == kind], key=lambda L: L['c'][ax])
        used = set()
        for i, A in enumerate(ls):
            if id(A) in used:
                continue
            best = None
            for B in ls[i + 1:]:
                if id(B) in used:
                    continue
                d = B['c'][ax] - A['c'][ax]
                if not (lo * width <= d <= hi * width):
                    continue
                o = 1 - ax
                a0, a1 = span(A, o); b0, b1 = span(B, o)
                ov = min(a1, b1) - max(a0, b0)
                if ov >= 0.5 * min(a1 - a0, b1 - b0) and ov > 15:
                    if best is None or abs(d - width) < abs(best[1] - width):
                        best = (B, d)
            if best:
                B, d = best
                used |= {id(A), id(B)}
                ca, cb = A['c'][ax], B['c'][ax]
                za = ax == 1 and any(abs(ca - z) < 1 for z in zones)
                zb = ax == 1 and any(abs(cb - z) < 1 for z in zones)
                if za and not zb: cb = ca + width
                elif zb and not za: ca = cb - width
                else:
                    m = (ca + cb) / 2; ca, cb = m - width / 2, m + width / 2
                A['c'] = A['c'].copy(); B['c'] = B['c'].copy()
                A['c'][ax], B['c'][ax] = ca, cb


def _nodes_of(start, segs):
    """node k = start of segment k. Returns list of dict(p index info)."""
    n = len(segs)
    ends = [start] + [sg[-1] for sg in segs[:-1]]
    return n, ends


def _move_node(start, segs, k, d):
    """Move node k by vector d, carrying its two handles."""
    n = len(segs)
    inc, out = segs[k - 1], segs[k]
    if k == 0:
        start[:] = start + d
    if inc[0] == 'c':
        inc[2] = inc[2] + d
    inc[-1] = inc[-1] + d
    if out[0] == 'c':
        out[1] = out[1] + d


def _apexes(start, segs, tol=0.8):
    """Nodes whose two handles are horizontal (a top/bottom of a bowl) or vertical."""
    n = len(segs)
    res = []
    for k in range(n):
        inc, out = segs[k - 1], segs[k]
        if inc[0] != 'c' or out[0] != 'c':
            continue
        p = start if k == 0 else segs[k - 1][-1]
        h1, h2 = inc[2] - p, out[1] - p
        if abs(h1[1]) < tol and abs(h2[1]) < tol and h1[0] * h2[0] < 0:
            kind = 'top' if (inc[-1] is not None and (segs[(k + 0) % n][-1][1] < p[1] and inc[1][1] < p[1] + 1e9)) else 'bot'
            # decide by the far side: the curve falls away from a top
            kind = 'top' if out[3][1] < p[1] else 'bot'
            res.append((k, kind, 'h'))
        elif abs(h1[0]) < tol and abs(h2[0]) < tol and h1[1] * h2[1] < 0:
            res.append((k, 'right' if out[3][0] < p[0] else 'left', 'v'))
    return res


def _node_pos(start, segs, k):
    return start if k == 0 else segs[k - 1][-1]


def _normalise_ovals(contours, zones, hair):
    """Balance closed four-node ovals (centre them) and give every bowl a hairline that is
    never thinner than the shared hairline: what a soft scan loses."""
    ovals = []
    for c in contours:
        st, segs = c
        if len(segs) == 4 and all(s[0] == 'c' for s in segs):
            ap = _apexes(st, segs)
            if len(ap) == 4:
                ovals.append(c)
    groups = []
    for c in ovals:                                   # rings that share a centre belong together (outer + counter)
        ap = _apexes(c[0], c[1])
        cx0 = np.mean([_node_pos(c[0], c[1], k)[0] for k, _, ax in ap if ax == 'h'])
        cy0 = np.mean([_node_pos(c[0], c[1], k)[1] for k, _, ax in ap if ax == 'v'])
        for g in groups:
            if abs(g['c'][0] - cx0) < 50 and abs(g['c'][1] - cy0) < 50:
                g['m'].append(c); break
        else:
            groups.append(dict(c=(cx0, cy0), m=[c]))
    for g in groups:
        xs, ys = [], []
        for st, segs in g['m']:
            for k, kind, ax in _apexes(st, segs):
                p = _node_pos(st, segs, k)
                (xs if ax == 'h' else ys).append(p[0] if ax == 'h' else p[1])
        cx, cy = float(np.mean(xs)), float(np.mean(ys))
        for st, segs in g['m']:
            for k, kind, ax in _apexes(st, segs):
                p = _node_pos(st, segs, k).copy()
                d = np.array([cx - p[0], 0.]) if ax == 'h' else np.array([0., cy - p[1]])
                _move_node(st, segs, k, d)
    # hairline floor between a bowl's inner and outer apex
    XH = zones[-1]
    allap = [(ci, k, kind, _node_pos(c[0], c[1], k).copy()) for ci, c in enumerate(contours)
             for k, kind, ax in _apexes(c[0], c[1]) if ax == 'h']
    capglyph = any(kind == 'top' and p[1] > XH + 60 for _, _, kind, p in allap)
    def _cw(c):                                       # ink on the right (PostScript outer direction)
        pts = [_node_pos(c[0], c[1], k) for k in range(len(c[1]))]
        return sum(pts[i][0] * pts[(i + 1) % len(pts)][1] - pts[(i + 1) % len(pts)][0] * pts[i][1] for i in range(len(pts))) < 0
    for ci, k, kind, p in allap:
        best = None
        for cj, k2, kind2, q in allap:
            if (cj == ci and k2 == k) or kind2 != kind or abs(q[0] - p[0]) > 90:
                continue
            gap = (q[1] - p[1]) if kind == 'top' else (p[1] - q[1])
            if cj == ci and abs(gap) < 2.0:           # one-stroke glyph (C, G): inner and outer apex coincide
                st_, sg_ = contours[ci]
                lead = sg_[k][1][0] - p[0]            # which way the stroke travels at this apex
                right = lead > 0
                inner = (right if kind == 'bot' else not right) if _cw(contours[ci]) else (not right if kind == 'bot' else right)
                if not inner:
                    continue
                gap = 0.0
            if (0 < gap < 70 or (cj == ci and gap == 0.0)) and (best is None or gap < best[0]):
                best = (gap, q)
        if best is None:
            continue
        gap, q = best
        hv = hair[0] if capglyph else hair[1]
        if gap < hv:
            dy = -(hv - gap) if kind == 'top' else (hv - gap)
            _move_node(contours[ci][0], contours[ci][1], k, np.array([0., dy]))
    return contours


def _widen_hairline_stems(lines, P, N, hair, stem, zones):
    """Two near-vertical edges closer than a hairline (the thin stems of N, M, U, the arms of V...)
    are pushed apart to the shared hairline width."""
    ls = sorted([L for L in lines if L.get('kind') == 'v'], key=lambda L: L['c'][0])
    used = set()
    for i, A in enumerate(ls):
        if id(A) in used:
            continue
        for B in ls[i + 1:]:
            d = B['c'][0] - A['c'][0]
            if d > 0.9 * stem:
                break
            if id(B) in used or not (0.4 * hair <= d < hair):
                continue
            a0, a1 = P[_span(A['a'], A['b'], N)][:, 1].min(), P[_span(A['a'], A['b'], N)][:, 1].max()
            b0, b1 = P[_span(B['a'], B['b'], N)][:, 1].min(), P[_span(B['a'], B['b'], N)][:, 1].max()
            if min(a1, b1) - max(a0, b0) > 60:
                m = (A['c'][0] + B['c'][0]) / 2
                A['c'] = A['c'].copy(); B['c'] = B['c'].copy()
                A['c'][0], B['c'][0] = m - hair / 2, m + hair / 2
                used |= {id(A), id(B)}
                break

# ---------------------------------------------------------------- bezier fit
def _B(u):
    m = 1 - u
    return m ** 3, 3 * u * m ** 2, 3 * u ** 2 * m, u ** 3


def _bez(c, u):
    b0, b1, b2, b3 = _B(u)
    return (b0[:, None] * c[0] + b1[:, None] * c[1] + b2[:, None] * c[2] + b3[:, None] * c[3])


def _gen(pts, u, t0, t3):
    p0, p3 = pts[0], pts[-1]
    b0, b1, b2, b3 = _B(u)
    base = (b0 + b1)[:, None] * p0 + (b2 + b3)[:, None] * p3
    d = pts - base
    e1, e2 = b1[:, None] * t0, -b2[:, None] * t3
    a11, a12, a22 = (e1 * e1).sum(), (e1 * e2).sum(), (e2 * e2).sum()
    r1, r2 = (e1 * d).sum(), (e2 * d).sum()
    det = a11 * a22 - a12 * a12
    chord = np.hypot(*(p3 - p0))
    al = bl = chord / 3
    if abs(det) > 1e-9:
        x1, x2 = (r1 * a22 - r2 * a12) / det, (a11 * r2 - a12 * r1) / det
        if 0.02 * chord < x1 < 1.2 * chord and 0.02 * chord < x2 < 1.2 * chord:
            al, bl = x1, x2
    return np.array([p0, p0 + al * t0, p3 - bl * t3, p3])


def _fit(pts, t0, t3, tol, depth=0):
    n = len(pts)
    if n < 3:
        p0, p3 = pts[0], pts[-1]
        return [np.array([p0, p0 + (p3 - p0) / 3, p0 + 2 * (p3 - p0) / 3, p3])]
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    u /= u[-1]
    c = _gen(pts, u, t0, t3)
    for _ in range(5):
        e = np.hypot(*(_bez(c, u) - pts).T)
        if e.max() < tol:
            return [c]
        # Newton reparametrisation
        q = _bez(c, u)
        m = 1 - u
        d1 = 3 * (m ** 2)[:, None] * (c[1] - c[0]) + 6 * (m * u)[:, None] * (c[2] - c[1]) + 3 * (u ** 2)[:, None] * (c[3] - c[2])
        d2 = 6 * m[:, None] * (c[2] - 2 * c[1] + c[0]) + 6 * u[:, None] * (c[3] - 2 * c[2] + c[1])
        num = ((q - pts) * d1).sum(1)
        den = (d1 * d1).sum(1) + ((q - pts) * d2).sum(1)
        u = np.clip(u - np.where(np.abs(den) > 1e-9, num / np.where(den == 0, 1, den), 0), 0, 1)
        u[0], u[-1] = 0, 1
        c = _gen(pts, u, t0, t3)
    e = np.hypot(*(_bez(c, u) - pts).T)
    if e.max() < tol or n < 8 or depth > 6:
        return [c]
    i = int(np.clip(e.argmax(), 3, n - 4))
    tc = _unit(pts[i + 1] - pts[i - 1])
    return _fit(pts[:i + 1], t0, tc, tol, depth + 1) + _fit(pts[i:], tc, t3, tol, depth + 1)


def _vertex(Pc, i, ax, N, K=36):
    """Where the bowl truly peaks: vertex of a parabola through the smoothed data around a
    node (a flat apex has no reliable single highest sample)."""
    o = 1 - ax
    idx = (np.arange(i - K, i + K + 1)) % N
    Q = Pc[idx]
    t = Q[:, o] - Q[K, o]
    A = np.vstack([t ** 2, t, np.ones_like(t)]).T
    a, b, c = np.linalg.lstsq(A, Q[:, ax], rcond=None)[0]
    if abs(a) < 1e-9:
        return Pc[i].copy()
    t0 = -b / (2 * a)
    if abs(t0) > K * STEP * 0.8:
        return Pc[i].copy()
    p = Pc[i].copy()
    p[o] = Q[K, o] + t0
    p[ax] = c - b * b / (4 * a)
    return p


def _fit_bowl(pts, t0, t3, tol, lo=0.45, hi=0.68):
    """One cubic for a whole smooth stretch (the way a type designer draws a bowl):
    end tangents fixed, handle lengths found by least squares and kept inside the range
    real drawn bowls use (0.45-0.68 of the span, a circle is 0.55). None if one cubic
    cannot follow the scan within tol."""
    n = len(pts)
    if n < 12:
        return None
    p0, p3 = pts[0], pts[-1]
    u = np.r_[0, np.cumsum(np.hypot(*np.diff(pts, axis=0).T))]
    u /= u[-1]
    ex0, ex3 = abs(np.dot(p3 - p0, t0)), abs(np.dot(p3 - p0, t3))
    chord = np.hypot(*(p3 - p0))
    def clamp(c):
        a, b = c[1] - c[0], c[2] - c[3]
        la, lb = np.hypot(*a), np.hypot(*b)
        if ex0 > 0.35 * chord and la > 1e-6:
            c[1] = c[0] + a / la * float(np.clip(la, lo * ex0, hi * ex0))
        if ex3 > 0.35 * chord and lb > 1e-6:
            c[2] = c[3] + b / lb * float(np.clip(lb, lo * ex3, hi * ex3))
        return c
    c = clamp(_gen(pts, u, t0, t3))
    for _ in range(8):
        q = _bez(c, u)
        m = 1 - u
        d1 = 3 * (m ** 2)[:, None] * (c[1] - c[0]) + 6 * (m * u)[:, None] * (c[2] - c[1]) + 3 * (u ** 2)[:, None] * (c[3] - c[2])
        d2 = 6 * m[:, None] * (c[2] - 2 * c[1] + c[0]) + 6 * u[:, None] * (c[3] - 2 * c[2] + c[1])
        num = ((q - pts) * d1).sum(1)
        den = (d1 * d1).sum(1) + ((q - pts) * d2).sum(1)
        u = np.clip(u - np.where(np.abs(den) > 1e-9, num / np.where(den == 0, 1, den), 0), 0, 1)
        u[0], u[-1] = 0, 1
        u = np.maximum.accumulate(u)
        c = clamp(_gen(pts, u, t0, t3))
    e = np.hypot(*(_bez(c, u) - pts).T)
    return c if e.max() < tol else None


def _find_lines(P, cidx, min_len, snap_deg, tol):
    """Greedy: repeatedly take the longest stretch of the boundary that is straight
    enough (tight if slanted, looser if it is near vertical/horizontal, where we know
    the type designer meant a straight edge), then trim its ends to where the points
    really leave the fitted line."""
    N = len(P)
    cset = set(int(c) for c in cidx)
    free = np.ones(N, bool)
    out = []
    cyc = lambda i, j: np.arange(i, j + 1) % N

    def ok(i, j):
        idx = cyc(i, j)
        if any(int(k) in cset for k in idx[1:-1]):
            return False
        Q = P[idx]
        ch = Q[-1] - Q[0]
        L = np.hypot(*ch)
        if L < 20:
            return False
        n = np.array([-ch[1], ch[0]]) / L
        dev = np.abs((Q - Q[0]) @ n).max()
        ang = np.degrees(np.arctan2(abs(ch[0]), abs(ch[1])))
        near = ang < snap_deg + 2 or ang > 88 - snap_deg
        if dev > (loose if near else tight):
            return False
        # a stem edge wobbles; a bowl bows.  Reject a systematic bend (sagitta of a parabola fit)
        tpar = (Q - Q[0]) @ (ch / L)
        res = (Q - Q[0]) @ n
        c2 = np.polyfit(tpar, res, 2)[0]
        return abs(c2) * L * L / 4 <= 0.3 * tol

    def long_enough(i, j):
        ch = P[j % N] - P[i % N]
        L = np.hypot(*ch)
        ang = np.degrees(np.arctan2(abs(ch[0]), abs(ch[1])))
        near = ang < snap_deg + 2 or ang > 88 - snap_deg
        at_corner = any(min((c - e) % N, (e - c) % N) <= 4 for c in cset for e in (i, j))
        need = (min_len if at_corner else 130) if near else (90 if at_corner else 170)
        return L >= need

    loose, tight = 1.5 * tol, 0.7 * tol
    out = []
    free = np.ones(N, bool)
    for _ in range(14):
        best = None
        for i in range(N):
            if not free[i]:
                continue
            m = 9
            j0 = i + m
            if j0 - i >= N - 2 or not free[cyc(i, j0)].all() or not ok(i, j0 % N if False else j0):
                continue
            lo, hi = j0, i + N - 3
            while lo < hi:                       # longest feasible end by bisection
                mid = (lo + hi + 1) // 2
                if free[cyc(i, mid)].all() and ok(i, mid):
                    lo = mid
                else:
                    hi = mid - 1
            if long_enough(i, lo) and (best is None or lo - i > best[1] - best[0]):
                best = (i, lo)
        if best is None:
            break
        i, j = best
        idx = cyc(i, j)
        c, d, dev = _fit_line(P[idx])
        n = np.array([-d[1], d[0]])
        # trim / extend ends by actual distance to the fitted line
        lim = 0.8 * (loose if np.degrees(np.arctan2(abs(d[0]), abs(d[1]))) < snap_deg + 2 or
                      np.degrees(np.arctan2(abs(d[0]), abs(d[1]))) > 88 - snap_deg else tight)
        dist = lambda k: abs((P[k % N] - c) @ n)
        while j - i > 9 and dist(i) > lim:
            i += 1
        while j - i > 9 and dist(j) > lim:
            j -= 1
        while dist(i - 1) <= lim and free[(i - 1) % N] and (i - 1) % N not in cset and j - i < N - 4:
            i -= 1
        while dist(j + 1) <= lim and free[(j + 1) % N] and (j + 1) % N not in cset and j - i < N - 4:
            j += 1
        idx = cyc(i, j)
        c, d, dev = _fit_line(P[idx])
        free[idx] = False
        free[cyc(i - 2, i)] = False          # keep a gap so neighbours do not touch
        free[cyc(j, j + 2)] = False
        out.append(dict(a=i % N, b=j % N, c=c, d=d))
    return out


# ---------------------------------------------------------------- one contour
def _clean_contour(P, zones, tol, snap_deg, corner_deg, straight_deg, min_line, spec=None, bowl_tol=6.0, drop_bowl=True, hair=None, drop_slanted=False):
    N = len(P)
    kc, ks = int(round(12 / STEP)), int(round(16 / STEP))
    tc_ = _turn(P, kc)
    ang = np.abs(tc_)
    # ---- corners: local maxima of turning angle
    thr = np.radians(corner_deg)
    corner = np.zeros(N, bool)
    for i in np.flatnonzero(ang > thr):
        w = np.arange(i - kc, i + kc + 1) % N
        if ang[i] >= ang[w].max() - 1e-12 and not corner[w].any():
            corner[i] = True
    cidx = np.flatnonzero(corner)
    # ---- straight runs: longest stretches (between corners) that stay near one line
    lines = _find_lines(P, cidx, min_line, snap_deg, tol)

    # ---- snap line orientation, zones
    for L in lines:
        d = L['d']
        if d[1] < 0 or (d[1] == 0 and d[0] < 0):
            pass
        ang_v = np.degrees(np.arctan2(abs(d[0]), abs(d[1])))      # 0 => vertical
        if ang_v < snap_deg:
            L['d'] = np.array([0., 1.]) * (1 if d[1] >= 0 else -1); L['kind'] = 'v'
        elif ang_v > 90 - snap_deg:
            L['d'] = np.array([1., 0.]) * (1 if d[0] >= 0 else -1); L['kind'] = 'h'
            y = L['c'][1]
            z = min(zones, key=lambda z: abs(z - y))
            if abs(z - y) < 16:
                L['c'] = np.array([L['c'][0], float(z)])
        else:
            L['kind'] = None
        L['dir'] = None

    if spec:
        if drop_bowl:
            lines = _drop_bowl_lines(lines, P, N, spec, cset=set(int(c) for c in cidx), drop_slanted=drop_slanted)
        _regularize(lines, P, N, spec, zones)
        if hair:
            _widen_hairline_stems(lines, P, N, hair, spec[0], zones)
    # moved edges drag their neighbouring curve with them (no ticks at the joins)
    P = P.copy()
    for L in lines:
        ax = {'v': 0, 'h': 1}.get(L.get('kind'))
        if ax is None:
            continue
        new = L['c'][ax]
        da, db = new - P[L['a']][ax], new - P[L['b']][ax]
        K = 24
        for k in range(1, K + 1):
            w = 0.5 * (1 + np.cos(np.pi * k / K))
            P[(L['a'] - k) % N, ax] += da * w
            P[(L['b'] + k) % N, ax] += db * w
        idx = _span(L['a'], L['b'], N)
        P[idx, ax] = new

    # data for curve fitting: gentle stretches get smoothed hard, tight ones (hooks, tips) are left alone
    kk = 8
    a_ = P - np.roll(P, kk, 0); b_ = np.roll(P, -kk, 0) - P
    turn = np.abs(np.arctan2(a_[:, 0] * b_[:, 1] - a_[:, 1] * b_[:, 0], (a_ * b_).sum(1)))
    rad = 2 * kk * STEP / np.maximum(turn, 1e-3)
    wgt = np.clip((rad - 70) / 110, 0, 1)[:, None]
    Pc = P * (1 - wgt) + ndi.gaussian_filter1d(P, 6.0, axis=0, mode='wrap') * wgt

    # ---- node list: corners + line ends + extremes inside curve spans
    nodes = {}                       # idx -> dict(corner=bool)
    for i in cidx:
        nodes[int(i)] = dict(corner=True)
    for L in lines:
        for e in (L['a'], L['b']):
            near = [k for k in nodes if min((k - e) % N, (e - k) % N) <= 3]
            if not near:
                nodes[int(e)] = dict(corner=False)
            else:
                L['a' if e == L['a'] else 'b'] = near[0]
    for L in lines:                                              # re-point ends at merged nodes
        for key, e in (('a', L['a']), ('b', L['b'])):
            near = [k for k in nodes if min((k - e) % N, (e - k) % N) <= 3]
            L[key] = near[0] if near else e
    # extremes
    Ps = ndi.gaussian_filter1d(P, 3.0, axis=0, mode='wrap')
    D = np.roll(Ps, -1, 0) - np.roll(Ps, 1, 0)
    line_pts = set()
    for L in lines:
        line_pts |= set(_span(L['a'], L['b'], N).tolist())
    ext = []
    for ax in (0, 1):
        sg = np.sign(D[:, ax])
        sg[sg == 0] = 1
        flips = [int(i) for i in np.flatnonzero(sg != np.roll(sg, 1)) if int(i) not in line_pts]
        flips.sort()
        groups = []
        for i in flips:                                      # cluster nearby flips: keep the true extreme
            if groups and (i - groups[-1][-1]) < 12:
                groups[-1].append(i)
            else:
                groups.append([i])
        if len(groups) > 1 and (groups[0][0] + N - groups[-1][-1]) < 12:
            groups[0] = groups.pop() + groups[0]
        for g in groups:
            peak = sg[(g[0] - 1) % N] > 0                      # going + then -: a maximum
            vals = [Ps[i, ax] for i in g]
            ext.append((g[int(np.argmax(vals) if peak else np.argmin(vals))], ax))
    for i, ax in ext:
        if any(min((k - i) % N, (i - k) % N) <= 5 for k in nodes):
            continue
        nodes[i] = dict(corner=False, ext=ax)
    if not nodes:                                              # closed smooth shape
        for ax in (0, 1):
            nodes[int(P[:, ax].argmin())] = dict(corner=False, ext=ax)
            nodes[int(P[:, ax].argmax())] = dict(corner=False, ext=ax)
    # a tiny segment between two nodes is a scan artefact (a nick or tick): drop the weaker node
    changed = True
    while changed and len(nodes) > 4:
        changed = False
        ids_ = sorted(nodes)
        line_end = {L['a'] for L in lines} | {L['b'] for L in lines}
        for j, i in enumerate(ids_):
            k = ids_[(j + 1) % len(ids_)]
            same_ax = (nodes[i].get('ext') is not None and nodes[i].get('ext') == nodes[k].get('ext')
                       and not nodes[i].get('corner') and not nodes[k].get('corner'))
            gentle = min(rad[i], rad[k]) > 150          # a broad bowl cannot have two real nodes a few units apart
            dist_ = ((k - i) % N) * STEP
            if dist_ >= (90 if same_ax else 60 if gentle else 22):
                continue
            weak = [n for n in (i, k) if not nodes[n].get('corner') and n not in line_end]
            if not weak and dist_ < 11:          # two corners a hair apart: a nick, make it one corner
                weak = [n for n in (k, i) if n not in line_end]
            if len(weak) == 2 and nodes[weak[0]].get('ext') is not None and nodes[weak[1]].get('ext') is None:
                weak = weak[::-1]
            if weak:
                nodes.pop(weak[0])
                changed = True
                break
    # a blip: several nodes packed into a few units that barely leave a straight chord.
    # Collapse them into one smooth node so no spike is drawn.
    line_end = {L['a'] for L in lines} | {L['b'] for L in lines}
    again = True
    while again and len(nodes) > 4:
        again = False
        ids_ = sorted(nodes)
        for j in range(len(ids_)):
            grp = [ids_[(j + t) % len(ids_)] for t in range(3)]
            if any(n in line_end for n in grp):
                continue
            span = (grp[2] - grp[0]) % N
            if span * STEP > 26:
                continue
            idx = _span(grp[0], grp[2], N)
            ch = P[grp[2]] - P[grp[0]]
            Lc = np.hypot(*ch)
            if Lc < 1:
                continue
            nrm = np.array([-ch[1], ch[0]]) / Lc
            if np.abs((P[idx] - P[grp[0]]) @ nrm).max() < 9:
                keep = [n for n in grp if nodes[n].get('ext') is not None]
                for n in grp:
                    nodes.pop(n)
                mid = grp[1]
                dx, dy = abs(ch[0]), abs(ch[1])
                nodes[mid] = dict(corner=False, ext=(1 if dy < dx * 0.3 else 0 if dx < dy * 0.3 else None))
                again = True
                break
    ids = sorted(nodes)
    if len(ids) < 2:
        ids = sorted({0, N // 2})
        for i in ids:
            nodes.setdefault(i, dict(corner=False))

    # ---- segment table
    def line_between(i0, i1):
        for L in lines:
            if L['a'] == i0 and L['b'] == i1:
                return L
        return None

    segs = []
    for j, i0 in enumerate(ids):
        i1 = ids[(j + 1) % len(ids)]
        segs.append(dict(i0=i0, i1=i1, line=line_between(i0, i1)))

    # ---- node positions
    pos = {}
    for j, i in enumerate(ids):
        prev, nxt = segs[j - 1], segs[j]
        Lp, Ln = prev['line'], nxt['line']
        p = P[i].copy()
        axis_line = any(L is not None and L.get('kind') in ('v', 'h') for L in (Lp, Ln))
        def near(q):                       # only trust geometry that stays on the scan's own corner
            # a snapped vertical/horizontal edge may sit a few units off a slightly skewed scan
            return q if np.hypot(*(q - P[i])) < (24 if axis_line else 10) else p
        if Lp and Ln:
            A = np.array([Lp['d'], -Ln['d']]).T
            if abs(np.linalg.det(A)) > 0.15:
                t = np.linalg.solve(A, Ln['c'] - Lp['c'])
                p = near(Lp['c'] + t[0] * Lp['d'])
            if p is P[i] or np.allclose(p, P[i]):
                ax_l = next((L for L in (Lp, Ln) if L.get('kind') in ('v', 'h')), Lp)   # keep the straight edge straight
                p = near(_proj(P[i], ax_l))
        elif Lp:
            p = near(_proj(p, Lp))
        elif Ln:
            p = near(_proj(p, Ln))
        pos[i] = p
    # snap extreme nodes of horizontal tangent to zones (+/- overshoot)
    for i in ids:
        e = nodes[i].get('ext')
        if e is not None and not any(L['a'] == i or L['b'] == i for L in lines):
            pos[i] = _vertex(Pc, i, e, N)                  # the true apex of the bowl, not a noisy sample
        if e == 1 and not any(L['a'] == i or L['b'] == i for L in lines):
            cands = [z + o for z in zones for o in (-10, 0, 10)]
            z = min(cands, key=lambda z: abs(z - pos[i][1]))
            if abs(z - pos[i][1]) < 9:
                dz = z - pos[i][1]
                pos[i][1] = z
                K = 22
                for k in range(-K, K + 1):                 # the curve beside it moves too: no nub
                    Pc[(i + k) % N, 1] += dz * 0.5 * (1 + np.cos(np.pi * k / K))

    # ---- tangents
    def tangent(i, forward):
        e = nodes[i].get('ext')
        k = int(round(10 / STEP))
        data = _unit(P[(i + k) % N] - P[i]) if forward else _unit(P[i] - P[(i - k) % N])
        sgn = _unit(P[(i + k) % N] - P[(i - k) % N])
        if e == 0:
            return np.array([0., 1.]) * (1 if sgn[1] >= 0 else -1)
        if e == 1:
            return np.array([1., 0.]) * (1 if sgn[0] >= 0 else -1)
        return data if nodes[i].get('corner') else sgn      # smooth node: same direction both sides

    contour = []
    for j, sg in enumerate(segs):
        i0, i1 = sg['i0'], sg['i1']
        p0, p3 = pos[i0], pos[i1]
        if sg['line'] is not None:
            contour.append(('l', p3))
            continue
        idx = _span(i0, i1, N)
        Q = Pc[idx].copy()
        Q[0], Q[-1] = p0, p3
        Ln_prev, Ln_next = sg_line_at(segs, j, -1), sg_line_at(segs, j, +1)
        t0 = Ln_prev['d'] * np.sign(np.dot(Ln_prev['d'], P[(i0 + 3) % N] - P[(i0 - 3) % N]) or 1) if Ln_prev else tangent(i0, True)
        t3 = Ln_next['d'] * np.sign(np.dot(Ln_next['d'], P[(i1 + 3) % N] - P[(i1 - 3) % N]) or 1) if Ln_next else tangent(i1, False)
        if nodes[i0].get('corner') and not Ln_prev:
            t0 = tangent(i0, True)
        if nodes[i1].get('corner') and not Ln_next:
            t3 = tangent(i1, False)
        t0u, t3u = _unit(t0), _unit(t3)
        for _ in range(40):                      # data sitting behind a moved apex is not part of the curve
            if len(Q) > 6 and np.dot(Q[1] - Q[0], t0u) < 0: Q = np.vstack([Q[:1], Q[2:]])
            else: break
        for _ in range(40):
            if len(Q) > 6 and np.dot(Q[-1] - Q[-2], t3u) < 0: Q = np.vstack([Q[:-2], Q[-1:]])
            else: break
        cb = _fit_bowl(Q, _unit(t0), _unit(t3), bowl_tol) if len(Q) * STEP >= 45 else None
        for c in ([cb] if cb is not None else _fit(Q, _unit(t0), _unit(t3), tol)):
            contour.append(('c', c[1], c[2], c[3]))
    global DBG
    DBG = dict(corners=cidx.tolist(), lines=[(L['a'], L['b'], L.get('kind'), [round(float(v),1) for v in L['c']], [round(float(v),3) for v in L['d']]) for L in lines], nodes=ids, N=N)
    return pos[ids[0]], contour


def sg_line_at(segs, j, off):
    """The straight line on the far side of a segment's start (off=-1) or end (off=+1)."""
    other = segs[(j + off) % len(segs)]
    return other['line']


def _proj(p, L):
    return L['c'] + L['d'] * np.dot(p - L['c'], L['d'])


def _drop_nicks(start, segs, min_chord=18.0):
    """A curve segment only a few units long between two nodes is a nick left by a scan
    speck. Remove it: the node before it absorbs the node after (handles carried along)."""
    start = np.array(start, float)
    segs = [[s[0]] + [np.array(p, float) for p in s[1:]] for s in segs]
    changed = True
    while changed and len(segs) > 4:
        changed = False
        pts = [start] + [s[-1] for s in segs]            # node j = start of segment j
        for j, sg in enumerate(segs):
            a, b = pts[j], sg[-1]
            if sg[0] != 'c' or np.hypot(*(b - a)) >= min_chord or j == len(segs) - 1:
                continue
            nxt = segs[(j + 1) % len(segs)]
            if nxt[0] == 'l' or segs[j - 1][0] == 'l':     # never tilt a straight edge
                continue
            d = a - b                                     # next segment now starts where this one began
            if nxt[0] == 'c':
                nxt[1] = nxt[1] + d
            segs.pop(j)
            changed = True
            break
    return start, segs


# ---------------------------------------------------------------- public
def refine(polys, zones, tol=4.0, snap_deg=4.0, corner_deg=50.0, straight_deg=3.5, min_line=30.0, spec=None, bowl_tol=6.0, drop_bowl=True, hair=None, hair_floor=None, normalise=True, drop_slanted=False, serif=None, shoulders=False, bar_fix=None):
    """polys: list of closed polylines (units) -> list of (start, segments) in
    fontkit's contour format, coordinates rounded to integers.
    hair: width a hairline stem is widened to; hair_floor: (cap, lowercase) minimum thickness at the
    top and bottom of bowls."""
    res = []
    for P in polys:
        start, segs = _clean_contour(P, zones, tol, snap_deg, corner_deg, straight_deg, min_line, spec, bowl_tol, drop_bowl, hair, drop_slanted)
        start, segs = _drop_nicks(start, segs)
        res.append((np.array(start, float), [[s[0]] + [np.array(p, float) for p in s[1:]] for s in segs]))
    if normalise and hair_floor:
        res = _normalise_ovals(res, zones, hair_floor)
    res = _fix_cusps(res)
    if shoulders:
        res = _round_shoulders(res, zones[1])
    if bar_fix and hair_floor:
        res = _bar_fix(res, zones[1], bar_fix, hair_floor[0])
    out = []
    R = lambda p: (int(round(p[0])), int(round(p[1])))
    for start, segs in res:
        out.append((R(start), [(s[0],) + tuple(R(p) for p in s[1:]) for s in segs]))
    if serif is not None:
        import serifs
        out = serifs.standardise(out, zones, cap_glyph=serif)
    return out


def _round_shoulders(contours, cap, rmin=120):
    """A flat cap-height stroke that turns into a bowl (R, P, B, D): replace the tight two-piece turn
    by one cubic quarter-turn, so no curvature jump or near-corner appears at the shoulder."""
    for st, segs in contours:
        n = len(segs)
        for k in range(n):
            a = segs[k]
            if a[0] != 'l':
                continue
            p0 = st if k == 0 else segs[k - 1][-1]
            p1 = a[-1]
            if abs(p0[1] - cap) > 3 or abs(p1[1] - cap) > 3 or p1[0] - p0[0] < 40:
                continue
            s1, s2 = segs[(k + 1) % n], segs[(k + 2) % n]
            if s1[0] != 'c' or s2[0] != 'c':
                continue
            e = s2[-1]
            if abs(s2[2][0] - e[0]) > 1.5 or e[1] > cap - rmin or e[0] <= p1[0]:
                continue                                   # last tangent must be vertical, heading down
            span_y = cap - e[1]
            x0 = max(p0[0] + 20, e[0] - 1.12 * span_y)
            if k + 2 >= n:
                continue
            a[-1] = np.array([x0, float(cap)])
            c1 = np.array([x0 + 0.56 * (e[0] - x0), float(cap)])
            c2 = np.array([e[0], e[1] + 0.56 * span_y])
            segs[k + 1] = ['c', c1, c2, e]
            del segs[k + 2]
            break
    return contours


def _fix_cusps(contours):
    """A handle that points past the far end of its own segment makes a loop or spur: pull it back to a third."""
    for st, segs in contours:
        for k, s in enumerate(segs):
            if s[0] != 'c':
                continue
            p0 = st if k == 0 else segs[k - 1][-1]
            p3 = s[3]
            ch = p3 - p0
            L = float(np.hypot(*ch))
            if L < 1:
                continue
            u = ch / L
            if np.dot(s[2] - p3, u) > 0.5 and L > 12:          # c2 beyond the end
                s[2] = p3 - u * L / 3.0
            if np.dot(s[1] - p0, u) < -0.5 and L > 12:         # c1 behind the start
                s[1] = p0 + u * L / 3.0
    return contours


def _sample(st, segs, n=24):
    pts = []
    p0 = np.array(st, float)
    for s in segs:
        if s[0] == 'l':
            pts += [p0 + (s[1] - p0) * t for t in np.linspace(0, 1, 6)]
        else:
            c1, c2, p3 = s[1], s[2], s[3]
            for t in np.linspace(0, 1, n):
                pts.append((1 - t) ** 3 * p0 + 3 * (1 - t) ** 2 * t * c1 + 3 * (1 - t) * t * t * c2 + t ** 3 * p3)
        p0 = s[-1]
    return np.array(pts)


def _bar_fix(contours, cap, bar, hair):
    """R, P: the stroke under the bowl (the bar) must be at least `bar` thick, and the stroke over the
    counter at least `hair`. Squash the counter (smooth, affine in y) rather than nudging nodes."""
    if len(contours) < 2:
        return contours
    big = max(range(len(contours)), key=lambda i: np.ptp(_sample(*contours[i])[:, 1]) * np.ptp(_sample(*contours[i])[:, 0]))
    outer = _sample(*contours[big])
    for ci, (st, segs) in enumerate(contours):
        if ci == big:
            continue
        pts = _sample(st, segs)
        cb, ct = pts[:, 1].min(), pts[:, 1].max()
        x0, x1 = pts[:, 0].min(), pts[:, 0].max()
        if ct < cap * 0.6:
            continue
        sel = outer[(outer[:, 0] > x0 + 5) & (outer[:, 0] < x0 + (x1 - x0) * 0.45) & (outer[:, 1] < cb) & (outer[:, 1] > cb - 60)]
        d = max(0.0, bar - (cb - sel[:, 1].max())) if len(sel) else 0.0
        dt = max(0.0, hair - (cap - ct)) if ct > cap - 40 else 0.0
        if d <= 0.5 and dt <= 0.5:
            continue
        new_b, new_t = cb + d, ct - dt
        f = lambda p: np.array([p[0], new_t - (ct - p[1]) * (new_t - new_b) / (ct - cb)])
        st[:] = f(st)
        for s in segs:
            for j in range(1, len(s)):
                s[j] = f(s[j])
    return contours
