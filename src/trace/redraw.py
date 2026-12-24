"""redraw.py - capitals drawn from the shared numbers rather than traced.

Where a scan outline cannot be smoothed into a beautiful one (soft print, ink gain, a joint that was never
resolved), the glyph is drawn: straight edges are straight, every bowl is one cubic per quarter turn,
and every stem gets the same foot and head serif as in serifs.py. Only widths, heights and the few
letter-specific features come from the specimens.

Contours: fontkit's format  (start, [('l', p) | ('c', c1, c2, p), ...]), clockwise (ink on the right).
"""
import numpy as np

CAP = 660
STEM = 67
BAR = 26          # hairline floor for capitals
FOOT = dict(L=108, hb=76, t=9)
HEAD_R = dict(L=108, hb=84)
HEAD_L = dict(L=118, hb=94)
K = 0.6           # bowl handle fraction


def P(x, y):
    return (float(x), float(y))


def _foot_up(x, side):
    """from the baseline tip, up to the stem edge at (x, hb).  side=-1: serif sticks out left of the stem."""
    q = FOOT
    B = (x + side * q['L'], float(q['t']))
    c2 = (B[0] - side * 0.58 * q['L'], q['t'])
    A = (x, float(q['hb']))
    c1 = (x, q['hb'] - 0.55 * (q['hb'] - q['t']))
    return [('l', (B[0], 0.0)), ('l', B), ('c', c2, c1, A)]       # path goes from the baseline up into the stem


def _head_beak(x):
    """stem left edge, going up, into the left head serif (the beak), ending at the zone line."""
    q = HEAD_L
    A = (x, CAP - q['hb'])
    B = (x - q['L'], float(CAP))
    d = np.array([-1.0, 0.42]); d /= np.hypot(*d)
    c1 = (x, A[1] + 0.5 * q['hb'])
    c2 = (B[0] - d[0] * 0.42 * q['L'], B[1] - d[1] * 0.42 * q['L'])
    return A, ('c', c1, c2, B)


def _head_right_down(x):
    """top edge arrives at the right head serif tip, curve down into the stem (right of stem)."""
    q = HEAD_R
    B = (x + q['L'], float(CAP))
    A = (x, CAP - q['hb'])
    d = np.array([1.0, 0.42]); d /= np.hypot(*d)
    c1 = (A[0], A[1] + 0.5 * q['hb'])
    c2 = (B[0] - d[0] * 0.42 * q['L'], B[1] - d[1] * 0.42 * q['L'])
    return B, ('c', c2, c1, A)


def D(x0=119, right=598):
    xs, xe = x0, x0 + STEM
    A, beak = _head_beak(xs)
    top0 = 330.0
    mid = CAP / 2.0
    outer = [beak, ('l', P(top0, CAP)),
             ('c', P(top0 + K * (right - top0), CAP), P(right, mid + K * mid), P(right, mid)),
             ('c', P(right, mid - K * mid), P(top0 + K * (right - top0), 0), P(top0, 0))]
    outer += _foot_up(xs, -1)
    outer += [('l', A)]
    # counter, drawn counter-clockwise, hairline BAR above and below, same brackets as the H
    cr = right - 75
    ctop, cbot = CAP - BAR, BAR
    cm = (ctop + cbot) / 2.0
    half = (ctop - cbot) / 2.0
    q = HEAD_R
    cx0 = xe + FOOT['L']
    cnt = [('l', P(xe, 76)),
           ('c', P(xe, 76 - 0.55 * (76 - cbot)), P(cx0 - 0.58 * FOOT['L'], cbot), P(cx0, cbot)),
           ('c', P(cx0 + K * (cr - cx0), cbot), P(cr, cm - K * half), P(cr, cm)),
           ('c', P(cr, cm + K * half), P(cx0 + K * (cr - cx0), ctop), P(cx0, ctop)),
           ('c', P(cx0 - 0.58 * q['L'], ctop), P(xe, CAP - q['hb'] + 0.55 * (ctop - (CAP - q['hb']))), P(xe, CAP - q['hb']))]
    return [(A, outer), (P(xe, CAP - q['hb']), cnt)]


def L(x0=120, spur_tip=545):
    xs, xe = x0, x0 + STEM
    A, beak = _head_beak(xs)
    B, back = _head_right_down(xe)
    outer = [beak, ('l', B), back,
             ('l', P(xe, 84)),
             ('c', P(xe, 52), P(xe + 56, BAR), P(xe + 112, BAR)),
             ('c', P(xe + 200, BAR), P(spur_tip - 70, 78), P(spur_tip, 142)),
             ('l', P(462, -51)),
             ('c', P(436, -36), P(420, 0), P(380, 0))]
    outer += _foot_up(xs, -1)
    outer += [('l', A)]
    return [(A, outer)]


