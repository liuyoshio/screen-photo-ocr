"""Render deck slides locally with headless Chrome (approximate preview of the Claude Slides deck).
    python report/final/deck/preview.py <out dir> <slide id> [<slide id> ...]
blobs.txt maps the deck's /_blob/ asset ids to the local panel files."""
import os, re, subprocess, sys
S = os.path.dirname(os.path.abspath(__file__))
D = os.path.join(S, 'project')
OUTD = sys.argv[1] if sys.argv[1].startswith('/') else S
sys.argv = sys.argv[1:] if OUTD != S else sys.argv
blobs = dict(l.split() for l in open(os.path.join(S, 'blobs.txt')) if l.strip())
css = open(os.path.join(D, 'deck.css')).read()
base = """@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400..700&family=Inter:wght@400;600&display=swap');
*{box-sizing:border-box;margin:0} body{margin:0} section{width:1920px;height:1080px;position:relative;overflow:hidden}
aside{display:none} x-connector{display:block;border-top:3px solid #172131} x-shape{display:block}
.in{animation:none!important}"""
CH = '/Applications/Google Chrome.app/Contents/MacOS/Google Chrome'
for sid in sys.argv[1:]:
    html = open(os.path.join(D, 'slides', sid + '.html')).read()
    html = re.sub(r'/_blob/([0-9a-f]+)', lambda m: 'file://' + os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(S))), blobs.get(m.group(1), 'missing')), html)
    f = os.path.join(OUTD, 'prev_' + sid + '.html')
    open(f, 'w').write(f'<html><head><style>{base}\n{css}</style></head><body>{html}</body></html>')
    out = os.path.join(OUTD, 'prev_' + sid + '.png')
    subprocess.run([CH, '--headless=new', '--disable-gpu', '--hide-scrollbars', '--allow-file-access-from-files',
                    f'--screenshot={out}', '--window-size=1920,1080', '--virtual-time-budget=3000', 'file://' + f],
                   capture_output=True, timeout=60)
    print(out)
