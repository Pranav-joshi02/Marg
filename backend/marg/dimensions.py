"""Recognize simple, horizontal dimension strings with two witness lines in vector PDFs."""
from collections import defaultdict
from math import isfinite
import re


def page_content(page, number, drawing):
    resources = page.get('/Resources')
    if not drawing or page.rotation or (resources and '/XObject' in resources.get_object()):
        return page.extract_text() or '', []
    segments, pending, labels = [], [], []
    cursor = None
    overflow = False

    def point(x, y, matrix):
        a, b, c, d, e, f = map(float, matrix)
        return (float(x) * a + float(y) * c + e, float(x) * b + float(y) * d + f)

    def operand(op, args, cm, tm):
        nonlocal cursor, overflow
        if overflow:
            return
        if op == b'm':
            cursor = point(*args, cm)
        elif op == b'l' and cursor is not None:
            end = point(*args, cm)
            if all(isfinite(v) for v in (*cursor, *end)):
                pending.append((*cursor, *end))
            cursor = end
        elif op in (b'S', b's', b'B', b'B*', b'b', b'b*'):
            segments.extend(pending)
            pending.clear()
            cursor = None
        elif op in (b'n', b'f', b'F', b'f*'):
            pending.clear()
            cursor = None
        elif op in (b'c', b'v', b'y', b'h', b're'):
            cursor = None
        if len(pending) + len(segments) > 3500:
            overflow = True

    def label(text, cm, tm, font, size):
        raw = text.strip()
        if len(labels) < 300 and re.fullmatch(r'\d+(?:\.\d+)?\s*(?:m|mm|cm)', raw):
            labels.append((raw, *point(tm[4], tm[5], cm)))

    text = page.extract_text(visitor_operand_before=operand, visitor_text=label) or ''
    if overflow:
        return text, []
    vertical = defaultdict(list)
    for x, y, u, v in segments:
        if abs(u - x) < .5 and abs(v - y) >= 4:
            vertical[round(x)].append((min(y, v), max(y, v)))
    def witness(x, y):
        return any(low <= y + 1 and high >= y - 1 for k in range(round(x)-1, round(x)+2)
                   for low, high in vertical[k])
    horizontal = [(min(x,u), y, max(x,u)) for x,y,u,v in segments if abs(y-v) < .5 and abs(x-u) >= 10
                  and witness(x, y) and witness(u, y)]
    result = []
    for raw, x, y in labels:
        matches = [(a,b,c) for a,b,c in horizontal if a < x < c and 0 <= y-b <= 16]
        if len(matches) != 1:
            continue
        a,b,c = matches[0]
        context = [s for s in segments if min(s[0],s[2]) <= c+16 and max(s[0],s[2]) >= a-16
                   and min(s[1],s[3]) <= y+20 and max(s[1],s[3]) >= b-20][:120]
        result.append({'raw': raw, 'field': 'dimension candidate', 'locator': f'Page {number} · dimension at ({x:.1f}, {y:.1f})',
                       'dimension': {'line': [a,b,c,b], 'label': [x,y], 'context': context}})
    return text, result
