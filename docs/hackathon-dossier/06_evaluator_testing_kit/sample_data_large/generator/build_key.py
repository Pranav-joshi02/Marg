import pickle
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from model import REG

BASE_DIR = Path(__file__).resolve().parent
WORK_DIR = BASE_DIR / '_build'
OUT_DIR = BASE_DIR.parent

with open(WORK_DIR / 'keyres.pkl', 'rb') as f:
    D, off, cnt = pickle.load(f)
VT = {'I':'Main Report','II':'Design Report','III':'Technical Schedules','IV':'Survey and Investigation Reports','V':'BOQ and Cost Estimate','VI':'Drawings','VII':'Environmental, Social and Utility Reports'}
F = 'Arial'
hfont = Font(name=F, bold=True, color='FFFFFF', size=10); hfill = PatternFill('solid', fgColor='1F3864')
body = Font(name=F, size=9); thin = Side(style='thin', color='BBBBBB'); brd = Border(left=thin, right=thin, top=thin, bottom=thin)
wrap = Alignment(wrap_text=True, vertical='top')
sevfill = {'Critical': 'F4B6B6', 'Major': 'FCE4B0', 'Minor': 'FFF6C2', 'Advisory': 'DDEBF7'}
wb = Workbook()

# ---------------- README
ws = wb.active; ws.title = 'README'
lines = [
 ('Synthetic NHAI-style DPR (NH-48E, Khed - Shirur, fictitious) - Ground-truth answer key', True),
 ('', False),
 (f'Purpose: this workbook lists every error deliberately seeded into the synthetic 7-volume, {sum(cnt.values()):,}-page sample DPR, so an AI/ML DPR-review tool can be scored for recall and precision.', False),
 ('Everything in the DPR is fictitious (places, people, structures, quantities, rates). It is modelled on the problem statement of the NHAI Innovation Hackathon 8.0 notice (technical-schedule validation, cross-document consistency, completeness, BOQ arithmetic, code compliance).', False),
 ('', False),
 ('How to use: run your tool on Sample_DPR_NH48E_Master.pdf (or the individual volumes). For each finding, compare against the Defects sheet (ID, location, evidence). Page numbers are given both as master-PDF page and volume-local page (footer of each page).', False),
 ('Severity scheme follows the notice: Critical (affects approval), Major, Minor, Advisory.', False),
 ('', False),
 ('IMPORTANT LIMITS: (1) Design thresholds used (see Reference Register sheet) are SIMPLIFIED values chosen for this test and are not a substitute for the actual IRC / MoRTH clauses or current editions. (2) The DPR is not a real design; do not use it for any engineering decision. (3) Only the defects listed here are intentional; other irregularities may exist unintentionally in generated filler content (e.g. repeated narrative).', False),
 ('(4) The hackathon notice says NHAI sample material must not be shared or reused; this DPR was generated from scratch and contains no NHAI material.', False),
 ('', False),
 ('Sheets: Defects (full register) | Summary (counts by category and severity, formulas) | Volume Map | Reference Register (simplified thresholds).', False),
]
for i, (t, b) in enumerate(lines, 1):
    c = ws.cell(row=i, column=1, value=t); c.font = Font(name=F, size=12 if b else 10, bold=b); c.alignment = Alignment(wrap_text=True, vertical='top')
ws.column_dimensions['A'].width = 140

# ---------------- Defects
wd = wb.create_sheet('Defects')
hdr = ['Defect ID', 'Category', 'Severity', 'Title', 'Description', 'Requirement / basis', 'Suggested compliance action', 'First master page', 'Evidence 1', 'Evidence 2', 'Evidence 3']
for j, h in enumerate(hdr, 1):
    c = wd.cell(row=1, column=j, value=h); c.font = hfont; c.fill = hfill; c.alignment = Alignment(wrap_text=True, vertical='center'); c.border = brd
for i, d in enumerate(D, 2):
    ev = []
    for l in d['locs']:
        pl = ', '.join(str(x) for x in l['pages_local']); pa = ', '.join(str(x) for x in l['pages_abs'])
        ev.append(f"Vol {l['vol']} p.{pl} (master p.{pa}) - {l['label']}")
    first = min((l['pages_abs'][0] for l in d['locs'] if l['pages_abs']), default=None)
    vals = [d['id'], d['cat'], d['sev'], d['title'], d['desc'], d['req'], d['action'], first] + ev + [''] * (3 - len(ev))
    for j, v in enumerate(vals, 1):
        c = wd.cell(row=i, column=j, value=v); c.font = body; c.alignment = wrap; c.border = brd
    wd.cell(row=i, column=3).fill = PatternFill('solid', fgColor=sevfill[d['sev']])
for col, w in zip('ABCDEFGHIJK', (9, 24, 10, 42, 60, 36, 36, 11, 48, 48, 48)): wd.column_dimensions[col].width = w
wd.freeze_panes = 'E2'; wd.auto_filter.ref = f"A1:K{len(D) + 1}"
n = len(D) + 1

