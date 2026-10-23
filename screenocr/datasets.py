"""Synthetic screen-photo datasets: parameter samplers per study + generation + loading.

Studies (one per team member, plus the combined set):
  persp   perspective distortion, angle levels 0/15/30/45 deg
  blur    defocus (radius 1.5..4.5 px) and camera shake (length 5..17 px), frontal
  glare   screen reflections (window / lamp / ceiling / haze) and backlight non-uniformity
  combo   all three artifacts at moderate random levels (full-pipeline evaluation)

Layout on disk:  data/synth/<split>/<study>/<id>.jpg   camera photo (JPEG, as a phone saves it)
                                       <id>.json  params + geometry + GT text
                                       <id>_ref.png  clean capture, rectified (blur/glare/combo only)
"""
import json
import math
import os
import random

import cv2
import numpy as np

from . import render
from . import simulate as S

ROOT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), 'data', 'synth')
RECT_W = 1920  # canonical width of rectified screen images


def rect_size(screen_size):
    ws, hs = screen_size
    return RECT_W, int(round(RECT_W * hs / ws))


def base_params(r):
    return dict(
        cam_w=2400, cam_h=1800, hfov=66, fill=r.uniform(0.74, 0.88),
        offset=(r.uniform(-0.04, 0.04), r.uniform(-0.04, 0.04)),
        yaw=r.uniform(-4, 4), pitch=r.uniform(-4, 4), roll=r.uniform(-3, 3),
        bezel=r.uniform(15, 60), bezel_albedo=r.choice([0.03, 0.05, 0.25]), ambient=r.uniform(0.08, 0.35),
        black_level=r.uniform(0.002, 0.01), backlight={'strength': r.uniform(0.0, 0.12)},
        blur={'kind': 'none', 'lens_sigma': r.uniform(0.5, 0.9)},
        reflection={'kind': 'none'},
        noise=(r.uniform(2e-4, 1e-3), r.uniform(1e-6, 1e-5)), sharpen=r.uniform(0.2, 0.7),
        jpeg=r.randint(85, 95), wb=tuple(1 + r.uniform(-0.05, 0.05) for _ in range(3)), ev=r.uniform(-0.3, 0.2),
    )


def _angles(r, level):
    a = level * r.uniform(0.85, 1.0)
    phi = r.uniform(0, 2 * math.pi)
    yaw, pitch = a * math.cos(phi), a * math.sin(phi) * 0.7
    return yaw, pitch


