from datetime import datetime, timezone
from io import BytesIO
import zipfile

import pytest
from fastapi.testclient import TestClient
from PIL import Image


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setenv('MARG_MODE', 'local')
    monkeypatch.setenv('MARG_SEED_DEMO', '1')
    monkeypatch.setenv('MARG_DATA_DIR', str(tmp_path))
    from marg import api, config
    from marg.repository import Repository
    monkeypatch.setattr(config, 'ROOT', tmp_path)
    monkeypatch.setattr(api, 'repo', Repository())
    with TestClient(api.app) as client:
        yield client


@pytest.fixture
def demo(client):
    cards = client.get('/api/v1/projects').json()
    path = '/api/v1/projects/' + cards[0]['id']
    return path, client.get(path).json()


def test_comparison_proof_revision_and_review(client, demo):
    path, project = demo
    proof = next(o for o in project['observations'] if o['check']['rule'] == 'SPAN')
    check = proof['check']
    assert '= 5 m' in check['trace']
    assert {i['value'] for i in check['inputs']} == {'30', '25'}
    assert not check['clause']
    for item in check['inputs']:
        response = client.get(f'{path}/sources/{item["source"]}/evidence', params={'block': item['id']})
        assert response.json()['data'][0]['locator'] == item['locator']
    missing = [c for c in project['checks'] if c['asset'] == 'design:B-14']
    assert missing and {c['outcome'] for c in missing} == {'insufficient_evidence'}
    endpoint = f'{path}/observations/{proof["id"]}/decisions'
    assert client.post(endpoint, json={'action': 'confirmed', 'reason': 'Verified both records.', 'version': 1}).status_code == 200
    assert client.post(endpoint, json={'action': 'rejected', 'reason': 'Stale review.', 'version': 1}).status_code == 409
    drawing = next(source for source in project['sources'] if source['role'] == 'drawing')
    revised = b'asset_id,chainage_system,span_m,width_m\nB-07,design,30,12.5\nB-08,design,24,10.5\nC-12,design,8,7.6\n'
    response = client.post(path + '/uploads', data={'supersedes': drawing['id']}, files={'files': ('revised-gad.csv', revised)})
    assert response.status_code == 201
    after = client.get(path).json()
    old = next(o for o in after['observations'] if o['id'] == proof['id'])
    assert (old['current'], old['revalidation'], old['state'], old['check']['revision']) == (False, 'pass', 'confirmed', 1)
    assert client.post(endpoint, json={'action': 'resolved', 'reason': 'Revised drawing reconciles.', 'version': 2}).status_code == 200
    export = client.get(path + '/exports/review', params={'state': 'resolved'}).json()
    assert export['revision'] == 2 and [i['id'] for i in export['observations']] == [proof['id']]
    assert any(event['action'] == 'review.changed' for event in client.get(path + '/events').json())


def test_ambiguous_operands_and_stations(client, demo):
    path, _ = demo
    for role, data in [
        ('schedule', b'asset_id,chainage_system,chainage_m,station\nT-01,design,1200,1+300\n'),
        ('boq', b'item_id,quantity,qty,rate,amount\nT-01,6,5,2,10\n'),
    ]:
        response = client.post(path + '/uploads', data={'role': role}, files={'files': (role + '.csv', data)})
        assert response.status_code == 201
    project = client.get(path).json()
    assert next(a for a in project['assets'] if a['id'] == 'design:T-01')['chainage'] is None
    check = next(c for c in project['checks'] if c['category'].startswith('boq:boq.csv:'))
    assert check['outcome'] == 'insufficient_evidence'
    assert [f['raw'] for f in check['inputs']] == ['6', '5', '2', '10']


def test_recheck_reuses_normalized_snapshot(client, demo, monkeypatch):
    from marg import validation
    path, project = demo
    def unexpected_rebuild(*args):
        pytest.fail('Unchanged source snapshot was normalized again')
    monkeypatch.setattr(validation, 'facts_and_assets', unexpected_rebuild)
    assert client.post(path + '/validation-runs').status_code == 200
    after = client.get(path).json()
    assert after['revision'] == project['revision'] + 1
    assert after['checks'] and all(not c['changed'] for c in after['checks'])


def test_inventory_then_gate_unapproved_technical_rule(client, demo):
    path, _ = demo
    malicious = BytesIO()
    with zipfile.ZipFile(malicious, 'w') as archive:
        archive.writestr('../invalid.csv', 'id,value\nA,1\n')
    response = client.post(path + '/uploads', files=[('files', ('invalid.zip', malicious.getvalue())), ('files', ('unknown.bin', b'unknown'))])
    assert response.status_code == 201
    assert {s['status'] for s in response.json()['sources']} == {'quarantined', 'unsupported'}
    generic = client.get(path + '/facts', params={'q': 'inspection_note'}).json()
    assert len([fact for fact in generic['data'] if fact['key'] == 'generic.inspection_note']) == 4
    clause = client.post(path + '/clauses', json={'title': 'Draft project conditions', 'edition': 'v1', 'locator': 'A.1', 'text': 'Synthetic placeholder for review.'}).json()
    rule = client.post(path + '/rules', json={'title': 'Test minimum', 'operator': 'minimum', 'field': 'span_m', 'tolerance': '0',
        'severity': 'Major', 'minimum': '35', 'clause': clause['id'], 'basis': 'Evaluation-only rule.'}).json()
    assert rule['state'] == 'draft'
    assert client.post(f'{path}/rules/{rule["id"]}/approve', json={'reason': 'Attempted approval'}).status_code == 409
    assert client.get('/api/v1/projects/missing/facts').status_code == 404


def test_workbook_preserves_cells_and_merged_ranges(client, demo):
    path, _ = demo
    main = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    rel = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    package_rel = 'http://schemas.openxmlformats.org/package/2006/relationships'
    book = BytesIO()
    with zipfile.ZipFile(book, 'w') as archive:
        archive.writestr('xl/workbook.xml', f'<workbook xmlns="{main}" xmlns:r="{rel}"><sheets><sheet name="Quantities" state="hidden" r:id="r1"/></sheets></workbook>')
        archive.writestr('xl/_rels/workbook.xml.rels', f'<Relationships xmlns="{package_rel}"><Relationship Id="r1" Target="worksheets/sheet1.xml"/></Relationships>')
        archive.writestr('xl/worksheets/sheet1.xml', f'''<worksheet xmlns="{main}"><sheetData>
          <row r="1"><c r="A1" t="inlineStr"><is><t>Item ID</t></is></c><c r="D1" t="inlineStr"><is><t>Amount</t></is></c></row>
          <row r="2"><c r="A2" t="inlineStr"><is><t>TEST</t></is></c><c r="D2"><f>2*3</f><v>6</v></c></row>
          </sheetData><mergeCells><mergeCell ref="A1:C1"/></mergeCells></worksheet>''')
    source = client.post(path + '/uploads', data={'role': 'boq'}, files={'files': ('test.xlsx', book.getvalue())}).json()['sources'][0]
    assert source['status'] == 'parsed' and any('Hidden sheet' in note for note in source['diagnostics'])
    facts = client.get(path + '/facts', params={'source': source['id']}).json()['data']
    assert any(f['locator'] == 'Quantities · A1:C1' for f in facts)
    assert any(f['locator'] == 'Quantities · D2' and f['raw'] == '6' and f['formula'] == '2*3' and f['status'] == 'unresolved' for f in facts)


