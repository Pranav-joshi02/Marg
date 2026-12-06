from hashlib import sha256
from io import BytesIO, StringIO
from pathlib import PurePosixPath
import csv
import json
from math import isfinite
import os
import re
import zipfile

from .config import MAX_BYTES
from .repository import now, put_blob, uid

ARCHIVE_LIMIT = 100
OFFICE_PART_LIMIT = 512
ITEM_LIMIT = 40000
PDF_OCR_PAGE_LIMIT = 8
ROLE_NAMES = {'schedule', 'report', 'drawing', 'boq', 'alignment', 'other'}


def identify(name, data):
    ext = PurePosixPath(name).suffix.lower()
    if data.startswith(b'%PDF-'):
        return '.pdf', 'application/pdf'
    for signature, suffix, mime in ((b'\x89PNG\r\n\x1a\n', '.png', 'image/png'), (b'\xff\xd8\xff', '.jpg', 'image/jpeg'), (b'II*\x00', '.tiff', 'image/tiff'), (b'MM\x00*', '.tiff', 'image/tiff')):
        if data.startswith(signature):
            return suffix, mime
    if data.startswith(b'RIFF') and data[8:12] == b'WEBP':
        return '.webp', 'image/webp'
    if data.startswith(b'PK\x03\x04'):
        return (ext if ext in {'.docx', '.xlsx', '.xlsm', '.pptx'} else '.zip'), 'application/octet-stream'
    if ext in {'.csv', '.tsv', '.txt', '.json', '.geojson', '.kml', '.gpx', '.dxf', '.xml'} and b'\x00' not in data[:4096]:
        return ext, 'text/plain'
    return '', 'application/octet-stream'


def safe_zip(data, entry_limit=ARCHIVE_LIMIT):
    with zipfile.ZipFile(BytesIO(data)) as archive:
        files = [item for item in archive.infolist() if not item.is_dir()]
        if len(files) > entry_limit or sum(item.file_size for item in files) > MAX_BYTES:
            raise ValueError('Archive exceeds expanded size or entry limit')
        names = set()
        remaining = MAX_BYTES
        for item in files:
            path = PurePosixPath(item.filename.replace('\\', '/'))
            if path.is_absolute() or '..' in path.parts or ':' in str(path) or str(path).casefold() in names:
                raise ValueError('Archive contains unsafe or duplicate paths')
            if item.flag_bits & 1 or (item.external_attr >> 16) & 0o170000 == 0o120000:
                raise ValueError('Encrypted entries and symbolic links are unsupported')
            names.add(str(path).casefold())
            chunks = []
            with archive.open(item) as stream:
                while chunk := stream.read(min(65536, remaining + 1)):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError('Archive exceeds expanded size or entry limit')
                    chunks.append(chunk)
            yield str(path), b''.join(chunks)


def clean_key(key):
    return re.sub(r'[^a-z0-9]+', '_', key.lower()).strip('_')


def geo_features(payload):
    candidates = payload.get('features') if payload['type'] == 'FeatureCollection' else [payload] if payload['type'] == 'Feature' else [{'type': 'Feature', 'geometry': payload, 'properties': {}}]
    if not isinstance(candidates, list) or len(candidates) > 5000:
        raise ValueError('GeoJSON feature collection is invalid or exceeds the feature limit')

    def position(value):
        return isinstance(value, list) and 2 <= len(value) <= 3 and all(type(v) in (int, float) and isfinite(v) for v in value) and -180 <= value[0] <= 180 and -90 <= value[1] <= 90

    def line(value):
        return isinstance(value, list) and 2 <= len(value) <= 10000 and all(position(p) for p in value)

    accepted = []
    for feature in candidates:
        geometry = feature.get('geometry') if isinstance(feature, dict) and feature.get('type') == 'Feature' else None
        if not isinstance(geometry, dict):
            continue
        kind, coordinates = geometry.get('type'), geometry.get('coordinates')
        valid = kind == 'Point' and position(coordinates) or kind == 'LineString' and line(coordinates) or kind == 'MultiLineString' and isinstance(coordinates, list) and len(coordinates) <= 100 and all(line(part) for part in coordinates)
        if valid:
            accepted.append({'type': 'Feature', 'geometry': {'type': kind, 'coordinates': coordinates}, 'properties': {}})
    return accepted, len(candidates) - len(accepted)