def sample(study, idx, split):
    """Return (page_seed, params, labels) for sample idx of a study."""
    r = random.Random(f'{split}-{study}-{idx}')
    p = base_params(r)
    lab = {}
    if study == 'persp':
        level = [0, 15, 30, 45][idx % 4] if split == 'test' else r.uniform(0, 50)
        p['yaw'], p['pitch'] = _angles(r, level)
        p['roll'] = r.uniform(-8, 8)
        p['fill'] = r.uniform(0.7, 0.85) - 0.003 * level
        p['offset'] = (r.uniform(-0.08, 0.08), r.uniform(-0.06, 0.06))
        lab = {'level': level}
    elif study == 'blur':
        if split == 'test':
            kinds = [('none', 0)] + [('defocus', s) for s in (1.5, 2.5, 3.5, 4.5)] + [('motion', s) for s in (5, 9, 13, 17)]
            kind, size = kinds[idx % len(kinds)]
        else:
            kind = r.choice(['defocus', 'motion', 'motion', 'gauss'])
            size = r.uniform(1.0, 5.0) if kind == 'defocus' else r.uniform(3, 19) if kind == 'motion' else r.uniform(0.8, 2.5)
        p['blur'] = {'kind': kind, 'size': size, 'lens_sigma': p['blur']['lens_sigma']}
        lab = {'kind': kind, 'level': size}
    elif study == 'glare':
        types = ['window', 'lamp', 'ceiling', 'haze', 'backlight']
        if split == 'test':
            t = types[idx % 5]
            lv = [0.15, 0.35, 0.6][(idx // 5) % 3]
        else:
            t = r.choice(types + ['mixed'])
            lv = r.uniform(0.05, 0.8)
        if t == 'backlight':
            p['backlight'] = {'strength': 0.25 + 0.6 * lv, 'glow': 0.02 + 0.06 * lv, 'cx': r.uniform(0.3, 0.7),
                              'cy': r.uniform(0.3, 0.7)}
            p['reflection'] = {'kind': 'none'}
        elif t == 'haze':
            p['reflection'] = {'kind': 'window', 'strength': lv * 0.4, 'haze': 0.3 + 0.4 * lv, 'blur': r.uniform(40, 80),
                               'silhouette': True}
        else:
            p['reflection'] = {'kind': t, 'strength': lv, 'haze': r.uniform(0.0, 0.1), 'blur': r.uniform(12, 50),
                               'silhouette': r.random() < 0.5}
        lab = {'kind': t, 'level': lv}
    elif study == 'combo':
        p['yaw'], p['pitch'] = _angles(r, r.uniform(10, 35))
        p['roll'] = r.uniform(-6, 6)
        kind = r.choice(['defocus', 'motion'])
        p['blur'] = {'kind': kind, 'size': r.uniform(1.5, 3.0) if kind == 'defocus' else r.uniform(5, 11),
                     'lens_sigma': p['blur']['lens_sigma']}
        p['reflection'] = {'kind': r.choice(['window', 'lamp', 'ceiling']), 'strength': r.uniform(0.15, 0.4),
                           'haze': r.uniform(0.02, 0.15), 'blur': r.uniform(15, 50), 'silhouette': r.random() < 0.5}
        lab = {'blur': kind}
    seed = r.randrange(10 ** 9)
    return seed, p, lab


def make_sample(study, idx, split, out_dir):
    page_seed, p, lab = sample(study, idx, split)
    scr, page = render.render_page(page_seed, split)
    sim_seed = page_seed % 100000
    jpeg_q = p['jpeg']
    photo, meta, psf = S.simulate(scr, p, sim_seed, disable=('jpeg',))
    sid = f'{study}_{idx:04d}'
    cv2.imwrite(os.path.join(out_dir, sid + '.jpg'), photo[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, jpeg_q])
    rw, rh = rect_size(meta['screen_size'])
    if study in ('blur', 'glare', 'combo'):
        off = {'blur': ('blur', 'noise', 'jpeg'), 'glare': ('reflection', 'backlight', 'noise', 'jpeg'),
               'combo': ('blur', 'reflection', 'backlight', 'noise', 'jpeg')}[study]
        clean, cmeta, _ = S.simulate(scr, p, sim_seed, disable=off)
        ref = S.rectify(clean, cmeta['corners'], rw, rh)
        cv2.imwrite(os.path.join(out_dir, sid + '_ref.png'), ref[..., ::-1])
    rec = {'id': sid, 'study': study, 'split': split, 'labels': lab, 'params': p, 'meta': meta,
           'rect_size': [rw, rh], 'psf': psf.tolist() if psf.size <= 41 * 41 else None,
           'page': {k: page[k] for k in ('theme', 'res', 'font', 'font_size', 'seed')},
           'text': page['text'], 'lines': page['lines']}
    with open(os.path.join(out_dir, sid + '.json'), 'w') as f:
        json.dump(rec, f)
    return sid


def _job(a):
    study, idx, split, out = a
    try:
        return make_sample(study, idx, split, out)
    except Exception as e:  # keep going, report at the end
        return f'ERR {study} {idx}: {e!r}'


def generate(study, n, split='test', workers=6):
    from multiprocessing import Pool
    out = os.path.join(ROOT, split, study)
    os.makedirs(out, exist_ok=True)
    todo = [(study, i, split, out) for i in range(n) if not os.path.exists(os.path.join(out, f'{study}_{i:04d}.json'))]
    with Pool(workers) as pool:
        res = list(pool.imap_unordered(_job, todo, chunksize=2))
    errs = [r for r in res if r.startswith('ERR')]
    for e in errs[:10]:
        print(e)
    return len(todo) - len(errs)


# ---------------------------------------------------------------- loading


def list_ids(study, split='test'):
    d = os.path.join(ROOT, split, study)
    return sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))


def load(sid, split='test'):
    study = sid.rsplit('_', 1)[0]
    d = os.path.join(ROOT, split, study)
    rec = json.load(open(os.path.join(d, sid + '.json')))
    rec['photo'] = cv2.imread(os.path.join(d, sid + '.jpg'))[..., ::-1].copy()
    refp = os.path.join(d, sid + '_ref.png')
    rec['ref'] = cv2.imread(refp)[..., ::-1].copy() if os.path.exists(refp) else None
    return rec


def oracle_rectified(rec):
    """Photo rectified with the ground-truth corners (isolates blur/glare from geometry)."""
    rw, rh = rec['rect_size']
    return S.rectify(rec['photo'], rec['meta']['corners'], rw, rh)


TEST_SIZES = {'persp': 120, 'blur': 180, 'glare': 180, 'combo': 60}

if __name__ == '__main__':
    import sys
    split = sys.argv[1] if len(sys.argv) > 1 else 'test'
    studies = sys.argv[2].split(',') if len(sys.argv) > 2 else list(TEST_SIZES)
    for st in studies:
        n = TEST_SIZES[st] if split == 'test' else int(sys.argv[3])
        print(st, generate(st, n, split), flush=True)