def test_field_retry_and_geofence(client, demo):
    from marg.api import location_status
    path, project = demo
    task = project['tasks'][0]
    photo = BytesIO()
    Image.new('RGB', (8, 8), color='teal').save(photo, format='PNG')
    timestamp = datetime.now(timezone.utc)
    data = {'capture_id': '10000000-0000-4000-8000-000000000011', 'consent': 'true', 'captured': timestamp.isoformat(),
            'located': timestamp.isoformat(), 'latitude': str(task['target'][1]), 'longitude': str(task['target'][0]), 'accuracy': '10'}
    endpoint = f'{path}/field-tasks/{task["id"]}/evidence'
    first = client.post(endpoint, data=data, files={'file': ('photo.png', photo.getvalue())})
    second = client.post(endpoint, data=data, files={'file': ('photo.png', photo.getvalue())})
    assert first.status_code == second.status_code == 201
    assert first.json()['id'] == second.json()['id']
    assert (first.json()['location'], second.json()['state']) == ('within', 'pending')
    other = client.post(endpoint, data={**data, 'notes': 'Changed payload'}, files={'file': ('photo.png', photo.getvalue())})
    assert other.status_code == 409
    assert len(client.get(path).json()['photos']) == 1
    assert location_status(task['target'], 100, 30, 73.792, 18.612, 10, timestamp, timestamp, 95)[0] == 'uncertain'
    assert location_status(task['target'], 100, 30, 73.792, 18.612, 10, timestamp, timestamp, 111)[0] == 'outside'
    assert location_status(task['target'], 100, 30, 73.792, 18.612, 31, timestamp, timestamp)[0] == 'unverified'
    assert client.post(f'{path}/field-evidence/{first.json()["id"]}/review', json={'action': 'verified', 'reason': 'Visual review complete.'}).status_code == 200


def test_finding_field_evidence_links_survive_repository_reopen(client, demo):
    from marg.repository import Repository
    path, project = demo
    finding = next(o for o in project['observations'] if o['check']['rule']=='SPAN')
    fact = finding['check']['inputs'][0]
    evidence = client.get(f"{path}/sources/{fact['source']}/evidence", params={'block': fact['id']})
    assert finding['id'] in [o['id'] for o in evidence.json()['observations']]
    payload = {'title':'Verify span on site', 'assignee':'local-reviewer', 'observation':finding['id']}
    assert client.post(path+'/field-tasks', json={**payload,'asset':'different'}).status_code == 422
    other = client.post('/api/v1/projects',json={'name':'Separate project'}).json()['id']
    assert client.post(f'/api/v1/projects/{other}/field-tasks',json=payload).status_code == 404
    task = client.post(path+'/field-tasks', json=payload).json()
    assert task['asset'] == finding['check']['asset']
    photo = BytesIO()
    Image.new('RGB', (8,8)).save(photo, format='PNG')
    data = {'capture_id':'10000000-0000-4000-8000-000000000012', 'consent':'true',
            'captured':datetime.now(timezone.utc).isoformat()}
    reply = client.post(f"{path}/field-tasks/{task['id']}/evidence", data=data,
                        files={'file':('site.png',photo.getvalue())})
    reply.raise_for_status()
    snapshot = Repository().read(project['id'])
    stored_photo = next(p for p in snapshot['photos'] if p['id']==reply.json()['id'])
    stored_task = next(t for t in snapshot['tasks'] if t['id']==stored_photo['task'])
    assert stored_task['observation']==finding['id']
    assert client.get(f"{path}/field-evidence/{stored_photo['id']}/image").content == photo.getvalue()

def test_geometry_claims_across_pages(client, demo):
    path, _ = demo
    rows = [f'B-{i},design,{i},12' for i in range(205)]
    csv = 'asset_id,chainage_system,span_m,width_m\n' + '\n'.join(rows)
    upload = client.post(path + '/uploads', data={'role': 'schedule'},
                         files={'files': ('span_m-schedule.csv', csv.encode())})
    assert upload.status_code == 201
    source = upload.json()['sources'][0]['id']
    params = {'source': source, 'key': 'span_m', 'limit': 200}
    first = client.get(path + '/facts', params=params).json()
    second = client.get(path + '/facts', params={**params, 'offset': 200}).json()
    claims = first['data'] + second['data']
    assert first['total'] == second['total'] == 205
    assert len(first['data']) == 200 and len(second['data']) == 5
    assert len({fact['id'] for fact in claims}) == 205
    assert {fact['key'] for fact in claims} == {'span_m'}


def test_crossing_review_and_draft_estimate(client, demo):
    path, project = demo
    endpoint = path + '/crossings'
    rows = client.get(endpoint).json()['rows']
    included, missing, conditional = [next(r for r in rows if r['title'] == k) for k in ('U-04', 'U-09', 'U-11')]
    assert included['questions'] == [] and included['chainage'] == 18910
    assert included['links']['drawing']['dimension']['line'] == [40, 115, 180, 115]
    assert conditional['state'] == 'conditional' and len(conditional['questions']) == 1
    assert any('schedule row' in question for question in missing['questions'])
    case = endpoint + '/' + included['id']
    version = {'version': 1, 'revision': project['revision']}
    impact = client.post(case + '/preview', json={**version, 'dimensions': ['23', '6', '1']})
    assert impact.json() == {'volume': '138', 'delta': '18', 'amount': '144000'}
    csv = 'crossing,item_id,length_m,width_m,depth_m\nU-04,12.3,23,6,1\n'
    impact = client.post(case + '/preview', json={**version, 'takeoff_csv': csv})
    assert impact.json()['amount'] == '144000' and impact.json()['line'] == 2
    assert client.post(case + '/preview', json={**version, 'takeoff_csv': csv+'U-04,12.3,1,1,1\n'}).status_code == 422
    assert client.post(endpoint+'/'+missing['id']+'/preview', json={**version, 'dimensions':['23','6','1']}).status_code == 422
    # Replacements must invalidate the current proof but keep historical inputs available.
    boq = included['links']['boq']['source']
    client.post(path+'/uploads', data={'supersedes':boq}, files={'files':('Crossing BOQ.csv', b'item_id,unit,currency,rate\n12.3,m3,INR,7000\n')}).raise_for_status()
    current = client.get(endpoint).json()
    updated = next(r for r in current['rows'] if r['id'] == included['id'])
    assert not updated['links']['boq']['current'] and updated['cost'] is None
    assert client.get(endpoint+'?revision=1').json()['rows'][0]['cost']['rate'] == '8000'
    assert client.post(case+'/preview', json={**version,'dimensions':['23','6','1']}).status_code == 409


def test_crossing_decision_and_evidence_links(client, demo):
    path, project = demo
    csv = 'request,chainage,chainage_system\nVillage requested an underpass,18+640,existing\n'
    client.post(path+'/uploads', data={'role':'report'}, files={'files':('Minutes.csv', csv.encode())}).raise_for_status()
    candidates = client.get(path+'/crossing-candidates').json()['data']
    ref = next(r for r in candidates if 'Village requested' in r['value'])
    endpoint = path+'/crossings'
    create = {'title':'Village road','passage':ref['id'],'revision':2}
    case_id = client.post(endpoint,json=create).json()['id']
    assert client.post(endpoint,json=create).json()['id'] == case_id
    assert ref['id'] not in [r['id'] for r in client.get(path+'/crossing-candidates').json()['data']]
    register = client.get(endpoint).json()['rows']
    included = next(r for r in register if r['title']=='U-04')
    review = endpoint+'/'+case_id+'/review'
    edit = {'revision':2,'version':1,'slot':'decision','block':included['links']['decision']['id'],
            'state':'approved','authority':'Committee','reason':'Signed response checked','origin':ref['id']}
    client.post(review,json=edit).raise_for_status()
    assert client.post(review,json=edit).status_code == 409
    assert client.post(review,json={**edit,'version':2,'block':'unknown'}).status_code == 422
    client.post(review,json={**edit,'version':2,'slot':'schedule','block':included['links']['schedule']['id'],'origin':None}).raise_for_status()
    row = next(r for r in client.get(endpoint).json()['rows'] if r['id']==case_id)
    assert any('chainage mapping' in q for q in row['questions'])
    assert row['origins']['decision']['id'] == ref['id'] and len(row['history']) == 3
    client.post(review,json={**edit,'version':3,'slot':'omission','block':included['links']['schedule']['id'],'origin':None}).raise_for_status()
    omitted = next(r for r in client.get(endpoint).json()['rows'] if r['id']==case_id)
    assert 'schedule' not in omitted['links'] and any('Confirmed schedule omission' in q for q in omitted['questions'])
    client.post(review,json={**edit,'version':4,'state':'rejected'}).raise_for_status()
    rejected = next(r for r in client.get(endpoint).json()['rows'] if r['id']==case_id)
    assert not rejected['questions']
    task = client.post(path+'/field-tasks',json={'crossing':case_id,'title':'Identify crossing','assignee':'local-reviewer'}).json()
    assert task['crossing'] == case_id
    assert client.get(path+'/events').json()[1]['action'] == 'crossing.reviewed'


