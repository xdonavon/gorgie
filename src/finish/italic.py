import cv2, numpy as np, potrace, sys, math, pickle
sys.path.insert(0,'/home/claude/work/kit')
import fontkit, smooth
from pathlib import Path
from fontTools.ttLib import TTFont
from fontTools.pens.recordingPen import RecordingPen

UPIMG='/mnt/user-data/attachments/3201e1a0-57e1-5305-9b2a-7fbc61850ce1/83844c9e-image.jpg'
S={}   # source -> dict(gray (work res), lab, st, f = work px per native px, thr)
g=cv2.imread(UPIMG,0).astype(np.float32)
S['u']=dict(g=g,lab=np.load('lab.npy'),st=np.load('st.npy'),f=1,thr=128)
TH={1:167,2:166,3:165,4:169,5:169,6:169,7:179,8:178,9:176,10:175,11:208,12:214,13:214,14:133}
for k in range(1,15):
    n=cv2.imread(f'm/norm{k}.png',0).astype(np.float32)
    big=cv2.GaussianBlur(cv2.resize(n,None,fx=4,fy=4,interpolation=cv2.INTER_CUBIC),(0,0),1.6)
    S[f'm{k}']=dict(g=big,lab=np.load(f'm/lab{k}.npy'),st=np.load(f'm/st{k}.npy'),f=4,thr=TH[k])

# the footer J, taken as the median of nine impressions of the same sort
j=np.load('jmed.npy') if False else cv2.imread('out/jmed.png',0).astype(np.float32)
t=128
num,lab,st,_=cv2.connectedComponentsWithStats((j<t).astype(np.uint8),8)
big_=1+int(np.argmax(st[1:,4])); lab=np.where(lab==big_,1,0).astype(np.int32)
S['j9']=dict(g=j,lab=lab,st=st[[0,big_]],f=8,thr=t)
# reading order per source line: (char, component ids)
def L(s):
    out=[]
    for tok in s.split():
        if tok=='|': out.append(None); continue
        ch,ids=tok.split(':'); out.append((ch,[int(i) for i in ids.split(',')]))
    return out