def unpack_rows(rows, sheet, blocks, records):
    for row, columns in rows:
        fields = {}
        for label, value, cell, formula in columns:
            if value is None and formula is None:
                continue
            block = {'id': uid(), 'locator': f'{sheet} · {cell}', 'raw': value, 'field': label, 'formula': formula}
            blocks.append(block)
            if label in fields:
                label = f'{label}_{cell}'
            fields[label] = block
            if len(blocks) >= ITEM_LIMIT:
                raise ValueError('Extraction row limit reached')
        if fields:
            records.append({'locator': f'{sheet} · row {row}', 'fields': fields})


def text_rows(text, locator, blocks, records, runs=()):
    bounds_by_line = {}
    for _, _, raw, bounds in runs:
        # Repeated labels on one page cannot be localized by text alone.
        bounds_by_line[raw] = None if raw in bounds_by_line else bounds
    fields = {}
    for line in text.splitlines():
        match = re.match(r'^\s*([\w \-/().]{2,64})\s*[:=]\s*(\S.*)', line)
        if not match:
            if line.strip():
                blocks.append({'id': uid(), 'locator': locator, 'raw': line, 'field': 'text'})
            continue
        key, value = match.groups()
        field = clean_key(key)
        if field in {'asset_id', 'structure_id', 'bridge_id'} and field in fields:
            records.append({'locator': locator, 'fields': fields})
            fields = {}
        block = {'id': uid(), 'locator': locator, 'raw': value, 'field': key}
        if bounds_by_line.get(line.strip()):
            block['bbox'] = bounds_by_line[line.strip()]
        blocks.append(block)
        fields[field if field not in fields else f'{field}_{len(fields)}'] = block
    if fields:
        records.append({'locator': locator, 'fields': fields})


class OcrUnavailable(ValueError):
    pass


def _tesseract_tsv(image, locator, output, *, sparse=False):
    import shutil
    import subprocess
    from tempfile import TemporaryDirectory
    from PIL import ImageOps

    binary = shutil.which('tesseract')
    if not binary:
        raise OcrUnavailable('Tesseract executable could not be found on PATH.')
    if image is None or image.width <= 0 or image.height <= 0:
        raise OcrUnavailable('No rendered image was available for OCR.')
    prepared = ImageOps.autocontrast(image.convert('L'), cutoff=0.2)
    with TemporaryDirectory() as temp:
        img_path = f'{temp}/page.png'
        prepared.save(img_path, format='PNG')
        proc = subprocess.run(
            [binary, img_path, 'stdout', '--psm', '11' if sparse else '6', '-c', 'tessedit_do_invert=0', 'tsv'],
            capture_output=True,
            text=True,
            encoding='utf-8',
            timeout=30,
            check=True,
        )
    lines = {}
    for row in csv.DictReader(StringIO(proc.stdout), delimiter='\t'):
        if row.get('level') != '5':
            continue
        word = (row.get('text') or '').strip()
        if not word:
            continue
        key = (row.get('block_num'), row.get('par_num'), row.get('line_num'))
        left = int(row['left'])
        top = int(row['top'])
        right = left + int(row['width'])
        bottom = top + int(row['height'])
        entry = lines.setdefault(key, {'words': [], 'box': [left, top, right, bottom], 'confidence': 100.0})
        entry['words'].append(word)
        entry['confidence'] = min(entry['confidence'], float(row['conf']))
        box = entry['box']
        box[0] = min(box[0], left)
        box[1] = min(box[1], top)
        box[2] = max(box[2], right)
        box[3] = max(box[3], bottom)
    w, h = float(image.width), float(image.height)
    for entry in lines.values():
        text = ' '.join(entry['words']).strip()
        if not text:
            continue
        l, t, r, b = entry['box']
        bbox = [round(max(0.0, l / w), 4), round(max(0.0, t / h), 4), round(min(1.0, r / w), 4), round(min(1.0, b / h), 4)]
        output.append((text, locator, {'bbox': bbox, 'method': 'ocr', 'ocr_confidence': round(entry['confidence'], 1)}))


