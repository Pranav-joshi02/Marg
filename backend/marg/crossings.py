"""Officer-reviewed crossing dossiers. References always identify immutable source blocks."""
import re
from collections import defaultdict
from decimal import Decimal
from fastapi import HTTPException

from .validation import ALIAS, decimal, normalize
from .repository import uid, now

SLOTS = ('request', 'decision', 'mapping', 'schedule', 'drawing', 'takeoff', 'boq', 'omission', 'exclusion', 'response')
DECISIONS = ('requested', 'conditional', 'approved', 'rejected')
ROLES = {'schedule': {'schedule'}, 'drawing': {'drawing'}, 'boq': {'boq'}, 'omission': {'schedule'}}


class EvidenceIndex:
    def __init__(self, project, suggestions=False):
        self.blocks = {}
        self.rows = {}
        self.schedule_keys = defaultdict(list)
        self.passages = defaultdict(list)
        self.sources = {s['id']: s for s in project['sources']}
        for source in project['sources']:
            for block in source['blocks']:
                self.blocks[block['id']] = (source, block)
                words = str(block['raw'] or '').casefold().split() if suggestions else []
                if len(words) >= 10:
                    self.passages[' '.join(words)].append(block['id'])
            for row in source['records']:
                if suggestions and source['role'] == 'schedule':
                    fields = row['fields']
                    subject = next((b for k,b in fields.items() if ALIAS.get(k) == 'asset_id' and b['raw']), None)
                    if subject:
                        for key in ('asset_id', 'village', 'road_name'):
                            value = subject if key == 'asset_id' else fields.get(key)
                            if value and value['raw']:
                                self.schedule_keys[key, str(value['raw']).strip().casefold()].append(subject['id'])
                for block in row['fields'].values():
                    self.rows[block['id']] = row['fields']

    def ref(self, key, active):
        source, block = self.blocks[key]
        return {'id': key, 'source': source['id'], 'name': source['name'], 'locator': block['locator'],
                'value': block['raw'], 'field': block['field'], 'current': source['id'] in active,
                'dimension': block.get('dimension')}

    def values(self, key):
        return {k: str(v['raw']).strip() for k, v in self.rows.get(key, {}).items()
                if v['raw'] is not None and not v.get('formula')}


def new_case(title, passage, revision, actor):
    return {'id': uid(), 'title': title, 'history': [{'revision': revision, 'at': now(), 'actor': actor,
            'state': 'requested', 'condition': '', 'authority': '', 'links': {'request': passage},
            'origins': {}, 'reason': 'Registered source passage', 'version': 1}]}


def edit(case, edit, index, active, revision, actor):
    prev = case['history'][-1]
    if prev['version'] != edit.version or revision != edit.revision:
        raise HTTPException(409, 'The crossing or project revision changed. Reload before saving.')
    slot, block = edit.slot, edit.block
    if slot not in SLOTS or slot == 'request' and not block:
        raise HTTPException(422, 'A crossing requires its source passage.')
    links, origins = prev['links'].copy(), prev['origins'].copy()
    if block:
        entry = index.blocks.get(block)
        if not entry or entry[0]['id'] not in active:
            raise HTTPException(422, 'Select evidence from the current revision.')
        if slot in ROLES and entry[0]['role'] not in ROLES[slot]:
            raise HTTPException(422, 'The selected source role does not match this evidence type.')
        if slot == 'schedule' and not index.rows.get(block):
            raise HTTPException(422, 'Select a schedule record with source fields.')
        if edit.origin:
            origin = index.blocks.get(edit.origin)
            if not origin or origin[0]['id'] not in active or origin[0]['id'] == entry[0]['id']:
                raise HTTPException(422, 'Select the original passage in another active source.')
        links[slot] = block
    else:
        links.pop(slot, None)
    if slot in ('schedule', 'omission') and block:
        opposite = 'omission' if slot == 'schedule' else 'schedule'
        links.pop(opposite, None)
        origins.pop(opposite, None)
    origins.pop(slot, None)
    if block and edit.origin:
        origins[slot] = edit.origin
    state = prev['state']
    condition, authority = prev['condition'], prev['authority']
    if slot == 'decision':
        state = edit.state if block else 'requested'
        condition, authority = (edit.condition.strip(), edit.authority.strip()) if block else ('', '')
        if state not in DECISIONS or (state == 'conditional' and not condition) or (block and not authority):
            raise HTTPException(422, 'Record the decision, authority and any outstanding condition.')
    case['history'].append({'revision': revision, 'at': now(), 'actor': actor, 'state': state, 'condition': condition,
                            'authority': authority, 'links': links, 'origins': origins,
                            'reason': edit.reason, 'version': prev['version'] + 1})


def quantities(index, takeoff, boq):
    """Supported family: rectangular concrete take-off, cubic metres, INR per cubic metre."""
    measure, price = index.values(takeoff), index.values(boq)
    if any(index.blocks[k][0]['status'] != 'parsed' for k in (takeoff, boq)):
        return None
    if not measure.get('item_id') or measure['item_id'] != price.get('item_id'):
        return None
    if price.get('unit') not in ('m3', 'm³') or price.get('currency') != 'INR':
        return None
    values = [decimal(measure.get(k)) for k in ('length_m', 'width_m', 'depth_m')]
    rate = decimal(price.get('rate') or price.get('unit_rate'))
    if rate is None or rate < 0 or any(v is None or v <= 0 for v in values):
        return None
    length, width, depth = values
    return {'item': price['item_id'], 'volume': str(length * width * depth), 'rate': str(rate),
            'dimensions': [str(v) for v in values]}