LINES={
'u1':('u',L("a:16 c:17 q:18 u:20 a:19 i:21,1 n:25 t:12 a:22 n:26 c:23 e:27 | r:28 i:29,2 p:13 e:30 n:31 e:32 d:7 | i:33,3 n:34 t:14 o:24 | a:35 | f:4 r:36 i:37,5 e:38 n:39,40 d:8 l:9 y:41 | i:42,6 n:43 t:15 i:44,10 m:45 a:46 c:47 y:48 ,:52 | a:49 n:50,51 d:11")),
'u2':('u',L("t:61 h:53 e:66 y:67 | s:68 o:69 o:70 n:71 | l:54 e:72 a:73 r:74 n:83,84,85 e:75 d:55 | e:76 a:77 c:78 h:56,79 | o:80 t:62 h:57,81 e:86 r:87 ':59 s:82 | v:88,102,89 i:90,58 e:91 w:92 s:93 | a:94 n:95 d:60 | p:63 r:96 o:97 s:98 p:64 e:100 c:99 t:65 s:101 .:103")),
'u3':('u',L("T:104 h:107,117 e:118 | n:119 a:120 t:112 u:121 r:122 a:123 l:105 | r:124 e:125 s:126 u:127 l:106 t:113 | w:128 a:129 s:130 | a:131 | c:132 o:133 p:114 a:134 r:135 t:115 n:136 e:137 r:138 s:139 h:110,140 i:141,108 p:116 | w:142 a:143 s:144 | f:109 o:145 r:146 m:147,148 e:149 d:111")),
'm1':('m1',L("b:2 u:15 s:19 i:20,3 n:30 e:21 s:22 s:16 .:44 | B:4 i:23,1 n:24 n:25 y:17 ,:45 | w:18 h:5 o:14 | w:26 a:27 s:28")),
'm2':('m2',L("i:42,15 n:44 | E:18 d:20 i:46,17 n:47 b:19 u:48 r:50 g:51 h:21 ,:53 | c:43 o:45 n:49 -:52")),
'm3':('m3',L("a:39 n:40 d:12 | | a:46 n:47 d:13 | t:22 o:42 o:43 k:14")),
'm4':('m4',L("t:16 w:40 e:41 e:42 n:43 n:44 | t:17 h:11 e:45 | b:9 e:48 g:51 i:52,7 | N:13 o:57 v:58 .:69")),
'm5':('m5',L("1:25 ,:71 | 1:26 7:24 9:27 6:8 ,:73 | e:28 s:29 t:17 a:30 b:9 l:11")),
'm6':('m6',L("t:27 h:14 e:33 | U:15 n:34,37 i:35,13 t:28 e:36 d:17 | S:16 t:29 a:39 t:30 e:38 s:40 .:74 | R:18 o:41")),
'm7':('m7',L("M:3 a:16 c:17 K:4 e:18 l:5 l:6 a:19 r:20 ,:29 | S:8 m:21 i:22,9 t:14 h:7 s:23 | &:10 | J:11 o:27 r:24 d:12 a:25 n:26 | C:13 o:28 .:30")),
'm9':('m9',L("A:4 m:14,15 e:13 r:16 i:21,5 c:17 a:18 n:19")),
'm10':('m10',L("a:33 r:34 m:25 | D:12 r:26 | F:6 r:27 a:21 n:28")),
'm11':('m11',L("I:5 | b:4 e:14 g:23 | a:12 t:8")),
'm12':('m12',L("1:8 2:9 3:10 4:11 5:12 6:2 7:5 8:3 9:6 0:7")),
'm13':('m13',L("O:10")),
'm14':('m14',L("W:2 e:12 | h:3,10 o:11 l:4 d:5")),
'm8':('m8',L("S:3 a:15 n:16 s:21 o:27 m:17,18 | S:9 t:12 r:22 e:19 e:23 t:13 ,:29 | P:10 h:1 i:24,4 l:5 a:25 d:6")),
}
XREF=set('acemnorsuviwz')
def mask_of(src,ids):
    lab=S[src]['lab']; m=np.zeros(lab.shape,np.uint8)
    for i in ids: m[lab==i]=1
    return m
def metrics(name):
    src,items=LINES[name]; st=S[src]['st']
    flat=[st[i] for it in items if it and it[0] in 'inurm' for i in it[1][:1]] or [st[i] for it in items if it and it[0] in XREF for i in it[1][:1]]
    base=float(np.median([s[1]+s[3] for s in flat]))
    xr=[st[it[1][0]] for it in items if it and it[0] in 'aeonrucm']
    top=float(np.median([s[1] for s in xr]))
    return base, base-top
LINES['j9']=('j9',L("J:1"))
def special(n):
    st=S[LINES[n][0]]['st']
    if n=='j9': return float(st[1][1]+st[1][3]), float(st[1][3])*0.55
    if n=='m12': return float(st[7][1]+st[7][3]), float(st[7][3])
    if n=='m13': return float(st[10][1]+st[10][3]), float(st[10][3])*0.63
    return metrics(n)
M={n:special(n) for n in LINES}

def trace_mask(src,m,gray=None,off=0,hair=True):
    """mask (work res) -> contours in work px coords, y down"""
    d=S[src]; f=d['f']
    ys,xs=np.where(m>0); pad=8*f
    x0,x1,y0,y1=max(xs.min()-pad,0),xs.max()+pad+1,max(ys.min()-pad,0),ys.max()+pad+1
    sub=m[y0:y1,x0:x1]
    r=3 if f==1 else 9
    keep=cv2.dilate(sub,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(r,r)))
    gg=(d['g'] if gray is None else gray)[y0:y1,x0:x1]
    gg=np.where(keep>0,gg,255.0).astype(np.float32)
    up=8 if f==1 else 2
    big=cv2.resize(gg,None,fx=up,fy=up,interpolation=cv2.INTER_CUBIC)
    xh_px=46*up if f==1 else 36*f*up if src not in('m7','m8') else 26*f*up
    big=cv2.GaussianBlur(big,(0,0),xh_px*0.009)
    bw=(big<d['thr']).astype(np.uint8)*255
    if off:
        r=int(round(off*up)); bw=cv2.erode(bw,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(2*r+1,2*r+1)) if hair else cv2.getStructuringElement(cv2.MORPH_RECT,(2*r+1,1)))
    cs,_=cv2.findContours(bw,cv2.RETR_LIST,cv2.CHAIN_APPROX_NONE)
    return [np.c_[x0+c[:,0,0]/up, y0+c[:,0,1]/up] for c in cs if cv2.contourArea(c)>(xh_px*0.05)**2]

