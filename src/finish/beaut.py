"""Hand-drawn italic glyphs (font units, y up). M start, C cubic, L line, Z close."""
import pathops
def P(s):
    out=[]; t=s.split(); i=0
    pt=lambda k:tuple(float(v) for v in t[k].split(','))
    while i<len(t):
        c=t[i]
        if c=='M': start=pt(i+1); segs=[]; i+=2
        elif c=='L': segs.append(('l',pt(i+1))); i+=2
        elif c=='C': segs.append(('c',pt(i+1),pt(i+2),pt(i+3))); i+=4
        elif c=='Z':
            if segs[-1][-1]!=start: segs.append(('l',start))
            out.append((start,segs)); i+=1
    return out

AMP=P("""M 22,172
C 22,265 85,322 148,358 C 196,385 226,405 226,442 C 226,472 196,492 196,535
C 196,592 262,648 345,648 C 408,648 450,605 450,545 C 450,512 428,490 398,490
C 372,490 358,506 348,526 C 339,546 330,556 312,556 C 282,556 256,522 256,480
C 256,452 280,436 316,436 C 372,436 392,390 446,390 C 478,390 495,402 532,402
C 620,402 692,345 778,345 C 838,345 882,368 882,404 C 882,422 870,430 852,427
C 815,420 776,425 776,462 C 776,492 802,515 838,515 C 888,515 924,472 924,420
C 924,322 846,258 752,258 C 705,258 672,288 636,288 C 602,288 602,240 594,192
C 578,98 456,10 292,10 C 134,10 22,80 22,172 Z
M 130,232
C 130,308 198,364 278,364 C 324,364 347,345 347,305 C 347,258 355,208 403,208
C 431,208 455,230 455,256 C 455,286 424,298 424,323 C 424,338 438,347 456,347
C 512,347 546,298 546,234 C 546,145 462,74 358,74 C 228,74 130,142 130,232 Z""")

V_HEAD="M 4,302 C 4,348 68,398 138,398 C 176,398 204,384 232,384 C 246,384 254,381 252,371"
V=P(V_HEAD+"""
C 247,346 232,328 214,296 L 130,148 C 112,116 102,96 102,76 C 102,50 124,36 154,36
C 240,36 340,180 346,278 C 349,306 343,322 343,346 C 343,378 362,397 386,397
C 410,397 424,378 422,344 C 414,190 262,-8 112,-8 C 56,-8 20,24 20,68
C 20,100 34,124 54,148 L 150,282 C 166,304 176,314 174,324 C 162,338 142,346 114,346
C 74,346 52,328 46,296 C 42,276 34,268 22,268 C 10,268 4,282 4,302 Z""")

W=P(V_HEAD+"""
C 247,346 232,328 214,296 L 112,132 C 100,113 96,99 96,82 C 96,56 122,40 158,40
C 214,40 260,76 264,142 C 268,182 268,206 290,262 C 320,336 350,383 394,383
C 420,383 430,366 430,336 C 430,268 374,184 336,128 C 326,112 322,100 322,86
C 322,56 344,34 378,34 C 452,34 537,142 537,234 C 537,276 532,300 532,330
C 532,362 556,381 580,381 C 604,381 616,364 613,332 C 602,190 476,-8 370,-8
C 326,-8 294,6 272,32 C 266,40 260,46 252,46 C 220,26 186,-8 128,-8
C 72,-8 36,30 36,82 C 36,124 80,188 150,282
C 166,304 176,314 174,324 C 162,338 142,346 114,346
C 74,346 52,328 46,296 C 42,276 34,268 22,268 C 10,268 4,282 4,302 Z
M 390,344 C 406,341 408,326 404,306 C 394,254 366,206 326,178 C 326,250 354,336 390,344 Z""")

# shared descender: straight stem (slope .42), ball tail
def tail(dx):
    X=lambda x:x+dx
    return (f"C {X(148)},-152 {X(182)},-98 {X(226)},6", )
