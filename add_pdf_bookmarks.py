#!/usr/bin/env python3
"""Add a bookmark (outline) panel to a PDF exported with Markdown PDF.

The bookmarks are built from the markdown headings (#, ##, ###, ####), nested by level,
and each one points to the page where that heading appears in the PDF.
Clicking a bookmark keeps your current zoom (e.g. Fit Width) instead of changing it.

Usage:   python add_pdf_bookmarks.py report.pdf report.md [output.pdf]
Needs:   pip install pypdf
Default output: report-bookmarked.pdf (the original PDF is left untouched).
"""
import re, sys
from pypdf import PdfReader, PdfWriter
from pypdf.generic import Fit

if len(sys.argv) < 3:
    sys.exit(__doc__)
pdf_path, md_path = sys.argv[1], sys.argv[2]
out_path = sys.argv[3] if len(sys.argv) > 3 else re.sub(r'\.pdf$', '', pdf_path, flags=re.I) + '.pdf'

norm = lambda t: re.sub(r'[\W_]+', '', t.lower())          # compare headings ignoring spaces, punctuation, bold marks

heads, fence = [], False
for line in open(md_path, encoding='utf-8'):
    if line.lstrip().startswith('```'): fence = not fence
    if fence: continue
    m = re.match(r'^(#{1,4})\s+(.*?)\s*#*\s*$', line)
    if m: heads.append((len(m.group(1)), m.group(2).replace('**', '').strip()))

reader = PdfReader(pdf_path)
if reader.outline:
    sys.exit('This PDF already has bookmarks. Run the script on the original export (the one without bookmarks).')
texts = [norm(p.extract_text() or '') for p in reader.pages]
# the table of contents on page 1 repeats every heading, so real searching starts on the first content page
first_content = next((i for i, t in enumerate(texts) if 'backtomainpage' in t), 0)

marks, missing, cur = [], [], first_content
for lvl, title in heads:
    key = norm(title)
    front = lvl == 1 or key == 'tableofcontents'
    page = next((i for i in range(0 if front else cur, len(texts)) if key in texts[i]), None)
    if page is None:
        missing.append(title); page = cur               # keep the outline intact; point at the last known page
    elif not front:
        cur = page
    marks.append((lvl, title, page))

writer = PdfWriter(clone_from=reader)                   # keeps the clickable links
stack = []
for lvl, title, page in marks:
    while stack and stack[-1][0] >= lvl: stack.pop()
    box = writer.pages[page].mediabox                   # "inherit zoom": go to the top of the page, keep the reader's zoom
    item = writer.add_outline_item(title, page, parent=stack[-1][1] if stack else None,
                                   fit=Fit.xyz(left=float(box.left), top=float(box.top), zoom=None))
    stack.append((lvl, item))
writer.page_mode = '/UseOutlines'                       # open with the bookmark panel showing
writer.write(out_path)
print(f'{len(marks)} bookmarks added -> {out_path}')
if missing: print('could not find these headings in the PDF text (pointed at the nearest page):', missing)