def describe(case, version, index, active):
    links = {slot: index.ref(block, active) for slot, block in version['links'].items()}
    valid = {slot: ref['id'] for slot, ref in links.items() if ref['current']}
    state = version['state'] if 'decision' in valid else 'requested'
    questions = []
    if 'request' not in valid:
        questions.append('Identify the consultation passage in the current revision.')
    if state == 'requested':
        questions.append('Supply the recorded decision on this crossing request.')
    if state == 'conditional':
        questions.append('Supply the signed disposition of the condition: ' + version['condition'])
    if state == 'approved' and 'exclusion' not in valid:
        for slot, question in [('schedule', 'Identify the structure schedule row, including any revised asset name.'),
                               ('drawing', 'Identify the GAD view and dimension for this crossing.'),
                               ('takeoff', 'Supply the crossing-specific measurement sheet supporting the BOQ allocation.'),
                               ('boq', 'Identify the priced BOQ item and its measurement unit.')]:
            if slot == 'schedule' and 'omission' in valid:
                questions.append('Confirmed schedule omission: request a revised structure schedule or a signed scope exclusion.')
            elif slot not in valid:
                questions.append(question)
    row = index.values(valid.get('schedule'))
    fields = {ALIAS.get(k, k): (k, v) for k, v in row.items()}
    station_key, station_raw = fields.get('chainage_m', ('', None))
    station, _ = normalize('chainage_m', station_key, station_raw)
    system = fields.get('chainage_system', ('', ''))[1].lower()
    request_row = index.values(valid.get('request'))
    requested_system = request_row.get('chainage_system', '').lower()
    if state in ('approved', 'conditional') and requested_system and system and requested_system != system and 'mapping' not in valid:
        questions.append(f'Supply the chainage mapping between {requested_system} and {system} for this crossing.')
    label = fields.get('asset_id', ('', ''))[1].upper()
    cost = quantities(index, valid['takeoff'], valid['boq']) if {'takeoff', 'boq'} <= valid.keys() else None
    if state == 'approved' and {'takeoff', 'boq'} <= valid.keys() and not cost and 'exclusion' not in valid:
        questions.append('Reconcile the take-off item, dimensions, BOQ unit, currency and rate.')
    # A documented source chain may have multiple mentions but only one known origin.
    matches = defaultdict(list)
    if 'schedule' not in valid and 'omission' not in valid and state in ('approved','conditional'):
        for key, term in [('asset_id', request_row.get('crossing') or request_row.get('asset_id') or case['title']),
                          ('village', request_row.get('village')), ('road_name', request_row.get('road_name'))]:
            if term:
                for candidate in index.schedule_keys[key, term.strip().casefold()]:
                    if index.blocks[candidate][0]['id'] in active:
                        matches[candidate].append(key)
    candidates = [{'evidence': index.ref(key, active), 'basis': fields} for key,fields in matches.items()]
    repeats = []
    for slot, ref in links.items():
        normalized = ' '.join(str(ref['value'] or '').casefold().split())
        for other in index.passages.get(normalized, ()):
            other_source = index.blocks[other][0]['id']
            if other_source != ref['source'] and other_source in active:
                repeats.append({'slot': slot, 'evidence': index.ref(other, active)})
                break
    origins = {slot: index.ref(block, active) for slot, block in version['origins'].items()}
    references = {}
    for slot, ref in links.items():
        if slot in origins:
            references.setdefault(origins[slot]['source'], set()).add(ref['source'])
    provenance = [{'origin': index.sources[root]['name'], 'mentions': sorted(index.sources[s]['name'] for s in mentions)}
                  for root, mentions in references.items()]
    return {'id': case['id'], 'title': case['title'], 'derivations': provenance, 'candidates': candidates, 'repeats': repeats, 'version': version['version'], 'state': state,
            'authority': version['authority'], 'condition': version['condition'], 'links': links, 'origins': origins,
            'chainage': float(station) if station is not None and system else None, 'system': system,
            'requested_system': requested_system, 'requested_station': request_row.get('chainage') or request_row.get('chainage_m'),
            'asset': f'{system}:{label}' if system and label else None, 'questions': questions, 'cost': cost,
            'reason': version['reason'], 'actor': version['actor']}


def draft_impact(cost, dimensions):
    if not cost:
        raise HTTPException(422, 'Verify a compatible take-off and INR BOQ rate before previewing a change.')
    numbers = [decimal(v) for v in dimensions]
    if any(v is None or v <= 0 or v > 100000 for v in numbers):
        raise HTTPException(422, 'Enter three positive dimensions in metres within the supported range.')
    after = numbers[0] * numbers[1] * numbers[2]
    delta = after - Decimal(cost['volume'])
    return {'volume': str(after), 'delta': str(delta), 'amount': str(delta * Decimal(cost['rate']))}


def suggestions(project, active, registered):
    """Offer source passages for officer triage; textual mentions never create commitments."""
    crossing = re.compile(r'\b(?:underpass(?:es)?|culverts?|crossings?|overpass(?:es)?)\b', re.I)
    action = re.compile(r'\b(?:request\w*|propos\w*|approv\w*|reject\w*|accept\w*|recommend\w*|provide|retain|omit\w*)\b', re.I)
    for source in project['sources']:
        if source['id'] not in active or source['role'] not in ('report', 'other'):
            continue
        for b in source['blocks']:
            raw = str(b['raw'] or '')
            if b['id'] not in registered and crossing.search(raw) and action.search(raw):
                yield {'id': b['id'], 'source': source['id'], 'name': source['name'], 'locator': b['locator'],
                       'value': raw, 'current': True}