F=P("""M 5,-164 C 5,-141 18,-128 36,-128 C 60,-128 74,-150 108,-150
C 146,-150 172,-90 203,-14 L 354,346 L 296,346 C 283,346 283,384 296,384 L 370,384
C 380,390 392,416 400,436 C 446,544 505,636 586,636 C 626,636 650,622 650,600
C 650,580 628,560 610,560 C 590,560 586,582 554,582 C 520,582 500,540 484,506
C 464,462 444,418 444,384 L 498,384 C 511,384 511,346 498,346 L 431,346
L 297,26 C 252,-80 172,-203 92,-203 C 74,-203 56,-195 40,-195
C 18,-195 5,-183 5,-164 Z""")

J=P("""M 40,298 C 40,346 112,386 176,386 C 210,386 230,368 230,338
C 230,308 214,270 199,236 L 98,-6 C 52,-112 -28,-203 -108,-203
C -126,-203 -146,-195 -163,-195 C -186,-195 -199,-183 -199,-164
C -199,-141 -186,-128 -168,-128 C -144,-128 -130,-150 -96,-150 C -58,-150 -32,-90 -1,-14
L 118,270 C 126,290 132,302 130,316 C 126,328 120,332 108,332 C 84,332 64,308 50,298
C 46,296 40,296 40,298 Z""")

Y=P("""M 170,296 C 170,344 244,388 310,388 C 342,388 362,370 362,340
C 362,318 357,294 353,272 L 318,84 C 388,120 470,232 488,284
C 500,324 496,392 530,392 C 552,392 560,378 558,352 C 552,292 514,226 464,160
C 364,28 208,-212 74,-212 C 34,-212 4,-195 4,-173 C 4,-150 22,-137 44,-137
C 60,-137 72,-140 90,-140 C 162,-140 250,-72 260,20 L 298,262
C 302,288 302,302 298,314 C 294,328 284,334 270,334
C 240,334 204,296 186,276 C 180,270 170,276 170,296 Z""")

# b: only the outside of the bowl below its widest point, and round to the left side
def b_fix(cont):
    a,segs=cont
    # segments 7..12 run from the bowl's right side round to the lower left
    new=[('c',(368,322),(368,306),(368,286)),
         ('c',(368,146),(244,-8),(114,-8)),
         ('c',(46,-8),(0,38),(0,108)),
         ('c',(0,128),(4,143),(10,159))]
    head=segs[:6]+[('c',(315,410),(329,394),(341,378))]
    head=segs[:7]
    head[6]=('c',(315,410),(330,398),(344,378))
    head.append(('c',(360,354),(368,330),(368,310)))
    low=[('c',(368,160),(250,-8),(114,-8)),('c',(46,-8),(0,38),(0,108)),('c',(0,126),(4,142),(10,159))]
    return (a,head+low+segs[14:])

def union(cont):
    p=pathops.Path()
    pen=p.getPen()
    for a,segs in cont:
        pen.moveTo(a)
        for s in segs:
            if s[0]=='l': pen.lineTo(s[1])
            else: pen.curveTo(*s[1:])
        pen.closePath()
    p.simplify()
    out=[]
    from fontTools.pens.recordingPen import RecordingPen
    r=RecordingPen(); p.draw(r)
    for op,a in r.value:
        if op=='moveTo': st=a[0]; segs=[]
        elif op=='lineTo': segs.append(('l',a[0]))
        elif op=='curveTo': segs.append(('c',*a))
        elif op=='qCurveTo': raise ValueError('quad')
        elif op in('closePath','endPath'):
            if segs and segs[-1][-1]!=st: segs.append(('l',st))
            out.append((st,segs))
    return out

def embolden(cont,d=11):
    """widen upright strokes exactly: union of copies shifted sideways"""
    all_=[]
    p=None
    for dx in (-d,-d/2,0,d/2,d):
        q=pathops.Path(); pen=q.getPen()
        for a,segs in cont:
            pen.moveTo((a[0]+dx,a[1]))
            for s in segs:
                if s[0]=='l': pen.lineTo((s[1][0]+dx,s[1][1]))
                else: pen.curveTo(*[(v[0]+dx,v[1]) for v in s[1:]])
            pen.closePath()
        q.simplify()
        p=q if p is None else pathops.op(p,q,pathops.PathOp.UNION)
    from fontTools.pens.recordingPen import RecordingPen
    r=RecordingPen(); p.draw(r); out=[]
    for op,a in r.value:
        if op=='moveTo': st=a[0]; segs=[]
        elif op=='lineTo': segs.append(('l',a[0]))
        elif op=='curveTo': segs.append(('c',*a))
        elif op in('closePath','endPath'):
            if segs and segs[-1][-1]!=st: segs.append(('l',st))
            out.append((st,segs))
    return out

