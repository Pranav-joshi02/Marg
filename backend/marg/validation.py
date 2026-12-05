from collections import Counter, defaultdict
from decimal import Decimal, InvalidOperation
from hashlib import sha256
from itertools import groupby
import json
import re

from .repository import now, uid

FIELDS = {
    'asset_id': ('asset_id', 'structure_id', 'bridge_id', 'item_id', 'item_code'),
    'span_m': ('span_m', 'span_ft', 'span', 'span_length_m'),
    'clear_span_m': ('clear_span_m', 'clear_span'),
    'overall_length_m': ('overall_length_m', 'overall_length'),
    'width_m': ('width_m', 'width_ft', 'width'),
    'chainage_m': ('chainage_m', 'chainage', 'station'),
    'chainage_system': ('chainage_system', 'station_system'),
    'asset_type': ('asset_type', 'structure_type'),
    'quantity': ('quantity', 'qty'),
    'rate': ('rate', 'unit_rate'),
    'analysis_rate': ('analysis_rate',),
    **{k:(k,) for k in ('component_quantity','component_rate','component_amount','direct_cost')},
    'amount': ('amount', 'total_amount'),
    'latitude': ('latitude', 'lat'),
    'longitude': ('longitude', 'lon', 'lng'),
    'radius_m': ('radius_m',),
    **{k:(k,) for k in ('transition_m','circular_length_m','superelevation_pct','deflection_deg',
                        'pi_station','ts_station','sc_station','cs_station','st_station')},
    'gradient_pct': ('gradient_pct',),
    'elevation_m': ('elevation_m',),
}
ALIAS = {alias: key for key, aliases in FIELDS.items() for alias in aliases}
METRIC = {'span_m', 'clear_span_m', 'overall_length_m', 'width_m', 'chainage_m', 'radius_m', 'elevation_m'}
STATIONS = {'pi_station','ts_station','sc_station','cs_station','st_station'}
METRIC.update({'transition_m','circular_length_m'})
NUMERIC = METRIC | STATIONS | {'quantity', 'rate', 'analysis_rate', 'amount', 'latitude', 'longitude', 'gradient_pct','superelevation_pct','deflection_deg',
                    'component_quantity','component_rate','component_amount','direct_cost'}
DEMO_RULES = [
    {'id': 'SPAN', 'title': 'Schedule span reconciliation', 'field': 'span_m', 'operator': 'compare', 'tolerance': '0.10', 'severity': 'Major'},
    {'id': 'WIDTH', 'title': 'Schedule width reconciliation', 'field': 'width_m', 'operator': 'compare', 'tolerance': '0.10', 'severity': 'Major'},
    {'id': 'BOQ', 'title': 'BOQ line amount', 'field': 'amount', 'operator': 'product', 'tolerance': '0.01', 'severity': 'Major'},
]


def decimal(value):
    try:
        number = Decimal(str(value).strip())
        return number if number.is_finite() and abs(number) <= Decimal('1e15') else None
    except (InvalidOperation, ValueError):
        return None


