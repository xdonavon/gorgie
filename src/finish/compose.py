from italic import *
import smooth, math
W,H,OX,OY=2400,1600,900,1100
def ras(cont,dx=0,dy=0):
    img=np.zeros((H,W),np.uint8)
    for c in cont:
        t=np.zeros_like(img); cv2.fillPoly(t,[np.array([(OX+p[0]+dx,OY-p[1]-dy) for p in pts([c])],np.int32)],255); img^=t
    return img
def vec(img,sig=3.0,tol=2.2,minA=300,straight=(3,190)):
    cs,_=cv2.findContours(img,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    out=[smooth.outline(np.c_[c[:,0,0]-OX, OY-c[:,0,1]],sig,tol,straight=straight) for c in cs if cv2.contourArea(c)>minA]
    return orient(out)
def run(img,y,n=0):
    row=img[OY-y]>0; d=np.diff(np.r_[0,row.astype(int),0]); a=np.where(d==1)[0]; b=np.where(d==-1)[0]
    return a[n]-OX,b[n]-OX
def above(img,y): r=img.copy(); r[OY-y:]=0; return r
def below(img,y): r=img.copy(); r[:OY-y]=0; return r

def make_h():
    n=ras(G['n']); l=ras(G['l'])
    a,b=run(n,150); c,d=run(l,150); dx=(a+b)/2-(c+d)/2
    l=ras(G['l'],dx)
    # clear the n's entry stroke above the shoulder, left of the stem line
    a,b=run(l,330); slope=math.tan(math.radians(25))
    yy,xx=np.mgrid[0:H,0:W]; X=xx-OX; Y=OY-yy
    n=n.copy(); n[(Y>230)&(X<a+(Y-330)*slope)]=0
    return vec(above(l,110)|n)

def make_j():
    i=[c for c in G['i']]; dot=min(i,key=lambda c:abs(area(c))); body=[c for c in i if c is not dot]
    b=ras(body); f=ras(G['f'])
    a,c=run(b,170); d,e=run(f,170); dx=(a+c)/2-(d+e)/2
    stem=above(b,160)|below(ras(G['f'],dx),185)
    m=stem.copy()
    out=vec(m)
    bx=bbox(out)
    return out+[dot]

def make_x():
    c=G['c']; bb=bbox(c); cx=(bb[0]+bb[2])/2; cy=(bb[1]+bb[3])/2
    im=ras(c)
    # rotate a second c half a turn and set the two back to back
    rot=tmap(c,lambda p:(2*cx-p[0],2*cy-p[1]))
    rb=bbox(rot); wid=rb[2]-rb[0]
    r=ras(rot,-wid*0.58); l=ras(c,wid*0.22)
    m=r|l
    return vec(m)

def roman():
    f=TTFont('/home/claude/work/s43/GorgieOldStyle-Regular.otf'); gs=f.getGlyphSet(); cmap=f.getBestCmap()
    def get(ch):
        pen=RecordingPen(); gs[cmap[ord(ch)]].draw(pen); out=[]
        for op,a in pen.value:
            if op=='moveTo': st_=a[0]; segs=[]
            elif op=='lineTo': segs.append(('l',a[0]))
            elif op=='curveTo': segs.append(('c',*a))
            elif op in('closePath','endPath'): out.append((st_,segs))
        return out
    return get,cmap
get,cmap=roman()
def _fixed(ch,g=get):
    if ch in '68Y':   # redrawn roman (roman45.py)
        import accents; from fontTools.ttLib import TTFont as T_
        new=accents.outline(T_('/home/claude/work/s45/GorgieOldStyle-Regular.otf'),ch)
        return [g(ch)[0],new[1]] if ch=='6' else new   # italic 6 keeps its own arm (beaut.fig)
    return g(ch)
get=_fixed
def slant(ch,k=CAPH/660):
    t=math.tan(math.radians(24.5))
    c=tmap(get(ch),lambda p:(p[0]*k*0.94+p[1]*k*t,p[1]*k))
    bx=bbox(c); return orient(tmap(c,lambda p:(p[0]-bx[0],p[1])))

for ch,fn in (('h',make_h),('j',make_j),('x',make_x)):
    G[ch]=fn(); SRC[ch]='composed'
G['z']=slant('z',1.0); SRC['z']='roman'
for ch in 'ABCDEFGHIKLMNOPQRSTUVWXYZ?!()':
    if ord(ch) in cmap: G[ch]=slant(ch); SRC[ch]='roman'
import jdraw
G['J']=orient(jdraw.glyph())
def plain(ch,w=9):
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,3))
    t=math.tan(math.radians(24.5)); d=tmap(get(ch),lambda p:(p[0]+p[1]*t,p[1]))
    return vec(cv2.dilate(ras(orient(d)),k),sig=2.0,tol=1.8,minA=200,straight=(2.5,120))
