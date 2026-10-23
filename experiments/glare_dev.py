"""Development set for the glare study (Member C): generation and evaluation.

The 72 samples are drawn from the *train* sampler (train text sources and fonts, artifact type
uniform over window / lamp / ceiling / haze / backlight / mixed, strength 0.05..0.8) with indices
5000..5071, so they overlap neither with the 1200 training samples (indices 0..1199) nor with the
test set.  They live in data/synth/dev/glare (load with datasets.load(sid, 'dev')) and were used to
tune every constant of screen_adapted and to choose between the de-glare network versions.

  python experiments/glare_dev.py gen                       # (re)generate missing samples
  python experiments/glare_dev.py eval name=module:fn ...   # Tesseract + PSNR/SSIM -> results/glare/dev/<name>.csv
  python experiments/glare_dev.py summary                   # table of everything in results/glare/dev
  (DEGLARE_WEIGHTS=<path> selects the network weights for ai_deglare)
"""
import os
import sys
import time
from multiprocessing import Pool

os.environ.setdefault('OMP_THREAD_LIMIT', '1')
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import pandas as pd  # noqa: E402

from screenocr import datasets as D  # noqa: E402
from screenocr import evalkit as E  # noqa: E402
from screenocr import metrics as M  # noqa: E402
from screenocr import ocr  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(D.ROOT, 'dev', 'glare')
RES = os.path.join(ROOT, 'results', 'glare', 'dev')
IDX = range(5000, 5072)


def _gen(i):
    if os.path.exists(os.path.join(OUT, f'glare_{i:04d}.json')):
        return 'skip'
    return D.make_sample('glare', i, 'train', OUT)


def ids():
    return D.list_ids('glare', 'dev')


def _one(args):
    sid, fn = args
    rec = D.load(sid, 'dev')
    inp = D.oracle_rectified(rec)
    t0 = time.time()
    img = inp if fn == 'none' else rec['ref'] if fn == 'ref' else E.resolve(fn)(inp, rec)
    dt = time.time() - t0
    g, gr = E.to_gray(img), E.to_gray(rec['ref'])
    return dict(id=sid, kind=rec['labels']['kind'], level=rec['labels']['level'], theme=rec['page']['theme'],
                psnr=M.psnr(g, gr), ssim=M.ssim(g, gr), t=dt, **M.text_scores(rec['text'], ocr.tesseract(img)))


def evaluate(name, fn, workers=3):
    os.makedirs(RES, exist_ok=True)
    with Pool(workers) as pool:
        rows = list(pool.imap(_one, [(s, fn) for s in ids()]))
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RES, name + '.csv'), index=False)
    print(f"{name:24s} CER {df.cer.mean():.4f}  wF1 {df.wf1.mean():.4f}  PSNR {df.psnr.mean():.2f}", flush=True)


def summary():
    # dark pages = ground-truth polarity from the clean reference (run_glare.page_polarity); the theme name
    # is not enough because slides are dark with probability 0.6
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from run_glare import with_polarity
    rows = {}
    for f in sorted(os.listdir(RES)):
        if f.endswith('.csv'):
            d = with_polarity(pd.read_csv(os.path.join(RES, f)), 'dev')
            dk = d[d.dark]
            rows[f[:-4]] = {'n': len(d), 'CER': d.cer.mean(), 'CER no sheet': d[d.theme != 'sheet'].cer.mean(),
                            'wF1': d.wf1.mean(), 'PSNR': d.psnr.mean(), 'SSIM': d.ssim.mean(),
                            'CER dark': dk.cer.mean(), 'wF1 dark': dk.wf1.mean()}
    t = pd.DataFrame(rows).T
    print(t.round(4).to_string())
    return t


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'summary'
    if cmd == 'gen':
        os.makedirs(OUT, exist_ok=True)
        with Pool(2) as p:
            print(list(p.imap_unordered(_gen, IDX)))
    elif cmd == 'eval':
        for a in sys.argv[2:]:
            name, fn = a.split('=', 1)
            evaluate(name, fn)
    else:
        summary()
