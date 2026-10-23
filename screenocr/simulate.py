"""Physically-motivated simulator of a smartphone photo of a monitor.

Pipeline (all in linear light until the ISP stage):
  screen content (sRGB) -> display emission (backlight non-uniformity, LCD black level,
  viewing-angle contrast loss) + additive reflection layer on the glass (window / lamp /
  ceiling light / haze with photographer silhouette) -> perspective projection of the
  screen + bezel into a camera with a procedural background -> lens PSF (defocus / camera
  shake / gaussian) -> auto exposure, clipping, Poisson-Gaussian noise -> ISP (white balance
  error, gamma, sharpening, JPEG).

Every stage is driven by an explicit parameter dict so that paired "clean" versions can be
produced by switching single stages off.
"""
import math

import cv2
import numpy as np
from scipy.signal import oaconvolve

# ---------------------------------------------------------------- colour helpers


def srgb_to_lin(x):
    x = np.asarray(x, np.float32) / 255.0
    return np.where(x <= 0.04045, x / 12.92, ((x + 0.055) / 1.055) ** 2.4).astype(np.float32)


def lin_to_srgb(y):
    y = np.clip(y, 0, 1)
    s = np.where(y <= 0.0031308, 12.92 * y, 1.055 * np.power(y, 1 / 2.4) - 0.055)
    return np.clip(s * 255 + 0.5, 0, 255).astype(np.uint8)


def _smooth_noise(rng, h, w, cells):
    g = rng.standard_normal((cells[1], cells[0])).astype(np.float32)
    return cv2.resize(g, (w, h), interpolation=cv2.INTER_CUBIC)


# ---------------------------------------------------------------- PSFs


def disk_psf(radius):
    r = max(radius, 0.5)
    n = int(math.ceil(r)) * 2 + 3
    ss = 8
    yy, xx = np.mgrid[0:n * ss, 0:n * ss]
    c = (n * ss - 1) / 2
    k = ((xx - c) ** 2 + (yy - c) ** 2 <= (r * ss) ** 2).astype(np.float32)
    k = cv2.resize(k, (n, n), interpolation=cv2.INTER_AREA)
    return k / k.sum()


def gaussian_psf(sigma):
    n = int(math.ceil(3 * sigma)) * 2 + 1
    g = cv2.getGaussianKernel(n, sigma)
    k = (g @ g.T).astype(np.float32)
    return k / k.sum()


def motion_psf(rng, length, linear=False, angle=None):
    """Camera-shake kernel: random walk with inertia (Boracchi & Foi style) or a linear streak."""
    n = int(math.ceil(length)) + 5
    n += (n + 1) % 2
    k = np.zeros((n * 4, n * 4), np.float32)
    steps = 400
    if linear:
        a = rng.uniform(0, math.pi) if angle is None else angle
        t = np.linspace(-0.5, 0.5, steps) * length
        pts = np.stack([t * math.cos(a), t * math.sin(a)], 1)
    else:
        v = rng.standard_normal(2)
        v /= np.linalg.norm(v)
        p = np.zeros(2)
        pts = []
        for _ in range(steps):
            v = 0.9 * v + 0.35 * rng.standard_normal(2)
            v /= np.linalg.norm(v) + 1e-9
            p = p + v
            pts.append(p.copy())
        pts = np.array(pts)
        pts -= pts.mean(0)
        span = np.linalg.norm(pts.max(0) - pts.min(0)) + 1e-9
        pts *= length / span
    for x, y in pts * 4 + n * 2:
        xi, yi = int(x), int(y)
        if 0 <= xi < n * 4 - 1 and 0 <= yi < n * 4 - 1:
            fx, fy = x - xi, y - yi
            k[yi, xi] += (1 - fx) * (1 - fy)
            k[yi, xi + 1] += fx * (1 - fy)
            k[yi + 1, xi] += (1 - fx) * fy
            k[yi + 1, xi + 1] += fx * fy
    k = cv2.resize(k, (n, n), interpolation=cv2.INTER_AREA)
    return k / k.sum()


def make_psf(rng, blur):
    kind = blur.get('kind', 'none')
    if kind == 'defocus':
        k = disk_psf(blur['size'])
    elif kind == 'motion':
        k = motion_psf(rng, blur['size'], linear=blur.get('linear', False), angle=blur.get('angle'))
    elif kind == 'gauss':
        k = gaussian_psf(blur['size'])
    else:
        k = np.ones((1, 1), np.float32)
    lens = blur.get('lens_sigma', 0.6)
    if lens > 0:
        k = cv2.filter2D(np.pad(k, 3), -1, gaussian_psf(lens), borderType=cv2.BORDER_CONSTANT)
    return (k / k.sum()).astype(np.float32)


