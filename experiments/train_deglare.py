"""Train the AI de-glare network (Member C, study 'glare').

Model: small U-Net (screenocr.methods.illumination.DeglareNet, 1.44M params) that looks at the
WHOLE rectified screen at 1/8 resolution (240 px wide: enough context to see the low-frequency
reflections and backlight fall-off).  Its input are block-wise mean / min / max of each channel
(local envelopes, so text contrast is not averaged away) and it predicts a physically-structured
correction field
    out_lin = (I_lin - A) * G          A additive (reflections / haze / glow), G > 0 gain
(per colour channel).  The fields are upsampled bilinearly and applied to the full-resolution
linear image, so the network never has to reproduce text strokes itself.
  --version 1 (first model, models/deglare_net_v1.pt): A >= -0.05 and G free at 1/8 resolution.
  --version 2 (final, default, models/deglare_net.pt): A >= 0 at 1/8 resolution, G smooth
              (predicted per 64x64 px block and interpolated) -- see DeglareNet for why.

Data: data/synth/train/glare (oracle-rectified photo -> rec['ref']), cached once at 1/2 resolution
(960 px wide) in data/cache/.  The loss is computed at 1/2 resolution, where text strokes are still
visible (needed to separate the additive from the multiplicative term).  5% of the train ids are
held out for validation / checkpoint selection.  The test split is never touched here.

Usage:  python experiments/train_deglare.py [--minutes 17] [--batch 8] [--version 2] [--out models/deglare_net.pt]
"""
import argparse
import os
import sys
import time
from multiprocessing import Pool

import cv2
import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from screenocr import datasets as D  # noqa: E402
from screenocr.methods import illumination as IL  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, 'data', 'cache')
HW = (640, 960)  # padded half-resolution canvas (rectified heights are 1080/1200/1280 at full res)


