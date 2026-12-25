import sys,uharfbuzz as hb
from PIL import Image,ImageDraw,ImageFont
T=["Quiet Quarto, QUEEN, Qu Qa","gh light through highgate","DE EDEN IDEA HIDE BADGE","nnnonnooo HHHOHHOOO","The quick brown fox jumps over","the lazy dog. Gorgie, Edinburgh","AVATAR WAVY Type Yonder, 1884","minimum fjord affix jig q.j;"]
def img(dirs,style,out,size=64):
    W=1000*len(dirs)+40;im=Image.new('L',(W,len(T)*92+60),255);d=ImageDraw.Draw(im)
    for i,(lab,p) in enumerate(dirs):
        f=ImageFont.truetype(f'{p}/GorgieOldStyle-{style}.otf',size,layout_engine=ImageFont.Layout.RAQM)
        d.text((20+i*1000,10),f'{style} — {lab}',font=ImageFont.truetype('/usr/share/fonts/truetype/liberation/LiberationSerif-Regular.ttf',26),fill=90)
        for j,t in enumerate(T): d.text((20+i*1000,60+j*92),t,font=f,fill=0)
    im.save(out)
S='/tmp/claude-0/-home-claude/3201e1a0-57e1-5305-9b2a-7fbc61850ce1/scratchpad'
for s in sys.argv[1:]: img([('before','before'),('after','out/final')],s,f'{S}/p-{s}.png')