for ch in '$\u2013\u2014"':
    if ord(ch) in cmap: G[ch]=plain(ch); SRC[ch]='roman'
# quotes made from the passage's own apostrophe and comma
q=G["'"]; G['\u2019']=q; SRC['\u2019']='passage'
G['\u201d']=orient(q+tmap(q,lambda p:(p[0]+130,p[1]))); SRC['\u201d']='passage'
bb=bbox(q); flip=tmap(q,lambda p:(bb[0]+bb[2]-p[0],bb[1]+bb[3]-p[1]))
G['\u2018']=flip; SRC['\u2018']='composed'
G['\u201c']=orient(flip+tmap(flip,lambda p:(p[0]+130,p[1]))); SRC['\u201c']='composed'
def dash(w):
    b=bbox(G['-']); y0,y1=b[1]+4,b[3]-4; s=math.tan(math.radians(24.5))*(y1-y0); r=(y1-y0)/2
    return orient([((0.,y0),[('l',(float(w),y0)),('l',(w+s,y1)),('l',(s,y1)),('l',(0.,y0))])])
G['\u2013']=dash(330); G['\u2014']=dash(640); SRC['\u2013']=SRC['\u2014']='composed'
# colon and semicolon from the passage's own dot and comma
dot=G['.']
up=tmap(dot,lambda p:(p[0]+115,p[1]+270))
G[':']=orient(dot+up); SRC[':']='passage'
G[';']=orient(G[',']+up); SRC[';']='passage'

import beaut
dot_i=min(G['i'],key=lambda c:abs(area(c)))
G['&']=orient(beaut.AMP); G['v']=orient(beaut.V); G['w']=orient(beaut.W); G['f']=orient(beaut.F); G['y']=orient(beaut.Y)
G['j']=orient(beaut.J+tmap([dot_i],lambda p:(p[0]-8,p[1])))
G['b']=orient(beaut.B(G['b']))
for c_ in '&vwfyj': SRC[c_]='composed'
# italic figures are the roman figures, slanted
for ch in '0123456789':
    G[ch]=orient(beaut.embolden(beaut.fig(ch,orient(slant(ch,1.0))))); SRC[ch]='figure'
# give the drawn capitals and figures the weight of the traced ones (mostly on the upright strokes)
for ch,v in list(SRC.items()):
    if v!='roman' or ch in '!?()': continue
    w=25 if ch.isupper() else (17 if ch.isdigit() else 12)
    k=cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(w,5))
    G[ch]=vec(cv2.dilate(ras(G[ch]),k),sig=2.0,tol=1.8,minA=200,straight=(2.5,120))

import beaut
beaut.spots(G)
beaut.spots2(G)
beaut.spots3(G)
for c_ in 'hm': G[c_]=orient(G[c_])
G['g']=orient(G['g'])
ZB={ch:G[ch] for ch in 'Zz'}
for ch in 'Zz': G[ch]=orient(beaut.z_tails(G,ch,both=True))
beaut.z_bars(G)
G['Z']=beaut.long_bar(G['Z'],30,230,250)
G['z']=beaut.long_bar(G['z'],20,135,160)
# C: thicken the outline itself, not a raster of it, so the shoulder stays clean
G['C']=orient(beaut.embolden(slant('C'),d=12))
# z: same x-height as its neighbours
G['z']=tmap(G['z'],lambda p:(p[0],p[1]*0.955))
# D G O Q U: same clean thickening as C (approved 2026-12-23)
for c_ in 'DGOQU': G[c_]=orient(beaut.embolden(slant(c_),d=12))