def _prep(args):
    sid, root = args
    D.ROOT = root  # (spawned worker processes do not inherit a modified module global)
    rec = D.load(sid, 'train')
    inp = D.oracle_rectified(rec)
    h, w = inp.shape[:2]
    size = (w // 2, h // 2)
    a = cv2.resize(inp, size, interpolation=cv2.INTER_AREA)
    b = cv2.resize(rec['ref'], size, interpolation=cv2.INTER_AREA)
    return sid, a, b


def build_cache(ids, workers=3):
    """Half-resolution uint8 memmaps of inputs and references (+ valid heights)."""
    os.makedirs(CACHE, exist_ok=True)
    n = len(ids)
    pin, pref, pmeta = (os.path.join(CACHE, f'glare_train_{k}') for k in ('in.u8', 'ref.u8', 'meta.npy'))
    if os.path.exists(pmeta):
        meta = np.load(pmeta, allow_pickle=True).item()
        if meta['ids'] == list(ids):
            return (np.memmap(pin, np.uint8, 'r', shape=(n, *HW, 3)), np.memmap(pref, np.uint8, 'r', shape=(n, *HW, 3)),
                    meta['h'])
    X = np.memmap(pin, np.uint8, 'w+', shape=(n, *HW, 3))
    Y = np.memmap(pref, np.uint8, 'w+', shape=(n, *HW, 3))
    hs = np.zeros(n, np.int32)
    pos = {s: i for i, s in enumerate(ids)}
    t0 = time.time()
    with Pool(workers) as pool:
        for k, (sid, a, b) in enumerate(pool.imap_unordered(_prep, [(i, D.ROOT) for i in ids], chunksize=4)):
            i = pos[sid]
            h = a.shape[0]
            # replicate-pad to the common canvas; the padded rows are masked out of the loss
            X[i] = np.pad(a, ((0, HW[0] - h), (0, 0), (0, 0)), mode='edge')
            Y[i] = np.pad(b, ((0, HW[0] - h), (0, 0), (0, 0)), mode='edge')
            hs[i] = h
            if k % 100 == 0:
                print(f'cache {k}/{n} {time.time() - t0:.0f}s', flush=True)
    X.flush()
    Y.flush()
    np.save(pmeta, {'ids': list(ids), 'h': hs})
    return X, Y, hs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--minutes', type=float, default=18.0)
    ap.add_argument('--batch', type=int, default=8)
    ap.add_argument('--lr', type=float, default=2e-3)
    ap.add_argument('--width', type=int, default=20)
    ap.add_argument('--version', type=int, default=2, help='output structure, see illumination.DeglareNet')
    ap.add_argument('--text-weight', type=float, default=0.0,
                    help='extra L1 weight on text pixels of the reference (0 = plain loss, as for versions 1/2)')
    ap.add_argument('--out', default=os.path.join(ROOT, 'models', 'deglare_net.pt'))
    ap.add_argument('--data-root', default=None, help='alternative data/synth root (smoke tests)')
    ap.add_argument('--cache', default=None, help='alternative cache directory')
    ap.add_argument('--max-steps', type=int, default=0)
    args = ap.parse_args()
    global CACHE
    if args.data_root:
        D.ROOT = args.data_root
    if args.cache:
        CACHE = args.cache

    import torch
    import torch.nn.functional as F
    torch.manual_seed(0)
    rng = np.random.default_rng(0)

    ids = D.list_ids('glare', 'train')
    print(f'{len(ids)} train samples', flush=True)
    X, Y, hs = build_cache(ids)
    n = len(ids)
    perm = rng.permutation(n)
    n_val = max(8, int(0.05 * n))
    val_idx, tr_idx = np.sort(perm[:n_val]), perm[n_val:]

    dev = torch.device('mps' if torch.backends.mps.is_available() else 'cpu')
    net = IL.DeglareNet(width=args.width, version=args.version).to(dev)
    print('params', sum(p.numel() for p in net.parameters()), 'device', dev, flush=True)
    opt = torch.optim.AdamW(net.parameters(), lr=args.lr, weight_decay=1e-4)

    def load_u8(idx):
        """uint8 arrays straight from the memmap (CPU side kept minimal: the machine is shared)."""
        return np.stack([X[i] for i in idx]), np.stack([Y[i] for i in idx]), hs[idx]

    rows = torch.arange(HW[0], device=dev).view(1, 1, HW[0], 1)

    def to_dev(xu, yu, hh, aug):
        t = lambda a: torch.from_numpy(a).to(dev).permute(0, 3, 1, 2).float() / 255.0
        xb, yb = t(xu), t(yu)
        m = (rows < torch.from_numpy(hh.astype(np.int64)).to(dev).view(-1, 1, 1, 1)).float().expand(-1, 1, -1, HW[1])
        if aug:
            n = xb.shape[0]
            # mirror: reflections and backlight fall-off have no preferred side
            fl = torch.from_numpy(rng.random(n) < 0.5).to(dev).view(-1, 1, 1, 1)
            xb, yb, m = (torch.where(fl, z.flip(-1), z) for z in (xb, yb, m))
            # exposure jitter of the INPUT only (the reference is exposed by its own metering)
            k = torch.from_numpy(np.where(rng.random(n) < 0.3, rng.uniform(0.75, 1.0, n), 1.0).astype(np.float32))
            xb = IL.lin_to_srgb_t(IL.srgb_to_lin_t(xb) * k.to(dev).view(-1, 1, 1, 1))
        return xb, yb, m.contiguous()

    def batch(idx, aug):
        return to_dev(*load_u8(idx), aug)

    # background thread prefetching uint8 batches (overlaps disk/memcpy with the GPU step)
    import queue
    import threading
    q = queue.Queue(maxsize=4)

    def producer():
        prng = np.random.default_rng(1)
        while True:
            q.put(load_u8(prng.choice(tr_idx, args.batch, replace=False)))

    threading.Thread(target=producer, daemon=True).start()

    def forward(xh):
        """xh: half-res sRGB batch -> corrected half-res sRGB batch."""
        a, g = net(IL.deglare_features(xh))            # 1/8 resolution envelope features -> fields
        a = F.interpolate(a, size=xh.shape[-2:], mode='bilinear', align_corners=False)
        g = F.interpolate(g, size=xh.shape[-2:], mode='bilinear', align_corners=False)
        lin = IL.srgb_to_lin_t(xh)
        return IL.lin_to_srgb_t((lin - a) * g)

    def text_mask(yb, m):
        """Text pixels of the reference: deviation from the local (9x9 half-res px) mean > 0.06.
        They are a few % of the screen, so a plain L1 is dominated by the background: a model can
        fix the background level with a gain and dim the text without paying much for it."""
        t = (torch.abs(yb - F.avg_pool2d(yb, 9, 1, 4, count_include_pad=False)).amax(1, keepdim=True) > 0.06).float()
        return F.max_pool2d(t, 3, 1, 1) * m

    def loss_fn(out, yb, m):
        wgt = m * (1 + args.text_weight * text_mask(yb, m)) if args.text_weight > 0 else m
        l1 = (torch.abs(out - yb) * wgt).sum() / (wgt.sum() * 3)
        # gradient term: keeps text contrast (the background dominates the plain L1)
        gx = lambda z: z[..., :, 1:] - z[..., :, :-1]
        gy = lambda z: z[..., 1:, :] - z[..., :-1, :]
        lg = ((torch.abs(gx(out) - gx(yb)) * m[..., :, 1:]).sum() + (torch.abs(gy(out) - gy(yb)) * m[..., 1:, :]).sum()) \
            / (m.sum() * 6)
        return l1 + lg

    def validate():
        """Mean gray PSNR over the validation screens, and the PSNR on their text pixels only.
        Checkpoints are selected on the mean of both when --text-weight > 0, else on PSNR."""
        net.eval()
        ps, pt = [], []
        with torch.no_grad():
            for s in range(0, len(val_idx), 4):
                xb, yb, m = batch(val_idx[s:s + 4], False)
                out = forward(xb)
                tm = text_mask(yb, m)
                g = lambda z: (z * torch.tensor([0.299, 0.587, 0.114], device=dev)[None, :, None, None]).sum(1)
                for k in range(out.shape[0]):
                    h = int(m[k, 0].sum(0).max().item())
                    se = (g(out[k:k + 1]) - g(yb[k:k + 1]))[:, :h] ** 2
                    ps.append(10 * np.log10(1 / max(se.mean().item(), 1e-10)))
                    tk = tm[k:k + 1, 0, :h]
                    pt.append(10 * np.log10(1 / max((se * tk).sum().item() / max(tk.sum().item(), 1), 1e-10)))
        net.train()
        return float(np.mean(ps)), float(np.mean(pt))

    # baseline: identity (no correction) PSNR on the validation ids
    with torch.no_grad():
        ps = []
        for i in val_idx:
            h = hs[i]
            a = cv2.cvtColor(np.asarray(X[i, :h]), cv2.COLOR_RGB2GRAY).astype(np.float64)
            b = cv2.cvtColor(np.asarray(Y[i, :h]), cv2.COLOR_RGB2GRAY).astype(np.float64)
            ps.append(10 * np.log10(255 ** 2 / np.mean((a - b) ** 2)))
    print(f'val PSNR identity {np.mean(ps):.2f} dB', flush=True)

    t0 = time.time()
    budget = args.minutes * 60
    step, best, hist = 0, -1.0, []
    while time.time() - t0 < budget and not (args.max_steps and step >= args.max_steps):
        xb, yb, m = to_dev(*q.get(), True)
        # cosine learning-rate decay over the wall-clock budget
        frac = (time.time() - t0) / budget
        for gq in opt.param_groups:
            gq['lr'] = args.lr * (0.05 + 0.95 * 0.5 * (1 + np.cos(np.pi * min(frac, 1.0))))
        loss = loss_fn(forward(xb), yb, m)
        opt.zero_grad()
        loss.backward()
        opt.step()
        hist.append(loss.item())
        step += 1
        if step % (200 if not args.max_steps else 20) == 0:
            v, vt = validate()
            sel = (v + vt) / 2 if args.text_weight > 0 else v
            msg = f'step {step} {time.time() - t0:.0f}s loss {np.mean(hist[-200:]):.4f} val PSNR {v:.2f} text PSNR {vt:.2f}'
            if sel > best:
                best = sel
                torch.save({'state': net.state_dict(), 'width': args.width, 'version': args.version, 'val_psnr': v,
                            'val_text_psnr': vt, 'text_weight': args.text_weight, 'step': step}, args.out)
                msg += ' *'
            print(msg, flush=True)
    v, vt = validate()
    sel = (v + vt) / 2 if args.text_weight > 0 else v
    if sel > best:
        torch.save({'state': net.state_dict(), 'width': args.width, 'version': args.version, 'val_psnr': v,
                    'val_text_psnr': vt, 'text_weight': args.text_weight, 'step': step}, args.out)
        best = sel
    print(f'done: {step} steps, {time.time() - t0:.0f}s, best selection score {best:.2f} -> {args.out}', flush=True)


if __name__ == '__main__':
    main()
