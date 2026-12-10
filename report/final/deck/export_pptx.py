"""Minimal PPTX (stdlib only, no python-pptx): one full-bleed slide picture per slide + the speaker notes of each
slide's <aside>. Upload it to Google Drive to get a Google Slides copy (pictures, not editable text).
    python report/final/deck/export_pptx.py <dir with slide_NN.jpg> <out.pptx>"""
import html, json, os, re, sys, zipfile
ROOT = '/Users/yoshio/workspace/cse253'; D = os.path.join(ROOT, 'report/final/deck/project')
IMG, OUT = sys.argv[1], sys.argv[2]
order = json.load(open(os.path.join(D, 'deck.json')))['order']
notes = [html.unescape(re.search(r'<aside>(.*?)</aside>', open(os.path.join(D, 'slides', s + '.html')).read(), re.S).group(1).strip()) for s in order]
N = len(order); W, H = 12192000, 6858000
P = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
RT = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships/'
def rels(items):
    return '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">' + \
        ''.join(f'<Relationship Id="{i}" Type="{RT}{t}" Target="{g}"/>' for i, t, g in items) + '</Relationships>'
def esc(s): return s.replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;')
GRP = '<p:nvGrpSpPr><p:cNvPr id="1" name=""/><p:cNvGrpSpPr/><p:nvPr/></p:nvGrpSpPr><p:grpSpPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="0" cy="0"/><a:chOff x="0" y="0"/><a:chExt cx="0" cy="0"/></a:xfrm></p:grpSpPr>'
CLR = '<p:clrMap bg1="lt1" tx1="dk1" bg2="lt2" tx2="dk2" accent1="accent1" accent2="accent2" accent3="accent3" accent4="accent4" accent5="accent5" accent6="accent6" hlink="hlink" folHlink="folHlink"/>'
THEME = ('<?xml version="1.0" encoding="UTF-8" standalone="yes"?><a:theme xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" name="Deck"><a:themeElements>'
  '<a:clrScheme name="Deck"><a:dk1><a:srgbClr val="172131"/></a:dk1><a:lt1><a:srgbClr val="FFFFFF"/></a:lt1><a:dk2><a:srgbClr val="172131"/></a:dk2><a:lt2><a:srgbClr val="F7F6F2"/></a:lt2>'
  + ''.join(f'<a:accent{k}><a:srgbClr val="2F6FDE"/></a:accent{k}>' for k in range(1, 7)) +
  '<a:hlink><a:srgbClr val="2F6FDE"/></a:hlink><a:folHlink><a:srgbClr val="2F6FDE"/></a:folHlink></a:clrScheme>'
  '<a:fontScheme name="Deck"><a:majorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:majorFont><a:minorFont><a:latin typeface="Arial"/><a:ea typeface=""/><a:cs typeface=""/></a:minorFont></a:fontScheme>'
  '<a:fmtScheme name="Deck"><a:fillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3 + '</a:fillStyleLst>'
  '<a:lnStyleLst>' + '<a:ln w="9525"><a:solidFill><a:schemeClr val="phClr"/></a:solidFill></a:ln>' * 3 + '</a:lnStyleLst>'
  '<a:effectStyleLst>' + '<a:effectStyle><a:effectLst/></a:effectStyle>' * 3 + '</a:effectStyleLst>'
  '<a:bgFillStyleLst>' + '<a:solidFill><a:schemeClr val="phClr"/></a:solidFill>' * 3 + '</a:bgFillStyleLst></a:fmtScheme></a:themeElements></a:theme>')
z = zipfile.ZipFile(OUT, 'w', zipfile.ZIP_DEFLATED)
ct = ['<Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/><Default Extension="xml" ContentType="application/xml"/><Default Extension="jpg" ContentType="image/jpeg"/>',
      '<Override PartName="/ppt/presentation.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.presentation.main+xml"/>',
      '<Override PartName="/ppt/slideMasters/slideMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideMaster+xml"/>',
      '<Override PartName="/ppt/slideLayouts/slideLayout1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slideLayout+xml"/>',
      '<Override PartName="/ppt/notesMasters/notesMaster1.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesMaster+xml"/>',
      '<Override PartName="/ppt/theme/theme1.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>',
      '<Override PartName="/ppt/theme/theme2.xml" ContentType="application/vnd.openxmlformats-officedocument.theme+xml"/>']
z.writestr('_rels/.rels', rels([('rId1', 'officeDocument', 'ppt/presentation.xml')]))
pres_rels = [('rId1', 'slideMaster', 'slideMasters/slideMaster1.xml'), ('rId2', 'notesMaster', 'notesMasters/notesMaster1.xml'), ('rId3', 'theme', 'theme/theme1.xml')]
pres_rels += [(f'rId{10 + i}', 'slide', f'slides/slide{i}.xml') for i in range(1, N + 1)]
z.writestr('ppt/_rels/presentation.xml.rels', rels(pres_rels))
z.writestr('ppt/presentation.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:presentation {P}><p:sldMasterIdLst><p:sldMasterId id="2147483648" r:id="rId1"/></p:sldMasterIdLst>'
           '<p:notesMasterIdLst><p:notesMasterId r:id="rId2"/></p:notesMasterIdLst><p:sldIdLst>' +
           ''.join(f'<p:sldId id="{255 + i}" r:id="rId{10 + i}"/>' for i in range(1, N + 1)) +
           f'</p:sldIdLst><p:sldSz cx="{W}" cy="{H}"/><p:notesSz cx="6858000" cy="9144000"/></p:presentation>')
