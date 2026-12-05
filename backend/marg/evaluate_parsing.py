"""Evaluate local PDF extraction against a human-labelled JSON manifest."""
import argparse
from collections import Counter
import json
from pathlib import Path
import re
from time import perf_counter

from .extraction import extract_pdf
from .validation import source_facts


def overlap(a, b):
    both = max(0, min(a[2], b[2])-max(a[0], b[0])) * max(0, min(a[3], b[3])-max(a[1], b[1]))
    union = (a[2]-a[0])*(a[3]-a[1]) + (b[2]-b[0])*(b[3]-b[1]) - both
    return both/union if union else 0


def measure(path, sample):
    source = {'id': 'evaluation', 'name': path.name, 'role': sample['role'], 'status': 'parsed',
              'blocks': [], 'records': [], 'diagnostics': []}
    start = perf_counter()
    extract_pdf(source, path.read_bytes())
    elapsed = perf_counter() - start
    columns = ('asset', 'key', 'value', 'unit')
    keys = set(sample['scored_fields'])
    expected = Counter(tuple(f[k] for k in columns) for f in sample['facts'])
    predicted = Counter(tuple(f[k] for k in columns) for f in source_facts(source) if f['usable'] and f['key'] in keys)
    correct = sum((predicted & expected).values())
    missing = expected - predicted
    extra = predicted - expected
    # Match remaining values across assets only after exact assignments are removed.
    def without_asset(counts):
        values = Counter()
        for (_, key, value, unit), count in counts.items():
            values[key, value, unit] += count
        return values
    wrong_asset_candidates = sum((without_asset(missing) & without_asset(extra)).values())
    blocks = source['blocks']
    candidates = [(int(m[1]), b) for b in blocks if (m := re.match(r'^Page (\d+)\b', b['locator']))]
    used, missed, silent = set(), [], []
    for label in sample.get('regions', []):
        matches = [(overlap(b['bbox'], label['bbox']), i) for i,(page,b) in enumerate(candidates)
                   if i not in used and page == label['page'] and b.get('bbox') and b['field'] in label['accept_fields']]
        score, index = max(matches, default=(0, -1))
        if score >= .5:
            used.add(index)
        else:
            missed.append(label)
            if not any(page == label['page'] and b.get('review_required') for page,b in candidates):
                silent.append(label)
    pages = source['coverage']['pages']
    return {'file':path.name,'facts_correct':correct,'automatically_assigned':sum(predicted.values()),
            'labelled_facts':sum(expected.values()), 'assignment_precision':correct/sum(predicted.values()) if predicted else None,
            'automatic_recall':correct/sum(expected.values()) if expected else None,
            'unmatched_labels':sum(missing.values()), 'unexpected_assignments':sum(extra.values()),
            'possible_wrong_asset_assignments':wrong_asset_candidates,
            'regions_found':len(used),'regions_labelled':len(sample.get('regions',[])),
            'missed_regions':missed,'misses_on_unflagged_pages':silent,'seconds_per_page':elapsed/pages if pages else None,
            'review_items':source['coverage']['unresolved']}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('manifest', type=Path)
    manifest = parser.parse_args().manifest
    for sample in json.loads(manifest.read_text(encoding='utf8')):
        print(json.dumps(measure(manifest.parent / sample['file'], sample), ensure_ascii=True))


if __name__ == '__main__':
    main()