def test_crossing_comparison_with_unspecified_identity(client, demo):
    path, _ = demo
    files = [('files',('Unlocated schedule.csv',b'asset_id,span_m\nX-07,30\n')),
             ('files',('Unlocated GAD.csv',b'asset_id,span_m\nX-07,25\n'))]
    client.post(path+'/uploads', files=files).raise_for_status()
    checks = client.get(path).json()['checks']
    comparison = next(c for c in checks if c['asset']=='unspecified:X-07' and c['rule']=='SPAN' and 'drawing' in c['category'])
    assert comparison['outcome']=='insufficient_evidence' and 'identity' in comparison['trace']

def test_mixed_pdf_limits_ocr_to_blank_pages_and_retains_native_claims(client, demo, monkeypatch):
    from pathlib import Path
    from pypdf import PdfReader, PdfWriter
    from marg import extraction
    path, _ = demo
    writer = PdfWriter()
    writer.add_page(PdfReader(Path(extraction.__file__).with_name('sample_gad.pdf')).pages[0])
    writer.add_blank_page(500, 600)
    contents = BytesIO()
    writer.write(contents)
    counts = []
    def fake_ocr(data, suffix):
        counts.append(len(PdfReader(BytesIO(data)).pages))
        return [('Inspected scan', 'Page 1 · OCR')]
    monkeypatch.setenv('MARG_ENABLE_OCR','1')
    monkeypatch.setattr(extraction,'ocr',fake_ocr)
    uploaded = client.post(path+'/uploads',data={'role':'drawing'},files={'files':('Mixed GAD.pdf',contents.getvalue())})
    uploaded.raise_for_status()
    source = uploaded.json()['sources'][0]
    assert counts == [1] and source['status']=='partial'
    facts = client.get(path+'/facts',params={'source':source['id'],'limit':200}).json()['data']
    assert any(f['key']=='span_m' and f['usable'] for f in facts)
    assert any('Page 2' in f['locator'] and not f['usable'] for f in facts)


def test_crossing_permissions_and_drawing_candidates(client, demo):
    from marg import api
    path, project = demo
    drawing = next(s for s in project['sources'] if s['name']=='Crossing GAD.pdf')
    blocks = client.get(path+'/sources/'+drawing['id']+'/evidence').json()['data']
    lines = {b['raw']: b['dimension']['line'] for b in blocks if 'dimension' in b}
    assert lines == {'25 m':[40,115,180,115], '30 m':[180,115,340,115]}
    # Verify API authorization using an existing project role and a separate identity.
    user='10000000-0000-4000-8000-000000000099'
    with api.repo.change(project['id'],'local-reviewer','test.membership') as (workspace,event):
        workspace['members'][user]='field'
        event['user']=user
    api.app.dependency_overrides[api.actor]=lambda:user
    try:
        assert client.get(path+'/crossings').status_code == 403
        assert client.post(path+'/crossings',json={'title':'Field edit','passage':'none','revision':1}).status_code == 403
    finally:
        api.app.dependency_overrides.pop(api.actor,None)


def test_suggest_renamed_crossing_and_do_not_infer_copied_evidence(client, demo):
    path, _ = demo
    passage = 'The village council requested an underpass connecting Mill Road with the local market.'
    files = [('files', ('Minutes-report.csv', f'crossing,village,request\nOld name,Mill,{passage}\n'.encode())),
             ('files', ('Annex-report.txt', passage.encode())),
             ('files', ('New schedule.csv', b'asset_id,village,chainage,chainage_system\nUP-28,Mill,14+115,design\n'))]
    client.post(path+'/uploads',files=files).raise_for_status()
    ref = next(r for r in client.get(path+'/crossing-candidates').json()['data'] if r['name']=='Minutes-report.csv')
    case = client.post(path+'/crossings',json={'revision':2,'passage':ref['id'],'title':'Old name'}).json()['id']
    seed = client.get(path+'/crossings').json()['rows'][0]
    client.post(f'{path}/crossings/{case}/review',json={'revision':2,'version':1,'slot':'decision','block':seed['links']['decision']['id'],
                                                        'state':'approved','reason':'Synthetic decision fixture','authority':'Committee'}).raise_for_status()
    review = next(r for r in client.get(path+'/crossings').json()['rows'] if r['id']==case)
    assert review['candidates'][0]['evidence']['value']=='UP-28'
    assert review['chainage'] is None and 'schedule' not in review['links']
    assert review['repeats'][0]['evidence']['name']=='Annex-report.txt' and not review['origins']


def test_project_banner_auto_assignment_and_custom_upload(client, demo):
    from marg import api
    _, demo_project = demo
    assert demo_project['banner'] == api.BANNERS[0]

    created_one = client.post('/api/v1/projects', json={'name': 'Eastern Expressway', 'highway': 'NH 24', 'package': 'PKG-02'}).json()
    created_two = client.post('/api/v1/projects', json={'name': 'Coastal Link', 'highway': 'NH 66', 'package': 'PKG-04'}).json()
    assert created_one['banner'] == api.BANNERS[1]
    assert created_two['banner'] == api.BANNERS[2]

    png = BytesIO()
    Image.new('RGB', (16, 16), color='teal').save(png, format='PNG')
    upload = client.post(f"/api/v1/projects/{created_one['id']}/banner", files={'file': ('custom.png', png.getvalue())})
    assert upload.status_code == 200
    assert upload.json()['banner'].startswith(f"/projects/{created_one['id']}/banner")
    fetched = client.get(f"/api/v1{upload.json()['banner']}")
    assert fetched.status_code == 200 and fetched.headers['content-type'] == 'image/png'

    svg = b'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 10 10"><rect width="10" height="10"/></svg>'
    svg_upload = client.post(f"/api/v1/projects/{created_two['id']}/banner", files={'file': ('banner.svg', svg)})
    assert svg_upload.status_code == 200
    svg_fetched = client.get(f"/api/v1{svg_upload.json()['banner']}")
    assert svg_fetched.status_code == 200 and 'image/svg+xml' in svg_fetched.headers['content-type']

    bad_svg = b'<svg xmlns="http://www.w3.org/2000/svg"><script>alert(1)</script></svg>'
    assert client.post(f"/api/v1/projects/{created_two['id']}/banner", files={'file': ('bad.svg', bad_svg)}).status_code == 422

def test_boq_file_lineage_reordering_and_resolution(client):
    response = client.post('/api/v1/projects', json={'name': 'Audit fixture', 'highway': 'NH 48',
                                                     'package': 'QA', 'manifest': ['boq']})
    response.raise_for_status()
    path = '/api/v1/projects/' + response.json()['id']

    def upload(rows, supersedes=''):
        result = client.post(path + '/uploads', data={'role': 'boq', 'supersedes': supersedes},
                             files={'files': ('items.csv', ('item_id,quantity,rate,amount\n' + rows).encode())})
        result.raise_for_status()
        return result.json()['sources'][0]['id']

    incorrect = upload('I,5,2,12\n')
    upload('I,5,2,10\n')
    summary = client.get(path, params={'summary': True}).json()
    assert summary['boq_coverage'] == dict(received=2, evaluated=0, failed=0, passed=0, insufficient=0, active=False)
    rule = summary['rules'][0]
    client.post(f'{path}/rules/{rule["id"]}/approve', json={'reason': 'Verified arithmetic fixture'}).raise_for_status()
    initial = client.get(path).json()
    arithmetic = [c for c in initial['checks'] if c['rule'] == rule['id']]
    assert len({c['key'] for c in arithmetic}) == 2
    assert initial['boq_coverage']['failed'] == 1
    finding = next(o for o in initial['observations'] if o['current'])
    detail = f'{path}/observations/{finding["id"]}'
    corrected = upload('J,1,1,1\nI,5,2,10\n', incorrect)
    fixed = client.get(path).json()
    same_key = next(c for c in fixed['checks'] if c['key'] == finding['check']['key'])
    assert same_key['row'] == 1 and same_key['outcome'] == 'pass'
    assert client.get(detail).json()['can_resolve']
    old_snapshot = client.get(f'{path}/revisions/{initial["revision"]}').json()
    assert old_snapshot['checks'] == initial['checks']
    client.post(path + '/validation-runs').raise_for_status()
    unchanged = client.get(path).json()
    assert client.get(f'{path}/revisions/{unchanged["revision"]}').json()['checks'] == unchanged['checks']
    assert all(not c['changed'] for c in unchanged['checks'])
    upload('I,5,2,14\n', corrected)
    assert not client.get(detail).json()['can_resolve']
    assert client.post(detail + '/decisions', json={'action': 'resolved', 'reason': 'Earlier repair', 'version': 1}).status_code == 409
    summary = client.get(path, params={'summary': True}).json()
    assert summary['checks'] == [] and summary['audit_summary']['current'] == 1
    page = client.get(path + '/observations', params={'asset': 'unspecified:I'}).json()
    assert page['total'] == 2 and all(not o['check']['inputs'] for o in page['data'])
    assert client.get(detail).json()['check']['inputs'][0]['source'] == incorrect


