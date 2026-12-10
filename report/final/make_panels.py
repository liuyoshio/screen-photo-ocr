"""Image panels for the final presentation (report/final/). Run from the repo root after
`experiments/run_pipeline.py real ...` has written scratch/pipeline/<photo stem>/<pipeline>.jpg.

    python report/final/make_panels.py all          # every panel below
    python report/final/make_panels.py preview Yibo # all photos of one member, small (to look at only)

Panels (each example photo is picked by a fixed rule, written next to it, never by eye):
  real_montage.jpg   12 of our photos, 6 per member, evenly spaced through each member's sorted file list
  strip_combo[_dark]_<0-3>.jpg   raw photo -> our A -> our A + C -> our A + C + NAFNet (ours_CB2, † post hoc):
                     the readable evaluation photo whose CER gain (none - ours_noB) is the median over all readable
                     evaluation photos (_dark: dark pages)
  strip_<B|C>_<0-3>.jpg  one crop per method after our A (none, original classical, ours, learned): the median photo by the gain of our method over
                     the original classical one (B: Yibo's photos that are blurred but partly readable after
                     our A, 0.3 <= CER(ours_A) < 0.9, gain A_B1 - ours_noC; C: dark pages, gain A_C1 - ours_noB)
  strip_C_full_<0-3>.jpg  the same C photo and methods, whole straightened page instead of a crop (`stripC` makes
                     only these and strip_C_<0-3>)
  sim_montage.jpg    simulated test photos: the first two of each test set (persp, blur, glare, combo)
  cover.jpg, art_<tilt|glare|lamp|blur>.jpg   illustrations only (no numbers on them), picked by eye from the
                     contact sheets: Zhuohan P14_1 (window reflection), P18_2 (tilt), P30_1 (lamp spot), Yibo p20_01 (blur)
  detect_A<1-4>.jpg  the screens found by A1 / A2 / ours on the photos at the 20/40/60/80th percentile of the
                     gain (A1 - ours_A) over the readable evaluation photos
  method_A.jpg, method_C.jpg, method_B_shake.jpg, method_B_kernels.jpg   simulated illustrations for the
                     method slides, copied from the Nov 20 project-update deck (not made by this script)

Outputs go to report/final/panels/ (PNG/JPG, sized for a 1920x1080 slide).
"""
import os
import sys

import cv2
import numpy as np

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, ROOT)
sys.path.insert(0, os.path.join(ROOT, 'experiments'))
OUT = os.path.join(ROOT, 'report', 'final', 'panels')


def load_small(path, long_side=900):
    import eval_photo as EP
    img = EP.load_photo(path)
    h, w = img.shape[:2]
    s = long_side / max(h, w)
    return cv2.resize(img, (round(w * s), round(h * s)), interpolation=cv2.INTER_AREA)


def tile(img, w, h):
    """Center-crop to the w:h aspect, then resize."""
    ih, iw = img.shape[:2]
    if iw / ih > w / h:
        nw = round(ih * w / h); x0 = (iw - nw) // 2; img = img[:, x0:x0 + nw]
    else:
        nh = round(iw * h / w); y0 = (ih - nh) // 2; img = img[y0:y0 + nh]
    return cv2.resize(img, (w, h), interpolation=cv2.INTER_AREA)


def montage(paths, cols, w, h, gap=8, bg=(247, 246, 242)):
    rows = (len(paths) + cols - 1) // cols
    canvas = np.full((rows * h + (rows - 1) * gap, cols * w + (cols - 1) * gap, 3), bg, np.uint8)
    for i, p in enumerate(paths):
        r, c = divmod(i, cols)
        canvas[r * (h + gap):r * (h + gap) + h, c * (w + gap):c * (w + gap) + w] = tile(load_small(p), w, h)
    return canvas


def save(name, img, q=88):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, name)
    cv2.imwrite(path, img[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, q] if path.endswith('.jpg') else [])
    print('wrote', os.path.relpath(path, ROOT), img.shape[1], 'x', img.shape[0])


import pandas as pd  # noqa: E402