def Z(left=14.0, flag=215.0, lean=70.0, base=190.0, bar=28.0, thick=95.0, h1=0.62, h2=0.38, rise=1.05):
    """capital Z from the specimen: thin bars, a straight heavy diagonal, and two long needle flags.
    The underside of each bar leaves the bar horizontally and sweeps into the flag in one cubic (no corner)."""
    right = left + 550.0
    slope = (right - left - thick) / CAP
    ytop = CAP - bar
    Lx = lambda y: left + slope * y
    Rx = lambda y: Lx(y) + thick
    S = (left + thick, float(CAP))                          # left end of the top bar
    Be = (left + 455.0, 0.0)                                # right end of the bottom bar
    T1 = (S[0] - lean, CAP - flag)                          # needle tip, upper left
    T2 = (Be[0] + lean, flag)                               # needle tip, lower right
    xt = S[0] + base
    xb = Be[0] - base
    u = _unit((1.0, rise))                                  # direction the sweep arrives at the tip (up and inward)

    def sweep(P, T, sgn):
        # sgn=-1: top-left (leaves P going left); sgn=+1: bottom-right (leaves P going right)
        span = abs(P[0] - T[0])
        c1 = (P[0] + sgn * h1 * span, P[1])
        c2 = (T[0] - sgn * h2 * span * u[0] * 1.0, T[1] - sgn * h2 * span * u[1])
        return ('c', c1, c2, T)

    path = [('l', (right, CAP)),
            ('l', (Rx(bar), bar)),
            ('l', (xb, bar)),
            sweep((xb, bar), T2, +1),
            ('l', Be),
            ('l', (left, 0.0)),
            ('l', (Lx(ytop), float(ytop))),
            ('l', (xt, float(ytop))),
            sweep((xt, ytop), T1, -1),
            ('l', S)]
    return [(S, path)]


GLYPHS = dict(D=D, L=L, Z=Z)


def glyph(ch):
    cont = GLYPHS[ch]()
    return [(tuple(int(round(v)) for v in st), [tuple([s[0]] + [tuple(int(round(v)) for v in p) for p in s[1:]]) for s in segs])
            for st, segs in cont]


# ---------------------------------------------------------------- lowercase v, w and capital A
XHT = 400
LCH = dict(L_l=68, hb_l=66, L_r=70, hb_r=54)


def _unit(v):
    v = np.array(v, float)
    return v / np.hypot(*v)


def _head(A, up, tip_x, zt, hb, L, going_to_tip):
    """one bracket between a slanted stem edge (point A, `up` = unit vector up the edge) and a head-serif tip on the zone line."""
    side = 1.0 if tip_x > A[0] else -1.0
    B = (tip_x, float(zt))
    d = _unit((side, 0.42))
    c1 = (A[0] + up[0] * 0.5 * hb, A[1] + up[1] * 0.5 * hb)
    c2 = (B[0] - d[0] * 0.42 * L, B[1] - d[1] * 0.42 * L)
    return ('c', c1, c2, B) if going_to_tip else ('c', c2, c1, A)


def v_geometry(x_off=0.0, ls=0.432, rs=0.46, thin=24.0):
    """lowercase v built from straight lines: thick left stroke, hairline right stroke, meeting at the foot."""
    Le = lambda y: 223.0 + x_off - ls * y               # left edge of the thick stroke
    Ril = lambda y: 288.6 + x_off - 0.43 * y            # right edge of the thick stroke
    Ro = lambda y: 223.2 + x_off + rs * y               # right edge of the hairline
    Rir = lambda y: Ro(y) - thin                        # left edge of the hairline
    return Le, Ril, Ro, Rir


