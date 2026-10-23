"""Render synthetic screen content (what the monitor displays) with exact text ground truth."""
import random
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from . import corpus

FONT_DIR = '/System/Library/Fonts/'
FONTS = {
    'sans': ['Supplemental/Arial.ttf', 'Helvetica.ttc', 'Supplemental/Verdana.ttf',
             'Supplemental/Tahoma.ttf', 'Supplemental/Trebuchet MS.ttf'],
    'serif': ['Supplemental/Georgia.ttf', 'Supplemental/Times New Roman.ttf'],
    'mono': ['Menlo.ttc', 'Monaco.ttf', 'Supplemental/Courier New.ttf', 'Supplemental/Andale Mono.ttf'],
}
# a few fonts are held out from training so the learned models are tested on unseen typefaces
TRAIN_ONLY = {'Supplemental/Trebuchet MS.ttf', 'Supplemental/Andale Mono.ttf', 'Supplemental/Times New Roman.ttf'}
TEST_ONLY = {'Supplemental/Verdana.ttf', 'Monaco.ttf', 'Supplemental/Tahoma.ttf'}

RESOLUTIONS = [(1440, 900), (1600, 900), (1500, 1000)]  # 16:10, 16:9, 3:2

THEMES = ['doc_light', 'web_light', 'code_dark', 'code_light', 'terminal', 'slide', 'sheet']

KEYWORDS = set('def class return if elif else for while in not and or import from as with try except '
               'finally raise yield lambda None True False pass break continue global is del assert'.split())


def _font(rng, family, split, size):
    pool = [f for f in FONTS[family] if not (split == 'train' and f in TEST_ONLY)
            and not (split == 'test' and f in TRAIN_ONLY)]
    path = rng.choice(pool)
    return ImageFont.truetype(FONT_DIR + path, size), path


def _wrap(draw, text, font, width):
    words, lines, cur = text.split(), [], ''
    for w in words:
        nxt = (cur + ' ' + w).strip()
        if draw.textlength(nxt, font=font) <= width or not cur:
            cur = nxt
        else:
            lines.append(cur)
            cur = w
    if cur:
        lines.append(cur)
    return lines


def _fit(draw, text, font, width):
    while text and draw.textlength(text, font=font) > width:
        text = text[:-1]
    return text.rstrip()


def _jitter(rng, c, d=12):
    # brightness jitter shared by all channels (+ tiny chroma) to avoid colour casts on dark themes
    b = rng.randint(-d, d)
    return tuple(int(np.clip(v + b + rng.randint(-2, 2), 0, 255)) for v in c)


class _Page:
    def __init__(self, w, h, bg):
        self.img = Image.new('RGB', (w, h), bg)
        self.draw = ImageDraw.Draw(self.img)
        self.lines = []

    def text(self, xy, s, font, fill, record=True):
        if not s.strip():
            return
        self.draw.text(xy, s, font=font, fill=fill)
        if record:
            self.lines.append({'text': s, 'bbox': list(self.draw.textbbox(xy, s, font=font))})

    def pieces(self, xy, pieces, font):
        """Draw a line made of differently coloured pieces; record it as one text line."""
        x, y = xy
        full = ''.join(p for p, _ in pieces)
        if not full.strip():
            return
        for s, col in pieces:
            self.draw.text((x, y), s, font=font, fill=col)
            x += self.draw.textlength(s, font=font)
        self.lines.append({'text': full, 'bbox': list(self.draw.textbbox(xy, full, font=font))})


