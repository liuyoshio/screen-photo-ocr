"""Train the corner-heatmap CNN (Member A, method `ai_cornernet`).

Data: data/synth/train/persp (GT active-area corners in meta.corners). Validation: the dev set
data/synth/dev/persp (train distribution, indices 9000+, see make_persp_dev.py). The test split
is never touched here.

The photos are downscaled once to 384x288 and cached (data/cache/persp_<split>_384.npz). The
network input is that image zero-padded by PAD px on each side (416x320) so that corners which
fall slightly outside the photo are still representable by the soft-argmax.

usage: python experiments/train_corner.py [minutes=15] [batch=16]
"""
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np
import torch
import torch.nn.functional as F

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D  # noqa: E402
from screenocr.methods import perspective as P  # noqa: E402

CACHE = os.path.join(P.ROOT, 'data', 'cache')
IN_W, IN_H, PAD = P.CNN_W, P.CNN_H, P.CNN_PAD
to_input = P.cnn_input


def _load_one(a):
    sid, split = a
    rec = D.load(sid, split)
    img = cv2.resize(rec['photo'], (IN_W, IN_H), interpolation=cv2.INTER_AREA)
    s = IN_W / rec['photo'].shape[1]
    return img, np.asarray(rec['meta']['corners'], np.float32) * s, rec['page']['theme']


def load_split(split, ids=None):
    """Downscaled photos (N,288,384,3) uint8 + corners (N,4,2) in 384x288 pixel units."""
    os.makedirs(CACHE, exist_ok=True)
    if ids is None:
        d = os.path.join(D.ROOT, split, 'persp')
        ids = sorted(f[:-5] for f in os.listdir(d) if f.endswith('.json'))
    path = os.path.join(CACHE, f'persp_{split}_{IN_W}.npz')
    if os.path.exists(path):
        z = np.load(path, allow_pickle=True)
        if list(z['ids']) == list(ids):
            return z['X'], z['Y'], list(z['ids'])
    with Pool(3) as pool:
        res = pool.map(_load_one, [(s, split) for s in ids], chunksize=8)
    X = np.stack([r[0] for r in res])
    Y = np.stack([r[1] for r in res])
    np.savez(path, X=X, Y=Y, ids=np.array(ids))
    return X, Y, ids


# ---------------------------------------------------------------- augmentation