def v(L_end=70):
    Le, Ril, Ro, Rir = v_geometry()
    zt = XHT
    A1 = (Le(zt - LCH['hb_l']), zt - LCH['hb_l'])
    T1 = (A1[0] - LCH['L_l'], zt)
    A2y = zt - LCH['hb_r']; A2 = (Ril(A2y), A2y); T2 = (A2[0] + LCH['L_r'], zt)
    A3y = zt - LCH['hb_r']; A3 = (Rir(A3y), A3y); T3 = (A3[0] - 62, zt)
    A4 = (Ro(A3y), A3y); T4 = (A4[0] + L_end, zt)
    # crotch: where the two inner edges meet
    yj = (288.6 - (Ro(0) - 24.0)) / (0.43 + 0.46)
    J = (Ril(yj), yj)
    up_l = _unit((-0.432, 1)); up_r = _unit((0.46, 1)); up_il = _unit((-0.43, 1))
    segs = [_head(A1, up_l, T1[0], zt, LCH['hb_l'], LCH['L_l'], True),
            ('l', T2),
            _head(A2, up_il, T2[0], zt, LCH['hb_r'], LCH['L_r'], False),
            ('l', J), ('l', A3),
            _head(A3, up_r, T3[0], zt, LCH['hb_r'], 62, True),
            ('l', T4),
            _head(A4, up_r, T4[0], zt, LCH['hb_r'], L_end, False)]
    segs += _barb(Ro, 0.0) + [('l', (Ro(0), 0.0)), ('l', A1)]
    return [(A1, segs)]


def w(dx=243.0, L_end=70):
    """lowercase w: two v's whose inner strokes cross; one outline, one middle serif."""
    Le, Ril, Ro, Rir = v_geometry()
    Le2, Ril2, Ro2, Rir2 = v_geometry(dx)
    zt = XHT
    hbl, hbr = LCH['hb_l'], LCH['hb_r']
    A1 = (Le(zt - hbl), zt - hbl); T1 = (A1[0] - LCH['L_l'], zt)
    A2 = (Ril(zt - hbr), zt - hbr); T2 = (A2[0] + LCH['L_r'], zt)
    yj = (288.6 - (Ro(0) - 24.0)) / (0.43 + 0.46); J1 = (Ril(yj), yj)
    # inner edge of the first hairline meets the left edge of the second thick stroke
    ytop = ((223.0 + dx) - (Ro(0) - 24.0)) / (0.46 + 0.432)
    Jt = (Rir(ytop), ytop)
    A5 = (Le2(zt - hbl), zt - hbl); T5 = (A5[0] - 62, zt)
    T6 = (A2[0] + dx + LCH['L_r'], zt); A6 = (Ril2(zt - hbr), zt - hbr)
    J2 = (Ril2(yj), yj)
    A7 = (Rir2(zt - hbr), zt - hbr); T7 = (A7[0] - 62, zt)
    A8 = (Ro2(zt - hbr), zt - hbr); T8 = (A8[0] + L_end, zt)
    ycross = dx / (0.46 + 0.432)
    X = (Ro(ycross), ycross)
    up_l = _unit((-0.432, 1)); up_r = _unit((0.46, 1)); up_il = _unit((-0.43, 1))
    segs = [_head(A1, up_l, T1[0], zt, hbl, LCH['L_l'], True),
            ('l', T2), _head(A2, up_il, T2[0], zt, hbr, LCH['L_r'], False),
            ('l', J1), ('l', Jt), ('l', A5),
            _head(A5, up_l, T5[0], zt, hbl, 62, True),
            ('l', T6), _head(A6, up_il, T6[0], zt, hbr, LCH['L_r'], False),
            ('l', J2), ('l', A7),
            _head(A7, up_r, T7[0], zt, hbr, 62, True),
            ('l', T8), _head(A8, up_r, T8[0], zt, hbr, L_end, False)]
    segs += _barb(Ro2, 0.0) + [('l', (Ro2(0), 0.0)), ('l', X)]
    segs += _barb(Ro, 0.0) + [('l', (Ro(0), 0.0)), ('l', A1)]
    return [(A1, segs)]


GLYPHS['v'] = v
GLYPHS['w'] = w


