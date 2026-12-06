"""Measure NH-753B drawing label OCR accuracy, missed labels, and runtime.

Run inside the backend Docker container (512 MB RAM, OMP_THREAD_LIMIT=1):
  docker run --rm --memory=512m --cpus=0.5 -e OMP_THREAD_LIMIT=1 ^
    -v "d:/MARG.io:/workspace" -w /workspace/backend marg-ocr-bench ^
    python /workspace/test/benchmark_nh753b_ocr.py
"""
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import re
import resource
import shutil
import sys
from time import perf_counter
from zipfile import ZipFile

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from marg.extraction import extract_pdf
from marg.pdf_layout import previews

SAMPLES_ZIP = ROOT / '.marg/samples/nh753b/Typical_Cross_Sections.zip'
PDF_MEMBER = 'Typical Cross Sections/NH 753B TCS -02-09-2026.pdf'

# Ground-truth labels verified from NH 753B TCS -02-09-2026.pdf pages 2, 4, 6, 14.
LABELED_PAGES = {
    2: ['TCS-1', '30000', '20610', '7000', '1500', '1000', '2.5%', '3.0%', 'MEDIAN', 'MINIMUM PROW'],
    4: ['TCS-3', '30000', '20610', '7000', '1500', '1000', '2.5%', '50', '250', '40', '200', 'DBM', 'WMM', 'BC', 'GSB'],
    6: ['7000', '2500', '2.5%', '50', '250', '40', '200', 'DBM', 'WMM', 'BC', 'GSB'],
    14: ['45000', '21500', '7000', '2500', 'MINIMUM PROW', 'CARRIAGEWAY', 'MEDIAN', 'PAVED'],
}


def packet(pages):
    writer = PdfWriter()
    for page in pages:
        writer.add_page(page)
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


def rasterize_page(page, scale=1800, resolution=150):
    rendered = previews(packet([page]), 1, scale=scale)
    try:
        image = next(rendered)
    finally:
        rendered.close()
    if image is None:
        raise RuntimeError('Poppler (pdftoppm) is required to build scan controls.')
    raster = BytesIO()
    image.save(raster, format='PDF', resolution=resolution)
    return PdfReader(raster).pages[0]


def normalize_text(text):
    return re.sub(r'\s+', ' ', text.upper()).strip()


def evaluate_page(name, data, expected, ocr_enabled):
    os.environ['MARG_ENABLE_OCR'] = str(int(ocr_enabled))
    source = dict(id='benchmark', name=name, role='report', status='parsed',
                  blocks=[], records=[], diagnostics=[])
    t0 = perf_counter()
    extract_pdf(source, data)
    seconds = perf_counter() - t0

    fields = Counter(b['field'] for b in source['blocks'])
    corpus = normalize_text('\n'.join(str(b.get('raw', '')) for b in source['blocks']))
    ocr_corpus = normalize_text('\n'.join(
        str(b.get('raw', '')) for b in source['blocks'] if b.get('method') == 'ocr'
    ))

    matched = [lbl for lbl in expected if lbl.upper() in corpus]
    missed = [lbl for lbl in expected if lbl.upper() not in corpus]
    ocr_matched = [lbl for lbl in expected if lbl.upper() in ocr_corpus]
    page_errors = fields['page extraction error'] + fields['OCR unavailable'] + fields['OCR crop unavailable']

    return {
        'sample': name,
        'ocr_enabled': ocr_enabled,
        'seconds': round(seconds, 3),
        'matched': len(matched),
        'expected': len(expected),
        'ocr_matched': len(ocr_matched),
        'missed_labels': missed,
        'ocr_lines': sum(1 for b in source['blocks'] if b.get('method') == 'ocr'),
        'page_errors': page_errors,
    }


def main():
    if not SAMPLES_ZIP.exists():
        raise FileNotFoundError(f'Missing sample archive: {SAMPLES_ZIP}')
    with ZipFile(SAMPLES_ZIP) as z:
        pdf_bytes = z.read(PDF_MEMBER)
    reader = PdfReader(BytesIO(pdf_bytes))

    print(json.dumps({'tesseract_available': bool(shutil.which('tesseract'))}), flush=True)

    for pno, expected in LABELED_PAGES.items():
        native_data = packet([reader.pages[pno - 1]])
        scan_data = packet([rasterize_page(reader.pages[pno - 1])])
        for kind, data in [(f'native_p{pno}', native_data), (f'scan_p{pno}', scan_data)]:
            for enabled in (False, True):
                print(json.dumps(evaluate_page(kind, data, expected, enabled)), flush=True)

    rss_kb = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    child_rss_kb = resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss
    print(json.dumps({'self_max_rss_mb': round(rss_kb / 1024, 1),
                      'child_max_rss_mb': round(child_rss_kb / 1024, 1)}), flush=True)


if __name__ == '__main__':
    main()