# ---------------------------------------------------------------- display + reflections


def _fresnel_boost(theta):
    return 1.0 + 1.5 * math.sin(theta) ** 2


def display_emission(s_lin, p, theta):
    h, w = s_lin.shape[:2]
    bl = p.get('black_level', 0.004)
    # LCD contrast collapses and black level rises with viewing angle
    bl = bl + p.get('angle_black', 0.03) * math.sin(theta) ** 2
    gam = 1.0 + p.get('angle_gamma', 0.25) * math.sin(theta) ** 2
    e = bl + (1 - bl) * np.power(s_lin, gam)
    bk = p.get('backlight', {})
    s = bk.get('strength', 0.0)
    if s > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        cx, cy = w * bk.get('cx', 0.5), h * bk.get('cy', 0.5)
        r2 = ((xx - cx) / (w / 2)) ** 2 + ((yy - cy) / (h / 2)) ** 2
        field = 1 - s * np.clip(r2 / 2, 0, 1)
        e = e * field[..., None]
        glow = bk.get('glow', 0.0)
        if glow > 0:  # IPS glow / edge LED bleed, visible on dark content
            d = np.minimum(np.minimum(xx, w - xx), np.minimum(yy, h - yy)) / (0.08 * w)
            e = e + glow * np.exp(-d)[..., None] * np.array([1.0, 0.95, 0.85], np.float32)
    return e.astype(np.float32)


def reflection_layer(rng, h, w, refl, theta):
    """Additive radiance reflected by the screen glass, in screen coordinates."""
    kind = refl.get('kind', 'none')
    out = np.zeros((h, w, 3), np.float32)
    if kind == 'none':
        return out
    kinds = ['window', 'lamp', 'ceiling'] if kind == 'mixed' else [kind]
    strength = refl.get('strength', 0.5) * _fresnel_boost(theta)
    sharp_sigma = refl.get('blur', 25.0)  # reflections are out of focus when focusing on the screen
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    for k in kinds:
        layer = np.zeros((h, w), np.float32)
        if k == 'window':
            for _ in range(rng.integers(1, 3)):
                ww, wh = rng.uniform(0.2, 0.5) * w, rng.uniform(0.3, 0.8) * h
                x0, y0 = rng.uniform(-0.1, 0.9) * w, rng.uniform(-0.2, 0.6) * h
                m = ((xx > x0) & (xx < x0 + ww) & (yy > y0) & (yy < y0 + wh)).astype(np.float32)
                # mullions
                nb = rng.integers(1, 4)
                for b in range(1, nb + 1):
                    bx = x0 + ww * b / (nb + 1)
                    m[(np.abs(xx - bx) < 0.012 * w) & (m > 0)] = 0.15
                m *= 0.6 + 0.4 * (1 + _smooth_noise(rng, h, w, (4, 3)) * 0.3)
                layer = np.maximum(layer, m)
            tint = np.array([0.92, 0.97, 1.05], np.float32)
        elif k == 'lamp':
            cx, cy = rng.uniform(0.1, 0.9) * w, rng.uniform(0.1, 0.9) * h
            sx, sy = rng.uniform(0.03, 0.12) * w, rng.uniform(0.03, 0.12) * w
            layer = np.exp(-(((xx - cx) / sx) ** 2 + ((yy - cy) / sy) ** 2) / 2) * rng.uniform(2.0, 5.0)
            layer += 0.15 * np.exp(-(((xx - cx) / (4 * sx)) ** 2 + ((yy - cy) / (4 * sy)) ** 2) / 2)
            tint = np.array([1.05, 0.9, 0.7], np.float32)
        else:  # ceiling fluorescent tubes
            ang = rng.uniform(-0.4, 0.4)
            for _ in range(rng.integers(1, 3)):
                c = rng.uniform(0.0, 0.7) * h
                d = (yy - c) * math.cos(ang) - (xx - w / 2) * math.sin(ang)
                half = rng.uniform(0.015, 0.04) * h
                along = (xx - w / 2) * math.cos(ang)
                ln = rng.uniform(0.3, 0.8) * w
                layer = np.maximum(layer, ((np.abs(d) < half) & (np.abs(along - rng.uniform(-0.3, 0.3) * w) < ln / 2))
                                   .astype(np.float32) * rng.uniform(1.5, 3.0))
            tint = np.array([0.98, 1.0, 1.02], np.float32)
        sig = sharp_sigma * (0.5 if k == 'lamp' else 1.0)
        layer = cv2.GaussianBlur(layer, (0, 0), max(sig, 0.5))
        out += layer[..., None] * tint
    haze = refl.get('haze', 0.0)
    if haze > 0:
        hz = haze * (1 + 0.3 * _smooth_noise(rng, h, w, (3, 2)))
        if refl.get('silhouette', True):  # the photographer blocks part of the room light
            cx, cy = rng.uniform(0.35, 0.65) * w, rng.uniform(0.55, 0.8) * h
            body = (((xx - cx) / (0.18 * w)) ** 2 + ((yy - cy - 0.35 * h) / (0.35 * h)) ** 2 < 1)
            head = (((xx - cx) / (0.07 * w)) ** 2 + ((yy - cy + 0.05 * h) / (0.1 * h)) ** 2 < 1)
            sil = cv2.GaussianBlur((body | head).astype(np.float32), (0, 0), 0.03 * w)
            hz = hz * (1 - 0.8 * sil)
        out += np.clip(hz, 0, None)[..., None]
    return out * strength