def A():
    """capital A: hairline left stroke, stem-weight right stroke, hairline crossbar, the shared feet."""
    Lout = lambda y: 270.0 - 0.269 * (608.0 - y)          # left edge of the hairline stroke
    Lin = lambda y: 280.0 - 0.265 * (540.0 - y)           # its right edge
    Rout = lambda y: 344.0 + 0.353 * (660.0 - y)          # right edge of the heavy stroke
    Rin = lambda y: 312.0 + 0.353 * (530.0 - y)           # its left edge
    bar0, bar1 = 208.0, 236.0
    hb, t = 76.0, 9.0
    dl = _unit((-0.269, -1.0)); dr = _unit((0.353, -1.0))
    k = 0.55 * 67
    Alo = (Lout(hb), hb); Blo = (Alo[0] - 108.0, t)
    Ali = (Lin(hb), hb); Bli = (Ali[0] + 90.0, t)
    Ari = (Rin(hb), hb); Bri = (Ari[0] - 100.0, t)
    Aro = (Rout(hb), hb); Bro = (Aro[0] + 100.0, t)
    P0 = (Lout(612.0), 612.0)
    add = lambda a, v, m: (a[0] + v[0] * m, a[1] + v[1] * m)
    Q = (Lout(585.0), 585.0)                               # where the hairline stroke leaves the apex spur
    P0 = Q
    segs = [('c', (Q[0] - 1, 600.0), (252.0, 614.0), (252.0, 636.0)),                 # the spur: a small barb on the left
            ('c', (258.0, 650.0), (292.0, 660.0), (318.0, 660.0)),
            ('l', (344.0, 660.0)),
            ('l', Aro),
            ('c', add(Aro, dr, k), (Bro[0] - 58, t), Bro),
            ('l', (Bro[0], 0.0)), ('l', (Bri[0], 0.0)), ('l', Bri),
            ('c', (Bri[0] + 58, t), add(Ari, dr, k), Ari),
            ('l', (Rin(bar0), bar0)), ('l', (Lin(bar0), bar0)), ('l', Ali),
            ('c', add(Ali, dl, k), (Bli[0] - 0.58 * 90, t), Bli),
            ('l', (Bli[0], 0.0)), ('l', (Blo[0], 0.0)), ('l', Blo),
            ('c', (Blo[0] + 0.58 * 108, t), add(Alo, dl, k), Alo),
            ('l', P0)]
    # counter above the bar: a plain triangle with the hairline and the heavy stroke as sides
    y_apex = (312.0 + 0.353 * 530.0 - 280.0 + 0.265 * 540.0) / (0.353 + 0.265)
    cnt = [('l', (Rin(bar1 + 0), bar1)), ('l', (Lin(y_apex), y_apex)), ('l', (Lin(bar1), bar1))]
    return [(P0, segs), ((Lin(bar1), bar1), cnt)]


GLYPHS['A'] = A


def _tail(Ro, Vx_off, rs):
    """the little tail at the foot of a capital V or W: the hairline's outer edge steps out into a barb, then runs back to the point."""
    E = (Ro(100.0), 100.0)
    T = (Vx_off + 50.0, 56.0)
    return [('l', E), ('c', (E[0] + 7.0, E[1] - 8.0), (T[0] + 5.0, T[1] + 14.0), T), ('l', (Ro(0.0), 0.0))]


def _barb(Ro, y_f, s=0.6):
    """the V's foot barb at lowercase scale: the hairline's outer edge steps out a little, then returns to the edge at y_f."""
    E = (Ro(y_f + 100.0 * s), y_f + 100.0 * s)
    T = (Ro(y_f) + 50.0 * s, y_f + 56.0 * s)
    return [('l', E), ('c', (E[0] + 7.0 * s, E[1] - 8.0 * s), (T[0] + 5.0 * s, T[1] + 14.0 * s), T), ('l', (Ro(y_f), float(y_f)))]