def test_duplicate_headers_numeric_ambiguity_and_field_target(client, demo):
    from marg.validation import normalize
    path, project = demo
    for role, data in [('boq', 'item_id,quantity,quantity,rate,amount\nX,5,6,2,10'),
                       ('schedule', 'asset_id,chainage_system,latitude,longitude\nX,design,18,74\nX,design,19,75')]:
        client.post(path + '/uploads', data={'role': role}, files={'files': (f'conflict-{role}.csv', data)}).raise_for_status()
    state = client.get(path).json()
    check = next(c for c in state['checks'] if 'conflict-boq.csv' in c['category'])
    assert check['outcome'] == 'insufficient_evidence'
    assert len({f['locator'] for f in check['inputs'] if f['key'] == 'quantity'}) == 2
    assert normalize('width_m', 'width_m', '3,50') == (None, None)
    assert normalize('amount', 'amount', '12,345.60')[0] == '12345.60'
    assert next(a for a in state['assets'] if a['id'] == 'design:X')['point'] is None
    task = {'title': 'Verify position', 'assignee': project['tasks'][0]['assignee'], 'asset': 'design:X'}
    result = client.post(path + '/field-tasks', json=task)
    result.raise_for_status()
    assert result.json()['target'] is None


def test_legacy_full_snapshot_with_reviewed_boq_survives_upgrade(client, demo):
    from marg import api
    path, project = demo
    with api.repo.change(project['id'], 'fixture', 'fixture.setup') as (stored, event):
        snapshot = stored['revisions'][-1]
        snapshot.pop('result_ids')
        snapshot.update(normalization_version=2, checks=stored['checks'])
        del stored['check_results']
        finding = next(o for o in stored['observations'] if o['check']['rule'] == 'BOQ')
        legacy_key = f"BOQ:{finding['check']['asset']}:{finding['check']['category']}"
        finding['check']['key'] = legacy_key
        finding['state'] = 'confirmed'
        event['legacy_fixture'] = True
    client.post(path + '/validation-runs').raise_for_status()
    upgraded = client.get(path).json()
    kept = next(o for o in upgraded['observations'] if o['id'] == finding['id'])
    assert kept['current'] and kept['state'] == 'confirmed' and kept['result_key'] != legacy_key
    assert client.get(path + '/revisions/1').json()['checks'] == snapshot['checks']


def positioned_pdf(pages, image=False):
    from pypdf import PdfWriter
    from pypdf.generic import DecodedStreamObject, DictionaryObject, NameObject, NumberObject
    writer = PdfWriter()
    for lines in pages:
        page = writer.add_blank_page(400, 400)
        font = DictionaryObject({NameObject('/Type'): NameObject('/Font'), NameObject('/Subtype'): NameObject('/Type1'),
                                 NameObject('/BaseFont'): NameObject('/Helvetica')})
        resources = DictionaryObject({NameObject('/Font'): DictionaryObject({NameObject('/F1'): font})})
        commands = []
        for x, y, value in lines:
            value = value.replace('(', r'\(').replace(')', r'\)')
            commands.append(f'BT /F1 12 Tf 1 0 0 1 {x} {y} Tm ({value}) Tj ET')
        if image:
            from PIL import ImageDraw
            scan = Image.new('L', (180, 70), 'white')
            pen = ImageDraw.Draw(scan)
            pen.text((5, 4), 'Asset ID       Span (m)', fill=0)
            pen.line((0, 26, 180, 26), fill=0)
            pen.text((5, 33), 'B-42           25', fill=0)
            raster = DecodedStreamObject()
            raster.update({NameObject('/Type'): NameObject('/XObject'), NameObject('/Subtype'): NameObject('/Image'),
                           NameObject('/Width'): NumberObject(180), NameObject('/Height'): NumberObject(70),
                           NameObject('/ColorSpace'): NameObject('/DeviceGray'), NameObject('/BitsPerComponent'): NumberObject(8)})
            raster.set_data(scan.tobytes())
            resources[NameObject('/XObject')] = DictionaryObject({NameObject('/Scan'): writer._add_object(raster)})
            commands.append('q 180 0 0 70 20 60 cm /Scan Do Q')
        page[NameObject('/Resources')] = resources
        stream = DecodedStreamObject()
        stream.set_data('\n'.join(commands).encode())
        page.replace_contents(stream)
    output = BytesIO()
    writer.write(output)
    return output.getvalue()


def test_hybrid_table_review_and_source_preview(client, demo):
    import shutil
    path, _ = demo
    pdf = positioned_pdf([[(20, 375, 'Structure Schedule')]], image=True)
    result = client.post(path+'/uploads', data={'role':'schedule'}, files={'files':('Mixed.pdf', pdf)})
    result.raise_for_status()
    source = result.json()['sources'][0]
    assert source['status'] == 'partial' and source['coverage']['inspected'] == 1
    endpoint = f"{path}/sources/{source['id']}/evidence"
    rows = client.get(endpoint, params={'unresolved':True}).json()['data']
    region = next(b for b in rows if b['field']=='embedded image')
    assert region['bbox'] == [.05, .675, .5, .85]
    if shutil.which('pdftoppm'):
        assert client.get(endpoint+'/'+region['id']+'/preview').content.startswith(b'\x89PNG')
    review = {'revision': result.json()['revision'], 'reason':'Verified both cells against original.',
              'disposition':'mapped', 'values':{'asset_id':'B-42','chainage_system':'design','span_m':'25'}}
    action = endpoint+'/'+region['id']+'/review'
    assert client.post(action, json=review).status_code == 200
    assert client.post(action, json=review).status_code == 409
    facts = client.get(path+'/facts',params={'source':source['id'],'key':'span_m'}).json()['data']
    assert [(f['asset'], f['value'], f['usable']) for f in facts] == [('design:B-42','25',True)]
    block = client.get(endpoint,params={'block':facts[0]['id']}).json()['data'][0]
    assert block['derived_from'] == region['id'] and block['method']=='officer_verified'


def test_native_table_continuation_requires_explicit_marker(client, demo):
    path, _ = demo
    pdf = positioned_pdf([[(20,360,'Asset ID'),(130,360,'Span (m)'),(20,320,'B-42'),(130,320,'25')],
                          [(20,380,'Structure schedule continued'),(20,320,'B-43'),(130,320,'30')],
                          [(20,320,'B-44'),(130,320,'35')]])
    source = client.post(path+'/uploads',data={'role':'schedule'},files={'files':('table.pdf',pdf)}).json()['sources'][0]
    assert source['coverage']['table_rows'] == 2
    facts = client.get(path+'/facts',params={'key':'span_m','source':source['id']}).json()['data']
    assert [(f['asset'],f['value'],f['unit']) for f in facts] == [('unspecified:B-42','25','m'),('unspecified:B-43','30','m')]
    cell = client.get(f"{path}/sources/{source['id']}/evidence",params={'block':facts[1]['id']}).json()['data'][0]
    assert cell['header_page'] == 1 and cell['header']=='Span (m)' and 'Page 2' in cell['locator']