# ---------------------------------------------------------------- geometry


def _rot(yaw, pitch, roll):
    cy, sy = math.cos(yaw), math.sin(yaw)
    cp, sp = math.cos(pitch), math.sin(pitch)
    cr, sr = math.cos(roll), math.sin(roll)
    ry = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    rx = np.array([[1, 0, 0], [0, cp, -sp], [0, sp, cp]])
    rz = np.array([[cr, -sr, 0], [sr, cr, 0], [0, 0, 1]])
    return rz @ rx @ ry


def screen_homography(p, ws, hs):
    """Homography mapping screen pixel coords -> camera pixel coords, plus viewing angle."""
    cw, ch = p['cam_w'], p['cam_h']
    f = cw / 2 / math.tan(math.radians(p.get('hfov', 66)) / 2)
    R = _rot(*(math.radians(p.get(k, 0)) for k in ('yaw', 'pitch', 'roll')))
    aspect = hs / ws
    D = f / (p.get('fill', 0.8) * cw)
    dx, dy = p.get('offset', (0.0, 0.0))
    t = np.array([dx * D * cw / f, dy * D * ch / f, D])
    corners_s = np.array([[0, 0], [ws, 0], [ws, hs], [0, hs]], np.float64)
    world = np.c_[(corners_s[:, 0] / ws - 0.5), (corners_s[:, 1] / ws - aspect / 2), np.zeros(4)]
    cam = world @ R.T + t
    uv = np.c_[f * cam[:, 0] / cam[:, 2] + cw / 2, f * cam[:, 1] / cam[:, 2] + ch / 2]
    H = cv2.getPerspectiveTransform(corners_s.astype(np.float32), uv.astype(np.float32))
    normal = R @ np.array([0, 0, -1.0])
    view = -t / np.linalg.norm(t)
    theta = math.acos(np.clip(abs(normal @ view), 0, 1))
    return H, uv, theta, f


def background(rng, cw, ch, p):
    base = np.array(p.get('bg_color', rng.choice([[0.35, 0.3, 0.25], [0.25, 0.25, 0.27], [0.45, 0.42, 0.38],
                                                   [0.15, 0.12, 0.1]])), np.float32)
    img = np.ones((ch, cw, 3), np.float32) * base
    img *= (1 + 0.25 * _smooth_noise(rng, ch, cw, (6, 4)))[..., None]
    img *= (1 + 0.06 * _smooth_noise(rng, ch, cw, (80, 60)))[..., None]
    for _ in range(rng.integers(0, 5)):  # objects / paper sheets: distractor rectangles and edges
        x0, y0 = rng.uniform(-0.2, 1.0) * cw, rng.uniform(-0.2, 1.0) * ch
        w, h = rng.uniform(0.05, 0.4) * cw, rng.uniform(0.05, 0.4) * ch
        pts = np.array([[x0, y0], [x0 + w, y0 + rng.uniform(-0.05, 0.05) * h], [x0 + w, y0 + h], [x0, y0 + h]])
        m = np.zeros((ch, cw), np.uint8)
        cv2.fillConvexPoly(m, pts.astype(np.int32), 1)
        col = rng.uniform(0.05, 0.9, 3).astype(np.float32) if rng.random() < 0.7 else np.full(3, 0.85, np.float32)
        img[m > 0] = col
    return img * p.get('ambient', 0.25)


# ---------------------------------------------------------------- main entry


