"""Text sources for rendered screen pages.

All text comes from the Python standard library (docstrings + source code,
PSF license) or is generated (tables/logs), so ground truth is exact and
licence-clean. Train and test splits use disjoint module lists so that the
learned models never see test text.
"""
import importlib
import inspect
import random
import re

TRAIN_MODULES = [
    'collections', 'json', 'os', 'pathlib', 'string', 'textwrap', 'itertools', 'functools',
    'argparse', 'logging', 'csv', 'random', 'statistics', 'heapq', 'bisect', 'shutil',
    'tempfile', 'glob', 'fnmatch', 'configparser', 'contextlib', 'enum', 'gettext', 'gzip',
]
TEST_MODULES = [
    'datetime', 'calendar', 'email.message', 'http.client', 'urllib.parse', 'sqlite3', 'zipfile',
    'tarfile', 'threading', 'queue', 'subprocess', 'socket', 'unittest', 'difflib', 'decimal',
    'fractions', 'base64', 'hashlib', 'copy', 'pprint', 'tokenize', 'shlex', 'smtplib', 'uuid',
]

_ascii = re.compile(r'[^\x20-\x7e]')
_cache = {}


def _clean(s):
    s = s.replace('’', "'").replace('‘', "'").replace('“', '"').replace('”', '"')
    s = s.replace('—', '-').replace('–', '-').replace('\t', '    ')
    return _ascii.sub('', s)


def _load(split):
    if split in _cache:
        return _cache[split]
    mods = TRAIN_MODULES if split == 'train' else TEST_MODULES
    paras, code = [], []
    for name in mods:
        try:
            mod = importlib.import_module(name)
        except Exception:
            continue
        docs = [inspect.getdoc(mod) or '']
        for _, obj in inspect.getmembers(mod):
            if (inspect.isfunction(obj) or inspect.isclass(obj)) and getattr(obj, '__module__', '') == mod.__name__:
                docs.append(inspect.getdoc(obj) or '')
        for d in docs:
            for p in re.split(r'\n\s*\n', d):
                p = ' '.join(_clean(p).split())
                # keep prose-like paragraphs, drop doctest/signature fragments
                if len(p) > 60 and '>>>' not in p and sum(c.isalpha() for c in p) / len(p) > 0.7:
                    paras.append(p)
        try:
            src = inspect.getsource(mod)
        except Exception:
            src = ''
        lines = [_clean(l.rstrip()) for l in src.splitlines()]
        code.append([l for l in lines if len(l) < 110])
    _cache[split] = (paras, code)
    return paras, code


def prose(rng, split, n_paras):
    paras, _ = _load(split)
    i = rng.randrange(len(paras))
    return [paras[(i + k) % len(paras)] for k in range(n_paras)]


def code_block(rng, split, n_lines):
    _, code = _load(split)
    src = code[rng.randrange(len(code))]
    while len(src) < n_lines + 20:
        src = code[rng.randrange(len(code))]
    # start at a def/class line when possible so the block reads like real code
    starts = [k for k, l in enumerate(src) if l.lstrip().startswith(('def ', 'class ')) and k + n_lines <= len(src)]
    starts = starts or [rng.randrange(len(src) - n_lines)]
    s = rng.choice(starts)
    block = src[s:s + n_lines]
    while len(block) < n_lines:
        block.append('')
    return block


_words = ['alpha', 'beta', 'gamma', 'delta', 'server', 'client', 'cache', 'queue', 'worker', 'ingest',
          'export', 'report', 'invoice', 'order', 'refund', 'user', 'session', 'token', 'upload', 'backup']


def table_rows(rng, n_rows):
    head = 'DATE        ID          ITEM            QTY     AMOUNT    STATUS'
    rows = [head]
    for _ in range(n_rows):
        d = f'2026-{rng.randint(1, 12):02d}-{rng.randint(1, 28):02d}'
        i = f'{rng.choice(["INV", "ORD", "TX", "PO"])}-{rng.randint(10000, 99999)}'
        it = f'{rng.choice(_words).capitalize()} {rng.choice("ABCDEFGH")}{rng.randint(1, 9)}'
        q = rng.randint(1, 250)
        a = f'${rng.randint(1, 9999)}.{rng.randint(0, 99):02d}'
        st = rng.choice(['paid', 'open', 'void', 'late', 'sent'])
        rows.append(f'{d:<12}{i:<12}{it:<16}{q:<8}{a:<10}{st}')
    return rows


def log_lines(rng, n_lines):
    lv = ['INFO', 'WARN', 'DEBUG', 'ERROR']
    out = []
    for _ in range(n_lines):
        t = f'{rng.randint(0, 23):02d}:{rng.randint(0, 59):02d}:{rng.randint(0, 59):02d}'
        msg = ' '.join(rng.choice(_words) for _ in range(rng.randint(2, 5)))
        out.append(f'{t} {rng.choice(lv)} [{rng.choice(_words)}] {msg} id={rng.randint(100, 99999)} '
                   f'took {rng.randint(1, 900)}ms')
    return out
