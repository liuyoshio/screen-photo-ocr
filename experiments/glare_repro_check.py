"""Check that the current screenocr/methods/illumination.py reproduces the stored per-photo test results
(results/glare/<method>.csv) on a few photos: Tesseract CER and PSNR must match exactly.

  python experiments/glare_repro_check.py > logs/glare_repro_check.log
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
os.environ.setdefault('OMP_NUM_THREADS', '1')
from multiprocessing import Pool
import pandas as pd
from screenocr import evalkit as E

R = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'results', 'glare')
IDS = ['glare_0008', 'glare_0020', 'glare_0034', 'glare_0067', 'glare_0100']
METHODS = ['screen_adapted', 'screen_adapted_full', 'screen_adapted_kd04', 'screen_adapted_full_kd04',
           'ai_deglare', 'ai_deglare_v1']

def job(a):
    """Evaluate one (photo id, method) pair exactly as evalkit.evaluate does."""
    sid, m = a
    row = E._run_one((sid, 'glare', 'enhance', f'screenocr.methods.illumination:{m}', ('tesseract',), None))
    row['method'] = m
    return row

if __name__ == '__main__':
    sub = pd.read_csv(f'{R}/screen_srgb__sub60.csv')['id'].tolist()
    jobs = [(s, m) for s in IDS for m in METHODS] + [(s, 'screen_srgb') for s in sub[:3]]
    with Pool(3) as p:
        rows = p.map(job, jobs)
    out = []
    for r in rows:
        f = f"{R}/{r['method']}.csv" if r['method'] != 'screen_srgb' else f'{R}/screen_srgb__sub60.csv'
        c = pd.read_csv(f).set_index('id').loc[r['id']]
        out.append({'id': r['id'], 'm': r['method'], 'cer': r.get('tesseract_cer'), 'cer_csv': c['tesseract_cer'],
                    'psnr': r.get('psnr'), 'psnr_csv': c['psnr'], 'err': r.get('error')})
    d = pd.DataFrame(out)
    d['ok'] = ((d.cer - d.cer_csv).abs() < 1e-6) & ((d.psnr - d.psnr_csv).abs() < 1e-3)
    pd.set_option('display.width', 200)
    print(d.round(4).to_string())
    print('ALL OK' if d.ok.all() else 'MISMATCH')