def _chrome(rng, pg, w, bar_col):
    """Window title bar without text (traffic-light buttons only)."""
    h = rng.randint(26, 40)
    pg.draw.rectangle([0, 0, w, h], fill=bar_col)
    for k, c in enumerate([(255, 95, 86), (255, 189, 46), (39, 201, 63)]):
        cx = 18 + 22 * k
        pg.draw.ellipse([cx - 6, h // 2 - 6, cx + 6, h // 2 + 6], fill=c)
    return h


def _code_pieces(line, fg, kw, st, cm):
    if line.lstrip().startswith('#'):
        return [(line, cm)]
    out = []
    for tok in re.split(r'(\s+|"[^"]*"|\'[^\']*\'|\w+)', line):
        if not tok:
            continue
        if tok in KEYWORDS:
            out.append((tok, kw))
        elif tok[:1] in '"\'':
            out.append((tok, st))
        else:
            out.append((tok, fg))
    return out


def render_page(seed, split='test', theme=None, res=None):
    rng = random.Random(seed)
    theme = theme or rng.choice(THEMES)
    w, h = res or rng.choice(RESOLUTIONS)
    meta = {'theme': theme, 'res': [w, h], 'seed': seed, 'split': split}

    if theme in ('doc_light', 'web_light', 'slide'):
        if theme == 'slide':
            size = rng.randint(30, 44)
            fam = rng.choice(['sans', 'serif'])
        else:
            size = rng.randint(14, 22)
            fam = rng.choice(['sans', 'serif'] if theme == 'doc_light' else ['sans'])
        font, fpath = _font(rng, fam, split, size)
        tfont = ImageFont.truetype(FONT_DIR + fpath, int(size * 1.45))
        if theme == 'doc_light':
            bg, fg = _jitter(rng, (255, 255, 255), 6), rng.choice([(20, 20, 20), (45, 45, 45), (70, 70, 80)])
            pg = _Page(w, h, bg)
            top = _chrome(rng, pg, w, _jitter(rng, (225, 225, 228), 8))
        elif theme == 'web_light':
            bg, fg = _jitter(rng, (246, 247, 249), 6), _jitter(rng, (40, 44, 52), 15)
            pg = _Page(w, h, bg)
            top = _chrome(rng, pg, w, _jitter(rng, (232, 232, 236), 8))
            band = rng.randint(50, 80)
            pg.draw.rectangle([0, top, w, top + band], fill=_jitter(rng, rng.choice([(36, 99, 235), (17, 94, 89), (88, 28, 135)]), 20))
            top += band
        else:
            dark = rng.random() < 0.6
            bg = _jitter(rng, (22, 35, 70), 20) if dark else _jitter(rng, (250, 250, 250), 5)
            fg = (240, 240, 240) if dark else (30, 30, 40)
            pg = _Page(w, h, bg)
            top = 0
        margin = rng.randint(50, 140) if theme != 'slide' else rng.randint(70, 140)
        lh = int(size * rng.uniform(1.35, 1.6))
        y = top + rng.randint(25, 60)
        paras = corpus.prose(rng, split, 12)
        title = _fit(pg.draw, ' '.join(paras[0].split()[:rng.randint(3, 7)]).rstrip('.,;:'), tfont, w - 2 * margin)
        pg.text((margin, y), title, tfont, fg)
        y += int(lh * 1.9)
        for p in paras[1:]:
            if theme == 'slide':
                sent = p.split('. ')[0]
                lines = _wrap(pg.draw, sent, font, w - 2 * margin - 40)[:2]
                if y + lh * len(lines) > h - 40:
                    break
                pg.draw.ellipse([margin, y + lh // 2 - 6, margin + 12, y + lh // 2 + 6], fill=fg)
                for ln in lines:
                    pg.text((margin + 40, y), ln, font, fg)
                    y += lh
                y += lh // 2
                continue
            for ln in _wrap(pg.draw, p, font, w - 2 * margin):
                if y + lh > h - 30:
                    break
                pg.text((margin, y), ln, font, fg)
                y += lh
            y += lh // 2
            if y + lh > h - 30:
                break

    elif theme in ('code_dark', 'code_light', 'terminal'):
        size = rng.randint(13, 20)
        font, fpath = _font(rng, 'mono', split, size)
        lh = int(size * rng.uniform(1.3, 1.55))
        if theme == 'code_dark':
            bg, fg, ln_col = _jitter(rng, (30, 30, 30), 8), (212, 212, 212), (110, 118, 129)
            kw, st, cm = (86, 156, 214), (206, 145, 120), (106, 153, 85)
            bar = _jitter(rng, (50, 50, 52), 6)
        elif theme == 'code_light':
            bg, fg, ln_col = _jitter(rng, (255, 255, 255), 4), (36, 41, 46), (150, 150, 160)
            kw, st, cm = (0, 92, 197), (163, 21, 21), (0, 128, 0)
            bar = _jitter(rng, (236, 236, 236), 6)
        else:
            bg = _jitter(rng, (12, 12, 12), 6)
            fg = rng.choice([(204, 204, 204), (80, 250, 123), (240, 240, 240)])
            ln_col = kw = st = cm = fg
            bar = _jitter(rng, (40, 40, 40), 6)
        pg = _Page(w, h, bg)
        top = _chrome(rng, pg, w, bar)
        x0 = rng.randint(16, 40)
        y = top + rng.randint(12, 30)
        n = (h - y - 10) // lh
        if theme == 'terminal':
            lines = ['user@devbox:~/app$ tail -n 40 logs/server.log'] + corpus.log_lines(rng, n - 1)
            for ln in lines:
                pg.text((x0, y), _fit(pg.draw, ln, font, w - x0 - 16), font, fg)
                y += lh
        else:
            sidebar = rng.choice([0, 0, rng.randint(160, 260)])
            if sidebar:
                pg.draw.rectangle([0, top, sidebar, h], fill=_jitter(rng, bar, 6))
            # no line-number gutter: a separate number column breaks OCR reading order and would
            # confound page-level CER with layout analysis errors
            xc0 = sidebar + x0 + rng.randint(10, 30)
            for code in corpus.code_block(rng, split, n):
                code = _fit(pg.draw, code, font, w - xc0 - 16)
                if code.strip():
                    pg.pieces((xc0, y), _code_pieces(code, fg, kw, st, cm), font)
                y += lh

    else:  # sheet
        size = rng.randint(13, 18)
        font, fpath = _font(rng, 'mono', split, size)
        bg, fg = _jitter(rng, (255, 255, 255), 4), _jitter(rng, (30, 30, 30), 10)
        pg = _Page(w, h, bg)
        top = _chrome(rng, pg, w, _jitter(rng, (16, 124, 65), 15))
        lh = int(size * rng.uniform(1.7, 2.0))
        x0 = rng.randint(30, 80)
        y = top + 20
        n = (h - y - 10) // lh
        for k, row in enumerate(corpus.table_rows(rng, n - 1)):
            if k == 0:
                pg.draw.rectangle([0, y - 4, w, y + lh - 6], fill=_jitter(rng, (230, 236, 245), 6))
            elif k % 2 == 0:
                pg.draw.rectangle([0, y - 4, w, y + lh - 6], fill=_jitter(rng, (247, 247, 247), 3))
            pg.draw.line([0, y + lh - 6, w, y + lh - 6], fill=(215, 215, 215), width=1)
            pg.text((x0, y), _fit(pg.draw, row, font, w - x0 - 10), font, fg)
            y += lh

    meta['font'] = fpath
    meta['font_size'] = size
    meta['lines'] = pg.lines
    meta['text'] = '\n'.join(l['text'] for l in pg.lines)
    return np.asarray(pg.img), meta