z.writestr('ppt/theme/theme1.xml', THEME); z.writestr('ppt/theme/theme2.xml', THEME)
z.writestr('ppt/slideMasters/slideMaster1.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldMaster {P}><p:cSld><p:spTree>{GRP}</p:spTree></p:cSld>{CLR}'
           '<p:sldLayoutIdLst><p:sldLayoutId id="2147483649" r:id="rId1"/></p:sldLayoutIdLst></p:sldMaster>')
z.writestr('ppt/slideMasters/_rels/slideMaster1.xml.rels', rels([('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'theme', '../theme/theme1.xml')]))
z.writestr('ppt/slideLayouts/slideLayout1.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sldLayout {P} type="blank"><p:cSld name="Blank"><p:spTree>{GRP}</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sldLayout>')
z.writestr('ppt/slideLayouts/_rels/slideLayout1.xml.rels', rels([('rId1', 'slideMaster', '../slideMasters/slideMaster1.xml')]))
def ph(id_, name, typ, idx, x, y, w, h, body=''):
    return (f'<p:sp><p:nvSpPr><p:cNvPr id="{id_}" name="{name}"/><p:cNvSpPr/><p:nvPr><p:ph type="{typ}"' + (f' idx="{idx}"' if idx is not None else '') + '/></p:nvPr></p:nvSpPr>'
            f'<p:spPr><a:xfrm><a:off x="{x}" y="{y}"/><a:ext cx="{w}" cy="{h}"/></a:xfrm></p:spPr>' + body + '</p:sp>')
z.writestr('ppt/notesMasters/notesMaster1.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notesMaster {P}><p:cSld><p:spTree>{GRP}'
           + ph(2, 'Slide Image', 'sldImg', None, 381000, 685800, 6096000, 3429000)
           + ph(3, 'Notes', 'body', 1, 685800, 4343400, 5486400, 4114800, '<p:txBody><a:bodyPr/><a:lstStyle/><a:p><a:endParaRPr lang="en-US"/></a:p></p:txBody>')
           + f'</p:spTree></p:cSld>{CLR}</p:notesMaster>')
z.writestr('ppt/notesMasters/_rels/notesMaster1.xml.rels', rels([('rId1', 'theme', '../theme/theme2.xml')]))
for i in range(1, N + 1):
    z.write(os.path.join(IMG, f'slide_{i:02d}.jpg'), f'ppt/media/image{i}.jpg')
    z.writestr(f'ppt/slides/slide{i}.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:sld {P}><p:cSld><p:spTree>{GRP}'
               f'<p:pic><p:nvPicPr><p:cNvPr id="2" name="Slide {i}" descr="{esc(order[i-1])}"/><p:cNvPicPr><a:picLocks noChangeAspect="1"/></p:cNvPicPr><p:nvPr/></p:nvPicPr>'
               f'<p:blipFill><a:blip r:embed="rId2"/><a:stretch><a:fillRect/></a:stretch></p:blipFill>'
               f'<p:spPr><a:xfrm><a:off x="0" y="0"/><a:ext cx="{W}" cy="{H}"/></a:xfrm><a:prstGeom prst="rect"><a:avLst/></a:prstGeom></p:spPr></p:pic>'
               f'</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:sld>')
    z.writestr(f'ppt/slides/_rels/slide{i}.xml.rels', rels([('rId1', 'slideLayout', '../slideLayouts/slideLayout1.xml'), ('rId2', 'image', f'../media/image{i}.jpg'), ('rId3', 'notesSlide', f'../notesSlides/notesSlide{i}.xml')]))
    paras = ''.join(f'<a:p><a:r><a:rPr lang="en-US" sz="1200" dirty="0"/><a:t>{esc(t)}</a:t></a:r></a:p>' for t in notes[i-1].split('\n') if t.strip())
    z.writestr(f'ppt/notesSlides/notesSlide{i}.xml', f'<?xml version="1.0" encoding="UTF-8" standalone="yes"?><p:notes {P}><p:cSld><p:spTree>{GRP}'
               + ph(2, 'Slide Image', 'sldImg', None, 381000, 685800, 6096000, 3429000)
               + ph(3, 'Notes', 'body', 1, 685800, 4343400, 5486400, 4114800, f'<p:txBody><a:bodyPr/><a:lstStyle/>{paras}</p:txBody>')
               + '</p:spTree></p:cSld><p:clrMapOvr><a:masterClrMapping/></p:clrMapOvr></p:notes>')
    z.writestr(f'ppt/notesSlides/_rels/notesSlide{i}.xml.rels', rels([('rId1', 'notesMaster', '../notesMasters/notesMaster1.xml'), ('rId2', 'slide', f'../slides/slide{i}.xml')]))
    ct += [f'<Override PartName="/ppt/slides/slide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.slide+xml"/>',
           f'<Override PartName="/ppt/notesSlides/notesSlide{i}.xml" ContentType="application/vnd.openxmlformats-officedocument.presentationml.notesSlide+xml"/>']
z.writestr('[Content_Types].xml', '<?xml version="1.0" encoding="UTF-8" standalone="yes"?><Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">' + ''.join(ct) + '</Types>')
z.close()
print(OUT, os.path.getsize(OUT), 'bytes,', N, 'slides,', sum(len(n.split()) for n in notes), 'note words')