# ---- round two: smooth emboldening (no flats at the tops and bottoms of curves)
import math
from fontTools.misc.bezierTools import splitCubicAtT, solveQuadratic
def _split(a,segs):
    out=[]; p0=a
    for s in segs:
        if s[0]=='l': out.append(('l',p0,s[1])); p0=s[1]; continue
        p=[p0,s[1],s[2],s[3]]; ts=set()
        for i in (0,1):
            d0,d1,d2=p[1][i]-p[0][i],p[2][i]-p[1][i],p[3][i]-p[2][i]
            for t in solveQuadratic(d0-2*d1+d2,2*(d1-d0),d0):
                if 0.04<t<0.96: ts.add(t)
        for q in splitCubicAtT(*p,*sorted(ts)): out.append(('c',*q))
        p0=s[3]
    return [e for e in out if math.dist(e[1],e[-1])>4]
def _unit(v):
    n=math.hypot(*v); return (v[0]/n,v[1]/n) if n else (0,0)
def _tan(e,end):
    pts=e[1:]
    if end:
        for q in reversed(pts[:-1]):
            if math.dist(q,pts[-1])>0.3: return _unit((pts[-1][0]-q[0],pts[-1][1]-q[1]))
    else:
        for q in pts[1:]:
            if math.dist(q,pts[0])>0.3: return _unit((q[0]-pts[0][0],q[1]-pts[0][1]))
    return (0,0)
def embolden(cont,d=11):
    s=lambda t:max(-1,min(1,-t[1]*2.2))     # sideways share of the outward normal
    out=[]
    for a,segs in cont:
        E=_split(a,segs); n=len(E); V=[]
        for i in range(n):
            t1=_tan(E[i-1],True); t2=_tan(E[i],False)
            s1,s2=s(t1)*d,s(t2)*d
            cr=t1[0]*t2[1]-t1[1]*t2[0]
            v=((s1+s2)/2,0)
            if abs(cr)>0.34:
                k=(s2-s1)*t2[1]/cr
                w=(s1+k*t1[0],k*t1[1])
                if math.hypot(*w)<2.2*d: v=w
            V.append(v)
        mv=lambda p,v:(p[0]+v[0],p[1]+v[1])
        segs2=[]
        for i,e in enumerate(E):
            v0,v1=V[i],V[(i+1)%n]
            if e[0]=='l': segs2.append(('l',mv(e[2],v1)))
            else: segs2.append(('c',mv(e[2],v0),mv(e[3],v1),mv(e[4],v1)))
        out.append((mv(E[0][1],V[0]),segs2))
    return out

# ---- circled spots
V_HEAD2=V_HEAD.replace("C 178,398 202,384 230,384 C 240,384 246,389 254,387","C 176,398 204,384 232,384 C 246,384 254,381 252,371")
_old_v="""C 250,352 232,328 214,296"""
def swap(src,old,new):
    assert old in src,old; return src.replace(old,new)

def B(old):
    head=None
    for a,segs in old:
        if abs(a[0]-233)<4: head=(a,segs)
    a,segs=head
    top=segs[:3]                      # head serif and right side of the ascender
    bowl=[('l',(191,390)),('c',(222,399),(258,411),(296,411)),('c',(344,411),(368,362),(368,306)),
          ('c',(368,160),(250,-8),(114,-8)),('c',(46,-8),(0,38),(0,108)),('c',(0,126),(4,142),(10,159))]
    outer=(a,top+bowl+segs[13:])
    counter=P("""M 248,368 C 278,368 296,352 296,322 C 296,286 276,232 250,174 C 214,94 162,30 114,30
    C 86,30 64,48 64,76 C 64,96 72,120 84,146 L 132,252 C 166,320 206,368 248,368 Z""")
    return [outer]+counter