def augment(img, c, rng):
    """Geometric (affine + flip) and photometric augmentation; c: (4,2) TL,TR,BR,BL."""
    h, w = img.shape[:2]
    if rng.random() < 0.5:  # horizontal flip: TL<->TR, BL<->BR
        img = img[:, ::-1]
        c = c.copy()
        # labels are full-res pixel coordinates times s = IN_W/2400, so small pixel j is centred at
        # label j + 0.5 - s/2 and the flip j -> w-1-j maps label L to w - L - s (not w - L). The
        # weights in models/corner_net.pt were trained with w - L (a ~1 full-res px x-jitter on
        # flipped samples, ~0.02% of the diagonal vs the CNN's 0.31% median error); not retrained.
        c[:, 0] = w - c[:, 0] - IN_W / 2400.0
        c = c[[1, 0, 3, 2]]
    ang = np.deg2rad(rng.uniform(-6, 6))
    sc = rng.uniform(0.88, 1.08)
    tx, ty = rng.uniform(-0.04, 0.04) * w, rng.uniform(-0.04, 0.04) * h
    A = cv2.getRotationMatrix2D((w / 2, h / 2), np.rad2deg(ang), sc)
    A[:, 2] += (tx, ty)
    # background fill: replicate the border so that no artificial straight edge appears
    img = cv2.warpAffine(np.ascontiguousarray(img), A, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    c = c @ A[:, :2].T + A[:, 2]
    x = img.astype(np.float32) / 255
    x = x ** rng.uniform(0.7, 1.4)                                   # gamma / exposure
    x = x * rng.uniform(0.75, 1.25) * rng.uniform(0.9, 1.1, 3)       # gain and white balance
    if rng.random() < 0.3:  # broad additive "glare" blob (robustness for the combined pipeline)
        yy, xx = np.mgrid[0:h, 0:w]
        cx, cy, r = rng.uniform(0, w), rng.uniform(0, h), rng.uniform(0.1, 0.4) * w
        x = x + rng.uniform(0.05, 0.35) * np.exp(-((xx - cx) ** 2 + (yy - cy) ** 2) / (2 * r * r))[..., None]
    if rng.random() < 0.4:
        x = cv2.GaussianBlur(x, (0, 0), rng.uniform(0.3, 1.5))
    x = x + rng.normal(0, rng.uniform(0, 0.02), x.shape)
    if rng.random() < 0.1:
        x = np.repeat(x.mean(2, keepdims=True), 3, 2)
    return np.clip(x, 0, 1).astype(np.float32), c.astype(np.float32)


# ---------------------------------------------------------------- training


def heatmap_targets(c, hh, ww, stride, sigma=1.5):
    """Gaussian target distributions (B,4,hh,ww) for the heatmap regulariser."""
    ys = (torch.arange(hh, device=c.device) + 0.5) * stride
    xs = (torch.arange(ww, device=c.device) + 0.5) * stride
    d2 = (xs[None, None, None, :] - c[..., 0, None, None]) ** 2 + (ys[None, None, :, None] - c[..., 1, None, None]) ** 2
    t = torch.exp(-d2 / (2 * (sigma * stride) ** 2))
    return t / t.sum((2, 3), keepdim=True).clamp_min(1e-12)


def evaluate(net, X, Y, dev, bs=32):
    """Mean corner error in % of the GT diagonal (same definition as metrics.corner_error)."""
    net.eval()
    errs = []
    with torch.no_grad():
        for i in range(0, len(X), bs):
            xb = torch.from_numpy(np.stack([to_input(x.astype(np.float32) / 255) for x in X[i:i + bs]])).to(dev)
            pred = net(xb)[0].cpu().numpy() - PAD
            gt = Y[i:i + bs]
            diag = np.linalg.norm(gt[:, 2] - gt[:, 0], axis=1)
            errs += list(np.linalg.norm(pred - gt, axis=2).mean(1) / diag * 100)
    net.train()
    errs = np.array(errs)
    return float(errs.mean()), float(np.median(errs)), float((errs < 2).mean())


def main():
    minutes = float(sys.argv[1]) if len(sys.argv) > 1 else 15
    bs = int(sys.argv[2]) if len(sys.argv) > 2 else 16
    torch.manual_seed(0)
    rng = np.random.default_rng(0)
    t0 = time.time()
    Xtr, Ytr, ids = load_split('train')
    Xdv, Ydv, _ = load_split('dev')
    print(f'train {len(Xtr)}  dev {len(Xdv)}  (loaded in {time.time() - t0:.0f}s)', flush=True)
    dev = torch.device('mps' if torch.backends.mps.is_available() else 'cpu')
    net = P.CornerNet().to(dev)
    print('params', sum(p.numel() for p in net.parameters()), flush=True)
    opt = torch.optim.AdamW(net.parameters(), lr=2e-3, weight_decay=1e-4)
    steps_per_epoch = len(Xtr) // bs
    budget = minutes * 60
    t_start = time.time()
    best, step, ep = 1e9, 0, 0
    log = open(os.path.join(P.ROOT, 'logs', 'train_corner.log'), 'a')
    while time.time() - t_start < budget:
        perm = rng.permutation(len(Xtr))
        tot = 0.0
        for b in range(steps_per_epoch):
            frac = min((time.time() - t_start) / budget, 1.0)
            lr = 2e-3 * (0.02 + 0.98 * 0.5 * (1 + np.cos(np.pi * frac)))   # cosine over wall clock
            if frac < 0.03:
                lr *= frac / 0.03                                            # warm-up
            for g in opt.param_groups:
                g['lr'] = lr
            idx = perm[b * bs:(b + 1) * bs]
            xs, cs = zip(*[augment(Xtr[i], Ytr[i], rng) for i in idx])
            xb = torch.from_numpy(np.stack([to_input(x) for x in xs])).to(dev)
            cb = torch.from_numpy(np.stack(cs) + PAD).to(dev)
            coords, logits = net(xb)
            hh, ww = logits.shape[2:]
            stride = xb.shape[3] / ww
            tgt = heatmap_targets(cb, hh, ww, stride)
            logp = F.log_softmax(logits.flatten(2), -1).view_as(logits)
            loss = (coords - cb).abs().mean() + 2.0 * -(tgt * logp).sum((2, 3)).mean() / np.log(hh * ww)
            opt.zero_grad()
            loss.backward()
            opt.step()
            tot += loss.item()
            step += 1
            if time.time() - t_start > budget:
                break
        ep += 1
        if ep % 3 == 0 or time.time() - t_start > budget:
            m, med, ok = evaluate(net, Xdv, Ydv, dev)
            msg = (f'ep {ep} step {step} loss {tot / max(b + 1, 1):.3f} lr {lr:.2e} dev_err mean {m:.3f} med {med:.3f} '
                   f'ok {ok:.3f}  t {time.time() - t_start:.0f}s')
            print(msg, flush=True)
            log.write(msg + '\n')
            log.flush()
            if m < best:
                best = m
                torch.save({'state': net.state_dict(), 'in_w': IN_W, 'in_h': IN_H, 'pad': PAD, 'n_train': len(Xtr),
                            'epoch': ep, 'dev_err': m}, P.MODEL_PATH)
    print('best dev err', best, flush=True)


if __name__ == '__main__':
    main()
