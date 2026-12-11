import zipfile,sys
from lxml import etree
W='http://schemas.openxmlformats.org/wordprocessingml/2006/main'
M='http://schemas.openxmlformats.org/officeDocument/2006/math'
z=zipfile.ZipFile(sys.argv[1])
root=etree.fromstring(z.read('word/document.xml'))
for i,p in enumerate(root.iter('{%s}p'%W)):
    ts=[t for t in p.iter('{%s}t'%W) if not any(a.tag.startswith('{%s}'%M) for a in t.iterancestors())]
    s=''.join(t.text or '' for t in ts)
    if s.strip(): print(i, s)