def test_mixed_page_reader_receives_only_scan_crop(client, demo, monkeypatch):
    import shutil
    if not shutil.which('pdftoppm'):
        pytest.skip('Local PDF renderer required for crop selection')
    from marg import extraction
    seen = []
    def recognize(blob, suffix):
        seen.append(suffix)
        assert suffix == '.png'
        with Image.open(BytesIO(blob)) as image:
            assert 2 < image.width/image.height < 3
        return [('25', 'Page 1 OCR table R2C2', {'header':'Span (m)', 'method':'ocr_table', 'bbox':[.5,.5,.9,.8]})]
    monkeypatch.setenv('MARG_ENABLE_OCR','1')
    monkeypatch.setattr(extraction, 'ocr', recognize)
    path, _ = demo
    result = client.post(path+'/uploads', data={'role':'schedule'}, files={'files':('cropped.pdf',
                         positioned_pdf([[(20,375,'Structure Schedule')]], image=True))})
    source = result.json()['sources'][0]
    assert seen == ['.png']
    evidence = client.get(f"{path}/sources/{source['id']}/evidence").json()['data']
    cell = next(b for b in evidence if b.get('method') == 'ocr_table')
    assert cell['raw'] == '25' and cell['review_required'] and cell['header'] == 'Span (m)'
    assert cell['bbox'] == pytest.approx([.275, .7625, .455, .815], abs=.001)
    assert cell['locator'].startswith('Page 1 image 1')


@pytest.mark.parametrize('rate,unit,spec,outcome', [
    ('10','each','S1','pass'), ('12','each','S1','fail'),
    ('12','kg','S1','insufficient_evidence'), ('12','each','S2','insufficient_evidence'),
])
def test_embedded_cost_join(client, rate, unit, spec, outcome):
    pid = client.post('/api/v1/projects', json={'name':'Embedded cost test'}).json()['id']
    path = '/api/v1/projects/' + pid
    columns = ['Row','Item','Description','Ref','Unit','Quantity','Rate (Rs)','Amount (Rs)','Specification']
    values = ['A1','T-1','Bolts','Span','each','2','10','20','S1']
    boq = [(10 + 42*i,y,value) for y,cells in [(350,columns),(320,values)] for i,value in enumerate(cells)]
    analysis = [(10,360-i*20,v) for i,v in enumerate(['Rate analysis T-1','Item : Bolts','Unit : '+unit,
                'Specification : '+spec,'Rate per unit (Rs) : '+rate])]
    result = client.post(path+'/uploads', data={'role':'report'}, files={'files':('price.pdf',positioned_pdf([boq,analysis]))})
    result.raise_for_status()
    checks = client.get(path).json()['checks']
    assert next(c for c in checks if c['rule']=='B01')['outcome'] == 'pass'
    result = next(c for c in checks if c['rule']=='B02')
    assert result['outcome'] == outcome
    if outcome == 'fail':
        assert '-2 INR/each' in result['trace']
        assert [i['locator'].split(' / ')[0] for i in result['inputs']] == ['Page 1','Page 2']


def test_large_pdf_archive_access(client, monkeypatch):
    import gzip
    import json
    from marg import pdf_layout
    monkeypatch.setattr(pdf_layout, 'previews', lambda data,last,first=1: iter([None]*(last-first+1)))
    path = '/api/v1/projects/' + client.post('/api/v1/projects', json={'name':'Batch fixture'}).json()['id']
    data = positioned_pdf([[(10,300,'Evidence line')]]*121)
    reply = client.post(path+'/uploads', data={'role':'report'}, files={'files':('many.pdf',data)})
    reply.raise_for_status()
    source = reply.json()['sources'][0]
    assert source['coverage']['inspected'] == 121
    assert source['page_batches'][-1]['first'] == 121
    assert 'key' not in source['page_batches'][0]
    endpoint = path+'/sources/'+source['id']+'/batches/'
    packet = json.loads(gzip.decompress(client.get(endpoint+'121').content))
    assert any(b['raw']=='Evidence line' and b['locator']=='Page 121' for b in packet['blocks'])
    assert client.get(endpoint+'122').status_code == 404


@pytest.mark.parametrize('printed,subtotal,extra,extension,total', [
    ('6.00','6.00',False,'pass','pass'), ('8.00','6.00',False,'fail','fail'),
    ('6.00','6.00',True,'pass','insufficient_evidence')])
def test_analysis_components(client, printed, subtotal, extra, extension, total):
    pid = client.post('/api/v1/projects',json={'name':'Resource pricing'}).json()['id']
    path = '/api/v1/projects/'+pid
    lines = [(10,375,'Rate analysis ZZ-01'),(10,355,'Item : Test works'),(10,335,'Unit : metre')]
    for y,cells in [(310,['Component','Type','Quantity','Basic rate (Rs)','Amount (Rs)']),
                    (290,['Resource (hr)','Labour','2.00','3.00',printed])]:
        lines.extend((10+75*i,y,raw) for i,raw in enumerate(cells))
    if extra:
        lines.append((10,270,'Unmapped resource'))
    lines.extend([(10,250,'Direct cost (Rs) : '+subtotal),(10,230,'Rate per unit (Rs) : 10')])
    client.post(path+'/uploads',data={'role':'report'}, files={'files':('resources.pdf',positioned_pdf([lines]))}).raise_for_status()
    checks = {c['rule']:c for c in client.get(path).json()['checks']}
    assert checks['B03']['outcome'] == extension
    assert checks['B04']['outcome'] == total


def test_checkpoint_retry_after_reader_recovers(tmp_path, monkeypatch):
    from types import SimpleNamespace
    from marg import config, page_batches
    monkeypatch.setattr(config,'ROOT',tmp_path)
    attempts = []
    def reader(packet,data,**bounds):
        attempts.append(bounds['first'])
        failed = len(attempts)==1
        packet['coverage'] = dict(inspected=1, regions=1, unresolved=int(failed), table_rows=0)
        packet['blocks'].append(dict(id='b1',field='OCR unavailable' if failed else 'text',
                                     locator='Page 1',raw='demo',review_required=failed))
    for upload in range(3):
        source = dict(id=str(upload),role='report',blocks=[],records=[],coverage={},diagnostics=[])
        page_batches.extract_batches(source,b'fixture',SimpleNamespace(pages=[1]),reader)
    assert attempts == [1,1]


def test_nh999_native_curve_and_rate_excerpt(client, monkeypatch):
    from pathlib import Path
    from pypdf import PdfReader, PdfWriter

    monkeypatch.setenv('MARG_ENABLE_OCR', '0')
    master = PdfReader(Path(__file__).resolve().parents[2] / 'test/Synthetic_DPR_NH999_Master.pdf')
    excerpt = PdfWriter()
    for page in (74, 955, 1147, 1203):
        excerpt.add_page(master.pages[page - 1])
    data = BytesIO()
    excerpt.write(data)
    path = '/api/v1/projects/' + client.post('/api/v1/projects', json={'name':'Native DPR excerpt'}).json()['id']
    client.post(path+'/uploads', data={'role':'report'}, files={'files':('excerpt.pdf',data.getvalue())}).raise_for_status()
    project = client.get(path).json()
    curve = next(a for a in project['assets'] if a['label'] == 'HC-01')
    assert curve['chainage'] == 121058
    facts = client.get(path+'/facts', params={'key':'radius_m'}).json()['data']
    radius = next(f for f in facts if f['asset'] == curve['id'])
    assert (radius['value'], radius['unit'], radius['role']) == ('2000', 'm', 'curve_schedule')
    assert not any(c['rule'] in ('B01','B02') and c['asset']==curve['id'] for c in project['checks'])
    comparisons = [c for c in project['checks'] if c['rule']=='X04' and c['asset']==curve['id']]
    assert len(comparisons)==3 and all(c['outcome']=='pass' for c in comparisons)
    assert [i['role'] for i in comparisons[0]['inputs']] == ['curve_schedule','curve_plan']
    mismatch = next(c for c in project['checks'] if c['rule']=='B02' and c['asset'].endswith(':RW-502'))
    assert mismatch['outcome']=='fail' and '-361' in mismatch['trace']
    assert [i['locator'].split(' / ')[0] for i in mismatch['inputs']] == ['Page 2', 'Page 3']