ILLUS = {'cover': ('Zhuohan/P14_1.HEIC', 880, 1080), 'art_glare': ('Zhuohan/P14_1.HEIC', 480, 360),
         'art_tilt': ('Zhuohan/P18_2.HEIC', 480, 360), 'art_lamp': ('Zhuohan/P30_1.HEIC', 480, 360)}


def do_sim():
    ps = [os.path.join(ROOT, 'data', 'synth', 'test', st, f'{st}_{i:04d}.jpg') for i in (0, 1) for st in ('persp', 'blur', 'glare', 'combo')]
    save('sim_montage.jpg', montage(ps, 4, 300, 225, gap=10))


def do_illustrations():
    for name, (f, w, h) in ILLUS.items():
        save(name + '.jpg', tile(load_small(os.path.join(ROOT, 'data', 'real', f), 1800), w, h))
    # blur: a 1:1 crop of the text (the blur shows only at full resolution)
    import eval_photo as EP
    img = EP.load_photo(os.path.join(ROOT, 'data', 'real', 'Yibo', 'p20_01.jpg'))
    H, W = img.shape[:2]
    c = img[int(.30 * H):int(.30 * H) + 900, int(.32 * W):int(.32 * W) + 1200]
    save('art_blur.jpg', cv2.resize(c, (480, 360), interpolation=cv2.INTER_AREA))

CSV = os.path.join(ROOT, 'results', 'real', 'pipeline.csv')
WORK = os.path.join(ROOT, 'scratch', 'pipeline')


def real_table():
    """CER per photo x pipeline for the readable evaluation-page photos (the rule of run_pipeline.summary)."""
    import run_pipeline as R
    df = pd.read_csv(CSV)
    df = df[df['photo'].str.startswith('data/real/') & df['page'].str.contains(r'/P\d\d\.json$')]
    df = df[df['page'].str.extract(r'P(\d\d)\.json$')[0].astype(int) > 6]
    t = df.pivot_table(index='photo', columns='pipeline', values='cer')
    t = t[t.min(axis=1) < R.UNREADABLE_CER]
    meta = df.drop_duplicates('photo').set_index('photo')[['member', 'polarity', 'theme']]
    return t.join(meta)


