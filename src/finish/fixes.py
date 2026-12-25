from fontTools.pens.transformPen import TransformPen
"""Hand redraws of single italic letters, approved on proofs. Applied before spacing."""
from fontTools.ttLib import TTFont
from fontTools.pens.t2CharStringPen import T2CharStringPen
G={'k': [('moveTo', [(273, 652)]), ('curveTo', [(276, 633), (287, 631), (299, 630)]), ('curveTo', [(308, 629), (316, 624), (317, 611)]), ('curveTo', [(319, 588), (284, 523), (264, 483)]), ('lineTo', [(61, 84)]), ('curveTo', [(45, 52), (36, 38), (35, 20)]), ('curveTo', [(34, 3), (46, -8), (61, -8)]), ('curveTo', [(86, -8), (100, 30), (121, 62)]), ('lineTo', [(180, 148)]), ('curveTo', [(195, 170), (208, 184), (223, 184)]), ('curveTo', [(243, 184), (248, 140), (249, 100)]), ('curveTo', [(251, 36), (264, -8), (310, -8)]), ('curveTo', [(356, -8), (404, 28), (438, 66)]), ('curveTo', [(454, 83), (472, 102), (472, 120)]), ('curveTo', [(472, 131), (465, 137), (456, 137)]), ('curveTo', [(428, 137), (398, 62), (360, 62)]), ('curveTo', [(326, 62), (312, 105), (312, 165)]), ('curveTo', [(312, 192), (318, 206), (338, 212)]), ('curveTo', [(424, 236), (506, 288), (506, 366)]), ('curveTo', [(506, 408), (484, 434), (446, 434)]), ('curveTo', [(400, 434), (336, 423), (298, 390)]), ('lineTo', [(421, 660)]), ('curveTo', [(419, 667), (414, 673), (407, 674)]), ('curveTo', [(397, 676), (299, 676), (288, 672)]), ('curveTo', [(279, 669), (275, 661), (273, 652)]), ('closePath', []), ('moveTo', [(374, 382)]), ('curveTo', [(404, 382), (424, 362), (424, 334)]), ('curveTo', [(424, 282), (332, 224), (248, 224)]), ('curveTo', [(232, 224), (222, 232), (226, 246)]), ('curveTo', [(250, 315), (311, 382), (374, 382)]), ('closePath', [])], 'd': [('moveTo', [(449, 653)]), ('curveTo', [(452, 632), (463, 632), (476, 631)]), ('curveTo', [(486, 631), (497, 631), (507, 620)]), ('lineTo', [(507, 619)]), ('curveTo', [(508, 611), (509, 606), (506, 597)]), ('curveTo', [(497, 573), (478, 538), (466, 514)]), ('lineTo', [(412, 401)]), ('curveTo', [(410, 396), (409, 396), (406, 393)]), ('curveTo', [(391, 396), (389, 403), (378, 412)]), ('curveTo', [(362, 424), (343, 429), (320, 429)]), ('curveTo', [(232, 429), (118, 300), (75, 154)]), ('curveTo', [(70, 136), (63, 115), (62, 96)]), ('curveTo', [(60, 49), (91, -8), (137, -8)]), ('curveTo', [(192, -8), (244, 28), (273, 71)]), ('curveTo', [(280, 60), (277, 53), (281, 42)]), ('curveTo', [(286, 22), (306, -2), (325, -2)]), ('curveTo', [(366, -3), (504, 81), (480, 131)]), ('curveTo', [(461, 140), (439, 118), (416, 95)]), ('curveTo', [(391, 69), (365, 43), (341, 57)]), ('curveTo', [(337, 68), (340, 77), (343, 88)]), ('lineTo', [(343, 89)]), ('curveTo', [(344, 97), (356, 117), (360, 126)]), ('lineTo', [(406, 225)]), ('lineTo', [(608, 655)]), ('lineTo', [(610, 661)]), ('curveTo', [(607, 666), (604, 671), (598, 673)]), ('curveTo', [(588, 675), (468, 675), (461, 671)]), ('curveTo', [(454, 668), (451, 661), (449, 653)]), ('closePath', []), ('moveTo', [(301, 383)]), ('curveTo', [(332, 384), (362, 345), (360, 310)]), ('curveTo', [(359, 293), (350, 270), (344, 253)]), ('curveTo', [(331, 218), (318, 184), (300, 152)]), ('curveTo', [(277, 113), (207, 38), (164, 39)]), ('curveTo', [(138, 39), (125, 63), (126, 90)]), ('curveTo', [(127, 106), (134, 131), (138, 146)]), ('curveTo', [(141, 160), (212, 306), (221, 316)]), ('curveTo', [(240, 342), (269, 383), (301, 383)]), ('closePath', [])]}
def apply(path):
    f=TTFont(path); top=f['CFF '].cff.topDictIndex[0]; priv=top.Private
    for ch,ops in G.items():
        n=f.getBestCmap()[ord(ch)]; adv=f['hmtx'][n][0]
        pen=T2CharStringPen(adv-getattr(priv,'nominalWidthX',0),None)
        for op,a in ops: getattr(pen,op)(*a)
        top.CharStrings[n]=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    f.save(path)

