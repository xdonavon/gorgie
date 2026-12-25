import base64, pathlib
from playwright.sync_api import sync_playwright
root=pathlib.Path(__file__).resolve().parents[2]
css=''.join(f"@font-face{{font-family:G;font-weight:{w};font-style:{s};src:url(data:font/woff2;base64,{base64.b64encode((root/f'fonts/GorgieOldStyle-{n}.woff2').read_bytes()).decode()})}}"
  for n,w,s in (('Light',300,'normal'),('Regular',400,'normal'),('Bold',700,'normal'),('Italic',400,'italic')))
html=f'''<style>{css} body{{margin:0;padding:60px;width:980px;height:436px;background:#f5f4ef;color:#161513;font-family:G;font-synthesis:none;font-size:29px;line-height:53px}}
h1{{font-weight:400;font-size:106px;line-height:128px;margin:0}} h2{{font-weight:400;font-style:italic;font-size:42px;margin:0 0 37px;line-height:54px}} div{{white-space:nowrap}}</style>
<h1>Gorgie Old Style</h1><h2>redrawn from the printed page</h2>
<div style="font-weight:300">Light. Shortly after his arrival he renewed his acquaintance with Archibald Binny.</div>
<div>Regular. Their acquaintance ripened into a friendly intimacy.</div>
<div style="font-weight:700">Bold. Philadelphia, 1796–1884</div>
<div style="font-style:italic">Italic. They soon learned each other’s views and prospects.</div>'''
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={'width':1100,'height':556},device_scale_factor=2)
    pg.set_content(html); pg.wait_for_timeout(600); pg.screenshot(path=str(root/'images/specimen.png')); b.close()
