import json, pickle, re, shutil, subprocess
from pathlib import Path
from pypdf import PdfReader, PdfWriter

BASE_DIR = Path(__file__).resolve().parent
WORK_DIR = BASE_DIR / '_build'
OUT_DIR = BASE_DIR.parent

with open(WORK_DIR / 'model2.pkl', 'rb') as f:
    M, OV, D = pickle.load(f)

VT = {
    'I': 'Main Report',
    'II': 'Design Report',
    'III': 'Technical Schedules',
    'IV': 'Survey and Investigation Reports',
    'V': 'Bill of Quantities and Cost Estimate',
    'VI': 'Drawings',
    'VII': 'Environmental, Social and Utility Reports',
}
VOL_FILES = {
    'I': 'Vol_I_Main_Report.pdf',
    'II': 'Vol_II_Design_Report.pdf',
    'III': 'Vol_III_Technical_Schedules.pdf',
    'IV': 'Vol_IV_Survey_Investigation_Reports.pdf',
    'V': 'Vol_V_BOQ_and_Cost_Estimate.pdf',
    'VI': 'Vol_VI_Engineering_Drawings.pdf',
    'VII': 'Vol_VII_Env_Social_Utility.pdf',
}
names = {'I': 1, 'II': 2, 'III': 3, 'IV': 4, 'V': 5, 'VI': 6, 'VII': 7}
w = PdfWriter(); off = {}; texts = {}; cnt = {}
p = 0
for v, n in names.items():
    src_pdf = WORK_DIR / 'out' / f'vol{n}.pdf'
    dst_pdf = OUT_DIR / VOL_FILES[v]
    shutil.copy2(src_pdf, dst_pdf)
    r = PdfReader(str(src_pdf)); k = len(r.pages)
    off[v] = p; cnt[v] = k
    for pg in r.pages: w.add_page(pg)
    w.add_outline_item(f"Volume {v}: {VT[v]} ({k} pages)", p)
    t = subprocess.run(['pdftotext', '-layout', str(src_pdf), '-'], capture_output=True, text=True, encoding='utf-8', errors='replace').stdout.split('\f')
    texts[v] = [re.sub(r'\s+', ' ', x) for x in t[:k]]
    p += k

master_pdf = OUT_DIR / 'Sample_DPR_NH48E_Master.pdf'
w.add_metadata({'/Title': 'Synthetic Sample DPR - NH-48E (fictitious) - Master (7 volumes) - FOR TESTING ONLY', '/Author': 'Synthetic DPR Generator'})
with open(master_pdf, 'wb') as f:
    w.write(f)
print('total pages', p, cnt)
unmatched = []
for d in D:
    for l in d['locs']:
        rx = re.compile(l['regex'])
        pages = [i for i, t in enumerate(texts[l['vol']]) if rx.search(t)]
        l['pages_local'] = [i + 1 for i in pages[:4]]
        l['pages_abs'] = [off[l['vol']] + i + 1 for i in pages[:4]]
        if not pages:
            unmatched.append((d['id'], l['vol'], l['label'], l['regex'][:90]))
print('unmatched', len(unmatched))
for u in unmatched:
    print(u)
assert len(unmatched) == 0, f"{len(unmatched)} unmatched defect locations!"
with open(WORK_DIR / 'keyres.pkl', 'wb') as f:
    pickle.dump((D, off, cnt), f)

from collections import Counter
summary = {
    'corridor': 'NH-48E (Khed - Shirur Section, Synthetic Evaluator Sample, Km 120+000 to Km 168+500)',
    'seed': 20261206,
    'master_pdf': master_pdf.name,
    'total_pages': p,
    'volume_page_counts': cnt,
    'total_seeded_defects': len(D),
    'severity_counts': dict(Counter(d['sev'] for d in D)),
    'category_counts': dict(Counter(d['cat'] for d in D)),
    'sample_verifiable_defects': [
        {
            'id': d['id'],
            'category': d['cat'],
            'severity': d['sev'],
            'title': d['title'],
            'description': d['desc'],
            'locations': [
                {'vol': l['vol'], 'label': l['label'], 'pages_local': l['pages_local'], 'pages_abs': l['pages_abs']}
                for l in d['locs']
            ],
        }
        for d in D
    ],
}
with open(OUT_DIR / 'expected_nh48e_summary.json', 'w', encoding='utf-8') as f:
    json.dump(summary, f, indent=2)
print('wrote', master_pdf, 'and expected_nh48e_summary.json')