def _vee(zt, Vx, ls, thickh, rs, thin, hbl, Ll, hbr, Lr, Lthin, dx=None, L_end=None, tail=False):
    """v / V / w / W from straight lines.  dx=None: a single v; dx=distance between the two feet: a w."""
    def lines(off):
        Le = lambda y: Vx + off - ls * y
        Ril = lambda y: Le(y) + thickh
        Ro = lambda y: Vx + off + rs * y
        Rir = lambda y: Ro(y) - thin
        return Le, Ril, Ro, Rir
    Le, Ril, Ro, Rir = lines(0.0)
    up_l = _unit((-ls, 1)); up_il = _unit((-ls, 1)); up_r = _unit((rs, 1))
    yj = (Le(0) + thickh - (Ro(0) - thin)) / (rs + ls)
    A1 = (Le(zt - hbl), zt - hbl); T1 = (A1[0] - Ll, float(zt))
    A2 = (Ril(zt - hbr), zt - hbr); T2 = (A2[0] + Lr, float(zt))
    J1 = (Ril(yj), yj)
    segs = [_head(A1, up_l, T1[0], zt, hbl, Ll, True), ('l', T2), _head(A2, up_il, T2[0], zt, hbr, Lr, False), ('l', J1)]
    if dx is None:
        A3 = (Rir(zt - hbr), zt - hbr); T3 = (A3[0] - Lthin, float(zt))
        A4 = (Ro(zt - hbr), zt - hbr); T4 = (A4[0] + (L_end or Lr), float(zt))
        segs += [('l', A3), _head(A3, up_r, T3[0], zt, hbr, Lthin, True), ('l', T4),
                 _head(A4, up_r, T4[0], zt, hbr, L_end or Lr, False)]
        segs += _tail(Ro, Vx, rs) if tail else [('l', (Ro(0), 0.0))]
        segs += [('l', A1)]
        return [(A1, segs)]
    Le2, Ril2, Ro2, Rir2 = lines(dx)
    ytop = ((Vx + dx) - (Ro(0) - thin)) / (rs + ls)
    Jt = (Rir(ytop), ytop)
    A5 = (Le2(zt - hbl), zt - hbl); T5 = (A5[0] - Lthin, float(zt))
    A6 = (Ril2(zt - hbr), zt - hbr); T6 = (A6[0] + Lr, float(zt))
    J2 = (Ril2(yj), yj)
    A7 = (Rir2(zt - hbr), zt - hbr); T7 = (A7[0] - Lthin, float(zt))
    A8 = (Ro2(zt - hbr), zt - hbr); T8 = (A8[0] + (L_end or Lr), float(zt))
    ycross = dx / (rs + ls)
    X = (Ro(ycross), ycross)
    segs += [('l', Jt), ('l', A5), _head(A5, up_l, T5[0], zt, hbl, Lthin, True), ('l', T6),
             _head(A6, up_il, T6[0], zt, hbr, Lr, False), ('l', J2), ('l', A7),
             _head(A7, up_r, T7[0], zt, hbr, Lthin, True), ('l', T8),
             _head(A8, up_r, T8[0], zt, hbr, L_end or Lr, False),
             ]
    segs += _tail(Ro2, Vx + dx, rs) if tail else [('l', (Ro2(0), 0.0))]
    segs += [('l', X)]
    segs += _tail(Ro, Vx, rs) if tail else [('l', (Ro(0), 0.0))]
    segs += [('l', A1)]
    return [(A1, segs)]


CAPV = dict(zt=CAP, Vx=354.0, ls=0.406, thickh=88.0, rs=0.40, thin=30.0, hbl=94, Ll=118, hbr=84, Lr=108, Lthin=100)


def V():
    return _vee(**CAPV, tail=True)


def W():
    return _vee(**{**CAPV, 'Lthin': 80}, dx=340.0, L_end=108, tail=True)


GLYPHS['V'] = V
GLYPHS['W'] = W


def B(x0=122, right_u=529, right_l=563, tu=52.0, tl=56.0, hair=23.0, bar=23.0):
    """capital B: two bowls drawn as quarter-turn cubics, so the counters are as even as the R's."""
    xs, xe = x0, x0 + STEM
    A, beak = _head_beak(xs)
    wy = 343.0                                             # waist (middle of the bar)
    ub, lt = wy + bar / 2, wy - bar / 2                    # bottom of upper counter, top of lower counter
    topx, botx = 300.0, 300.0
    uy = (CAP + wy) / 2.0                                  # upper bowl widest point
    ly = wy / 2.0
    W = (right_u - 70.0, wy + 2.0)                         # outer waist notch
    outer = [beak, ('l', P(topx, CAP)),
             ('c', P(topx + K * (right_u - topx), CAP), P(right_u, uy + K * (CAP - uy)), P(right_u, uy)),
             ('c', P(right_u, uy - 0.55 * (uy - wy)), P(W[0] + 30, W[1] + 22), P(W[0], W[1])),
             ('c', P(W[0] + 40, W[1] - 12), P(right_l, ly + K * (wy - ly)), P(right_l, ly)),
             ('c', P(right_l, ly - K * ly), P(botx + K * (right_l - botx), 0), P(botx, 0))]
    outer += _foot_up(xs, -1)
    outer += [('l', A)]
    q = HEAD_R
    cx0 = xe + FOOT['L']
    ctop = CAP - hair
    cru = right_u - tu
    cmu = (ctop + ub) / 2.0; hu = (ctop - ub) / 2.0
    upper = [('l', P(xe, ub)), ('l', P(cx0, ub)),
             ('c', P(cx0 + K * (cru - cx0), ub), P(cru, cmu - K * hu), P(cru, cmu)),
             ('c', P(cru, cmu + K * hu), P(cx0 + K * (cru - cx0), ctop), P(cx0, ctop)),
             ('c', P(cx0 - 0.58 * q['L'], ctop), P(xe, CAP - q['hb'] + 0.55 * (ctop - (CAP - q['hb']))), P(xe, CAP - q['hb']))]
    crl = right_l - tl
    cbot = hair
    cml = (lt + cbot) / 2.0; hl = (lt - cbot) / 2.0
    lower = [('l', P(xe, 76)),
             ('c', P(xe, 76 - 0.55 * (76 - cbot)), P(cx0 - 0.58 * FOOT['L'], cbot), P(cx0, cbot)),
             ('c', P(cx0 + K * (crl - cx0), cbot), P(crl, cml - K * hl), P(crl, cml)),
             ('c', P(crl, cml + K * hl), P(cx0 + K * (crl - cx0), lt), P(cx0, lt)),
             ('l', P(xe, lt))]
    return [(A, outer), (P(xe, CAP - q['hb']), upper), (P(xe, lt), lower)]