def ocr(data, suffix):
    if os.getenv('MARG_ENABLE_OCR') != '1':
        return []
    import shutil
    import subprocess
    from PIL import Image

    if not shutil.which('tesseract'):
        raise OcrUnavailable('Tesseract executable could not be found on PATH.')
    output = []
    if suffix == '.pdf':
        from pypdf import PdfReader
        from .pdf_layout import previews

        pages = min(len(PdfReader(BytesIO(data)).pages), 200)
        if not pages:
            return []
        stream = previews(data, pages, first=1, scale=2600)
        try:
            for page_no, image in enumerate(stream, 1):
                locator = f'Page {page_no} OCR'
                sparse = image is not None and image.width > 1.25 * image.height
                try:
                    page_output = []
                    _tesseract_tsv(image, locator, page_output, sparse=sparse)
                    output.extend(page_output)
                except OcrUnavailable as error:
                    output.append((str(error), locator, {'ocr_failed': True}))
                except subprocess.TimeoutExpired:
                    output.append(('Tesseract exceeded the page time limit.', locator, {'ocr_failed': True}))
                except (OSError, subprocess.CalledProcessError, ValueError) as error:
                    output.append((f'OCR page reader failed ({type(error).__name__}).', locator, {'ocr_failed': True}))
        finally:
            stream.close()
        return output
    with Image.open(BytesIO(data)) as img:
        _tesseract_tsv(img.convert('L'), 'Image OCR', output)
    return output


def ocr_field_candidate(raw, metadata):
    """Suggest only explicit, parseable fields from a localized OCR line."""
    from .validation import ALIAS, METRIC, NUMERIC, normalize

    if metadata.get('ocr_confidence', 0) < 75 or not metadata.get('bbox'):
        return None
    match = re.fullmatch(r'\s*([\w /().-]{2,40})\s*[:=]\s*(\S.*)', raw)
    if match:
        label, value = match.groups()
        alias = clean_key(label)
        key = ALIAS.get(alias)
        if key in NUMERIC and normalize(key, alias, value)[0] is not None:
            return alias, value
        if key == 'asset_id' and re.fullmatch(r'[A-Za-z]{1,8}-\d+[A-Za-z]?', value):
            return alias, value
        return None
    station = re.fullmatch(r'\s*(?:ch\.?|chainage)\s+(\d+\+\d{1,3}(?:\.\d+)?)\s*', raw, re.I)
    if station:
        return 'chainage', station.group(1)
    metric = re.fullmatch(r'\s*(clear\s+span|span|overall\s+length|width|radius|elevation)\s+([+-]?\d+(?:\.\d+)?\s*(?:m|mm|cm|km|ft))\s*', raw, re.I)
    if metric:
        alias = clean_key(metric.group(1))
        key = ALIAS.get(alias) or ALIAS.get(f'{alias}_m')
        if key in METRIC and normalize(key, alias, metric.group(2))[0] is not None:
            return alias if alias in ALIAS else f'{alias}_m', metric.group(2)
    return None


def ocr_evidence(raw, locator, metadata):
    block = {'id': uid(), 'raw': raw, 'field': 'OCR candidate', 'method': 'ocr',
             'locator': locator, **metadata, 'review_required': True}
    proposed = ocr_field_candidate(raw, metadata)
    if proposed is not None:
        alias, value = proposed
        block.update(field=alias, raw=value, ocr_text=raw)
    return block


