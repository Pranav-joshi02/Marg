"""Compare native and rasterized NH999 excerpts using the production PDF reader.

Run from backend: python ../test/benchmark_nh999_ocr.py
"""
from collections import Counter
from io import BytesIO
import json
import os
from pathlib import Path
import re
import shutil
import sys
from time import perf_counter

from pypdf import PdfReader, PdfWriter

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'backend'))
from marg.extraction import extract_pdf
from marg.pdf_layout import previews
from marg.validation import source_facts


def packet(pages):
    writer = PdfWriter()
    for page in pages:
        writer.add_page(page)
    stream = BytesIO()
    writer.write(stream)
    return stream.getvalue()


def measure(name, data, enabled):
    os.environ['MARG_ENABLE_OCR'] = str(int(enabled))
    source = dict(id='benchmark', name=name, role='report', status='parsed',
                  blocks=[], records=[], diagnostics=[])
    start = perf_counter()
    extract_pdf(source, data)
    seconds = perf_counter() - start
    # Independent labels transcribed from schedule p74 and plan p1203.
    expected = {'HC-01': '2000', 'HC-02': '600'}
    found = set()
    wrong = set()
    for fact in source_facts(source):
        asset = (fact['asset'] or '').split(':')[-1]
        if asset in expected and fact['usable'] and fact['key'] == 'radius_m':
            if fact['value'] == expected[asset] and fact['unit'] == 'm':
                found.add(asset)
            else:
                wrong.add((asset, fact['value'], fact['unit']))
    fields = Counter(b['field'] for b in source['blocks'])
    recognized = set()
    for block in source['blocks']:
        if block['field'] != 'OCR candidate':
            continue
        for asset, radius in re.findall(r'\b(HC-\d+)\s+R\s*=\s*(\d+)\s*m\b', block['raw'], re.I):
            if expected.get(asset.upper()) == radius:
                recognized.add(asset.upper())
    return dict(sample=name, ocr_enabled=enabled, seconds=round(seconds, 3),
                correct_unique_assets=len(found), labelled_assets=len(expected),
                incorrect_radius_assignments=len(wrong), ocr_candidate_lines=fields['OCR candidate'],
                correct_plan_labels_in_ocr_text=len(recognized),
                unavailable_diagnostics=fields['OCR unavailable'] + fields['OCR crop unavailable'])


def main():
    master = PdfReader(ROOT / 'test/Synthetic_DPR_NH999_Master.pdf')
    schedule, plan = master.pages[73], master.pages[1202]
    rendered = previews(packet([plan]), 1, scale=1800)
    try:
        image = next(rendered)
    finally:
        rendered.close()
    if image is None:
        raise RuntimeError('Poppler is required to construct the scan control.')
    raster = BytesIO()
    image.save(raster, format='PDF', resolution=150)
    scan = PdfReader(raster).pages[0]
    print(json.dumps({'tesseract_available': bool(shutil.which('tesseract'))}))
    for name, pages in [('native_schedule_p74', [schedule]), ('native_plan_p1203', [plan]),
                        ('scan_of_p1203', [scan]), ('mixed_p74_and_scan', [schedule, scan])]:
        data = packet(pages)
        for enabled in (False, True):
            print(json.dumps(measure(name, data, enabled)))


if __name__ == '__main__':
    main()