GLYPHS['B'] = B


def B_prev():
    """round 6 B (narrower, heavier bowls), kept in case the wider one is rejected."""
    return B(right_u=517, right_l=550, tu=72.0, tl=76.0, hair=BAR, bar=26.0)


GLYPHS['B_prev'] = B_prev


# ---------------------------------------------------------------- X and x: two straight strokes, heads copied from V
def _bracket(A, along, B, hb, L, k, first_tangent_out):
    """foot/head bracket from a slanted edge point A to a serif tip B.  `along` = unit vector along the edge, pointing toward B's side of travel."""
    d = _unit((np.sign(B[0] - A[0]) or 1.0, 0.42))
    c1 = (A[0] + along[0] * k, A[1] + along[1] * k)
    return c1


def _cross_glyph(zt, st, sh, thick, thin, Lt0, Rh0, heads, feet, tmin):
    """st, sh: |dx/dy| of the heavy and the hairline stroke.  Lt0=(x,y): a point on the heavy stroke's left edge;
    Rh0=(x,y): a point on the hairline's right edge.  heads / feet: serif dicts."""
    Lt = lambda y: Lt0[0] - st * (y - Lt0[1])
    Rt = lambda y: Lt(y) + thick
    Rh = lambda y: Rh0[0] + sh * (y - Rh0[1])
    Lh = lambda y: Rh(y) - thin
    h = heads; f = feet
    dn_t = _unit((st, -1.0)); dn_h = _unit((-sh, -1.0))      # down along the heavy / hairline strokes
    up_t = (-dn_t[0], -dn_t[1]); up_h = (-dn_h[0], -dn_h[1])

    def head_to(A, up, tip_x, hb, L, going_to_tip):
        return _head(A, up, tip_x, zt, hb, L, going_to_tip)

    # crossings
    y_c1 = (Rt(0) - Lh(0)) / (sh + st)                   # Rt = Lh
    y_c2 = (Rt(0) - Rh(0)) / (sh + st)                   # Rt = Rh
    y_c3 = (Lt(0) - Rh(0)) / (sh + st)                   # Lt = Rh
    y_c4 = (Lt(0) - Lh(0)) / (sh + st)                   # Lt = Lh
    C1 = (Rt(y_c1), y_c1); C2 = (Rt(y_c2), y_c2); C3 = (Lt(y_c3), y_c3); C4 = (Lt(y_c4), y_c4)
    # heads
    # tips sit at the same distance from the stroke's top corner as on the V / v, so the head serifs read identically
    A1 = (Lt(zt - h['hb_l']), zt - h['hb_l']); T1 = (Lt(zt) + h['o_l'], float(zt))
    A2 = (Rt(zt - h['hb_r']), zt - h['hb_r']); T2 = (Rt(zt) + h['o_r'], float(zt))
    A3 = (Lh(zt - h['hb_r']), zt - h['hb_r']); T3 = (Lh(zt) + h['o_tl'], float(zt))
    A4 = (Rh(zt - h['hb_r']), zt - h['hb_r']); T4 = (Rh(zt) + h['o_tr'], float(zt))
    L1, L2, L3, L4 = abs(T1[0]-A1[0]), abs(T2[0]-A2[0]), abs(T3[0]-A3[0]), abs(T4[0]-A4[0])
    segs = [head_to(A1, up_t, T1[0], h['hb_l'], L1, True), ('l', T2),
            head_to(A2, up_t, T2[0], h['hb_r'], L2, False), ('l', C1), ('l', A3),
            head_to(A3, up_h, T3[0], h['hb_r'], L3, True), ('l', T4),
            head_to(A4, up_h, T4[0], h['hb_r'], L4, False), ('l', C2)]
    # feet. heavy stroke, bottom right: down the right edge, out to the tip, along the baseline, back to the left edge
    hb, t = f['hb'], f['t']
    k = 0.55 * (hb - t) / 0.966
    def foot(edge, dn, out_x, in_x, outward_is_right):
        A = (edge(hb), float(hb))
        return A

    def foot_down(Aedge, dn, tip_x):
        """from the edge point down a slanted edge, bracket to the tip (x=tip_x) at height t, then the face to the baseline."""
        B = (tip_x, float(t))
        side = 1.0 if tip_x > Aedge[0] else -1.0
        c1 = (Aedge[0] + dn[0] * k, Aedge[1] + dn[1] * k)
        c2 = (B[0] - side * 0.58 * abs(B[0] - Aedge[0]), t)
        return [('c', c1, c2, B), ('l', (B[0], 0.0))]

    def foot_up(Aedge, up, tip_x):
        B = (tip_x, float(t))
        side = 1.0 if tip_x > Aedge[0] else -1.0
        c2 = (Aedge[0] + up[0] * -k, Aedge[1] + up[1] * -k)
        c1 = (B[0] - side * 0.58 * abs(B[0] - Aedge[0]), t)
        return [('l', (B[0], 0.0)), ('l', B), ('c', c1, c2, Aedge)]

    Rt_hb = (Rt(hb), float(hb)); Lt_hb = (Lt(hb), float(hb))
    Rh_hb = (Rh(hb), float(hb)); Lh_hb = (Lh(hb), float(hb))
    # heavy stroke, bottom right
    segs += [('l', Rt_hb)] + foot_down(Rt_hb, dn_t, Rt_hb[0] + f['out'])
    segs += [('l', (Lt_hb[0] - f['in'], 0.0))] + foot_up(Lt_hb, up_t, Lt_hb[0] - f['in'])[1:]
    segs += [('l', C3)]
    # hairline, bottom left
    segs += [('l', Rh_hb)] + foot_down(Rh_hb, dn_h, Rh_hb[0] + f['in'])
    segs += [('l', (Lh_hb[0] - f['out'], 0.0))] + foot_up(Lh_hb, up_h, Lh_hb[0] - f['out'])[1:]
    segs += [('l', C4), ('l', A1)]
    return [(A1, segs)]


