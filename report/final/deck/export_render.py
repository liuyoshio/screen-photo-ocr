"""Render every deck slide (deck order, real page numbers) to <out dir>/slide_NN.jpg, for export_pptx.py.
    python report/final/deck/export_render.py <out dir>"""
import json, os, re, subprocess, sys
import cv2
ROOT = '/Users/yoshio/workspace/cse253'
S = os.path.join(ROOT, 'report/final/deck'); D = os.path.join(S, 'project')
OUT = sys.argv[1]
blobs = dict(l.split() for l in open(os.path.join(S, 'blobs.txt')) if l.strip())
css = open(os.path.join(D, 'deck.css')).read()
base = """@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&display=swap');
*{box-sizing:border-box;margin:0} body{margin:0} section{width:1920px;height:1080px;position:relative;overflow:hidden}
aside{display:none} x-connector{display:block;border-top:3px solid #172131} x-shape{display:block}
.in{animation:none!important} *{animation:none!important;transition:none!important}"""
CH = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
order = json.load(open(os.path.join(D, 'deck.json')))['order']
for i, sid in enumerate(order, 1):
    html = open(os.path.join(D, 'slides', sid + '.html')).read()
    html = re.sub(r'/_blob/([0-9a-f]+)', lambda m: 'file://' + os.path.join(ROOT, blobs.get(m.group(1), 'missing')), html)
    f = os.path.join(OUT, f'slide_{i:02d}.html')
    open(f, 'w').write(f'<html><head><style>{base}\n{css}\n.foot-r::after{{content:"{i}"!important}}</style></head><body>{html}</body></html>')
    png = os.path.join(OUT, f'slide_{i:02d}.png')
    subprocess.run([CH, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    f'--screenshot={png}', '--window-size=1920,1080', '--virtual-time-budget=4000', 'file://' + f],
                   capture_output=True, timeout=90)
    cv2.imwrite(os.path.join(OUT, f'slide_{i:02d}.jpg'), cv2.imread(png), [cv2.IMWRITE_JPEG_QUALITY, 90])
    print(i, sid)