def extract_pdf(source, data, *, pdf=None, first=1, last=None, header=None, ocr_budget=PDF_OCR_PAGE_LIMIT):
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import LimitReachedError
    from .dimensions import page_content
    from .pdf_layout import cross_section_intervals, inspect_layout, previews, residuals, table_rows
    pdf = pdf or PdfReader(BytesIO(data))
    if pdf.is_encrypted:
        raise ValueError('Encrypted PDF requires authorized decryption')
    blocks, records = source['blocks'], source['records']
    coverage = source['coverage'] = {'pages': len(pdf.pages), 'inspected': 0, 'regions': 0, 'unresolved': 0, 'table_rows': 0}
    def region(kind, locator, reason, bounds=None):
        blocks.append({'id': uid(), 'field': kind, 'locator': locator, 'raw': reason,
                       'method': 'coverage', 'review_required': True, 'bbox': bounds})
        coverage['regions'] += 1
        coverage['unresolved'] += 1
    if last is None and len(pdf.pages) > 120:
        from .page_batches import extract_batches
        return extract_batches(source, data, pdf, extract_pdf)
    for name in pdf.attachment_list if first == 1 else ():
        region('attachment', 'PDF attachment', f'Embedded file retained in original: {name.name}')
    count = last or len(pdf.pages)
    ocr_pages = []
    ocr_candidates = []
    coverage.update(ocr_pages_selected=0, ocr_pages_deferred=0)
    ocr_enabled = os.getenv('MARG_ENABLE_OCR') == '1'
    from .cost_register import cost_records
    from .curve_register import curve_records
    for n, preview in zip(range(first, count + 1), previews(data, count, first=first)):
        locator = f'Page {n}'
        page = pdf.pages[n-1]
        before, record_start = len(blocks), len(records)
        inspected_before = coverage['inspected']
        try:
            text, runs, images = inspect_layout(page)
            start = len(blocks)
            text_rows(text, locator, blocks, records, runs if not page.rotation else ())
            if source['role'] == 'drawing':
                _, dims = page_content(page, n, True)
                for dim in dims:
                    line = dim['dimension']['line']
                    x,y = dim['dimension']['label']
                    bounds = page.mediabox
                    dim['bbox'] = [max(0,(line[0]-float(bounds.left))/float(bounds.width)),
                                   max(0,(float(bounds.top)-y-12)/float(bounds.height)),
                                   min(1,(line[2]-float(bounds.left))/float(bounds.width)),
                                   min(1,(float(bounds.top)-line[1]+5)/float(bounds.height))]
                    blocks.append(dict(dim, id=uid(), review_required=True, candidates=['clear_span_m', 'overall_length_m']))
                    coverage['regions'] += 1
                    coverage['unresolved'] += 1
            for block in blocks[start:]:
                block['method'] = 'native_pdf'
            if not page.rotation:
                section_records = cost_records(runs, n) + curve_records(runs, n)
                intervals = cross_section_intervals(runs, n)
                section_records.extend(intervals)
                for record in section_records:
                    records.append(record)
                    blocks.extend(record['fields'].values())
                coverage['table_rows'] += len(section_records)
                rows, header, unmatched = table_rows(runs, header, n)
                if intervals:
                    recognized = set()
                    for interval in intervals:
                        boxes = [b['bbox'] for b in interval['fields'].values()]
                        recognized.add((min(b[0] for b in boxes), min(b[1] for b in boxes),
                                        max(b[2] for b in boxes), max(b[3] for b in boxes)))
                    unmatched = [bounds for bounds in unmatched if tuple(bounds) not in recognized]
                for i,bounds in enumerate(unmatched,1):
                    region('unmapped columns', f'{locator} aligned text {i}', 'Verify column headers and units.', bounds)
                for i, row in enumerate(rows, 1):
                    fields = {}
                    for j, (key, raw, bounds, label, header_page) in enumerate(row, 1):
                        block = {'id': uid(), 'field': key, 'raw': raw, 'bbox': bounds, 'method': 'native_pdf',
                                 'header': label, 'header_page': header_page, 'locator': f'{locator} table row {i} col {j}'}
                        blocks.append(block)
                        fields[key if key not in fields else f'{key}_{j}'] = block
                    records.append({'locator': f'{locator} table row {i}', 'fields': fields})
                    coverage['table_rows'] += 1
                for index, bounds in enumerate(images, 1):
                    region('embedded image', f'{locator} image {index}', 'Image content requires verification.', bounds)
                if preview is not None:
                    for index, bounds in enumerate(residuals(preview, [r[3] for r in runs]+images), 1):
                        region('unassigned visual region', f'{locator} region {index}', 'Visible marks outside mapped text and images.', bounds)
            else:
                header = None
                region('rotated layout', locator, 'Verify rotated visual layout against original page.', [0,0,1,1])
            if preview is None:
                region('render unavailable', locator, 'Visual coverage could not be measured.')
            if not text.strip():
                region('no native text', locator, 'No native text; inspect page or OCR candidates.')
            for index, annot in enumerate(page.get('/Annots', []), 1):
                obj = annot.get_object()
                region('annotation', f'{locator} annotation {index}', str(obj.get('/Contents') or obj.get('/Subtype')))
            # A readable heading plus one painted image is a common mixed page.
            # Read the crop independently; send complex or full scans through the table pipeline as pages.
            crop_read = False
            large_image = any((r-l)*(b-t) >= .15 for l,t,r,b in images)
            has_image = (
                large_image
                or (len(images) == 1 and any((r-l)*(b-t) >= .01 for l,t,r,b in images))
                or (len(text.split()) < 40 and any((r-l)*(b-t) >= .01 for l,t,r,b in images))
            )
            sparse_visual = len(text.split()) < 12 and any(b.get('field') == 'unassigned visual region' for b in blocks[before:])
            needs_ocr = not text.strip() or has_image or sparse_visual
            if ocr_enabled and needs_ocr and text.strip() and len(images) == 1 and not page.rotation and preview is not None and coverage['ocr_pages_selected'] < ocr_budget:
                left,top,right,bottom = images[0]
                if .01 <= (right-left)*(bottom-top) <= .7:
                    rendered = previews(data, n, first=n, scale=2200)
                    try:
                        hi = next(rendered)
                    finally:
                        rendered.close()
                    if hi is not None:
                        x0, y0 = int(left * hi.width), int(top * hi.height)
                        crop = hi.crop((x0, y0, int(right * hi.width), int(bottom * hi.height)))
                        stream = BytesIO()
                        crop.save(stream, format='PNG')
                        try:
                            for raw,label,*extra in ocr(stream.getvalue(), '.png'):
                                metadata = dict(extra[0]) if extra else {}
                                bounds = metadata.get('bbox')
                                if bounds:
                                    l, t, r, b = bounds
                                    metadata['bbox'] = [(x0 + l * crop.width) / hi.width, (y0 + t * crop.height) / hi.height,
                                                        (x0 + r * crop.width) / hi.width, (y0 + b * crop.height) / hi.height]
                                else:
                                    metadata['bbox'] = images[0]
                                blocks.append(ocr_evidence(raw, f'{locator} image 1 / {label}', metadata))
                                crop_read = True
                                if len(blocks) >= ITEM_LIMIT:
                                    break
                        except OcrUnavailable as error:
                            region('OCR crop unavailable', locator, str(error), images[0])
                        except Exception as error:
                            region('OCR crop unavailable', locator, f'Crop reader failed ({type(error).__name__}).', images[0])
                    if crop_read:
                        coverage['ocr_pages_selected'] += 1
            if ocr_enabled and needs_ocr and not crop_read:
                priority = 0 if not text.strip() else (1 if sparse_visual else 2)
                ocr_candidates.append((priority, n, locator))
            coverage['inspected'] += 1
        except LimitReachedError:
            header = None
            del blocks[before:]
            del records[record_start:]
            region('vector stream limit reached', locator,
                   'Page vector stream exceeded parser limit; routed to OCR.' if ocr_enabled else 'Page vector stream exceeded parser limit; inspect original page.')
            if ocr_enabled:
                ocr_candidates.append((0, n, locator))
            coverage['inspected'] += 1
        except Exception as error:
            header = None
            region('page extraction error', locator, f'Inspect original page ({type(error).__name__}).')
        if len(blocks) >= ITEM_LIMIT:
            coverage['inspected'] = inspected_before
            del blocks[before:]
            del records[record_start:]
            coverage['overflow'] = n
            region('limit reached', f'Pages {n}-{count}', 'Evidence limit reached. Review remaining content in original.')
            break
    if ocr_enabled and ocr_candidates:
        remaining = max(0, ocr_budget - coverage['ocr_pages_selected'])
        ordered = sorted(ocr_candidates, key=lambda item: (item[0], item[1]))
        ocr_pages = [n for _, n, _ in ordered[:remaining]]
        coverage['ocr_pages_selected'] += len(ocr_pages)
        for _, _, loc in ordered[remaining:]:
            coverage['ocr_pages_deferred'] += 1
            region('OCR deferred', loc, 'Document OCR page budget reached. Review the original page.')
    if ocr_enabled:
        for start in range(0,len(ocr_pages),8):
            batch = ocr_pages[start:start+8]
            try:
                writer = PdfWriter()
                for n in batch:
                    writer.add_page(pdf.pages[n-1])
                stream = BytesIO()
                writer.write(stream)
                for raw, label, *extra in ocr(stream.getvalue(), '.pdf'):
                    match = re.match(r'Page (\d+)\b(.*)', label)
                    locator = f'Page {batch[int(match[1])-1]}{match[2]}' if match and 1 <= int(match[1]) <= len(batch) else f'OCR batch {batch}'
                    metadata = extra[0] if extra else {}
                    if metadata.get('ocr_failed'):
                        region('OCR unavailable', locator, raw)
                    else:
                        blocks.append(ocr_evidence(raw, locator, metadata))
                    if len(blocks) >= ITEM_LIMIT:
                        coverage['overflow'] = batch[0]
                        region('OCR limit reached', f'Pages {batch[0]}-{ocr_pages[-1]}', 'OCR evidence budget reached. Inspect remaining candidates.')
                        break
            except OcrUnavailable as error:
                region('OCR unavailable', f'Pages {batch}', str(error))
            except Exception as error:
                region('OCR unavailable', f'Pages {batch}', f'OCR reader failed ({type(error).__name__}).')
            if len(blocks) >= ITEM_LIMIT:
                break
    if coverage.get('overflow') and last is None and count > 1:
        from .page_batches import extract_batches
        blocks.clear()
        records.clear()
        return extract_batches(source, data, pdf, extract_pdf)
    coverage['unresolved'] = sum(bool(b.get('review_required')) for b in blocks)
    coverage['regions'] = sum(bool(b.get('bbox') or b.get('review_required')) for b in blocks)
    source['continuation_header'] = header
    if coverage['unresolved']:
        source['status'] = 'partial'
        source['diagnostics'].append(f"{coverage['unresolved']} extraction regions require review. See source evidence.")