CAPX = dict(zt=CAP, st=0.70, sh=0.78, thick=102.0, thin=36.0, Lt0=(169.0, 551.0), Rh0=(398.0, 387.0),
            heads=dict(hb_l=94, hb_r=84, o_l=-79.8, o_r=142.1, o_tl=-133.6, o_tr=74.4),
            feet=dict(hb=76, t=9, out=108, **{'in': 100}), tmin=0)
LCX = dict(zt=XHT, st=0.71, sh=0.85, thick=89.0, thin=30.0, Lt0=(190.0, 186.0), Rh0=(251.0, 216.0),
           heads=dict(hb_l=66, hb_r=54, o_l=-39.5, o_r=93.2, o_tl=-86.8, o_tr=45.2),
           feet=dict(hb=58, t=7, out=72, **{'in': 45}), tmin=0)


def X():
    return _cross_glyph(**CAPX)


def x():
    return _cross_glyph(**LCX)


GLYPHS['X'] = X
GLYPHS['x'] = x


# ---------------------------------------------------------------- lowercase o and y
def o():
    """o: outer and counter built from four quarter-turn cubics each (nodes on the axis extremes)."""
    K = 0.56

    def ring_cw(cx, cy, rx, ry):
        """clockwise from the bottom: bottom -> left -> top -> right -> bottom"""
        n = [(cx, cy - ry), (cx - rx, cy), (cx, cy + ry), (cx + rx, cy), (cx, cy - ry)]
        h = [((-K * rx, 0), (0, -K * ry)), ((0, K * ry), (-K * rx, 0)), ((K * rx, 0), (0, K * ry)), ((0, -K * ry), (K * rx, 0))]
        segs = []
        for i in range(4):
            P, Q = n[i], n[i + 1]
            (a, b), (c, d) = h[i]
            segs.append(('c', (P[0] + a, P[1] + b), (Q[0] + c, Q[1] + d), Q))
        return n[0], segs

    def reverse(start, segs):
        pts = [start] + [s[-1] for s in segs]
        out = []
        for k in range(len(segs) - 1, -1, -1):
            s = segs[k]
            out.append(('c', s[2], s[1], pts[k]))
        return pts[-1], out

    outer = ring_cw(186.0, 196.0, 186.0, 206.0)             # x 0..372, y -10..402
    inner = reverse(*ring_cw(183.0, 196.0, 120.0, 186.0))   # x 63..303, y 10..382
    return [outer, inner]