def tmap(cont,fn):
    return [(fn(a),[(s[0],)+tuple(fn(p) for p in s[1:]) for s in segs]) for a,segs in cont]
def pts(cont):
    for a,segs in cont:
        prev=a
        for s in segs:
            if s[0]=='l': yield s[1]
            else:
                for t in np.linspace(0,1,12):
                    u=1-t
                    yield tuple(u**3*prev[i]+3*u*u*t*s[1][i]+3*u*t*t*s[2][i]+t**3*s[3][i] for i in (0,1))
            prev=s[-1]
def bbox(c):
    p=np.array(list(pts(c))); return (*p.min(0),*p.max(0))
def area(cont):
    a,segs=cont; p=np.array(list(pts([cont])))
    x,y=p[:,0],p[:,1]; return 0.5*float(np.sum(x*np.roll(y,-1)-np.roll(x,-1)*y))
def reverse(c):
    a,segs=c; P=[a]+[s[-1] for s in segs]; out=[]
    for i in range(len(segs)-1,-1,-1):
        s=segs[i]
        out.append(('l',P[i]) if s[0]=='l' else ('c',s[2],s[1],P[i]))
    return (P[-1],out)
def orient(cont):
    """outer clockwise (y up), counters ccw"""
    polys=[np.array(list(pts([c])),np.float32) for c in cont]
    out=[]
    for i,c in enumerate(cont):
        depth=sum(cv2.pointPolygonTest(polys[j],tuple(map(float,polys[i][0])),False)>0 for j in range(len(cont)) if j!=i)
        cw=area(c)<0
        want=(depth%2==0)
        out.append(c if cw==want else reverse(c))
    return out

def to_units(cont,base,s,x0):
    return tmap(cont,lambda p:((p[0]-x0)*s,(base-p[1])*s))

# glyph picks: char -> (line, ids)
PICK={'a':('u3',[131]),'b':('m1',[2]),'c':('u2',[99]),'d':('u1',[7]),'e':('u2',[66]),'f':('u3',[109]),'g':('m4',[51]),
'h':('u2',[53]),'i':('u1',[42,6]),'k':('m3',[14]),'l':('u3',[105]),'m':('u1',[45]),'n':('u1',[26]),'o':('u2',[70]),'p':('u2',[63]),
'q':('u1',[18]),'r':('u2',[87]),'s':('u2',[68]),'t':('u2',[61]),'u':('u3',[121]),'v':('m4',[58]),'w':('u3',[128]),'y':('u2',[67]),
'T':('u3',[104]),'B':('m1',[4]),'E':('m2',[18]),'N':('m4',[13]),'U':('m6',[15]),'S':('m6',[16]),'R':('m6',[18]),
'A':('m9',[4]),'D':('m10',[12]),'F':('m10',[6]),
'M':('m7',[3]),'K':('m7',[4]),'J':('j9',[1]),'C':('m7',[13]),'P':('m8',[10]),'&':('m7',[10]),
'1':('m12',[8]),'2':('m12',[9]),'3':('m12',[10]),'4':('m12',[11]),'5':('m12',[12]),'6':('m12',[2]),'7':('m12',[5]),'8':('m12',[3]),'9':('m12',[6]),'0':('m12',[7]),
'I':('m11',[5]),'O':('m13',[10]),'W':('m14',[2]),
',':('u1',[52]),'.':('u2',[103]),"'":('u2',[59]),'-':('m2',[52])}
XH=400.0; CAPH=None
# inward offset in work pixels of the source (optical-size footer capitals print heavy)
OFFU={'W':12,'I':0,'O':0,'A':4,'D':13,'F':11,'M':10,'K':13,'J':10,'C':18,'P':14,'&':10,'S':4,'R':3}
OFF={}
STRAIGHT={c:(7,150) for c in 'BENURMKP17AFIW'}
STRAIGHT.update({c:(3,190) for c in 'bdhklpqTf'})
def native_base(name):
    b,x=M[name]; f=S[LINES[name][0]]['f']; return b,x
