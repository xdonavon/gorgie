"""The ct ligature (MacKellar, Smiths & Jordan, p. 113): Gorgie's own c and t,
joined by a drawn loop. Loop proportions follow the print."""
import math, pathops
from fontTools.pens.t2CharStringPen import T2CharStringPen
from fontTools.pens.transformPen import TransformPen

def stem(g,italic):
    """right edge and width of the t stem, deskewed"""
    xs=[]
    y=300
    for x0,y0,x1,y1 in g.edges('t'):
        if (y0<=y)!=(y1<=y): xs.append(x0+(y-y0)*(x1-x0)/(y1-y0)-y*g.tan)
    return max(xs), max(xs)-min(xs)

def loop(pen,L,R,sw,italic,cl,tan,solid=False):
    """drawn upright, then sheared"""
    def P(x,y): return (x+y*tan,y)
    c=lambda a,b,d: pen.curveTo(P(*a),P(*b),P(*d))
    l=lambda p: pen.lineTo(P(*p))
    m=(L+R)/2; r=(R-L)/2
    side=sw*0.70; top=sw*0.46
    pen.moveTo(P(R,330))
    if True:                                  # a round bow that closes into the c
        Y=655; k=0.55; my=Y-r*0.92; iy=Y-top; ri=r-side
        l((R,my))
        c((R,my+(Y-my)*k),(m+r*k,Y),(m,Y))
        c((m-r*k,Y),(L,my+(Y-my)*k),(L,my))
        c((L,my-48),(L+14,418),(L+52,396))    # one curve down into the c
        if solid: l((R,330)); pen.closePath(); return
        l((L+side+40,386))
        c((L+side+14,420),(L+side,my-38),(L+side,my))
        c((L+side,my+(iy-my)*k),(m-ri*k,iy),(m,iy))
        c((m+ri*k,iy),(R-side,my+(iy-my)*k),(R-side,my))
    l((R-side,330))
    pen.closePath()

# Italic: the font's own italic c and t; only the connecting stroke is drawn,
# after the print (p. 113). Points are for a c whose left edge is at x=53.
LINK="""258,392
240,420 229,455 229,505|229,585 275,638 350,640|385,640 420,622 475,622|520,622 545,638 610,637
668,636 706,606 706,558|706,505 682,462 664,424|653,401 645,378 646,354|630,350 615,345 600,345
590,354 582,363 576,371|588,396 600,421 612,447|628,480 638,505 638,535|638,574 606,594 556,593
525,593 505,574 465,574|425,574 395,583 345,582|305,581 276,552 276,505|276,462 288,428 308,402|292,398 275,395 258,392"""
def italic_build(g,adv):
    cdx,_=adv['c']; tdx,tadv=adv['t']
    L=g.edges('c')[:,0].min()+cdx                # c as spaced
    off=round(L+373-(g.edges('t')[:,0].min()+tdx))
    parts=[]
    for ch,o in (('c',0),('t',off)):
        p=pathops.Path(); g.gs[g.cmap[ord(ch)]].draw(TransformPen(p.getPen(),(1,0,0,1,o,0))); parts.append(p)
    p=pathops.Path(); pen=p.getPen()
    pt=lambda q:(round(float(q.split(',')[0])+L-53),float(q.split(',')[1]))
    lines=LINK.split('\n'); pen.moveTo(pt(lines[0]))
    for line in lines[1:]:
        for seg in line.split('|'): pen.curveTo(*[pt(q) for q in seg.split()])
    pen.closePath(); parts.append(p)
    cut=pathops.Path(); q=cut.getPen()
    q.moveTo((576+L-53,371)); q.lineTo((600+L-53,354)); q.lineTo((730+L-53,354)); q.lineTo((760+L-53,620)); q.lineTo((576+L-53,620)); q.closePath()
    parts[1]=pathops.op(parts[1],cut,pathops.PathOp.DIFFERENCE)
    out=parts[0]                                  # one at a time: directions differ
    for q in parts[1:]: out=pathops.op(out,q,pathops.PathOp.UNION)
    return out, off+tadv

def build(g,adv,kern):
    """g: space.Face, adv: {char:(dx,advance)} after spacing -> (path, advance, lsb shift)"""
    italic=g.tan>0.01
    if italic: return italic_build(g,adv)
    cdx,cadv=adv['c']; tdx,tadv=adv['t']; tx=cadv+kern
    sr,sw=stem(g,italic)
    R=tx+tdx+sr
    e=g.edges('c'); xs=e[:,0]-e[:,1]*g.tan
    left,right=xs.min()+cdx, xs.max()+cdx; w=right-left
    if italic: cl=left+w*0.56; L=cl-34
    else:      L=R-w*0.98; cl=left+w*0.66
    parts=[]
    for ch,off in (('c',0),('t',tx)):      # outlines are already shifted
        p=pathops.Path(); g.gs[g.cmap[ord(ch)]].draw(TransformPen(p.getPen(),(1,0,0,1,round(off),0))); parts.append(p)
    p=pathops.Path(); loop(p.getPen(),L,R,sw,italic,cl,g.tan); parts.append(p)
    # nothing of the t's tip may stick out past the loop
    keep=pathops.Path(); loop(keep.getPen(),L,R,sw,italic,cl,g.tan,True)
    low=pathops.Path(); q=low.getPen()
    q.moveTo((-200,-400)); q.lineTo((1500,-400)); q.lineTo((1500,420)); q.lineTo((-200,420)); q.closePath()
    allow=pathops.Path(); pathops.union([keep,low],allow.getPen())
    t=pathops.Path(); pathops.intersection([parts[1]],[allow],t.getPen()); parts[1]=t
    out=pathops.Path(); pathops.union(parts,out.getPen())
    return out, tx+tadv