GLYPHS['o'] = o


def y():
    """lowercase y: the v's straight strokes and head serifs, with the hairline running down into the tail."""
    xo = 14.0
    Le, Ril, Ro, Rir = v_geometry(xo)
    zt = XHT
    hbl, hbr = LCH['hb_l'], LCH['hb_r']
    A1 = (Le(zt - hbl), zt - hbl); T1 = (A1[0] - LCH['L_l'], float(zt))
    A2 = (Ril(zt - hbr), zt - hbr); T2 = (A2[0] + LCH['L_r'], float(zt))
    yj = (Ril(0.0) - Rir(0.0)) / (0.43 + 0.46)
    J = (Ril(yj), yj)
    up_l = _unit((-0.432, 1)); up_il = _unit((-0.43, 1)); up_r = _unit((0.46, 1))
    A3 = (Rir(zt - hbr), zt - hbr); T3 = (A3[0] - 62, float(zt))
    A4 = (Ro(zt - hbr), zt - hbr); T4 = (A4[0] + 70, float(zt))
    E = (Le(11.0) - 7.0, 11.0)
    R = (Ro(0.0), 0.0)
    d = _unit((-0.46, -1))
    segs = [('c', (37, -219), (-4, -196), (-4, -177)),
            ('c', (-4, -170), (5, -154), (10, -149)),
            ('c', (50, -114), (80, -171), (110, -171)),
            ('c', (126, -171), (130, -174), (144, -164)),
            ('c', (160, -150), (E[0] + 6, -4), E),
            ('l', A1),
            _head(A1, up_l, T1[0], zt, hbl, LCH['L_l'], True), ('l', T2),
            _head(A2, up_il, T2[0], zt, hbr, LCH['L_r'], False), ('l', J), ('l', A3),
            _head(A3, up_r, T3[0], zt, hbr, 62, True), ('l', T4),
            _head(A4, up_r, T4[0], zt, hbr, 70, False)] + _barb(Ro, 0.0) + [
            ('c', (R[0] + d[0] * 75, R[1] + d[1] * 75), (178, -219), (72, -219))]
    return [((72.0, -219.0), segs)]


GLYPHS['y'] = y


# ---------------------------------------------------------------- lowercase i and j (shared head and dot)
_DOT = [('c', (79, 541), (52, 567), (52, 588)), ('c', (52, 610), (80, 636), (102, 636)),
        ('c', (125, 636), (153, 609), (153, 588)), ('c', (153, 567), (125, 541), (102, 541))]
_DOT_START = (102, 541)


def _head_lc(x0, top=390.0):
    """head of i / j.  x0 = left edge of the stem (58 wide).  Returns the segments from the stem's left edge at y=282 up
    over the flag to the apex on the stem's right edge (x0+58, top)."""
    xr = x0 + 58.0
    tip = (x0 - 59.0, 333.0)
    return [('l', (x0, 282.0)),
            ('c', (x0, 312.0), (x0 - 32.0, 330.0), tip),
            ('c', (tip[0] + 37.0, 345.0), (xr - 36.0, top - 25.0), (xr, top))]


def i():
    dot = (_DOT_START, list(_DOT))
    segs = [('c', (35, 0), (70, 25), (70, 46))] + _head_lc(70.0) + [('l', (128, 69)),
            ('c', (128, 38), (165, 0), (196, 0)), ('l', (5, 0))]
    return [dot, ((5.0, 0.0), segs)]


def j():
    dx = 69.0
    dot = ((_DOT_START[0] + dx, _DOT_START[1]),
           [(s[0],) + tuple((p[0] + dx, p[1]) for p in s[1:]) for s in _DOT])
    segs = [('c', (50, -257), (9, -232), (9, -193)),
            ('c', (9, -160), (21, -144), (46, -144)),
            ('c', (71, -144), (73, -202), (102, -202)),
            ('c', (108, -202), (139, -202), (139, -188))]
    segs += _head_lc(139.0)[0:1] + _head_lc(139.0)[1:]
    segs += [('l', (197, -135)), ('c', (197, -190), (136, -257), (86, -257))]
    return [dot, ((86.0, -257.0), segs)]


GLYPHS['i'] = i
GLYPHS['j'] = j
