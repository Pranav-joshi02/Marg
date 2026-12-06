"""Bounded page previews, visible-region accounting and positioned native PDF cells."""
from collections import deque
from io import BytesIO
from math import hypot
from pathlib import Path
import re
import shutil
import subprocess
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from .validation import ALIAS
from .repository import uid


def previews(data, pages, first=1, scale=768):
    """Render in small batches so a long DPR never resides in memory as page images."""
    renderer = shutil.which('pdftoppm')
    if not renderer:
        for _ in range(first, pages+1):
            yield None
        return
    with TemporaryDirectory() as temp:
        root = Path(temp)
        original = root / 'source.pdf'
        original.write_bytes(data)
        for start in range(first, pages + 1, 8):
            end = min(pages, start + 7)
            try:
                subprocess.run([renderer, '-f', str(start), '-l', str(end), '-scale-to', str(scale), '-gray',
                                str(original), str(root / 'view')], capture_output=True, timeout=45, check=True)
            except (OSError, subprocess.SubprocessError):
                pass
            files = {int(p.stem.split('-')[-1]): p for p in root.glob('view-*.pgm')}
            for n in range(start, end + 1):
                image = None
                if n in files:
                    with Image.open(BytesIO(files[n].read_bytes())) as src:
                        image = src.copy()
                    files[n].unlink()
                yield image


def inspect_layout(page):
    cells, images = [], []
    w, h = float(page.mediabox.width), float(page.mediabox.height)
    ox, oy = float(page.mediabox.left), float(page.mediabox.bottom)
    resources = page.get('/Resources')
    objects = resources.get_object().get('/XObject', {}) if resources else {}
    if hasattr(objects, 'get_object'):
        objects = objects.get_object()

    def box(x, y, right, top):
        return [max(0, min(1, v)) for v in ((x-ox)/w, 1-(top-oy)/h, (right-ox)/w, 1-(y-oy)/h)]

    def text_run(raw, cm, tm, font, size):
        raw = raw.strip()
        if not raw or len(cells) >= 40000:
            return
        a,b,c,d,e,f = cm
        x, y = a*tm[4]+c*tm[5]+e, b*tm[4]+d*tm[5]+f
        size = abs(size) * hypot(a,b) * hypot(tm[0],tm[1])
        cells.append((x, y, raw, box(x, y-size*.3, x+size*.57*len(raw), y+size)))

    def painted(op, args, cm, tm):
        if op not in (b'Do', b'INLINE IMAGE') or len(images) >= 1000:
            return
        obj = objects.get(args[0]) if op == b'Do' and args else None
        if obj and obj.get_object().get('/Subtype') != '/Image':
            return
        a,b,c,d,e,f = cm
        xs, ys = (e,a+e,c+e,a+c+e), (f,b+f,d+f,b+d+f)
        images.append(box(min(xs), min(ys), max(xs), max(ys)))
    text = page.extract_text(visitor_text=text_run, visitor_operand_before=painted) or ''
    return text, cells, images


def residuals(image, covered):
    """Group adjacent ink-bearing tiles outside native text and registered images."""
    if image is None:
        return []
    im = image.convert('L')
    pen = ImageDraw.Draw(im)
    w, h = im.size
    for left, top, right, bottom in covered:
        pen.rectangle((max(0,left*w-2),max(0,top*h-2),right*w+2,bottom*h+2),fill=255)
    mask = im.point(lambda p: 255 if p < 205 else 0)
    grid = mask.resize((32,32), Image.Resampling.BOX)
    live = {(x,y) for y in range(32) for x in range(32) if grid.getpixel((x,y)) >= 3}
    boxes = []
    while live:
        group = [live.pop()]
        queue = deque(group)
        while queue:
            x,y = queue.popleft()
            for pos in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
                if pos in live:
                    live.remove(pos)
                    group.append(pos)
                    queue.append(pos)
        xs,ys = zip(*group)
        boxes.append([min(xs)/32,min(ys)/32,(max(xs)+1)/32,(max(ys)+1)/32])
    return sorted(boxes, key=lambda b: (b[1], b[0]))


def cross_section_intervals(cells, page_no):
    """Read native TCS register rows with two printed stations and a section code."""
    code = re.compile(r'TCS-\d+[A-Z]?', re.I)
    if not any(code.fullmatch(cell[2].strip()) for cell in cells):
        return []
    lines = []
    for cell in sorted(cells, key=lambda c: (-c[1], c[0])):
        if not lines or lines[-1][0][1] - cell[1] > 2:
            lines.append([])
        lines[-1].append(cell)
    output = []
    keys = ('serial_number', 'from_chainage', 'to_chainage', 'printed_length', 'cross_section_type', 'description')
    for line in lines:
        if len(line) != len(keys):
            continue
        line.sort(key=lambda c: c[0])
        serial, start, end, length, section, description = [c[2].strip() for c in line]
        if not (serial.isdecimal() and all(re.fullmatch(r'\d+\+\d{3}(?:\.\d+)?', s) for s in (start, end))
                and re.fullmatch(r'\d+(?:\.\d+)?', length) and code.fullmatch(section) and description):
            continue
        locator = f'Page {page_no} / TCS row {serial}'
        fields = {key: dict(id=uid(), field=key, raw=c[2], bbox=c[3], method='native_pdf',
                            locator=f'{locator} / {key}') for key, c in zip(keys, line)}
        output.append(dict(locator=locator, fields=fields, section_role='cross_section_interval'))
    return output


def table_rows(cells, prior, page_no):
    """Only match explicit supported headers and one unambiguous cell per column."""
    lines = []
    for cell in sorted(cells, key=lambda c: (-c[1],c[0])):
        if not lines or abs(lines[-1][0][1] - cell[1]) > 2:
            lines.append([])
        lines[-1].append(cell)
    header = None
    continued = any(re.search(r'\bcontinu(?:ed|ation)\b', c[2], re.I) for c in cells)
    if continued:
        header = prior
    rows, unmatched = [], []
    for line in lines:
        line.sort(key=lambda c: c[0])
        keys = [re.sub('[^a-z0-9]+','_',c[2].lower()).strip('_') for c in line]
        if len(keys) >= 2 and any(ALIAS.get(k)=='asset_id' for k in keys) and any(ALIAS.get(k) in
                ('span_m','width_m','quantity','rate','amount','chainage_m') for k in keys):
            header = [(c[0],key,c[2],page_no) for c,key in zip(line,keys)]
            continue
        if not header or len(line) != len(header) or any(abs(c[0]-col[0]) > 4 for c,col in zip(line,header)):
            if len(line) > 1 and any(re.search(r'\d', c[2]) for c in line):
                boxes = [c[3] for c in line]
                unmatched.append([min(b[0] for b in boxes),min(b[1] for b in boxes),
                                  max(b[2] for b in boxes),max(b[3] for b in boxes)])
            continue
        if any('\n' in c[2] for c in line):
            continue
        rows.append([(col[1], c[2], c[3], col[2], col[3]) for c,col in zip(line,header)])
    return rows, header, unmatched