def simulate(screen_srgb, p, seed, disable=()):
    """Render a camera photo of `screen_srgb` under parameters `p`.

    disable: subset of {'blur', 'noise', 'jpeg', 'reflection', 'backlight', 'isp'} to produce
    paired clean versions (geometry and all other randomness are unchanged).
    Returns (photo_uint8, meta) with meta['corners'] = TL,TR,BR,BL of the active area.
    """
    hs, ws = screen_srgb.shape[:2]
    cw, ch = p['cam_w'], p['cam_h']
    rng_geo = np.random.default_rng(seed)
    rng_ref = np.random.default_rng(seed + 1)
    rng_psf = np.random.default_rng(seed + 2)
    rng_noise = np.random.default_rng(seed + 3)

    H, corners, theta, f = screen_homography(p, ws, hs)
    s_lin = srgb_to_lin(screen_srgb)
    pd = dict(p)
    if 'backlight' in disable:
        pd['backlight'] = {}
    emission = display_emission(s_lin, pd, theta)

    # canvas = active area + bezel, in screen pixel units
    P = int(p.get('bezel', 40))
    bezel_alb = p.get('bezel_albedo', 0.04)
    amb = p.get('ambient', 0.25)
    canvas = np.full((hs + 2 * P, ws + 2 * P, 3), bezel_alb * amb, np.float32)
    canvas[P:P + hs, P:P + ws] = emission
    if 'reflection' not in disable:
        canvas += reflection_layer(rng_ref, hs + 2 * P, ws + 2 * P, p.get('reflection', {}), theta)
    canvas = cv2.GaussianBlur(canvas, (0, 0), 0.5)  # anti-alias before resampling

    T = np.array([[1, 0, -P], [0, 1, -P], [0, 0, 1]], np.float64)
    Hc = H @ T
    warped = cv2.warpPerspective(canvas, Hc, (cw, ch), flags=cv2.INTER_LINEAR, borderValue=0)
    mask = cv2.warpPerspective(np.ones(canvas.shape[:2], np.float32), Hc, (cw, ch), flags=cv2.INTER_LINEAR)
    bg = background(rng_geo, cw, ch, p)
    img = bg * (1 - mask[..., None]) + warped * mask[..., None]

    psf = make_psf(rng_psf, p.get('blur', {}) if 'blur' not in disable else {'lens_sigma': p.get('blur', {}).get('lens_sigma', 0.6)})
    if psf.size > 1:
        pad = psf.shape[0]
        img = oaconvolve(np.pad(img, ((pad, pad), (pad, pad), (0, 0)), mode='edge'), psf[..., None], mode='same',
                         axes=(0, 1))[pad:-pad, pad:-pad]

    # auto exposure metered on the screen area, then EV bias. The meter is the larger of a highlight
    # percentile and 3x the mean: bright pages are effectively average-metered (mean -> ~0.28 linear,
    # so white renders mid-gray as in real "gray paper/snow" phone shots), dark pages are exposed for
    # their text highlights without lifting the background more than ~3x.
    scr = cv2.warpPerspective(np.ones((hs, ws), np.float32), H, (cw, ch)) > 0.5
    lum = img[..., 1][scr] if scr.any() else img[..., 1].ravel()
    meter = max(np.percentile(lum, p.get('ae_pct', 99.5)), 3 * lum.mean(), 1e-4)
    gain = p.get('ae_target', 0.85) / meter * 2 ** p.get('ev', 0.0)
    img = img * gain
    if 'isp' not in disable:
        img = img * np.array(p.get('wb', (1.0, 1.0, 1.0)), np.float32)
    if 'noise' not in disable:
        a, b = p.get('noise', (4e-4, 4e-6))
        img = img + rng_noise.standard_normal(img.shape).astype(np.float32) * np.sqrt(np.clip(a * img + b, 0, None))
    out = lin_to_srgb(img)
    if 'isp' not in disable and p.get('sharpen', 0) > 0:
        o = out.astype(np.float32)
        out = np.clip(o + p['sharpen'] * (o - cv2.GaussianBlur(o, (0, 0), 1.2)), 0, 255).astype(np.uint8)
    if 'jpeg' not in disable and p.get('jpeg', 0):
        ok, buf = cv2.imencode('.jpg', out[..., ::-1], [cv2.IMWRITE_JPEG_QUALITY, int(p['jpeg'])])
        out = cv2.imdecode(buf, cv2.IMREAD_COLOR)[..., ::-1]
    meta = {'corners': corners.tolist(), 'H': H.tolist(), 'theta_deg': math.degrees(theta), 'focal_px': f,
            'screen_size': [ws, hs], 'gain': float(gain)}
    return np.ascontiguousarray(out), meta, psf


def rectify(photo, corners, out_w, out_h=None, aspect=None, flags=cv2.INTER_CUBIC):
    """Warp the quadrilateral `corners` (TL,TR,BR,BL) of `photo` to an out_w x out_h rectangle."""
    if out_h is None:
        out_h = int(round(out_w / aspect))
    dst = np.array([[0, 0], [out_w, 0], [out_w, out_h], [0, out_h]], np.float32)
    M = cv2.getPerspectiveTransform(np.asarray(corners, np.float32), dst)
    return cv2.warpPerspective(photo, M, (out_w, out_h), flags=flags, borderMode=cv2.BORDER_REPLICATE)