def extract(name, data, role, project_id, remaining=None, depth=0, parent=None):
    remaining = [MAX_BYTES, ARCHIVE_LIMIT] if remaining is None else remaining
    suffix, mime = identify(name, data)
    digest = sha256(data).hexdigest()
    key = f'{project_id}/sources/{digest}'
    put_blob(key, data, mime)
    source = {'id': uid(), 'name': name, 'role': role, 'sha256': digest, 'bytes': len(data), 'mime': mime,
              'key': key, 'at': now(), 'status': 'parsed', 'adapter': suffix or 'inventory', 'diagnostics': [],
              'parent': parent, 'blocks': [], 'records': [], 'geometry': []}
    blocks, records = source['blocks'], source['records']
    children = []
    try:
        if suffix == '.zip':
            if depth >= 2:
                raise ValueError('Nested archive depth limit reached')
            for child_name, child_data in list(safe_zip(data)):
                remaining[0] -= len(child_data)
                remaining[1] -= 1
                if min(remaining) < 0:
                    raise ValueError('Expanded upload budget exceeded')
                children.extend(extract(f'{name}/{child_name}', child_data, infer_role(child_name, role), project_id, remaining, depth + 1, source['id']))
        elif suffix in {'.csv', '.tsv'}:
            text = data.decode('utf-8-sig')
            reader = csv.reader(StringIO(text), delimiter='\t' if suffix == '.tsv' else ',')
            headers = next(reader, [])
            sheet = 'CSV' if suffix == '.csv' else 'TSV'
            for i, header in enumerate(headers, 1):
                blocks.append({'id': uid(), 'locator': f'{sheet} · R1C{i}', 'field': 'column header', 'raw': header})
            unpack_rows(((index, [((clean_key(headers[i]) if i < len(headers) else '') or f'column_{i+1}', value or None, f'R{index}C{i+1}', None) for i, value in enumerate(row)])
                         for index, row in enumerate(reader, 2)), sheet, blocks, records)
        elif suffix in {'.xlsx', '.xlsm'}:
            from .workbook import MAIN, read_workbook, sheet_rows
            entries = list(safe_zip(data, OFFICE_PART_LIMIT))
            for path, _ in entries:
                if path.startswith(('xl/media/', 'xl/charts/', 'xl/embeddings/', 'xl/drawings/')) and '/_rels/' not in path:
                    blocks.append({'id': uid(), 'field': 'embedded object', 'locator': path, 'raw': path, 'review_required': True})
            for title, visibility, root, shared in read_workbook(entries):
                if visibility != 'visible':
                    source['diagnostics'].append(f'Hidden sheet: {title}')
                if root.find(f'{MAIN}mergeCells') is not None:
                    source['diagnostics'].append(f'{title}: merged ranges retained without filling unmapped cells.')
                    for merge in root.iter(f'{MAIN}mergeCell'):
                        blocks.append({'id': uid(), 'locator': f'{title} · {merge.get("ref")}', 'field': 'merged range', 'raw': merge.get('ref')})
                from itertools import chain
                from .validation import ALIAS
                rows = iter(sheet_rows(root, shared))
                first_no, first = next(rows, ('1', []))
                second_no, second = next(rows, ('2', []))
                headers = {c: (clean_key(v), v, loc) for c,loc,v,f in first if v is not None and not f}
                second_labels = {c: (clean_key(v),v,loc) for c,loc,v,f in second if v is not None and not f}
                merged_headers = []
                def col_number(col):
                    value = 0
                    for letter in col:
                        value = 26*value + ord(letter)-ord('A')+1
                    return value
                for merge in root.iter(f'{MAIN}mergeCell'):
                    bounds = re.fullmatch(r'([A-Z]+)(\d+):([A-Z]+)(\d+)', merge.get('ref',''))
                    if bounds and bounds[2] == bounds[4] == str(first_no) and bounds[1] in headers:
                        merged_headers.append((col_number(bounds[1]),col_number(bounds[3]),headers[bounds[1]]))
                is_subheader = bool(merged_headers and second_labels and any(key in ALIAS for key,_,_ in second_labels.values())
                                    and all(not re.search(r'\d', raw) for _,raw,_ in second_labels.values()))
                for _,loc,v,f in first + (second if is_subheader else []):
                    if v is not None:
                        blocks.append({'id':uid(),'field':'column header','raw':v,'formula':f,'locator':f'{title} / {loc}'})
                if is_subheader:
                    for col,(key, raw, loc) in second_labels.items():
                        parent = next((h for lo,hi,h in merged_headers if lo <= col_number(col) <= hi), headers.get(col))
                        combined = clean_key(parent[1]+' '+raw) if parent else key
                        headers[col] = (combined if combined in ALIAS else key,
                                        parent[1]+' / '+raw if parent else raw, loc)
                for row, values in chain([] if is_subheader or not second else [(second_no,second)], rows):
                    repeated = bool(values and len(values)>1 and all(c in headers and v is not None and
                                    clean_key(v) == headers[c][0] and not f for c,_,v,f in values))
                    if repeated:
                        blocks.extend({'id':uid(),'field':'repeated header','raw':v,'locator':f'{title} / {loc}'} for c,loc,v,f in values)
                        continue
                    start = len(blocks)
                    unpack_rows([(row, [(headers.get(c, (f'column_{c.lower()}',))[0], v, loc, f)
                                        for c,loc,v,f in values])], title, blocks, records)
                    for block, (c,_,_,_) in zip(blocks[start:], (cell for cell in values if cell[2] is not None or cell[3] is not None)):
                        if c in headers:
                            block.update(header=headers[c][1], header_locator=f'{title} / {headers[c][2]}')
        elif suffix == '.pdf':
            extract_pdf(source, data)
        elif suffix in {'.png', '.jpg', '.tiff', '.webp'}:
            blocks.append({'id': uid(), 'field': 'image', 'locator': 'Source image', 'raw': 'Verify image contents against original.', 'review_required': True})
            for line, locator, *extra in ocr(data, suffix):
                blocks.append(ocr_evidence(line, locator, extra[0] if extra else {}))
            source['status'] = 'partial'
            source['diagnostics'].append('Image registered. OCR text requires manual verification.')
        elif suffix in {'.docx', '.pptx'}:
            from defusedxml.ElementTree import fromstring
            for path, blob in safe_zip(data, OFFICE_PART_LIMIT):
                if re.search(r'/(?:media|charts|embeddings|diagrams)/', path) and '/_rels/' not in path:
                    blocks.append({'id': uid(), 'field': 'embedded object', 'locator': path, 'raw': path, 'review_required': True})
                if path == 'word/document.xml' or re.fullmatch(r'(?:ppt/slides/slide\d+|ppt/notesSlides/notesSlide\d+|word/(?:header\d+|footer\d+|footnotes|endnotes|comments))\.xml', path):
                    root = fromstring(blob)
                    paragraphs = [''.join(t.text or '' for t in p.iter() if t.tag.endswith('}t')) for p in root.iter() if p.tag.endswith('}p')]
                    text_rows('\n'.join(paragraphs), path, blocks, records)
                    for ti, table in enumerate((t for t in root.iter() if t.tag.endswith('}tbl')), 1):
                        rows = [[ ''.join(t.text or '' for t in cell.iter() if t.tag.endswith('}t'))
                                  for cell in row if cell.tag.endswith('}tc')]
                                for row in table if row.tag.endswith('}tr')]
                        if not rows:
                            continue
                        merged = any(t.tag.endswith(('}gridSpan', '}vMerge')) or t.get('gridSpan') for t in table.iter())
                        headers = [] if merged else [clean_key(v) for v in rows[0]]
                        if merged:
                            blocks.append({'id': uid(), 'field': 'merged table', 'raw': 'Verify header hierarchy',
                                           'review_required': True, 'locator': f'{path} table {ti}'})
                        unpack_rows(((i, [(headers[j] if j < len(headers) and headers[j] else f'column_{j+1}', v,
                                          f'R{i}C{j+1}', None) for j,v in enumerate(row)])
                                     for i,row in enumerate(rows[1:],2)), f'{path} table {ti}', blocks, records)
        elif suffix in {'.json', '.geojson'}:
            payload = json.loads(data)
            if isinstance(payload, dict) and payload.get('type') in {'FeatureCollection', 'Feature', 'LineString', 'MultiLineString', 'Point'}:
                source['geometry'], omitted = geo_features(payload)
                if omitted:
                    source['status'] = 'partial'
                    source['diagnostics'].append(f'{omitted} unsupported or invalid geographic feature(s). Raw input retained.')
            entries = payload if isinstance(payload, list) else [payload]
            unpack_rows(((i, [(clean_key(key), json.dumps(value, ensure_ascii=False) if isinstance(value, (dict, list)) else str(value), f'$[{i-1}].{key}' if isinstance(payload, list) else f'$.{key}', None) for key, value in (row.items() if isinstance(row, dict) else [('value', row)]) if value is not None])
                         for i, row in enumerate(entries, 1)), 'JSON', blocks, records)
        elif suffix in {'.kml', '.gpx', '.xml'}:
            from defusedxml.ElementTree import fromstring
            root = fromstring(data)
            for index, element in enumerate(root.iter()):
                if element.text and element.text.strip():
                    tag = element.tag.split('}')[-1]
                    blocks.append({'id': uid(), 'locator': f'XML element {index} · {tag}', 'field': tag, 'raw': element.text.strip()})
                if len(blocks) >= ITEM_LIMIT:
                    raise ValueError('Extraction row limit reached')
            if suffix in {'.kml', '.gpx'}:
                source['status'] = 'partial'
                source['diagnostics'].append('XML indexed. Import verified route geometry as GeoJSON.')
        elif suffix == '.dxf':
            import ezdxf
            doc = ezdxf.read(StringIO(data.decode('utf-8-sig', errors='replace')))
            for entity in doc.modelspace():
                if entity.dxftype() in {'TEXT', 'MTEXT'}:
                    raw = entity.plain_text() if entity.dxftype() == 'MTEXT' else entity.dxf.text
                    text_rows(raw, f'Layer {entity.dxf.layer} · entity {entity.dxf.handle}', blocks, [])
                else:
                    blocks.append({'id': uid(), 'field': 'CAD ' + entity.dxftype(), 'raw': entity.dxftype(),
                                   'locator': f'Layer {entity.dxf.layer} / entity {entity.dxf.handle}', 'review_required': True})
                if len(blocks) >= ITEM_LIMIT:
                    raise ValueError('Extraction row limit reached')
            source['status'] = 'partial'
            source['diagnostics'].append('Native labels indexed. Dimension associations and drawing scale require review.')
        elif suffix == '.txt':
            text_rows(data.decode('utf-8-sig'), 'Text document', blocks, records)
        else:
            source['status'] = 'unsupported'
            source['diagnostics'].append('Original retained. No enabled adapter for this format.')
        if suffix != '.pdf' and any(b.get('review_required') for b in blocks):
            count = sum(bool(b.get('review_required')) for b in blocks)
            source['coverage'] = {'regions': count, 'unresolved': count}
            source['diagnostics'].append(f'{count} items flagged at extraction. See source evidence for current status.')
            if source['status'] == 'parsed':
                source['status'] = 'partial'
                for b in blocks:
                    if not b.get('review_required'):
                        b['method'] = 'native_office'
        if len(blocks) > ITEM_LIMIT and not source.get('page_batches'):
            del blocks[ITEM_LIMIT:]
            records.clear()
            raise ValueError('Extraction row limit reached')
        if not (blocks or children or source['geometry']) and source['status'] == 'parsed':
            source['status'] = 'partial'
            source['diagnostics'].append('No readable evidence was found.')
    except Exception as error:
        source['status'] = 'quarantined' if suffix == '.zip' else 'partial' if blocks else 'failed'
        source['diagnostics'].append(type(error).__name__ + (f': {error}' if isinstance(error, ValueError) else ' while extracting source'))
        if source['status'] == 'quarantined':
            children.clear()
    return [source, *children]


def infer_role(name, fallback='other'):
    lower = name.lower()
    for role, keys in {'schedule': ('schedule',), 'drawing': ('drawing', 'gad'), 'report': ('report', 'dpr'), 'boq': ('boq', 'estimate'), 'alignment': ('alignment', 'geojson')}.items():
        if any(key in lower for key in keys):
            return role
    return fallback