# figures: the circled spots, redrawn on the slanted roman before it is emboldened
def fig(ch,cont):
    a,segs=cont[0]; rest=cont[1:]
    if ch=='4':
        segs=segs[:2]+[('l',(8,33)),('c',(-6,33),(-7,41),(3,50)),('l',(357,365))]+segs[6:13]+[('c',(184,-203),(172,-208),(156,-208))]
        a=(156,-208); segs[0]=('c',(140,-208),(121,-202),(126,-192))
    if ch=='6':
        segs=segs[:4]+[('c',(398,585),(304,540),(218,434)),('c',(246,447),(284,449),(320,449)),('c',(440,449),(468,338),(409,215))]+segs[9:]
    if ch=='7':
        segs=segs[:4]+[('l',(508,374))]+segs[6:8]+[('c',(197,325),(306,451),(322,466)),('c',(329,473),(337,471),(340,464)),('c',(345,449),(352,440),(370,440))]+segs[11:]
    if ch=='9':
        segs=segs[:1]+[('c',(145,-164),(258,-106),(346,3)),('c',(318,-9),(292,-14),(256,-14)),('c',(136,-14),(108,119),(159,232))]+segs[6:]
    if ch=='4': rest=[((68,74),[('l',(251,74)),('l',(376,349)),('l',(68,74))])]
    return [(a,segs)]+rest

# ---- round three: h, m, g circled spots; the L's foot on Z and z
def spots(G):
    a,s=G['h'][0]                       # one straight left edge on the lower stem
    G['h']=[(a,s[:31]+[('c',(8,-8),(-4,3),(-4,18)),('c',(-4,34),(5,48),(19,76)),('l',(204,435))]+s[39:])]+G['h'][1:]
    a,s=G['m'][0]                       # one curve over the first head
    G['m']=[(a,s[:1]+[('c',(28,312),(94,383),(163,383))]+s[4:])]+G['m'][1:]
    out=list(G['g'])                    # one curve at the foot of the upper counter
    k=[i for i,c in enumerate(out) if abs(c[0][0]-385)<4][0]; a,s=out[k]
    out[k]=(a,s[:2]+[('c',(352,136),(437,222),(437,307))]+s[6:])
    G['g']=out

def L_foot(L):
    a,s=L[0]
    return [s[7][-1]]+s[8:16]           # start point, then the foot's segments

def z_tails(G,ch,both=True):
    foot=L_foot(G['L']); a,s=G[ch][0]
    if ch=='Z': k,tx,K,H=1.0,364,438,656
    else:       k,tx,K,H=0.8,215,325,400
    loc=lambda p:(k*(p[0]-334),-2+k*(p[1]+2))
    def place(fn):
        return fn(loc(foot[0])),[(g[0],)+tuple(fn(loc(p)) for p in g[1:]) for g in foot[1:]]
    bs,bsegs=place(lambda p:(p[0]+tx,p[1]))
    last={'Z':12,'z':12}[ch]; upto={'Z':5,'z':7}[ch]
    body=s[:upto]+[('l',bs)]+bsegs+s[last:]
    if both:
        ts,tsegs=place(lambda p:(K-p[0],H-p[1]))
        end=tsegs[-1][-1]
        keep={'Z':16,'z':16}[ch]
        i=body.index(s[keep-1])
        body=body[1:i+1]+[('l',ts)]+tsegs
        a=end
    return [(a,body)]+G[ch][1:]

