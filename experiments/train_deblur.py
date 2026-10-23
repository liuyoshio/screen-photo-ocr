"""Train the NAFNet-style deblurring network used by screenocr.methods.deblur:ai_deblur.

Data: data/synth/train/blur (TRAIN split only). Input = datasets.oracle_rectified(rec) (the photo
rectified with the GT corners, exactly what the enhancement methods receive at test time),
target = rec['ref'] (clean capture, rectified).

Stage 1 (prep, cached): for every train sample, cut CROPS random 256x256 crop pairs, biased towards
text (most of them chosen among candidates by edge density of the target, one fully random so flat
UI areas are seen too), stored as one uint8 .npy per sample in data/cache/blur_crops/.
Stage 2 (train): MPS, at most --minutes wall clock, L1 + edge (gradient-L1) loss, AdamW, time-based
cosine learning-rate schedule; samples with index % 20 == 0 are held out for validation.
Weights -> models/deblur_net.pt (best validation PSNR).

Usage:  python experiments/train_deblur.py --minutes 18
"""
import argparse
import json
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D  # noqa: E402
from screenocr.methods import deblur as B  # noqa: E402

CACHE = os.path.join(B.ROOT, 'data', 'cache', 'blur_crops')
CROP, CROPS = 256, 6


def _prep_one(sid):
    out = os.path.join(CACHE, sid + '.npy')
    if os.path.exists(out):
        return sid
    rec = D.load(sid, 'train')
    inp, ref = D.oracle_rectified(rec), rec['ref']
    H, W = ref.shape[:2]
    rng = np.random.default_rng(int(sid.split('_')[1]))
    g = cv2.cvtColor(ref, cv2.COLOR_RGB2GRAY).astype(np.float32)
    e = np.abs(cv2.Sobel(g, cv2.CV_32F, 1, 0)) + np.abs(cv2.Sobel(g, cv2.CV_32F, 0, 1))
    cand = [(rng.integers(0, H - CROP + 1), rng.integers(0, W - CROP + 1)) for _ in range(4 * CROPS)]
    score = [e[a:a + CROP, b:b + CROP].mean() for a, b in cand]
    order = np.argsort(score)[::-1]
    pick = [cand[i] for i in order[:CROPS - 1]] + [cand[order[-1 - rng.integers(0, len(cand) // 2)]]]
    arr = np.stack([np.stack([inp[a:a + CROP, b:b + CROP], ref[a:a + CROP, b:b + CROP]]) for a, b in pick])
    np.save(out + '.tmp.npy', arr)
    os.replace(out + '.tmp.npy', out)
    return sid


def prep(workers=3):
    os.makedirs(CACHE, exist_ok=True)
    ids = D.list_ids('blur', 'train')
    # a sample is complete when its json exists (written last by datasets.make_sample)
    with Pool(workers) as p:
        done = list(p.imap_unordered(_prep_one, ids, chunksize=4))
    return sorted(done)


def _batch(arrs, idx, rng, bs):
    """Random batch (with h/v flips) from the per-sample crop memmaps."""
    xs, ys = [], []
    for _ in range(bs):
        a = arrs[idx[rng.integers(len(idx))]]
        c = a[rng.integers(a.shape[0])]
        x, y = c[0], c[1]
        if rng.random() < 0.5:
            x, y = x[:, ::-1], y[:, ::-1]
        if rng.random() < 0.5:
            x, y = x[::-1], y[::-1]
        xs.append(x)
        ys.append(y)
    f = lambda v: np.ascontiguousarray(np.stack(v).transpose(0, 3, 1, 2), np.float32) / 255.0
    return f(xs), f(ys)


def train(minutes, bs=8, lr=1e-3, width=32, log=None):
    import torch
    dev = torch.device('mps' if torch.backends.mps.is_available() else 'cpu')
    ids = sorted(f[:-4] for f in os.listdir(CACHE) if f.endswith('.npy') and not f.endswith('.tmp.npy'))
    arrs = {s: np.load(os.path.join(CACHE, s + '.npy'), mmap_mode='r') for s in ids}
    val = [s for s in ids if int(s.split('_')[1]) % 20 == 0]
    tr = [s for s in ids if s not in set(val)]
    print(f'{len(tr)} train / {len(val)} val samples ({CROPS} crops each), device {dev}', flush=True)
    vx = np.concatenate([arrs[s][:2, 0] for s in val]).transpose(0, 3, 1, 2).astype(np.float32) / 255
    vy = np.concatenate([arrs[s][:2, 1] for s in val]).transpose(0, 3, 1, 2).astype(np.float32) / 255

    arch = dict(width=width, enc=(1, 1, 2), mid=2, dec=(1, 1, 1))
    net = B.make_net(**arch).to(dev)
    nparam = sum(p.numel() for p in net.parameters())
    opt = torch.optim.AdamW(net.parameters(), lr=lr, betas=(0.9, 0.9), weight_decay=1e-4)
    rng = np.random.default_rng(0)

    def loss_fn(o, t):
        l1 = (o - t).abs().mean()
        gx = ((o[..., :, 1:] - o[..., :, :-1]) - (t[..., :, 1:] - t[..., :, :-1])).abs().mean()
        gy = ((o[..., 1:, :] - o[..., :-1, :]) - (t[..., 1:, :] - t[..., :-1, :])).abs().mean()
        return l1 + 0.5 * (gx + gy)

    def validate():
        net.eval()
        mse = []
        with torch.no_grad():
            for i in range(0, len(vx), 16):
                o = net(torch.from_numpy(vx[i:i + 16]).to(dev)).clamp(0, 1).cpu().numpy()
                mse.append(((o - vy[i:i + 16]) ** 2).mean((1, 2, 3)))
        net.train()
        return float(np.mean(10 * np.log10(1 / np.maximum(np.concatenate(mse), 1e-10))))

    base = float(np.mean(10 * np.log10(1 / np.maximum(((vx - vy) ** 2).mean((1, 2, 3)), 1e-10))))
    print(f'params {nparam}, val PSNR of the blurred input {base:.2f} dB', flush=True)
    t0, it, best, hist = time.time(), 0, -1.0, []
    total = minutes * 60
    while True:
        el = time.time() - t0
        if el > total:
            break
        frac = el / total
        cur = lr * (min(1.0, (it + 1) / 300) * 0.5 * (1 + np.cos(np.pi * frac)) + 1e-3)
        for gp in opt.param_groups:
            gp['lr'] = cur
        x, y = _batch(arrs, tr, rng, bs)
        x, y = torch.from_numpy(x).to(dev), torch.from_numpy(y).to(dev)
        loss = loss_fn(net(x), y)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(net.parameters(), 0.5)
        opt.step()
        it += 1
        if it % 500 == 0:
            v = validate()
            hist.append({'iter': it, 'min': el / 60, 'loss': float(loss), 'val_psnr': v, 'lr': cur})
            print(json.dumps(hist[-1]), flush=True)
            if v > best:
                best = v
                torch.save({'state': {k: t.cpu() for k, t in net.state_dict().items()}, 'arch': arch, 'iter': it,
                            'val_psnr': v, 'val_psnr_input': base, 'n_train': len(tr), 'n_val': len(val),
                            'params': nparam, 'minutes': minutes, 'hist': hist}, B.NET_PATH)
    v = validate()
    print(f'done: {it} iters in {(time.time() - t0) / 60:.1f} min, final val {v:.2f}, best {max(best, v):.2f} dB', flush=True)
    if v > best:
        torch.save({'state': {k: t.cpu() for k, t in net.state_dict().items()}, 'arch': arch, 'iter': it,
                    'val_psnr': v, 'val_psnr_input': base, 'n_train': len(tr), 'n_val': len(val), 'params': nparam,
                    'minutes': minutes, 'hist': hist}, B.NET_PATH)


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=18)
    ap.add_argument('--prep-only', action='store_true')
    ap.add_argument('--no-prep', action='store_true')
    ap.add_argument('--bs', type=int, default=8)
    a = ap.parse_args()
    os.makedirs(os.path.dirname(B.NET_PATH), exist_ok=True)
    if not a.no_prep:
        t = time.time()
        n = len(prep())
        print(f'prepared crops for {n} train samples in {time.time() - t:.0f} s', flush=True)
    if not a.prep_only:
        train(a.minutes, bs=a.bs)