@pytest.mark.parametrize('plan_revision,station,copies,outcome', [
    ('A','1+200',1,'fail'), ('B','1+200',1,'insufficient_evidence'),
    ('A','1+201',1,'insufficient_evidence'), ('A','1+200',2,'insufficient_evidence'),
])
def test_curve_plan_comparison_scope(client, plan_revision, station, copies, outcome):
    headers = ['Curve','PI Ch','Delta (deg)','R (m)','Ls (m)','e (%)','TS','SC','CS','ST','Lc (m)','Dir']
    values = ['HC-20','1+200','5','250','30','2.5','1+100','1+130','1+270','1+300','140','LHS']
    schedule = [(10,380,'Doc. No. Example Rev A')]
    for y, cells in [(350,headers),(320,values)]:
        schedule.extend((5+31*i,y,text) for i,text in enumerate(cells))
    plan = [(10,380,'REV: '+plan_revision),(10,320,f'HC-20 R=300 m Ls=30 m e=2.5% PI {station}')]
    path = '/api/v1/projects/' + client.post('/api/v1/projects',json={'name':'Curve comparison'}).json()['id']
    data = positioned_pdf([schedule] + [plan]*copies)
    client.post(path+'/uploads', data={'role':'report'},files={'files':('alignment.pdf',data)}).raise_for_status()
    check = next(c for c in client.get(path).json()['checks'] if c['rule']=='X04' and c['category']=='radius_m')
    assert check['outcome']==outcome
    if outcome=='fail':
        assert '50 m' in check['trace']

def test_officer_pdf_review_acceptance(client, monkeypatch):
    from pathlib import Path
    from time import perf_counter
    from unittest.mock import Mock
    import shutil
    from marg import api, extraction, validation

    fixtures = Path(__file__).resolve().parents[2] / 'fixtures/officer-review'
    monkeypatch.setenv('MARG_ENABLE_OCR', '0')
    project = client.post('/api/v1/projects', json={'name': 'Synthetic PDF review'}).json()
    path = '/api/v1/projects/' + project['id']

    rule = client.post(path + '/rules', json={
        'title': 'Compare schedule and drawing spans', 'operator': 'compare', 'field': 'span_m',
        'tolerance': '0.1', 'severity': 'Major', 'basis': 'Synthetic project consistency check.'
    })
    rule.raise_for_status()
    rule_id = rule.json()['id']
    client.post(f'{path}/rules/{rule_id}/approve', json={'reason': 'Fixture tolerance reviewed.'}).raise_for_status()

    def upload(name, role, replaces=None):
        data = {'role': role}
        if replaces:
            data['supersedes'] = replaces
        response = client.post(path + '/uploads', data=data, files={'files': (name, (fixtures / name).read_bytes())})
        response.raise_for_status()
        return response.json()['sources'][0]['id']

    extract_pdf = Mock(wraps=extraction.extract_pdf)
    numeric_check = Mock(wraps=validation.numeric_check)
    monkeypatch.setattr(extraction, 'extract_pdf', extract_pdf)
    monkeypatch.setattr(validation, 'numeric_check', numeric_check)
    start = perf_counter()
    upload('schedule.pdf', 'schedule')
    drawing = upload('drawing.pdf', 'drawing')
    full_seconds = perf_counter() - start
    initial_pages = sum(call.args[0]['coverage']['pages'] for call in extract_pdf.call_args_list)
    initial_checks = numeric_check.call_count
    extract_pdf.reset_mock()
    numeric_check.reset_mock()
    before = client.get(path).json()
    proof = next(o for o in before['observations'] if o['check']['rule'] == rule_id)
    check = proof['check']
    assert {f['value'] for f in check['inputs']} == {'25', '30'}
    assert '= 5 m' in check['trace']
    assert any(c['asset'] == 'design:B-82' and c['outcome'] == 'insufficient_evidence' for c in before['checks'])
    for fact in check['inputs']:
        source = f"{path}/sources/{fact['source']}"
        block = client.get(source + '/evidence', params={'block': fact['id']}).json()['data'][0]
        assert block['id'] == fact['id'] and block['bbox']
        assert client.get(source + '/original').content == (fixtures / fact['source_name']).read_bytes()
        if shutil.which('pdftoppm'):
            image = client.get(f"{source}/evidence/{fact['id']}/preview")
            assert image.status_code == 200 and image.headers['content-type'] == 'image/png'
    endpoint = f"{path}/observations/{proof['id']}/decisions"
    client.post(endpoint, json={'version': 1, 'action': 'confirmed', 'reason': 'Checked both pages.'}).raise_for_status()
    start = perf_counter()
    upload('corrected-drawing.pdf', 'drawing', drawing)
    revision_seconds = perf_counter() - start
    assert [call.args[0]['name'] for call in extract_pdf.call_args_list] == ['corrected-drawing.pdf']
    assert extract_pdf.call_args.args[0]['coverage']['pages'] == 1
    assert numeric_check.call_count == 1
    after = client.get(path).json()
    historical = next(o for o in after['observations'] if o['id'] == proof['id'])
    assert historical['check']['trace'] == check['trace']
    assert not historical['current'] and historical['revalidation'] == 'pass'
    assert len({o['id'] for o in after['observations']}) == len(after['observations'])
    print(f'Initial two uploads {full_seconds:.3f}s; corrected drawing {revision_seconds:.3f}s; '
          f'PDF pages {initial_pages} vs 1; numeric evaluations {initial_checks} vs {numeric_check.call_count}; '
          f'changed checks {sum(c["changed"] for c in after["checks"])}/{len(after["checks"])}')
    ambiguous = b'asset_id,chainage_system,span_m\nB-81,design,29\n'
    client.post(path + '/uploads', data={'role': 'schedule'},
                files={'files': ('additional-schedule.csv', ambiguous)}).raise_for_status()
    result = next(c for c in client.get(path).json()['checks']
                  if c['rule'] == rule_id and c['asset'] == 'design:B-81' and c['category'] == 'schedule vs drawing')
    assert result['outcome'] == 'insufficient_evidence'
    assert sorted(f['value'] for f in result['inputs']) == ['29', '30', '30']
    # Exercise the application membership boundary with a second synthetic owner.
    api.app.dependency_overrides[api.actor] = lambda: 'second-fixture-officer'
    try:
        other = client.post('/api/v1/projects', json={'name': 'Independent synthetic project'}).json()
        assert client.get('/api/v1/projects/' + other['id']).status_code == 200
        for suffix in ['', f"/sources/{drawing}/original", f"/observations/{proof['id']}"]:
            assert client.get(path + suffix).status_code == 404
    finally:
        api.app.dependency_overrides.pop(api.actor)


