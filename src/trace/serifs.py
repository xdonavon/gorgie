"""serifs.py - one serif and bracket shape for every stem.

The scans give each stem its own wobbly serif. A type designer draws one serif and
reuses it. This module finds, on an already-refined outline, every
    vertical stem edge -> bracket curves -> serif tip -> horizontal serif edge
and redraws the part between the stem edge and the tip as ONE bracket curve with the
shared parameters below (reach, height, tip thickness), so every foot and every head
serif has the same construction, mirrored left and right. Stems, bars, bowls and
everything letter-specific are untouched.

Contours are in fontkit's format: (start, [('l', p) | ('c', c1, c2, p), ...]).
"""
import numpy as np

# reach beyond the stem edge, height of the bracket on the stem, thickness of the tip
CAP = dict(foot=dict(L=108, hb=76, t=9),
           top_r=dict(L=108, hb=84),          # head serif, right of a stem (tip is a point)
           top_l=dict(L=118, hb=94))          # head serif, left of a stem (the beak)
LC = dict(foot=dict(L=70, hb=58, t=7),
          top_r=dict(L=70, hb=54),
          top_l=dict(L=86, hb=66))


def _elems(start, segs):
    E, cur = [], np.array(start, float)
    for s in segs:
        p = np.array(s[-1], float)
        if s[0] == 'l':
            E.append(['l', cur, p])
        else:
            E.append(['c', cur, np.array(s[1], float), np.array(s[2], float), p])
        cur = p
    return E


def _segs(E):
    out = []
    for e in E:
        out.append(('l', e[2]) if e[0] == 'l' else ('c', e[2], e[3], e[4]))
    return E[0][1], out


def _rev(E):
    R = []
    for e in reversed(E):
        R.append(['l', e[2], e[1]] if e[0] == 'l' else ['c', e[4], e[3], e[2], e[1]])
    return R


def _is_vline(e, minlen=30):
    return e[0] == 'l' and abs(e[1][0] - e[2][0]) < 1.5 and abs(e[1][1] - e[2][1]) > minlen


def _is_hline(e, minlen=25):
    return e[0] == 'l' and abs(e[1][1] - e[2][1]) < 3 and abs(e[1][0] - e[2][0]) > minlen


def _end(f):
    return f[4] if f[0] == 'c' else f[2]


def _rotate(E):
    k = max(range(len(E)), key=lambda i: abs(E[i][2][1] - E[i][1][1]) if E[i][0] == 'l' else -1)
    return E[k:] + E[:k]


def _pass(E, tops, P):
    E = _rotate(E)
    i = 0
    while i < len(E):
        n = len(E)
        e = E[i]
        if not _is_vline(e):
            i += 1
            continue
        x, yend = float(e[2][0]), float(e[2][1])
        going_down = e[2][1] < e[1][1]
        if going_down and 25 < yend < 160:
            j, ok = i + 1, False
            while j < min(i + 8, n):
                f = E[j]
                if f[0] == 'l' and np.hypot(*(f[2] - f[1])) >= 22:
                    break
                if -3 <= _end(f)[1] <= 14:
                    ok = True
                    break
                if _end(f)[1] < -3:
                    break
                j += 1
            if ok and j + 1 < n and _is_hline(E[j + 1]) and abs(E[j + 1][1][1]) < 14:
                tip = _end(E[j])
                reach = tip[0] - x
                if 25 < abs(reach) < 200 and e[1][1] - P['foot']['hb'] > 15:
                    side = 1 if reach > 0 else -1
                    q = P['foot']
                    A = np.array([x, float(q['hb'])])
                    B = np.array([x + side * q['L'], float(q['t'])])
                    c1 = A - np.array([0, 0.55 * (q['hb'] - q['t'])])
                    c2 = B - np.array([side * 0.58 * q['L'], 0])
                    face0 = np.array([B[0], 0.0])
                    e[2] = A.copy()
                    E[i + 1:j + 1] = [['c', A, c1, c2, B], ['l', B, face0]]
                    E[i + 3][1] = face0.copy()
                    E[i + 3][2] = np.array([E[i + 3][2][0], 0.0])
                    i += 3
                    continue
        if not going_down:
            zt = next((z for z in tops if z - 170 < yend < z - 30), None)
            if zt is not None:
                j, ok = i + 1, False
                while j < min(i + 8, n):
                    f = E[j]
                    if f[0] == 'l' and np.hypot(*(f[2] - f[1])) >= 28:
                        break
                    if _end(f)[1] >= zt - 14:
                        ok = True
                        break
                    j += 1
                if ok and j + 1 < n and _is_hline(E[j + 1]) and abs(E[j + 1][1][1] - zt) < 6:
                    tip = _end(E[j])
                    reach = tip[0] - x
                    if 20 < abs(reach) < 220 and zt - P['top_r']['hb'] - e[1][1] > 15:
                        side = 1 if reach > 0 else -1
                        q = P['top_r'] if side > 0 else P['top_l']
                        A = np.array([x, zt - float(q['hb'])])
                        B = np.array([x + side * q['L'], float(zt)])
                        dirv = np.array([side * 1.0, 0.42]); dirv /= np.hypot(*dirv)
                        c1 = A + np.array([0, 0.5 * q['hb']])
                        c2 = B - dirv * 0.42 * q['L']
                        e[2] = A.copy()
                        E[i + 1:j + 1] = [['c', A, c1, c2, B]]
                        E[i + 2][1] = B.copy()
                        E[i + 2][2] = np.array([E[i + 2][2][0], float(zt)])
                        i += 2
                        continue
        i += 1
    return E


def standardise(contours, zones, cap_glyph=True, ascender=None):
    """contours: [(start, segs)] in font units -> same format, serifs unified."""
    P = CAP if cap_glyph else LC
    out = []
    ymax = max(max(np.array(s[-1], float)[1] for s in segs) for _, segs in contours)
    tops = [zones[1]] if cap_glyph else ([ymax] if ymax > zones[2] + 60 else [])
    for start, segs in contours:
        E = _elems(start, segs)
        E = _pass(E, tops, P)
        E = _rev(_pass(_rev(E), tops, P))
        # close check: contour must still be closed
        s, sg = _segs(E)
        out.append(((int(round(s[0])), int(round(s[1]))),
                    [(t[0],) + tuple((int(round(p[0])), int(round(p[1]))) for p in t[1:]) for t in sg]))
    return out