def normalize(key, alias, raw):
    if raw is None:
        return None, None
    if key not in NUMERIC:
        return str(raw).strip(), None
    text = str(raw).strip()
    if ',' in text:
        # A lone separator can denote a decimal or a thousands group; Indian 2,2,3 grouping has >= 2 commas.
        western = re.fullmatch(r'[+-]?\d{1,3}(?:,\d{3})+(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
        indian = re.fullmatch(r'[+-]?\d{1,2}(?:,\d{2})+,\d{3}(?:\.\d+)?\s*(?:m|mm|cm|km|ft|%)?', text, re.I)
        if not (western or indian) or (text.count(',') == 1 and '.' not in text):
            return None, None
        text = text.replace(',', '')
    if key == 'chainage_m' or key in STATIONS:
        station = re.fullmatch(r'(?:(?:ch\.?|km)\s*)?(\d+)\s*\+\s*(\d{1,3}(?:\.\d+)?)', text, re.I)
        if station:
            return str(Decimal(station[1]) * 1000 + Decimal(station[2])), 'm'
        km = re.fullmatch(r'km\s+(\d+(?:\.\d+)?)', text, re.I)
        if km:
            return str(Decimal(km[1]) * 1000), 'm'
    if key in STATIONS:
        return None, None
    if key in METRIC:
        match = re.fullmatch(r'([+-]?[0-9]+(?:\.[0-9]+)?)\s*(m|mm|cm|km|ft)?', text, re.I)
        if not match:
            return None, None
        value = decimal(match[1])
        unit = match[2].lower() if match[2] else 'm' if alias.endswith('_m') else 'ft' if alias.endswith('_ft') else None
        if value is None or unit is None:
            return None, None
        return str(value * {'m': Decimal(1), 'mm': Decimal('.001'), 'cm': Decimal('.01'), 'km': Decimal(1000), 'ft': Decimal('.3048')}[unit]), 'm'
    unit = {'gradient_pct':'%', 'superelevation_pct':'%', 'deflection_deg':'deg'}.get(key)
    value = decimal(text.removesuffix('%') if unit == '%' else text)
    return (str(value), unit) if value is not None else (None, None)


def active_sources(project):
    active = set(project['active'])
    return [source for source in project['sources'] if source['id'] in active]


def source_facts(source):
    recorded = set()
    for row, record in enumerate(source['records']):
        # The physical cell keeps its header even when the dictionary key needed a suffix.
        cells = [(re.sub(r'[^a-z0-9]+', '_', b['field'].lower()).strip('_'), b)
                 for b in record['fields'].values()]
        identities = {str(b['raw']).strip().upper() for k, b in cells if ALIAS.get(k) == 'asset_id' and b['raw']}
        systems = {str(b['raw']).strip().lower() for k, b in cells if ALIAS.get(k) == 'chainage_system' and b['raw']}
        identity = None
        if len(identities) == 1 and len(systems) <= 1 and not any(
                b.get('formula') for k, b in cells if ALIAS.get(k) in ('asset_id', 'chainage_system')):
            identity = f'{next(iter(systems), "unspecified")}:{next(iter(identities))}'
        for alias, block in cells:
            key = ALIAS.get(alias, f'generic.{alias}')
            value, unit = normalize(key, alias, block.get('numeric_value', block['raw']))
            fact = make_fact(block, source, key, value, unit, identity, row)
            if block.get('section_role'):
                fact['section_role'] = block['section_role']
                fact['role'] = block['section_role']
            if block.get('formula'):
                fact.update(usable=False, status='unresolved')
            yield fact
            recorded.add(block['id'])
    for block in source['blocks']:
        if block['id'] not in recorded:
            yield make_fact(block, source, 'generic.' + block['field'], block['raw'], None, None, None)


def facts_and_assets(sources, retained=()):
    by_source = defaultdict(list)
    for fact in retained:
        by_source[fact['source']].append(fact)
    facts, assets = [], {}
    stations, points = defaultdict(set), defaultdict(set)
    for source in sources:
        materialized = by_source.get(source['id']) or source_facts(source)
        for _, group in groupby(materialized, key=lambda f: f['row']):
            row = list(group)
            facts.extend(row)
            identity = row[0]['asset']
            if not identity:
                continue
            system = next((str(f['raw']).strip().lower() for f in row if f['key'] == 'chainage_system' and f['raw']), 'unspecified')
            label = next(str(f['raw']).strip().upper() for f in row if f['key'] == 'asset_id' and f['raw'])
            asset = assets.setdefault(identity, {'id': identity, 'label': label, 'system': system,
                                                  'chainage': None, 'type': 'Asset', 'point': None})
            coordinates = defaultdict(set)
            for fact in row:
                key = fact['key']
                if key == 'asset_type' and fact['usable'] and fact['value']:
                    asset['type'] = fact['value']
                if ((key == 'chainage_m' and source['role'] == 'schedule') or
                    (key == 'pi_station' and fact['role'] == 'curve_schedule')) and fact['usable']:
                    stations[identity].add(Decimal(fact['value']))
                if source['role'] in ('schedule', 'alignment') and key in ('latitude', 'longitude'):
                    coordinates[key].add(Decimal(fact['value']) if fact['usable'] else None)
            if coordinates:
                lat, lon = coordinates['latitude'], coordinates['longitude']
                point = None
                if len(lat) == len(lon) == 1 and None not in lat and None not in lon:
                    y, x = next(iter(lat)), next(iter(lon))
                    if -90 <= y <= 90 and -180 <= x <= 180:
                        point = (x, y)
                points[identity].add(point)
    for identity, values in stations.items():
        if len(values) == 1:
            assets[identity]['chainage'] = float(next(iter(values)))
    for identity, candidates in points.items():
        if len(candidates) == 1 and None not in candidates:
            assets[identity]['point'] = list(map(float, next(iter(candidates))))
    return facts, sorted(assets.values(), key=lambda a: (a['chainage'] is None, a['chainage'] or 0, a['label']))


def make_fact(block, source, key, value, unit, identity, index):
    return {'id': block['id'], 'key': key, 'raw': block['raw'], 'value': value, 'unit': unit, 'formula': block.get('formula'),
            'asset': identity, 'row': index, 'role': source['role'], 'source': source['id'], 'source_name': source['name'],
            'locator': block['locator'], 'status': 'extracted' if value is not None and not block.get('review_required') else 'unresolved',
            **{k: block[k] for k in ('method', 'derived_from') if k in block},
            'usable': value is not None and not block.get('review_required') and (source['status'] == 'parsed' or (
                source['status'] == 'partial' and block.get('method') in ('native_pdf', 'native_office', 'officer_verified') and
                ('coverage' in source or any('lack native text' in issue for issue in source['diagnostics']))))}


def make_check(rule, asset, comparison, outcome, inputs, trace):
    return {'key': f'{rule["id"]}:{asset}:{comparison}', 'rule': rule['id'], 'rule_version': rule.get('version', 1),
            'title': rule['title'], 'asset': asset, 'category': comparison, 'outcome': outcome, 'inputs': inputs, 'trace': trace,
            'severity': rule['severity'], 'clause': rule.get('clause'), 'tolerance': rule['tolerance']}


def source_lineages(project):
    lineage = {}
    for source in project['sources']:
        lineage[source['id']] = lineage.get(source.get('supersedes'), source['id'])
    return lineage


def boq_key(rule, source, row, asset, count, lineage):
    identity = [lineage[source], asset] if asset and count == 1 else [source, row]
    return json.dumps([rule, 'boq', *identity], separators=(',', ':'))


def evaluate(project, facts, assets, previous=None):
    rules = [rule for rule in project['rules'] if rule['state'] == 'active']
    indexed = defaultdict(list)
    rows = defaultdict(lambda: defaultdict(list))
    source_roles = {source['role'] for source in active_sources(project) if source['status'] == 'parsed'}
    for fact in facts:
        if fact['asset']:
            indexed[fact['asset'], fact['role'], fact['key']].append(fact)
        if fact['role'] == 'boq' and fact['row'] is not None:
            rows[fact['source'], fact['row']][fact['key']].append(fact)
    checks = []
    previous = previous or {}
    lineage = source_lineages(project)
    item_counts = Counter((source, group['asset_id'][0]['asset'])
                          for (source, _), group in rows.items() if group.get('asset_id'))

    def calculate(rule, asset, category, inputs, count, unique=True, key=None):
        key = key or f'{rule["id"]}:{asset}:{category}'
        old = previous.get(key)
        if (old and old['rule_version'] == rule.get('version', 1) and old['category'] == category
                and [i['id'] for i in old['inputs']] == [i['id'] for i in inputs]
                and old.get('unique_inputs') == unique):
            return old.copy()
        result = numeric_check(rule, asset, category, inputs, count, unique)
        result.update(key=key, unique_inputs=unique)
        return result
    for role in project['manifest']:
        rule = {'id': 'COVERAGE', 'severity': 'Advisory', 'title': 'Submission completeness', 'tolerance': '0'}
        present = role in source_roles
        checks.append(make_check(rule, None, role, 'pass' if present else 'insufficient_evidence', [], 'Parsed source available.' if present else f'No parsed {role} source is available.'))
    for rule in rules:
        if rule['operator'] == 'product':
            for (source, row), group in rows.items():
                ref = next(iter(group.values()))[0]
                operands = [group[k] for k in ('quantity', 'rate', 'amount')]
                inputs = [fact for candidates in operands for fact in candidates]
                asset = ref['asset']
                # Only uniquely identified items can follow a replacement across row moves.
                key = boq_key(rule['id'], source, row, asset, item_counts[source, asset], lineage)
                check = calculate(rule, asset, f'boq:{ref["source_name"]}:{row}', inputs, 3,
                                  all(len(candidates) == 1 for candidates in operands), key)
                check.update(source=source, row=row)
                checks.append(check)
        elif rule['operator'] == 'minimum':
            for asset in assets:
                inputs = indexed[asset['id'], 'schedule', rule['field']]
                checks.append(calculate(rule, asset['id'], 'technical', inputs, 1))
        else:
            for asset in assets:
                asset_id = asset['id']
                relevant = any(indexed[asset_id, role, key] for role in ('schedule', 'drawing', 'report') for key in (rule['field'], 'asset_id'))
                if not relevant:
                    continue
                for role in ('drawing', 'report'):
                    if role not in project['manifest'] and role not in source_roles:
                        continue
                    left = indexed[asset_id, 'schedule', rule['field']]
                    right = indexed[asset_id, role, rule['field']]
                    if asset['system'] == 'unspecified' and left and right:
                        checks.append(make_check(rule, asset_id, f'schedule vs {role}', 'insufficient_evidence', left + right,
                                                 'Verify asset identity: chainage reference system is unspecified.'))
                    else:
                        checks.append(calculate(rule, asset_id, f'schedule vs {role}', left + right, 2, len(left) == 1 and len(right) == 1))
    checks.extend(embedded_cost_checks(facts, rules, lineage, item_counts))
    checks.extend(curve_plan_checks(facts, lineage))
    return checks


def curve_plan_checks(facts, lineage):
    curves = defaultdict(lambda: defaultdict(lambda: defaultdict(list)))
    for fact in facts:
        role = fact.get('section_role')
        if role in ('curve_schedule', 'curve_plan') and fact['asset']:
            curves[fact['source'], fact['asset']][role][fact['key']].append(fact)
    for (source, asset), roles in curves.items():
        schedule, plan = roles['curve_schedule'], roles['curve_plan']
        reason = None
        for key, label in [('asset_id', 'curve ID'), ('generic.printed_revision', 'printed revision'),
                           ('pi_station', 'PI station')]:
            left, right = schedule[key], plan[key]
            if len(left) != 1 or len(right) != 1:
                reason = f'One schedule and one plan {label} are required.'
                break
            if not (left[0]['usable'] and right[0]['usable'] and left[0]['value'] == right[0]['value']):
                reason = f'The schedule and plan {label} must be verified and agree.'
                break
        for key, label in [('radius_m','radius'), ('transition_m','transition length'),
                           ('superelevation_pct','superelevation')]:
            rule = dict(id='X04', title=f'Printed curve {label} agreement', severity='Advisory',
                        tolerance='0', operator='compare')
            operands = schedule[key] + plan[key]
            check = numeric_check(rule,asset,key,operands,2,
                                  reason is None and len(schedule[key])==len(plan[key])==1)
            if reason:
                check['trace'] = reason
            check['key'] = json.dumps(['X04', lineage[source], asset, key], separators=(',',':'))
            yield check


def embedded_cost_checks(facts, rules, lineage, item_counts):
    """Internal INR consistency checks on recognized priced tables inside a document."""
    records = defaultdict(lambda: defaultdict(list))
    for fact in facts:
        if fact.get('section_role') in ('boq', 'rate_analysis', 'rate_component'):
            records[fact['source'], fact['row']][fact['key']].append(fact)
    analyses = defaultdict(list)
    components = defaultdict(list)
    billed = []
    for (source,row), group in records.items():
        identifier = group['asset_id']
        if len(identifier) != 1:
            continue
        asset = identifier[0]['asset']
        if identifier[0]['role'] == 'rate_analysis':
            analyses[source,asset].append(group)
        elif identifier[0]['role'] == 'rate_component':
            components[source,asset].append(group)
        else:
            billed.append((source,row,asset,group))
    checks = []
    for (source, asset), groups in components.items():
        # The header and footer must belong to the same page and item.
        for analysis in analyses[source,asset]:
            footer = analysis['direct_cost']
            if len(footer) != 1:
                continue
            page = footer[0]['locator'].split(' / ')[0]
            lines = [g for g in groups if g['asset_id'][0]['locator'].split(' / ')[0] == page]
            amounts = []
            for group in lines:
                operands = [f for k in ('component_quantity','component_rate','component_amount') for f in group[k]]
                if len(operands) != 3:
                    continue
                qty, rate, amount = [decimal(f['value']) for f in operands]
                if None in (qty,rate,amount):
                    continue
                # Bound the effect of rounding both printed operands to their displayed precision.
                dq, dr, da = [Decimal(1).scaleb(v.as_tuple().exponent)/2 for v in (qty,rate,amount)]
                tolerance = abs(rate)*dq + abs(qty)*dr + dq*dr + da
                rule = dict(id='B03',title='Printed rate component extension (INR)',operator='product',severity='Major',tolerance=str(tolerance))
                label = group['generic.component'][0]['value']
                comparison = f"component:{source}:{group['asset_id'][0]['row']}:{label}"
                checks.append(numeric_check(rule,asset,comparison,operands,3,bool(re.search(r'\([^()]+\)$',label))))
                amounts.append(operands[2])
            expected_count = analysis['generic.component_count']
            values = [decimal(f['value']) for f in amounts + footer]
            rule = dict(id='B04',title='Printed direct cost subtotal (INR)',severity='Major',tolerance='0')
            result, trace = 'insufficient_evidence', 'A complete component table and direct cost footer are required.'
            if (len(expected_count)==1 and str(len(amounts))==expected_count[0]['value'] and
                    all(f['usable'] for f in amounts+footer) and None not in values):
                delta = sum(values[:-1]) - values[-1]
                tolerance = sum(Decimal(1).scaleb(v.as_tuple().exponent)/2 for v in values)
                rule['tolerance'] = str(tolerance)
                result = 'fail' if abs(delta)>tolerance else 'pass'
                trace = f"Component sum {sum(values[:-1])} minus printed direct cost {values[-1]} = {delta} INR. Display rounding allowance {tolerance} INR."
            checks.append(make_check(rule,asset,f'direct cost:{source}:{page}',result,amounts+footer,trace))
    arithmetic = {'id':'B01', 'title':'Printed BOQ line amount (INR)', 'operator':'product','severity':'Major','tolerance':'0.50'}
    rates = {'id':'B02','title':'BOQ versus analysed unit rate (INR)','operator':'compare','severity':'Major','tolerance':'0.01'}
    for source,row,asset,group in billed:
        category = f'boq:{source}:{row}'
        operands = [f for k in ('quantity','rate','amount') for f in group[k]]
        if not any(r['operator']=='product' for r in rules):
            check = numeric_check(arithmetic,asset,category,operands,3,all(len(group[k])==1 for k in ('quantity','rate','amount')))
            check.update(source=source,row=row,key=boq_key('B01', source, row, asset, item_counts[source,asset], lineage))
            checks.append(check)
        candidates = analyses[source,asset]
        comparable = []
        for other in candidates:
            match_fields = ['generic.description', 'generic.pay_unit']
            if group['generic.specification']:
                match_fields.append('generic.specification')
            if group['generic.document_revision'] or other['generic.document_revision']:
                match_fields.append('generic.document_revision')
            if all(len(group[k])==len(other[k])==1 and group[k][0]['usable'] and other[k][0]['usable']
                   and ' '.join(group[k][0]['value'].casefold().split()) == ' '.join(other[k][0]['value'].casefold().split())
                   for k in match_fields):
                comparable.extend(other['analysis_rate'])
        inputs = group['rate'] + comparable
        check = numeric_check(rates,asset,f'rate analysis:{source}:{row}',inputs,2,len(group['rate'])==len(comparable)==1)
        if check['outcome'] != 'insufficient_evidence':
            difference = decimal(inputs[0]['value']) - decimal(inputs[1]['value'])
            unit = group['generic.pay_unit'][0]['value']
            check['trace'] = f"Printed BOQ minus analysed rate: {difference:f} INR/{unit}. Tolerance {rates['tolerance']} INR/{unit}."
            if not group['generic.specification']:
                check['trace'] += ' Matched on printed description and unit. Verify specification against the BOQ before appraisal.'
        check.update(source=source,row=row,key=boq_key('B02', source, row, asset, item_counts[source,asset], lineage))
        checks.append(check)
    return checks


def numeric_check(rule, asset, comparison, facts, count, unique=True):
    inputs = [fact for fact in facts if fact['usable'] and fact['locator']]
    values = [decimal(fact['value']) for fact in inputs]
    if not unique or len(inputs) != count or len(inputs) != len(facts) or any(value is None for value in values):
        return make_check(rule, asset, comparison, 'insufficient_evidence', facts, 'Required comparable values are missing, ambiguous or unverified.')
    tolerance = Decimal(rule['tolerance'])
    if rule['operator'] == 'product':
        quantity, rate, declared = values
        expected = quantity * rate
        delta = abs(expected - declared)
        fail = delta > tolerance
        trace = f'{quantity} × {rate} = {expected}. Declared {declared}. Absolute difference {delta}, tolerance {tolerance}.'
    elif rule['operator'] == 'minimum':
        minimum = Decimal(rule['minimum'])
        fail = values[0] + tolerance < minimum
        trace = f'Observed {values[0]}. Approved minimum {minimum}, tolerance {tolerance}.'
    else:
        a, b = values
        delta = abs(a - b)
        fail = delta > tolerance
        unit = inputs[0]['unit'] or ''
        trace = f'|{a} − {b}| = {delta.normalize():f} {unit}. Tolerance {tolerance} {unit}.'
    return make_check(rule, asset, comparison, 'fail' if fail else 'pass', inputs, trace)


NORMALIZATION_VERSION = 7


def boq_coverage(project):
    sources = active_sources(project)
    received = sum(sum(r.get('section_role',s['role'])=='boq' for r in s['records']) for s in sources)
    outcomes = {}
    priority = {'pass': 0, 'insufficient_evidence': 1, 'fail': 2}
    for check in project['checks']:
        if not check['category'].startswith('boq:'):
            continue
        first = next(iter(check['inputs']), {})
        row = (check.get('source', first.get('source')), check.get('row', first.get('row')))
        if row[0] is not None and priority[check['outcome']] >= priority.get(outcomes.get(row), -1):
            outcomes[row] = check['outcome']
    counts = Counter(outcomes.values())
    return {'received': received, 'evaluated': counts['pass'] + counts['fail'],
            'passed': counts['pass'], 'failed': counts['fail'], 'insufficient': counts['insufficient_evidence'],
            'active': any(c['rule']=='B01' for c in project['checks']) or any(r['operator'] == 'product' and r['state'] == 'active' for r in project['rules'])}


def revision_checks(project, snapshot):
    if 'checks' in snapshot:  # Historical full snapshots remain readable.
        return snapshot['checks']
    base = snapshot
    if 'result_set' in snapshot:
        base = next(r for r in project['revisions'] if r['id'] == snapshot['result_set'])
    results = project['check_results']
    return [dict(results[key], revision=snapshot['id'], changed=results[key]['revision'] == snapshot['id'])
            for key in base['result_ids']]


def migrate_observation_keys(project):
    # Resolve legacy keys against the evidence in the previous snapshot, including
    # the source being replaced in this transaction. Leave historical proofs intact.
    rows = {(f['source'], f['row'], f['asset']) for f in project['facts'] if f['role'] == 'boq' and f['row'] is not None}
    counts = Counter((source, asset) for source, _, asset in rows)
    lineage = source_lineages(project)
    for observation in project['observations']:
        check = observation['check']
        if check['category'].startswith('boq:') and check['inputs']:
            fact = check['inputs'][0]
            source, row, asset = fact['source'], fact['row'], check['asset']
            if (source, row, asset) in rows:
                observation['result_key'] = boq_key(check['rule'], source, row, asset, counts[source, asset], lineage)


def revision(project, changed):
    project['revision'] += 1
    number = project['revision']
    prior = project['revisions'][-1] if project['revisions'] else {}
    compatible = prior.get('normalization_version') == NORMALIZATION_VERSION
    same_sources = compatible and not changed and prior.get('snapshot') == project['active']
    policy = sha256(json.dumps([project['manifest'], [r for r in project['rules'] if r['state'] == 'active']],
                               sort_keys=True).encode()).hexdigest()
    metadata = {'id': number, 'at': now(), 'changed_sources': changed, 'snapshot': project['active'][:],
                'normalization_version': NORMALIZATION_VERSION, 'policy': policy}
    if same_sources and prior.get('policy') == policy:
        project['checks'] = [dict(c, revision=number, changed=False) for c in project['checks']]
        metadata.update(result_set=prior.get('result_set', prior['id']), changed_checks=0)
        project['revisions'].append(metadata)
        return
    if prior and not compatible:
        migrate_observation_keys(project)
    if not same_sources:
        invalidated = set(changed)
        retained = (f for f in project['facts'] if f['source'] not in invalidated) if compatible else ()
        project['facts'], project['assets'] = facts_and_assets(active_sources(project), retained)
    previous = {item['key']: item for item in project['checks']}
    checks = evaluate(project, project['facts'], project['assets'], previous if compatible else {})
    lookup = {check['key']: check for check in checks}
    current = {}
    for observation in project['observations']:
        historical = observation['check']
        if observation['current']:
            current[observation.get('result_key', historical['key'])] = observation
    results = project.setdefault('check_results', {})
    for check in checks:
        old = previous.get(check['key'])
        if 'fingerprint' not in check:
            proof = [check['rule_version'], check['category'], check['outcome'], check['trace'], [i['id'] for i in check['inputs']]]
            check['fingerprint'] = sha256(json.dumps(proof).encode()).hexdigest()
        check['changed'] = not compatible or old is None or old['fingerprint'] != check['fingerprint']
        check['id'] = uid() if check['changed'] else old['id']
        check['revision'] = number
        if check['changed']:
            results[check['id']] = check.copy()
        if check['outcome'] == 'fail':
            observation = current.get(check['key'])
            if observation and not check['changed']:
                continue
            # Keep officer decisions when upgrading the identity of the same proof.
            if observation and not compatible:
                historical = observation['check']
                evidence_keys = ('id', 'asset', 'key', 'value', 'unit', 'usable')
                old_inputs = [tuple(f.get(k) for k in evidence_keys) for f in historical['inputs']]
                new_inputs = [tuple(f.get(k) for k in evidence_keys) for f in check['inputs']]
                if historical['trace'] == check['trace'] and old_inputs == new_inputs:
                    continue
            if observation:
                observation.update(current=False, revalidation='superseded', revalidated_revision=number)
            project['observations'].append({'id': uid(), 'check': check, 'state': 'machine_proposed', 'current': True,
                                            'version': 1, 'history': [], 'severity_override': None, 'at': now()})
    for key, observation in current.items():
        item = lookup.get(key)
        if item is None or item['outcome'] != 'fail':
            observation.update(current=False, revalidation=item['outcome'] if item else 'not_checked',
                               revalidated_revision=number)
    project['checks'] = checks
    project['boq_coverage'] = boq_coverage(project)
    metadata.update(result_ids=[c['id'] for c in checks], changed_checks=sum(c['changed'] for c in checks))
    project['revisions'].append(metadata)
