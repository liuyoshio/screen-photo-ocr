"""Fetch a ~0.6 GB subset of SmartDoc-QA (CC-BY-4.0) via HTTP range requests.

Subset: Samsung phone, category-1 (contemporary) documents D1-D10
  - all single-distortion images (S_*: lighting L1-L5, motion blur, defocus)
  - 40 multi-distortion images without blur (M_*: perspective angles a/b, lighting)
plus README.txt and the Ground_truth/ text transcriptions.

usage: python tools/fetch_smartdoc_subset.py data/smartdoc_qa
"""
import json, re, sys, os
from remotezip import RemoteZip

URL = 'https://zenodo.org/api/records/5293201/files/Dataset%20SmartDoc-QA.zip/content'
out = sys.argv[1]


def doc_id(name):
    return int(re.search(r'_D(\d+)_', name).group(1))


with RemoteZip(URL) as z:
    infos = [i for i in z.infolist() if '/Samsung_phone/Images/' in i.filename and i.filename.endswith('.jpg')]
    single = [i for i in infos if os.path.basename(i.filename).startswith('S_') and doc_id(i.filename) <= 10]
    multi = [i for i in infos if os.path.basename(i.filename).startswith('M_') and doc_id(i.filename) <= 10
             and '_Mb' not in i.filename and '_Ob' not in i.filename]
    multi = sorted(multi, key=lambda i: i.filename)[::max(1, len(multi) // 40)][:40]
    meta = [i for i in z.infolist() if not i.is_dir() and ('/Ground_truth/' in i.filename or i.filename.endswith('README.txt'))]
    todo = meta + single + multi
    print(f'{len(single)} single + {len(multi)} multi, {sum(i.file_size for i in todo)/1e6:.0f} MB', flush=True)
    for k, i in enumerate(todo):
        dst = os.path.join(out, 'Dataset SmartDoc-QA', *i.filename.split('/')[1:])
        if os.path.exists(dst) and os.path.getsize(dst) == i.file_size:
            continue
        z.extract(i, out)
        if k % 10 == 0:
            print(k, i.filename.split('/')[-1], flush=True)
print('done')