def test_indian_number_formatting_and_security_edge_cases(client, demo, monkeypatch):
    from pypdf import PdfWriter
    from marg import extraction
    path, _ = demo
    assert client.get('/health').status_code == 200
    assert client.get('/openapi.json').status_code == 200
    assert client.get(path + '/analytics').json()['total'] > 0

    # Indian lakhs/crores comma grouping in CSV BOQ vs ambiguous single comma
    boq = 'item_id,description,quantity,rate,amount\nIND-1,Earthworks,"1,25,000",10,"12,50,000"\nIND-2,Concrete,"1,25,000",10,"12,00,000"\n'
    res = client.post(path + '/uploads', data={'role': 'boq'}, files={'files': ('indian-boq.csv', boq.encode())})
    assert res.status_code == 201
    proj = client.get(path).json()
    b01 = [c for c in proj['checks'] if 'indian-boq.csv' in c['category']]
    assert {c['asset']: c['outcome'] for c in b01} == {'unspecified:IND-1': 'pass', 'unspecified:IND-2': 'fail'}

    # Empty CSV, corrupt PDF, encrypted PDF, CSV formula injection guard
    assert client.post(path + '/uploads', data={'role': 'schedule'}, files={'files': ('empty.csv', b'')}).json()['sources'][0]['status'] == 'partial'
    assert client.post(path + '/uploads', data={'role': 'report'}, files={'files': ('corrupt.pdf', b'%PDF-1.4\nbad')}).json()['sources'][0]['status'] == 'failed'
    writer = PdfWriter()
    writer.add_blank_page(200, 200)
    writer.encrypt('secret')
    locked = BytesIO()
    writer.write(locked)
    assert client.post(path + '/uploads', data={'role': 'report'}, files={'files': ('locked.pdf', locked.getvalue())}).json()['sources'][0]['status'] == 'failed'
    inj = client.post(path + '/uploads', data={'role': 'schedule'}, files={'files': ('inj.csv', b'asset_id,inspection_note\nB-99,=CMD()\n')}).json()['sources'][0]['id']
    assert "'=CMD()" in client.get(path + '/exports/facts', params={'source': inj}).text

    # ZIP bomb guard: spoofed file_size header or small MAX_BYTES limit
    monkeypatch.setattr(extraction, 'MAX_BYTES', 1024)
    big = BytesIO()
    with zipfile.ZipFile(big, 'w', compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr('huge.csv', b'a,b\n' + b'1,2\n' * 1000)
    bomb_bytes = bytearray(big.getvalue())
    # Verify actual decompressed read stops at MAX_BYTES even if header is patched small
    with pytest.raises(ValueError, match='exceeds expanded size'):
        list(extraction.safe_zip(bytes(bomb_bytes)))


def test_auto_seed_western_corridor_for_any_user(client, monkeypatch):
    # Even when a user creates another project first, Western Bypass Corridor is always visible when MARG_SEED_DEMO=1
    monkeypatch.setenv('MARG_SEED_DEMO', '0')
    custom = client.post('/api/v1/projects', json={'name': 'Custom Corridor'}).json()
    assert [p['id'] for p in client.get('/api/v1/projects').json()] == [custom['id']]
    monkeypatch.setenv('MARG_SEED_DEMO', '1')
    cards = client.get('/api/v1/projects').json()
    assert {c['name'] for c in cards} == {'Custom Corridor', 'Western Bypass Corridor'}


def test_demo_session_endpoint_controls(client, monkeypatch):
    import httpx
    from marg import api, config
    assert client.post('/api/v1/auth/demo-session').status_code == 400
    monkeypatch.setenv('MARG_ENABLE_DEMO_LOGIN', '0')
    assert client.post('/api/v1/auth/demo-session').status_code == 403
    monkeypatch.setenv('MARG_ENABLE_DEMO_LOGIN', '1')
    monkeypatch.setattr(config, 'MODE', 'shared')
    monkeypatch.setattr(config, 'SUPABASE', 'https://example.supabase.co')
    monkeypatch.setattr(config, 'ANON_KEY', 'anon-key')
    monkeypatch.setattr(config, 'SERVICE_KEY', 'service-key')
    calls = []
    def fake_post(url, **kwargs):
        calls.append(url)
        if 'token' in url and len(calls) == 1:
            return httpx.Response(400, json={'error': 'invalid_grant'}, request=httpx.Request('POST', url))
        if 'admin/users' in url:
            return httpx.Response(201, json={'id': 'demo-uid'}, request=httpx.Request('POST', url))
        return httpx.Response(200, json={'access_token': 'tok-a', 'refresh_token': 'tok-r'}, request=httpx.Request('POST', url))
    monkeypatch.setattr(httpx, 'post', fake_post)
    res = client.post('/api/v1/auth/demo-session')
    assert res.status_code == 200 and res.json() == {'access_token': 'tok-a', 'refresh_token': 'tok-r'}


def test_presentation_disable_auth_mode(client, monkeypatch):
    import httpx
    from uuid import uuid4
    from marg import api, config
    monkeypatch.setattr(config, 'MODE', 'shared')
    monkeypatch.setattr(config, 'SUPABASE', 'https://example.supabase.co')
    monkeypatch.setattr(config, 'ANON_KEY', 'anon-key')
    monkeypatch.setattr(config, 'SERVICE_KEY', 'service-key')
    monkeypatch.setenv('MARG_DISABLE_AUTH', '0')
    assert client.get('/api/v1/projects').status_code == 401

    demo_uid = str(uuid4())
    api._demo_actor_cache.clear()
    monkeypatch.setenv('MARG_DISABLE_AUTH', '1')
    monkeypatch.setattr(httpx, 'post', lambda url, **kw: httpx.Response(201, json={'id': demo_uid}, request=httpx.Request('POST', url)))
    monkeypatch.setattr(api.repo, 'projects', lambda actor: [{'id': 'p1', 'name': 'Western Bypass Corridor', 'highway': 'NH 48', 'package': 'PKG-07', 'revision': 1, 'demo': True, 'created_at': '2026-01-01', 'members': {actor: 'owner'}}])
    monkeypatch.setenv('MARG_SEED_DEMO', '0')
    res = client.get('/api/v1/projects')
    assert res.status_code == 200 and res.json()[0]['name'] == 'Western Bypass Corridor'
    assert api._demo_actor_cache[('https://example.supabase.co', 'demo-presenter@marg.local')] == demo_uid


def test_tesseract_ocr_tsv_parsing(monkeypatch):
    import shutil
    import subprocess
    from PIL import Image
    from marg import extraction

    buf = BytesIO()
    Image.new('RGB', (200, 100), 'white').save(buf, format='PNG')
    tsv = '\n'.join([
        'level\tpage_num\tblock_num\tpar_num\tline_num\tword_num\tleft\ttop\twidth\theight\tconf\ttext',
        '5\t1\t1\t1\t1\t1\t20\t10\t40\t15\t95\tSpan',
        '5\t1\t1\t1\t1\t2\t70\t12\t30\t15\t94\t30m',
        '5\t1\t1\t1\t2\t1\t20\t50\t60\t20\t92\tB-07',
    ])
    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    monkeypatch.setattr(shutil, 'which', lambda name: '/usr/bin/tesseract' if name == 'tesseract' else None)
    monkeypatch.setattr(subprocess, 'run', lambda *a, **kw: subprocess.CompletedProcess(a[0], 0, stdout=tsv, stderr=''))

    rows = extraction.ocr(buf.getvalue(), '.png')
    assert len(rows) == 2
    assert rows[0][0] == 'Span 30m' and rows[0][1] == 'Image OCR'
    assert rows[0][2] == {'bbox': [0.1, 0.1, 0.5, 0.27], 'method': 'ocr', 'ocr_confidence': 94.0}
    assert rows[1][0] == 'B-07' and rows[1][2] == {'bbox': [0.1, 0.5, 0.4, 0.7], 'method': 'ocr', 'ocr_confidence': 92.0}


def test_ocr_fields_require_labels_parseable_values_and_confidence():
    from marg.extraction import ocr_field_candidate

    evidence = {'bbox': [.1, .2, .3, .4], 'ocr_confidence': 92}
    assert ocr_field_candidate('Chainage: 12+350', evidence) == ('chainage', '12+350')
    assert ocr_field_candidate('Clear span: 25 m', evidence) == ('clear_span', '25 m')
    assert ocr_field_candidate('25 m', evidence) is None
    assert ocr_field_candidate('Clear span: 2S m', evidence) is None
    assert ocr_field_candidate('Clear span: 25 m', dict(evidence, ocr_confidence=62)) is None
    assert ocr_field_candidate('Ch. 12+500', evidence) == ('chainage', '12+500')
    assert ocr_field_candidate('Clear span 25 m', evidence) == ('clear_span', '25 m')
    assert ocr_field_candidate('Radius 600 m', evidence) == ('radius_m', '600 m')


def test_ocr_timeout_keeps_neighboring_pages_and_original_page_numbers(monkeypatch):
    import shutil
    from subprocess import TimeoutExpired
    from pypdf import PdfWriter
    from marg import extraction, pdf_layout

    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    monkeypatch.setattr(shutil, 'which', lambda name: name)
    monkeypatch.setattr(pdf_layout, 'previews', lambda data, last, first=1, scale=768: (
        Image.new('L', (20, 20), 255) for _ in range(first, last + 1)))

    def recognize(image, locator, output, *, sparse):
        if locator == 'Page 2 OCR':
            raise TimeoutExpired('tesseract', 30)
        output.append(('Chainage: 12+350', locator, {'ocr_confidence': 95, 'bbox': [0, 0, 1, 1]}))

    monkeypatch.setattr(extraction, '_tesseract_tsv', recognize)
    writer = PdfWriter()
    for _ in range(5):
        writer.add_blank_page(100, 100)
    data = BytesIO()
    writer.write(data)
    source = dict(role='drawing', blocks=[], records=[], status='parsed', diagnostics=[])
    extraction.extract_pdf(source, data.getvalue(), first=3, last=5)
    assert [b['locator'] for b in source['blocks'] if b['field'] == 'chainage'] == ['Page 3 OCR', 'Page 5 OCR']
    failure, = [b for b in source['blocks'] if b['field'] == 'OCR unavailable']
    assert failure['locator'] == 'Page 4 OCR'
    assert failure['review_required']


def test_standalone_pdf_gets_larger_upload_budget(client, demo, monkeypatch):
    from marg import config

    pdf = positioned_pdf([[(20, 375, 'Span: 25 m')]])
    monkeypatch.setattr(config, 'MAX_BYTES', len(pdf) - 1)
    monkeypatch.setattr(config, 'MAX_PDF_BYTES', len(pdf))
    path, _ = demo
    upload = path + '/uploads'
    assert client.post(upload, files={'files': ('drawing.pdf', pdf)}).status_code == 201
    assert client.post(upload, files={'files': ('drawing.pdf', pdf + b' ')}).status_code == 413
    assert client.post(upload, files={'files': ('fake.pdf', b'x' * len(pdf))}).status_code == 413
    assert client.post(upload, files=[('files', ('drawing.pdf', pdf)),
                                      ('files', ('notes.txt', b'notes'))]).status_code == 413

def test_missing_tesseract_reports_unavailability(monkeypatch):
    import shutil
    from marg import extraction

    monkeypatch.setattr(shutil, 'which', lambda name: None)
    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    with pytest.raises(extraction.OcrUnavailable, match='Tesseract executable'):
        extraction.ocr(b'', '.png')
    monkeypatch.setenv('MARG_ENABLE_OCR', '0')
    assert extraction.ocr(b'', '.png') == []


@pytest.mark.parametrize('raw, expected', [
    ('CH. 121 + 058', '121058'), ('KM 121.058', '121058.000'),
    ('121 + 058.5', '121058.5'), ('CH 121 + 1058', None), ('KM 121O58', None),
])
def test_chainage_notation(raw, expected):
    from marg.validation import normalize
    assert normalize('chainage_m', 'chainage', raw) == (expected, 'm' if expected else None)

def test_empty_crop_retries_page_ocr(client, demo, monkeypatch):
    import shutil
    from marg import extraction
    if not shutil.which('pdftoppm'):
        pytest.skip('PDF renderer required for crop selection')
    calls = []
    def recognize(data, suffix):
        calls.append(suffix)
        return [] if suffix == '.png' else [('B-42 25 m', 'Page 1 OCR', {})]
    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    monkeypatch.setattr(extraction, 'ocr', recognize)
    path, _ = demo
    response = client.post(path + '/uploads', data={'role': 'schedule'}, files={'files': (
        'empty-crop.pdf', positioned_pdf([[(20,375,'Structure Schedule')]], image=True))})
    response.raise_for_status()
    assert calls == ['.png', '.pdf']
    source = response.json()['sources'][0]
    blocks = client.get(f"{path}/sources/{source['id']}/evidence").json()['data']
    assert any(b['raw'] == 'B-42 25 m' and b['review_required'] for b in blocks)

def test_cross_section_interval_keeps_distinct_endpoints_and_source_boxes():
    from marg.pdf_layout import cross_section_intervals
    cells = [(x*30, 120, text, [x/10, .2, (x+1)/10, .25]) for x,text in enumerate(
        ['18','9+200','10+075','875','TCS-12B','Service road'])]
    row, = cross_section_intervals(cells, 3)
    fields = row['fields']
    assert fields['from_chainage']['raw'] == '9+200' and fields['to_chainage']['raw'] == '10+075'
    assert fields['printed_length']['bbox'] == cells[3][3]
    assert fields['cross_section_type']['locator'] == 'Page 3 / TCS row 18 / cross_section_type'
    assert cross_section_intervals(cells[:2] + cells[3:], 3) == []
    assert cross_section_intervals(cells + [(200, 120, 'extra', [0,0,1,1])], 3) == []


def test_pdf_ocr_budget_spans_checkpoints_and_marks_deferred_pages(tmp_path, monkeypatch):
    from pypdf import PdfReader, PdfWriter
    from marg import config, extraction, pdf_layout

    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    monkeypatch.setattr(config, 'MODE', 'local')
    monkeypatch.setattr(config, 'ROOT', tmp_path)
    monkeypatch.setattr(pdf_layout, 'previews', lambda data, last, *, first: iter([None] * (last-first+1)))
    calls = []
    def recognize(data, suffix):
        calls.append(len(PdfReader(BytesIO(data)).pages))
        return []
    monkeypatch.setattr(extraction, 'ocr', recognize)
    writer = PdfWriter()
    for _ in range(121):
        writer.add_blank_page(100, 100)
    stream = BytesIO()
    writer.write(stream)
    source = extraction.extract('scanned.pdf', stream.getvalue(), 'drawing', 'budget-test')[0]
    assert calls == [8]
    assert source['coverage']['inspected'] == 121
    assert source['coverage']['ocr_pages_deferred'] == 113
    assert any(b['field'] == 'OCR deferred' and b['locator'] == 'Page 121' for b in source['blocks'])


def test_vector_stream_limit_falls_back_to_ocr_and_prioritizes_blank_pages(monkeypatch):
    from pypdf import PdfReader, PdfWriter
    from pypdf.errors import LimitReachedError
    from marg import extraction, pdf_layout

    monkeypatch.setenv('MARG_ENABLE_OCR', '1')
    monkeypatch.setattr(pdf_layout, 'previews', lambda data, last, *, first=1: iter([None] * (last - first + 1)))

    def fake_layout(page):
        idx = getattr(page, '_test_idx', 0)
        if idx == 2:
            raise LimitReachedError('Reached maximum number of tokens per stream.')
        return ('Rich native CAD text ' * 5, [], [[0.1, 0.1, 0.4, 0.4]])

    monkeypatch.setattr(pdf_layout, 'inspect_layout', fake_layout)
    monkeypatch.setattr(extraction, 'ocr', lambda data, suffix: [('Chainage: 12+500', 'Page 1 OCR', {'bbox': [0, 0, 1, 1], 'ocr_confidence': 95.0})])

    writer = PdfWriter()
    for _ in range(3):
        writer.add_blank_page(100, 100)
    stream = BytesIO()
    writer.write(stream)
    pdf = PdfReader(BytesIO(stream.getvalue()))
    for idx, page in enumerate(pdf.pages):
        page._test_idx = idx

    source = dict(id='s', name='cad.pdf', role='report', status='parsed', blocks=[], records=[], diagnostics=[])
    extraction.extract_pdf(source, stream.getvalue(), pdf=pdf, ocr_budget=1)

    assert source['coverage']['inspected'] == 3
    assert source['coverage']['ocr_pages_selected'] == 1
    assert source['coverage']['ocr_pages_deferred'] == 2
    assert any(b['field'] == 'vector stream limit reached' and b['locator'] == 'Page 3' for b in source['blocks'])
    assert any(b['field'] == 'chainage' and b['locator'] == 'Page 3 OCR' and b['raw'] == '12+500' for b in source['blocks'])
