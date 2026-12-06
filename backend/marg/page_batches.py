"""Checkpoint bounded page batches. Keep full evidence outside transactional workspace JSON."""
from collections import defaultdict
from hashlib import sha256
from importlib import metadata
import gzip
import json
import os
from pathlib import Path
import shutil
from uuid import uuid4, uuid5, NAMESPACE_URL

from . import config
from .repository import put_blob


def extract_batches(source, data, pdf, reader):
    from .extraction import PDF_OCR_PAGE_LIMIT
    size = 24
    total = len(pdf.pages)
    identity = source.get('key','').split('/')[0] or 'evaluation'
    versions = [metadata.version('pypdf')]
    digest = sha256(data).hexdigest()
    adapters = ('page_batches.py','extraction.py','cost_register.py','curve_register.py','pdf_layout.py','dimensions.py','validation.py')
    signature = sha256(b''.join(Path(__file__).with_name(name).read_bytes() for name in adapters)).hexdigest()
    options = [digest, source['role'], os.getenv('MARG_ENABLE_OCR','0'), versions,
               shutil.which('pdftoppm'), shutil.which('tesseract'), signature]
    cache = config.ROOT / 'checkpoints' / sha256(json.dumps([identity,options]).encode()).hexdigest()
    cache.mkdir(parents=True, exist_ok=True)
    batches = source['page_batches'] = []
    stats = source['coverage']
    stats.update(pages=total,inspected=0,regions=0,unresolved=0,table_rows=0,ocr_pages_selected=0,ocr_pages_deferred=0)
    header = None
    def process(first,last):
        nonlocal header
        remaining = PDF_OCR_PAGE_LIMIT - stats['ocr_pages_selected']
        stamp = sha256(json.dumps([header, remaining]).encode()).hexdigest()[:16]
        path = cache / f'{first}-{last}-{stamp}.json.gz'
        packet = None
        if path.exists():
            try:
                packet = json.loads(gzip.decompress(path.read_bytes()))
            except (OSError, ValueError, EOFError):
                packet = None
        if packet is None:
            packet = dict(role=source['role'],blocks=[],records=[],status='parsed',diagnostics=[])
            reader(packet,data,pdf=pdf,first=first,last=last,header=header,ocr_budget=remaining)
            if packet['coverage'].get('overflow') and first < last:
                mid = (first+last)//2
                process(first,mid)
                process(mid+1,last)
                return
            blob = gzip.compress(json.dumps(packet, separators=(',',':')).encode(),mtime=0)
            retry_fields = {'OCR unavailable', 'OCR crop unavailable', 'page extraction error', 'render unavailable'}
            if not packet['coverage'].get('overflow') and not any(b['field'] in retry_fields for b in packet['blocks']):
                tmp = path.with_suffix('.'+uuid4().hex)
                tmp.write_bytes(blob)
                tmp.replace(path)
        else:
            blob = path.read_bytes()
        header = packet.get('continuation_header')
        blobkey = f'{identity}/extraction/{sha256(blob).hexdigest()}.gz'
        put_blob(blobkey,blob,'application/gzip')
        cov = packet['coverage']
        for key in ('ocr_pages_selected', 'ocr_pages_deferred'):
            stats[key] += cov.get(key, 0)
        batches.append(dict(first=first,last=last,key=blobkey,inspected=cov['inspected'],blocks=len(packet['blocks'])))
        for key in ('inspected','regions','unresolved','table_rows'):
            stats[key] += cov[key]
        # Re-key cached IDs per source instance; two uploads can share immutable extraction output.
        def block_id(value):
            return str(uuid5(NAMESPACE_URL,source['id']+'/'+value))
        index = {}
        grouped = defaultdict(list)
        for record in packet['records']:
            for b in record['fields'].values():
                old = b['id']
                if old not in index:
                    index[old] = dict(b,id=block_id(old))
                    source['blocks'].append(index[old])
            source['records'].append(dict(record,fields={k:index[b['id']] for k,b in record['fields'].items()}))
        for b in packet['blocks']:
            if b['id'] in index:
                continue
            if b['field'] in ('text','unmapped columns','unassigned visual region'):
                grouped[b['locator'].split(' / ')[0].split(' aligned text')[0].split(' region')[0], b['field']].append(b)
            else:
                source['blocks'].append(dict(b,id=block_id(b['id'])))
        for (locator,field),items in grouped.items():
            text = '\n'.join(str(b['raw']) for b in items) if field=='text' else f'{len(items)} regions; inspect original page and batch evidence.'
            source['blocks'].append(dict(id=block_id(items[0]['id']),locator=locator,field=field,raw=text,
                                         method=items[0].get('method'), review_required=field!='text',batch_first=first))
    for first in range(1,total+1,size):
        process(first,min(first+size-1,total))
    stats['unresolved_regions'] = stats['unresolved']
    stats['unresolved'] = sum(bool(b.get('review_required')) for b in source['blocks'])
    if stats['unresolved'] or stats['inspected']!=total:
        source['status']='partial'
        source['diagnostics'].append(f"{stats['inspected']} of {total} pages inspected; {stats['unresolved_regions']} regions flagged during extraction.")