# ---- round four: m and h undersides, h shoulder and leg, the whole outside of the g
GOUT=P("""M 236,123 C 208,138 194,172 194,222 C 194,318 290,402 392,402
C 436,402 465,391 485,374 C 498,362 506,350 519,350 C 544,350 566,392 601,392
C 624,392 638,379 638,361 C 638,342 620,327 595,327 L 572,327 C 538,327 514,322 507,297
C 490,204 396,126 284,96 C 250,87 222,79 222,54 C 222,38 240,34 262,30
C 350,14 418,-26 418,-100 C 418,-178 322,-226 211,-226 C 92,-226 -1,-190 -1,-130
C -1,-70 116,-52 180,-13 C 156,6 141,18 141,44 C 141,90 212,88 236,123 Z""")
def spots2(G):
    a,s=G['m'][0]
    G['m']=[(a,s[:29]+[('c',(272,300),(250,256),(215,210)),('l',(104,66)),('c',(85,41),(58,-8),(27,-8))]+s[33:])]+G['m'][1:]
    a,s=G['h'][0]
    new=(s[:6]+[('l',(181,242)),('c',(232,292),(290,370),(365,370)),('c',(389,370),(410,362),(410,335)),
                ('c',(410,312),(403,283),(375,233))]
         +s[14:26]+[('c',(304,324),(249,265),(213,220)),('l',(108,89)),('c',(84,59),(58,-8),(23,-7))]+s[31:])
    G['h']=[(a,new)]+G['h'][1:]
    G['g']=[GOUT[0] if abs(c[0][0]-236)<4 else c for c in G['g']]

# ---- round five: four points on the h; the whole m redrawn in long curves
MOUT=P("""M 20,270 C 20,310 92,383 163,383 C 195,383 209,362 209,332 C 209,304 198,274 198,253
C 252,314 310,381 369,381 C 400,381 416,361 416,329
C 416,296 392,252 392,225 C 456,292 520,384 590,384
C 630,384 653,368 653,342 C 653,268 520,124 520,60 C 520,40 532,32 546,32
C 578,32 622,116 650,116 C 658,116 662,109 662,100 C 662,70 562,-7 498,-7
C 460,-7 435,12 435,42 C 435,112 566,262 566,304 C 566,316 558,322 546,322
C 510,322 450,261 409,201 L 323,69 C 304,40 282,-7 251,-7 C 229,-7 215,6 215,25
C 215,47 240,82 261,124 L 298,199 C 318,240 346,290 346,307 C 346,317 337,320 326,320
C 290,320 256,264 215,210 L 104,66 C 85,41 58,-8 27,-8 C 12,-8 -1,-2 -1,12
C -1,32 24,58 39,91 L 105,237 C 118,266 132,290 132,305 C 132,316 126,320 116,320
C 84,320 66,248 38,248 C 27,248 20,258 20,270 Z""")
def spots3(G):
    G['m']=list(MOUT)
    a,s=G['h'][0]
    new=(s[:10]+[('l',(288,77)),('c',(277,58),(279,37),(303,37)),('c',(336,37),(362,113),(390,113)),
                 ('c',(402,113),(409,103),(409,90)),('c',(409,78),(398,68),(388,60))]
         +s[15:23]+[('l',(78,51)),('c',(60,28),(46,-7),(23,-7))]+s[25:30]+[('c',(232,554),(208,550),(208,568))])
    new[0]=('c',(209,598),(246,606),(286,606))
    G['h']=[((208,568),new)]+G['h'][1:]

def z_bars(G):
    a,s=G['z'][0]                       # clean the two inner corners of the bars
    G['z']=[(a,s[:2]+[('l',(86,20)),('l',(171,20)),('c',(214,20),(253,39),(285,54))]+s[8:17]
             +[('l',(425,379)),('l',(370,379)),('c',(330,379),(287,361),(255,346))]+s[21:])]+G['z'][1:]
    a,s=G['Z'][0]
    G['Z']=[(a,s[:2]+[('l',(134,30))]+[('l',(309,30))]+s[5:16]+[('l',(493,626)),('c',(449,626),(390,607),(350,588))]+s[19:])]+G['Z'][1:]

def long_bar(cont,d,ymax,xmin):
    """lengthen a Z's bottom bar: carry its right end, foot and all, d units to the right"""
    f=lambda p:(p[0]+d,p[1]) if p[1]<=ymax and p[0]>=xmin else p
    return [(f(a),[(s[0],)+tuple(f(p) for p in s[1:]) for s in segs]) for a,segs in cont]