G={}; SRC={}
def scale_for(name,ch):
    base,x=M[name]
    return XH/x
# cap height from the passage T
b,x=M['u3']; CAPH=(b-S['u']['st'][104][1])*XH/x
DESC=set('abcdefghijklmnopqrstuvwxyz')-set('gjpqyf')
def localbase(name,cx):
    src,items=LINES[name]; st=S[src]['st']; base,x=M[name]
    P=[(st[i][0],st[i][1]+st[i][3]) for it in items if it and it[0] in DESC|set('ABDEFKMNPRSTU.') for i in it[1][:1]]
    if len(P)<3: return base
    P=np.array(P,float); keep=np.abs(P[:,1]-base)<x*0.2; P=P[keep]
    if len(P)<3 or np.ptp(P[:,0])<x*4: return base
    a,b=np.polyfit(P[:,0],P[:,1],1); return a*cx+b
def glyph(ch):
    name,ids=PICK[ch]; src=LINES[name][0]; base,x=M[name]; st=S[src]['st']
    m=mask_of(src,ids)
    gray=None
    if ch=='h':   # rejoin the broken hairline where the arch leaves the stem
        hx,hy=st[53][:2]
        poly=np.array([(140,500),(245,385),(300,328),(348,312),(345,352),(305,385),(262,430),(215,485),(170,525)],float)/10+(hx,hy)
        gray=S[src]['g'].copy(); cv2.fillPoly(gray,[np.round(poly*16).astype(np.int32)],0,cv2.LINE_AA,4); cv2.fillPoly(m,[np.round(poly).astype(np.int32)],1)
    s=XH/x
    if ch.isupper() or ch=='&':
        ys=np.where(m>0)[0]
        if ch!='T':
            h=st[ids[0]][3]
            bot=base
            if ch=='J': h=h*0.80; bot=st[ids[0]][1]+h
            if ch=='&': s=CAPH*1.0/h; bot=st[ids[0]][1]+h
            else: s=CAPH/(bot-st[ids[0]][1]); 
            base=bot
    if ch!='J' and ch!='&': 
        lb=localbase(name,st[ids[0]][0]); base=lb
    off=OFFU.get(ch,0)/s
    c=trace_mask(src,m,gray,off=off,hair=ch not in "ADFW")
    pas=src=='u'
    c=[smooth.outline(np.c_[(P[:,0]-st[ids[0]][0])*s,(base-P[:,1])*s], 3.5 if pas else (6.5 if src not in('m7','m8','m11','m12','m13') else 8.5) if src!='j9' else 4.0, 2.2 if pas else 3.2,
        straight=STRAIGHT.get(ch)) for P in c]
    c=orient(c)
    bot=bbox(c)[1]
    if (ch in DESC or ch in 'ABDEFKMNPRSTUC16.') and abs(bot+8)<60:
        dy=-8-bot; c=tmap(c,lambda p:(p[0],p[1]+dy))
    return c
for ch in PICK:
    G[ch]=glyph(ch)
    SRC[ch]='passage' if PICK[ch][0][0]=='u' else 'msj'
pickle.dump((G,SRC,M,CAPH),open('out/traced.pkl','wb'))
if __name__=='__main__':
    pass