# ---- c and t: the tail end lies flatter; the right end of the t bar is rounded
# points are in the coordinates of the published 1.002 fonts, moved to fit
def P(txt): return [('curveTo',[tuple(map(int,q.split(','))) for q in seg.split()]) for seg in txt.split('|')]
# Roman t and c tails: the curve rises as in the print; only the very end is
# blunted. bottom, far right of tip, top of tip, inner point, inner handle
TAIL={ # style, letter: (segments replaced, least x of reference, B, xr, yt, I, handle)
 ('Light','t'):(2,2,(176,0),261,52,(211,32),(232,32)),
 ('Light','c'):(2,36,(223,-10),362,54,(266,27),(316,27)),
 ('Regular','t'):(6,1,(185,0),280,62,(220,43),(240,43)),
 ('Regular','c'):(6,18,(228,-10),379,64,(271,38),(322,38)),
 ('Bold','t'):(7,1,(196,0),302,70,(194,67),(210,52)),
 ('Bold','c'):(7,17,(238,-10),402,72,(281,44),(330,44)),
}
def _tail(style,ch):
    count,ref,(bx,by),xr,yt,I,h=TAIL[style,ch]
    r={'Light':9,'Regular':12,'Bold':14}[style]
    w=xr-bx
    outer=[(bx+.48*w,by),(xr-.12*w,by+(yt-by)*.42),(xr,yt-r*.8)]
    cap=[(xr+1,yt-r*.25),(xr-r*.4,yt+1),(xr-r,yt)]
    back=xr-r-I[0]
    inner=[(xr-r-back*.35,yt-r*.45),h,I]
    return count,ref,[('curveTo',outer),('curveTo',cap),('curveTo',inner)]
# c with cedilla starts its outer curve a little further right and higher
CED={'Light':(10,3),'Regular':(13,3),'Bold':(-20,4)}

def _points(v): return [p for _,a in v for p in a]

def _round_bar(v):
    """roman t: a level bar with a round right end"""
    far=max(x for x,y in _points(v))
    for i in range(1,len(v)-1):
        op,a=v[i]
        if op!='lineTo': continue
        x,y=a[0]; base=v[i-1][1][-1]
        if not (x>far-30 and 340<y<400 and base[0]<200 and abs(base[1]-y)<20): continue
        nop,na=v[i+1]; end=na[-1]
        if abs(end[1]-y)<4:  lo,hi,j=base[1],end[1],i+2      # Light: ..L(tip) L(top)
        else:                lo,hi,j=base[1],end[1],i+2      # ..L(tip) L(top)
        r=(hi-lo)/2; k=0.55*r; x=max(x,end[0])
        return v[:i]+[('lineTo',[(x-r,lo)]),('curveTo',[(x-r+k,lo),(x,lo+r-k),(x,lo+r)]),
                      ('curveTo',[(x,hi-r+k),(x-r+k,hi),(x-r,hi)]),('lineTo',[end if end[0]<x-r else (x-r-1,hi)])]+v[j:]
    raise ValueError('t bar not found')

def tails(path,style):
    from fontTools.pens.recordingPen import RecordingPen
    f=TTFont(path); top=f['CFF '].cff.topDictIndex[0]; priv=top.Private; cm=f.getBestCmap(); gs=f.getGlyphSet()
    todo=('t',) if style=='Italic' else ('t','c','\u00e7')
    if style!='Italic':
        # the i's head was thin and low beside the v: raise it, the tip more than the peak
        for ch in 'i\u00ec\u00ed\u00ee\u00ef\u012b':
            if ord(ch) not in cm: continue
            n=cm[ord(ch)]; r=RecordingPen(); gs[n].draw(r)
            def up(p):
                x,y=p
                if not 290<y<450: return p
                peak={'Light':9,'Regular':10,'Bold':12}[style]
                t=min(max((x-41)/130,0),1)
                return (x, y+(19+(peak-19)*t)*min((y-290)/45,1))
            pen=T2CharStringPen(f['hmtx'][n][0]-getattr(priv,'nominalWidthX',0),None)
            for op,a in r.value: getattr(pen,op)(*[up(p) for p in a])
            top.CharStrings[n]=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    for ch in todo:
        n=cm[ord(ch)]; r=RecordingPen(); gs[n].draw(r); v=list(r.value)
        x0=min(x for x,y in _points(v))
        if style=='Italic':
            # lower stem: one straight right edge parallel to the left, round foot
            j=next(j for j,(op,a) in enumerate(v) if op=='curveTo' and abs(a[-1][0]-x0-84)<3 and abs(a[-1][1]-41)<3)
            stem=P('184,61 170,42 148,42|134,42 127,54 134,74')+[('lineTo',[(222,261)])]+P('232,283 244,308 271,309')
            v[j:j+6]=[(o,[(x+x0-48,y) for x,y in a]) for o,a in stem]
            i=next(i for i,(op,a) in enumerate(v) if op=='curveTo' and abs(a[-1][1]-336)<3 and abs(a[-1][0]-x0-251)<6)
            d=x0-29
            new=P('269,310 284,317 284,332|284,346 270,351 249,354')
            v[i:i+2]=[(o,[(x+d,y) for x,y in a]) for o,a in new]
        else:
            count,ref,new=_tail(style,'c' if ch!='t' else 't')
            if ch=='\u00e7':
                ex,ey=CED[style]; (ax,ay),b,c=new[0][1]
                new=[('curveTo',[(ax+ex,ay+ey),b,c])]+new[1:]
            d=x0-ref
            v[1:1+count]=[(o,[(x+d,y) for x,y in a]) for o,a in new]
            if ch=='t': v=_round_bar(v)
        pen=T2CharStringPen(f['hmtx'][n][0]-getattr(priv,'nominalWidthX',0),None)
        for op,a in v: getattr(pen,op)(*a)
        top.CharStrings[n]=pen.getCharString(priv,f['CFF '].cff.GlobalSubrs)
    f.save(path)