def median_pick(t, gain):
    """Index of the photo whose gain is the median (the lower middle one for an even count)."""
    g = gain.dropna().sort_values()
    return g.index[(len(g) - 1) // 2], g


def stage(photo, pipe):
    stem = os.path.splitext(os.path.basename(photo))[0]
    img = cv2.imread(os.path.join(WORK, stem, pipe + '.jpg'))
    return img[..., ::-1]


def crop_text(img, w=880, h=500):
    """Top-left text region of a rectified 1920-px page (the window bar and the first lines)."""
    H, W = img.shape[:2]
    s = 1920 / W
    if abs(s - 1) > 1e-3:
        img = cv2.resize(img, (1920, round(H * s)), interpolation=cv2.INTER_AREA)
    y0, x0 = round(0.06 * img.shape[0]), round(0.04 * 1920)
    return img[y0:y0 + h, x0:x0 + w]


def hstack(imgs, gap=12, bg=(247, 246, 242)):
    h = max(i.shape[0] for i in imgs)
    out = [np.vstack([i, np.full((h - i.shape[0], i.shape[1], 3), bg, np.uint8)]) for i in imgs]
    sep = np.full((h, gap, 3), bg, np.uint8)
    res = out[0]
    for i in out[1:]:
        res = np.hstack([res, sep, i])
    return res


def fit(img, w, h):
    """Resize to fit inside w x h, keeping the aspect."""
    s = min(w / img.shape[1], h / img.shape[0])
    return cv2.resize(img, (round(img.shape[1] * s), round(img.shape[0] * s)), interpolation=cv2.INTER_AREA)


def do_montage():
    import glob
    ps = []
    for m in ('Zhuohan', 'Yibo'):
        fs = sorted(glob.glob(os.path.join(ROOT, 'data', 'real', m, '*')))
        ps += [fs[round(k * (len(fs) - 1) / 5)] for k in range(6)]
    save('real_montage.jpg', montage(ps, 4, 300, 225, gap=10))


def do_combo(t, name='strip_combo', h=420):
    """raw -> our A -> our A + C -> + NAFNet († post hoc) on the photo of t whose gain (none - ours_noB) is the
    median; one image per stage."""
    ph, g = median_pick(t, t['none'] - t['ours_noB'])
    print(name + ':', ph, {k: round(t.loc[ph, k], 3) for k in ('none', 'ours_A', 'ours_noB', 'ours_CB2')}, f'(median of {len(g)})')
    raw = load_small(os.path.join(ROOT, ph), 1200)
    imgs = [fit(raw, 2 * h, h)] + [fit(stage(ph, p), 2 * h, h) for p in ('ours_A', 'ours_noB', 'ours_CB2')]
    for k, im in enumerate(imgs):
        save(f'{name}_{k}.jpg', im)
    return ph


def do_method_strip(t, name, sub, base, ours, pipes, full=False):
    ph, g = median_pick(sub, sub[base] - sub[ours])
    print(f'{name} strip:', ph, {k: round(t.loc[ph, k], 3) for k in pipes}, f'(median of {len(g)})')
    for k, p in enumerate(pipes):  # one full-resolution crop per method (880 x 500 of the 1920-px page)
        save(f'strip_{name}_{k}.jpg', crop_text(stage(ph, p)))
        if full:  # the whole straightened page, so uneven light across the page is visible
            save(f'strip_{name}_full_{k}.jpg', fit(stage(ph, p), 1200, 900))
    return ph


def do_detect(t, qs=(0.2, 0.4, 0.6, 0.8)):
    """The screens found by A1 (orange), A2 (grey) and ours (blue) on 4 photos: those at the 20/40/60/80th
    percentile of the CER gain A1 - ours_A over the readable evaluation photos."""
    from screenocr.methods import perspective as P
    import eval_photo as EP
    g = (t['A1'] - t['ours_A']).dropna().sort_values()
    tiles = []
    for q in qs:
        ph = g.index[round(q * (len(g) - 1))]
        print(f'detect q{q:.1f}:', ph, {k: round(t.loc[ph, k], 3) for k in ('none', 'A1', 'ours_A', 'A2')})
        cam, _ = EP.to_camera_scale(EP.load_photo(os.path.join(ROOT, ph)))
        vis = cam.copy()
        for det, col in (('baseline_contour', (217, 115, 31)), ('ai_cornernet', (150, 150, 150)), ('screen_adapted', (47, 111, 222))):
            q4 = np.asarray(getattr(P, det)(cam)['corners'], np.int32).reshape(-1, 1, 2)
            cv2.polylines(vis, [q4], True, col, 22 if det == 'screen_adapted' else 16, cv2.LINE_AA)
        tiles.append(fit(vis, 800, 600))
    for i, im in enumerate(tiles):
        save(f'detect_A{i + 1}.jpg', im)
    return g


if __name__ == '__main__':
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'all'
    if cmd == 'illus':
        do_illustrations()
        do_sim()
        do_montage()
    if cmd == 'all':
        do_illustrations()
        do_sim()
        t = real_table()
        do_montage()
        do_combo(t)
        do_combo(t[t['polarity'] == 'dark'], 'strip_combo_dark')
        do_detect(t)
        do_method_strip(t, 'B', t[(t['member'] == 'Yibo') & t['ours_A'].between(0.3, 0.9, inclusive='left')], 'A_B1', 'ours_noC', ['ours_A', 'A_B1', 'ours_noC', 'A_B2'])
        do_method_strip(t, 'C', t[t['polarity'] == 'dark'], 'A_C1', 'ours_noB', ['ours_A', 'A_C1', 'ours_noB', 'A_C2'], full=True)
    if cmd == 'stripC':  # only the C strips (crops and full pages)
        t = real_table()
        do_method_strip(t, 'C', t[t['polarity'] == 'dark'], 'A_C1', 'ours_noB', ['ours_A', 'A_C1', 'ours_noB', 'A_C2'], full=True)
    if cmd == 'preview':  # every photo of one member, small, to look at
        import glob
        m = sys.argv[2]
        ps = sorted(glob.glob(os.path.join(ROOT, 'data', 'real', m, '*')))
        save(f'_preview_{m}.jpg', montage(ps, 10, 240, 180, gap=4), q=80)
