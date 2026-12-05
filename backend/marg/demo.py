import json
from pathlib import Path

SOURCES = [
    ('Structure Schedule.csv', 'schedule',
     b'asset_id,asset_type,chainage,chainage_system,span_m,width_m,latitude,longitude,inspection_note\n'
     b'B-07,Bridge,12+400,design,30,12.5,18.612,73.792,Approach settlement noted\n'
     b'B-08,Bridge,18+200,design,24,10.5,18.646,73.768,Joint detail pending\n'
     b'C-12,Culvert,25+550,design,8,8,18.675,73.729,Drainage outlet to inspect\n'
     b'B-14,Bridge,33+700,design,36,13,18.718,73.682,Drawing awaited\n'),
    ('GAD Bridge Register.pdf', 'drawing', Path(__file__).with_name('sample_gad.pdf').read_bytes()),
    ('Bill of Quantities.csv', 'boq',
     b'item_id,description,quantity,rate,amount\nE-01,Earthworks,1270,250,317500\nE-02,Structural concrete,130,4500,570000\nE-03,Drainage pipe,700,420,294000\n'),
    ('Alignment.geojson', 'alignment', json.dumps({'type': 'Feature', 'properties': {'name': 'Synthetic road alignment'},
      'geometry': {'type': 'LineString', 'coordinates': [[73.838,18.566],[73.822,18.583],[73.802,18.588],[73.792,18.612],
       [73.789,18.630],[73.768,18.646],[73.752,18.646],[73.751,18.660],[73.729,18.675],[73.716,18.694],[73.694,18.695],
       [73.682,18.718],[73.653,18.737]]}}).encode()),
]

SOURCES.extend([
    ('Crossing consultation.csv', 'report',
     b'crossing,request,decision,authority,condition\n'
     b'U-04,Village road underpass requested,Approved for inclusion,Demo review committee,\n'
     b'U-09,Canal road crossing requested,Approved for inclusion,Demo review committee,\n'
     b'U-11,Access crossing requested,Accepted subject to survey,Demo review committee,Survey alignment sign-off\n'),
    ('Crossing schedule.csv', 'schedule', b'asset_id,asset_type,chainage,chainage_system\nU-04,Underpass,18+910,design\n'),
    ('Crossing GAD.pdf', 'drawing', Path(__file__).with_name('sample_crossing.pdf').read_bytes()),
    ('Crossing takeoff.csv', 'other', b'crossing,item_id,length_m,width_m,depth_m\nU-04,12.3,20,6,1\n'),
    ('Crossing BOQ.csv', 'boq', b'item_id,description,unit,currency,rate\n12.3,Structural concrete,m3,INR,8000\n'),
])


def seed_crossings(project):
    from .crossings import new_case
    by_name = {s['name']: s for s in project['sources']}
    cases = []
    for i, record in enumerate(by_name['Crossing consultation.csv']['records']):
        row = record['fields']
        case = new_case(row['crossing']['raw'], row['request']['id'], project['revision'], 'synthetic fixture')
        version = case['history'][0]
        version.update(state='conditional' if i == 2 else 'approved', authority=row['authority']['raw'],
                       condition=row.get('condition', {}).get('raw', ''), reason='Synthetic consultation review')
        version['links']['decision'] = row['decision']['id']
        if i == 0:
            for slot, filename, field in [('schedule','Crossing schedule.csv','asset_id'), ('takeoff','Crossing takeoff.csv','length_m'),
                                          ('boq','Crossing BOQ.csv','rate')]:
                version['links'][slot] = by_name[filename]['records'][0]['fields'][field]['id']
            candidates = by_name['Crossing GAD.pdf']['blocks']
            dim = next((b for b in candidates if b.get('dimension') and b['raw'] == '25 m'), None)
            if dim:
                version['links']['drawing'] = dim['id']
        cases.append(case)
    project['crossings'] = cases