# ---------------- Summary (formulas)
wsu = wb.create_sheet('Summary')
cats = sorted({d['cat'] for d in D}); sevs = ['Critical', 'Major', 'Minor', 'Advisory']
wsu.cell(row=1, column=1, value='Seeded defects by category and severity (formulas count the Defects sheet)').font = Font(name=F, bold=True, size=11)
for j, h in enumerate(['Category'] + sevs + ['Total'], 1):
    c = wsu.cell(row=3, column=j, value=h); c.font = hfont; c.fill = hfill; c.border = brd
for i, cat in enumerate(cats, 4):
    wsu.cell(row=i, column=1, value=cat).font = body
    for j, sv in enumerate(sevs, 2):
        wsu.cell(row=i, column=j, value=f'=COUNTIFS(Defects!$B$2:$B${n},$A{i},Defects!$C$2:$C${n},{get_column_letter(j)}$3)').font = body
    wsu.cell(row=i, column=6, value=f'=SUM(B{i}:E{i})').font = body
tr = 4 + len(cats)
wsu.cell(row=tr, column=1, value='Total').font = Font(name=F, bold=True, size=9)
for j in range(2, 7):
    wsu.cell(row=tr, column=j, value=f'=SUM({get_column_letter(j)}4:{get_column_letter(j)}{tr - 1})').font = Font(name=F, bold=True, size=9)
for r in range(3, tr + 1):
    for j in range(1, 7): wsu.cell(row=r, column=j).border = brd
wsu.column_dimensions['A'].width = 42
for col in 'BCDEF': wsu.column_dimensions[col].width = 12

# ---------------- Volume map
wv = wb.create_sheet('Volume Map')
for j, h in enumerate(['Volume', 'Title', 'Pages', 'Master start page', 'Master end page'], 1):
    c = wv.cell(row=1, column=j, value=h); c.font = hfont; c.fill = hfill; c.border = brd
for i, v in enumerate(VT, 2):
    wv.cell(row=i, column=1, value=v); wv.cell(row=i, column=2, value=VT[v]); wv.cell(row=i, column=3, value=cnt[v]); wv.cell(row=i, column=4, value=off[v] + 1)
    wv.cell(row=i, column=5, value=f'=D{i}+C{i}-1')
    for j in range(1, 6): wv.cell(row=i, column=j).font = body; wv.cell(row=i, column=j).border = brd
r = len(VT) + 2
wv.cell(row=r, column=2, value='Total pages').font = Font(name=F, bold=True, size=9); wv.cell(row=r, column=3, value=f'=SUM(C2:C{r - 1})').font = Font(name=F, bold=True, size=9)
for col, w in zip('ABCDE', (9, 46, 10, 18, 18)): wv.column_dimensions[col].width = w

# ---------------- Reference register
wr = wb.create_sheet('Reference Register')
wr.cell(row=1, column=1, value='Simplified requirements register used to seed technical-validation defects (NOT the actual codes - verify against current IRC/MoRTH editions)').font = Font(name=F, bold=True, size=10)
rows = [('Minimum radius, 100 / 80 / 60 km/h (m)', '360 / 230 / 130', 'IRC:73 (ruling minimum, simplified)'), ('Maximum superelevation (%)', '7.0', 'IRC:73'),
        ('Limiting gradient plain / rolling / hilly (%)', '3.3 / 3.3 / 6.0', 'IRC:SP:84 (simplified)'), ('Ruling gradient plain / rolling / hilly (%)', '2.5 / 2.5 / 5.0', 'IRC:SP:84 (simplified)'),
        ('Min K crest 100 / 80 / 60 km/h', '74 / 33 / 18', 'SSD 180 / 120 / 90 m, S^2/440'), ('Min K sag 100 / 80 / 60 km/h', '42 / 25 / 17', 'SSD-based headlight criterion'),
        ('Transition length (m)', 'max(0.0215 V^3/(C R), 2.7 V^2/R, 30), rounded to 5 m', 'IRC:73'), ('Required superelevation (%)', 'V^2 / (4 R) i.e. (0.75V)^2/(225R), min 2.5 camber, max 7.0', 'IRC:73'),
        ('VUP / LVUP / PUP vertical clearance (m)', '5.5 / 3.5 / 2.5', 'IRC:SP:84 (simplified)'), ('Minimum pipe culvert diameter (m)', '1.2', 'IRC:SP:13'), ('Median width (m)', '4.5 minimum', 'IRC:SP:84'),
        ('Standard ROW (m)', '60', 'Project standard (Schedule A/B of the DPR)'), ('Bridge clear width per carriageway (m)', '12.0 minimum', 'Project standard (Schedule B of the DPR)'),
        ('Pavement design traffic', 'N = 365 A [((1+r)^n - 1)/r] D F / 10^6', 'IRC:37 form of equation')]
for j, h in enumerate(['Parameter', 'Value used', 'Source / note'], 1):
    c = wr.cell(row=3, column=j, value=h); c.font = hfont; c.fill = hfill; c.border = brd
for i, rr in enumerate(rows, 4):
    for j, v in enumerate(rr, 1):
        c = wr.cell(row=i, column=j, value=v); c.font = body; c.alignment = wrap; c.border = brd
for col, w in zip('ABC', (48, 56, 48)): wr.column_dimensions[col].width = w
out_xlsx = OUT_DIR / 'Ground_Truth_Answer_Key_NH48E.xlsx'
wb.save(str(out_xlsx))
print('saved', len(D), 'to', out_xlsx)
