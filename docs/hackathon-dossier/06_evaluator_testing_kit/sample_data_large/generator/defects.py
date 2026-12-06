"""Seed defects into the synthetic DPR and build the ground-truth answer key."""
import pickle, re, math
from model import *

with open(WORK_DIR / 'model.pkl', 'rb') as _f:
    M = pickle.load(_f)
OV = {}
D = []
VOL = {'MR': 'I', 'DR': 'II', 'TS': 'III', 'SI': 'IV', 'BQ': 'V', 'DW': 'VI', 'ES': 'VII'}
E = re.escape


def rr(key, *vals):
    return key + r'\b.{0,450}?' + r'.{0,80}?'.join(E(v) for v in vals)


def loc(doc, regex, label):
    return dict(vol=VOL[doc], regex=regex, label=label)


def add(cat, sev, title, desc, req, action, locs):
    D.append(dict(id=f"D{len(D) + 1:03d}", cat=cat, sev=sev, title=title, desc=desc, req=req, action=action, locs=locs))


def nth(t, k): return [s for s in M['structs'] if s['type'] == t][k - 1]
def sid_(i): return next(s for s in M['structs'] if s['id'] == i)
def curve(i): return next(c for c in M['curves'] if c['id'] == i)
def vip(i): return next(v for v in M['vips'] if v['id'] == i)


def spans_str(s): return f"{s['nspan']} x {s['span']:.1f}"


TV, XD, CP, BQ_, AD = 'Technical validation (design vs code)', 'Cross-document consistency', 'Completeness', 'BOQ / cost estimate', 'Advisory / documentation'

# ================================================================ A. TECHNICAL VALIDATION (model-intrinsic)
for c in [x for x in M['curves'] if x['flag'] == 'low_radius']:
    mn = REG['min_radius'][c['V']]
    add(TV, 'Critical' if c['V'] >= 80 else 'Major', f"Horizontal curve {c['id']}: radius below minimum for design speed",
        f"{c['id']} (PI {fch(c['PI'])}, {c['terr']} terrain, design speed {c['V']} km/h) has R = {c['R']} m; minimum radius for {c['V']} km/h is {mn} m. "
        f"Required superelevation ({c['e_req']:.1f}%) exceeds the 7.0% maximum.",
        f"Min. radius {mn} m at {c['V']} km/h (IRC:73 / IRC:SP:84, simplified register); e max 7.0%",
        f"Increase radius to >= {mn} m or obtain approved design-speed relaxation; re-check Ls and widening.",
        [loc('DR', rf"{c['id']}\s+\S+\s+\S+\s+{c['R']}\b", f"Table 2.1 curve schedule: R = {c['R']} m"),
         loc('DR', rf"Curve {c['id']} : Design Sheet.{{0,500}}?Radius of curve, R \(m\) = {c['R']}", f"Curve design sheet {c['id']}"),
         loc('DW', rf"{c['id']}\s+R={c['R']}\b", f"Plan & profile sheet annotation {c['id']} R={c['R']}")])

for v in [x for x in M['vips'] if x['seg_flag_out'] == 'steep']:
    lim = REG['max_grade'][sect(v['ch'] + 250)[2]]
    terr = sect(v['ch'] + 250)[2]
    add(TV, 'Critical' if terr == 'Plain' else 'Major', f"Gradient {abs(v['g_out']):.2f}% exceeds limiting gradient ({terr})",
        f"Segment starting {fch(v['ch'])} ({v['id']}) has a design gradient of {v['g_out']:+.2f}%, above the {lim}% limiting gradient for {terr} terrain.",
        f"Limiting gradient {lim}% for {terr} terrain (IRC:SP:84, simplified register)",
        "Re-grade the profile within the limiting gradient or justify with an approved relaxation.",
        [loc('DR', rf"{v['id']}\s+{E(fch(v['ch']))}.{{0,160}}?{E(format(v['g_out'], '+.2f'))}", f"Table 3.1 VIP schedule: {v['id']} grade out {v['g_out']:+.2f}%"),
         loc('DW', rf"{v['id']}.{{0,80}}?{E(format(v['g_out'], '+.2f'))}%", f"Profile annotation {v['id']}")])

for v in [x for x in M['vips'] if x['kflag'] == 'low_K']:
    add(TV, 'Major', f"Vertical curve at {v['id']}: K value below minimum ({v['typ']})",
        f"{v['id']} ({fch(v['ch'])}) {v['typ']} curve provided K = {v['K']} against the minimum {v['K_min']} for {v['V']} km/h (SSD-based).",
        f"Min. K ({v['typ']}) = {v['K_min']} at {v['V']} km/h", "Lengthen the vertical curve so that K >= minimum.",
        [loc('DR', rf"{v['id']}\s+{E(fch(v['ch']))}.{{0,200}}?\s{v['K']}\s", f"Table 3.1: K = {v['K']}"),
         loc('DR', rf"Vertical curve {v['id']} : Design Sheet.{{0,500}}?K value = {v['K']}\b", f"Vertical curve design sheet {v['id']}")])

for sid, sev in (('VUP-03', 'Critical'), ('VUP-06', 'Critical')):
    s = sid_(sid)
    add(TV, sev, f"{sid}: vertical clearance {s['clear']:.1f} m below 5.5 m",
        f"{sid} at {fch(s['ch'])} has vertical clearance {s['clear']:.1f} m; minimum for vehicular underpass is 5.5 m.",
        "VUP vertical clearance >= 5.5 m (IRC:SP:84)", "Revise vertical profile / structure depth to achieve >= 5.5 m.",
        [loc('DR', rf"{sid}.{{0,300}}?Vertical clearance \(m\)\s*=?\s*{s['clear']:.2f}", f"Structure design sheet {sid}: clearance {s['clear']:.2f} m"),
         loc('TS', rr(sid, f"{s['clear']:.2f}"), f"Schedule B structure list {sid}: {s['clear']:.2f} m")])
s = sid_('LVUP-02')
add(TV, 'Major', "LVUP-02: vertical clearance 3.00 m below 3.5 m", f"LVUP-02 at {fch(s['ch'])} provides 3.00 m clearance; minimum 3.5 m.",
    "LVUP vertical clearance >= 3.5 m", "Increase clearance or reclassify with approval.",
    [loc('DR', rf"LVUP-02.{{0,300}}?Vertical clearance \(m\)\s*=?\s*3\.00", "Structure design sheet LVUP-02"),
     loc('TS', rr('LVUP-02', '3.00'), "Schedule B structure list LVUP-02")])
s = sid_('MNB-08')
add(TV, 'Critical', "MNB-08: clear carriageway width 10.50 m below 12.00 m standard",
    f"Minor bridge MNB-08 at {fch(s['ch'])} has 10.50 m clear width per carriageway; project standard is 12.00 m (7.0 m carriageway + 2.5 m shoulders + crash barriers).",
    "Bridge clear width >= 12.0 m per carriageway (Schedule-B / IRC:SP:84)", "Revise bridge width to 12.0 m.",
    [loc('DR', rf"MNB-08.{{0,300}}?Clear width per carriageway \(m\)\s*=?\s*10\.50", "Structure design sheet MNB-08"),
     loc('TS', rr('MNB-08', '10.5'), "Schedule B list MNB-08 width"),
     loc('DW', rf"MNB-08.{{0,200}}?10\.50", "GAD MNB-08")])
for sid in [x['id'] for x in M['structs'] if x['type'] == 'CV' and x.get('dia') == 0.9]:
    s = sid_(sid)
    add(TV, 'Major', f"{sid}: pipe culvert diameter 0.9 m below 1.2 m minimum", f"{sid} at {fch(s['ch'])} is a pipe culvert of 0.9 m diameter; minimum on NH is 1.2 m.",
        "Pipe culvert min. diameter 1.2 m (IRC:SP:13)", "Replace with >= 1.2 m pipe or box culvert.",
        [loc('DR', rr(sid, '0.9'), f"Table 9.1 culvert design: {sid} 0.9 m dia"), loc('TS', rr(sid, '0.9'), f"Schedule B culvert list {sid}")])
add(TV, 'Major', "TCS-2 (cutting): median width 3.0 m below 4.5 m minimum", "Typical cross-section TCS-2 shows median width 3.0 m; standard is 4.5 m.",
    "Median width >= 4.5 m", "Provide 4.5 m median or document an approved relaxation.",
    [loc('DR', r"TCS-2.{0,220}?3\.0", "Table 4.1 typical cross sections"), loc('DW', r"TCS-2.{0,200}?MEDIAN 3\.00", "Typical cross-section drawing TCS-2")])
add(TV, 'Minor', "TCS-5 (built-up stretch): ROW 40 m below 60 m standard without justification", "TCS-5 adopts ROW 40.0 m; standard ROW for the project is 60 m.",
    "Standard ROW 60 m (Schedule A/B)", "Provide justification / approval for reduced ROW in built-up stretches.",
    [loc('DR', r"TCS-5.{0,220}?40\.0", "Table 4.1 typical cross sections"), loc('TS', r"TCS-5.{0,220}?40\.0", "Schedule B TCS table")])

# ---- seeded DR-only overrides (design report vs requirement)
pl = [c for c in M['curves'] if c['terr'] == 'Plain' and c['flag'] is None]
c_e = pl[5]
OV[('DR', c_e['id'], 'e')] = 8.0
add(TV, 'Major', f"{c_e['id']}: superelevation 8.0% exceeds 7.0% maximum", f"Design report adopts e = 8.0% for {c_e['id']} (R = {c_e['R']} m).",
    "Max superelevation 7.0% (IRC:73)", "Limit e to 7.0% (or less per computed value).",
    [loc('DR', rf"{c_e['id']}\s+\S+\s+\S+\s+{c_e['R']}\s+\S+\s+8\.0", "Table 2.1 e = 8.0"),
     loc('DR', rf"Curve {c_e['id']} : Design Sheet.{{0,700}}?Superelevation provided, e \(%\) = 8\.0", "Curve design sheet")])
rl = [c for c in M['curves'] if c['terr'] == 'Rolling' and c['flag'] is None and c['Ls'] >= 65 and c['id'] not in ('HC-22',)]
c_l = rl[0]
OV[('DR', c_l['id'], 'Ls')] = 40
add(TV, 'Major', f"{c_l['id']}: transition length 40 m shorter than required {c_l['Ls']:.0f} m",
    f"Design report provides Ls = 40 m while computed minimum for V = 80 km/h, R = {c_l['R']} m is {c_l['Ls']:.0f} m.",
    "Ls >= max(0.0215 V^3/(C R), 2.7 V^2/R)", f"Provide Ls >= {c_l['Ls']:.0f} m.",
    [loc('DR', rf"{c_l['id']}\s+\S+\s+\S+\s+{c_l['R']}\s+40\b", "Table 2.1 Ls = 40"),
     loc('DR', rf"Curve {c_l['id']} : Design Sheet.{{0,700}}?Transition length provided, Ls \(m\) = 40", "Curve design sheet")])
p3 = M['pave'][2]
wrong_msa = round(p3['msa'] * 0.72, 1)
wrong_dbm = next(d for cap, d in PAVE_BANDS if wrong_msa <= cap)
OV[('DR', 'P3', 'msa')] = wrong_msa; OV[('DR', 'P3', 'dbm')] = wrong_dbm
add(TV, 'Critical', "Pavement section P3: design traffic (MSA) under-computed", f"Design report states {wrong_msa} msa for P3; recomputing from stated CVPD, growth, VDF and LDF gives {p3['msa']:.1f} msa. Crust (DBM {wrong_dbm} mm) is therefore inadequate; {p3['DBM']} mm required.",
    "N = 365 x A x [((1+r)^n - 1)/r] x D x F (IRC:37)", "Recompute MSA and revise crust thickness.",
    [loc('DR', rf"P3.{{0,200}}?{wrong_msa}", "Table 6.2 pavement design traffic P3"),
     loc('DR', rf"P3\s+{E(fch(p3['ch0']))}\s+{E(fch(p3['ch1']))}\s+{wrong_msa}", "Table 6.3 crust composition P3 (adopted on under-computed MSA)")])

# ================================================================ B. CROSS-DOCUMENT CONSISTENCY (OV)
def chdelta(c, d): return c + d

for sid, d, sev in (('MJB-03', 90, 'Critical'), ('MNB-02', -60, 'Major'), ('MNB-09', 130, 'Major'), ('VUP-04', -45, 'Major'),
                    ('ROB-01', 70, 'Critical'), ('CV-037', 95, 'Major')):
    s = sid_(sid); w = s['ch'] + d
    OV[('TS', sid, 'ch')] = w
    add(XD, sev, f"{sid}: chainage differs between Technical Schedule and design/drawings", f"Schedule B lists {sid} at {fch(w)}; design report and drawings place it at {fch(s['ch'])}.",
        "Schedules must agree with DPR design chapters and drawings", "Reconcile chainage across all documents.",
        [loc('TS', rr(sid, fch(w)), f"Schedule B: {sid} at {fch(w)}"), loc('DR', rr(sid, fch(s['ch'])), f"Design report: {sid} at {fch(s['ch'])}"),
         loc('DW', rf"{sid}.{{0,60}}?{E(fch(s['ch']))}", f"Drawing: {sid} at {fch(s['ch'])}")])

for sid, sev in (('MJB-01', 'Critical'), ('MNB-05', 'Major'), ('MNB-11', 'Major'), ('MJB-05', 'Critical')):
    s = sid_(sid); n = s['nspan'] + 1
    ws = f"{n} x {s['span']:.1f}"; wl = n * s['span']
    OV[('TS', sid, 'spans')] = ws; OV[('TS', sid, 'length')] = wl
    add(XD, sev, f"{sid}: span arrangement / overall length differs", f"Schedule B: {ws} m = {wl:.1f} m; design report and GAD: {spans_str(s)} m = {s['length']:.1f} m.",
        "Structure data must be identical in schedules, design and drawings", "Reconcile span arrangement and length; check BOQ quantities.",
        [loc('TS', rr(sid, ws), f"Schedule B: {sid} {ws}"), loc('DR', rr(sid, spans_str(s)), f"Design report {sid} {spans_str(s)}")])
for sid, w in (('MNB-07', 11.0), ('MJB-02', 11.5)):
    s = sid_(sid); OV[('TS', sid, 'width')] = w
    add(XD, 'Major', f"{sid}: clear width differs (TS {w:.1f} m vs design 12.0 m)", f"Schedule B lists width {w:.1f} m; design report 12.00 m.",
        "Consistency across documents; width >= 12.0 m", "Correct schedule or design.",
        [loc('TS', rr(sid, f"{w:.1f}"), f"Schedule B {sid} width {w:.1f}"), loc('DR', rr(sid, '12.00'), f"Design report {sid} 12.00")])
OV[('TS', 'SUMMARY', 'ncv')] = 118
add(XD, 'Major', "Culvert count: Schedule B summary 118 vs 120 listed", "Schedule B summary states 118 culverts; the culvert list and BOQ contain 120.",
    "Totals must agree with item lists", "Correct summary or list.", [loc('TS', r"Culverts \(all types\)\s+118", "Schedule B summary table"), loc('TS', r"CV-120", "Schedule B culvert list (120 rows)")])
OV[('MR', 'SUMMARY', 'nmnb')] = 15
add(XD, 'Major', "Minor bridge count: Main Report 15 vs 14 in schedule/BOQ", "Main report executive summary states 15 minor bridges; the Schedule and BOQ contain 14.",
    "Totals must agree", "Correct the narrative.", [loc('MR', r"Minor bridges\s+15", "Main Report Table 1.1"), loc('TS', r"MNB-14", "Schedule B list ends at MNB-14")])
OV[('TS', 'SUMMARY', 'end')] = 168850
add(XD, 'Critical', "Project end chainage: Schedule A 168+850 vs Main Report 168+500", "Schedule A gives project length 48.850 km (168+850); main report, drawings and BOQ are for 168+500 (48.500 km).",
    "Project limits must agree across documents", "Correct Schedule A.", [loc('TS', r"168\+850", "Schedule A site description"), loc('MR', r"168\+500", "Main Report Table 1.1")])
la_true = round(sum(v['area'] for v in M['villages']), 2)
OV[('MR', 'SUMMARY', 'la')] = round(la_true + 6.57, 2)
add(XD, 'Major', "Total land to be acquired: Main Report vs Schedule A land schedule", f"Main report quotes {la_true + 6.57:.2f} ha; village-wise schedule totals {la_true:.2f} ha.",
    "Totals must equal sum of village-wise areas", "Reconcile totals and LA cost.", [loc('MR', rf"{la_true + 6.57:.2f}", "Main report LA total"), loc('TS', rf"{la_true:.2f}", "Schedule A total")])
p2 = M['pave'][1]
OV[('TS', 'P2', 'dbm')] = p2['DBM'] - 20
add(XD, 'Major', "Pavement P2: DBM thickness differs (TS vs DR)", f"Schedule B pavement composition shows DBM {p2['DBM'] - 20} mm for P2; design report {p2['DBM']} mm.",
    "Consistency; crust must match design", "Correct the schedule or re-design.", [loc('TS', rr('P2', str(p2['DBM'] - 20)), "Schedule B pavement table"), loc('DR', rr('P2', str(p2['DBM'])), "Design report Table 6.3")])
OV[('TS', 'DS', 'rolling')] = 100
add(XD, 'Major', "Design speed for rolling section: Schedule 100 km/h vs design 80 km/h", "Schedule D lists 100 km/h for 135+000-152+000 (rolling); design report adopts 80 km/h.",
    "Design speed per terrain class", "Correct the schedule.", [loc('TS', r"135\+000.{0,60}?152\+000.{0,60}?Rolling\s+100", "Schedule D design speed table"), loc('DR', r"135\+000.{0,60}?152\+000.{0,60}?Rolling\s+80", "Design report Table 1.2")])
OV[('TS', 'P2', 'start')] = 135500
add(XD, 'Major', "Pavement section P2 start: 135+500 (TS) vs 135+000 (DR)", "Schedule B starts pavement section P2 at 135+500; design report at 135+000, leaving 500 m with undefined crust.",
    "Chainage limits of pavement sections must be contiguous", "Correct the schedule.", [loc('TS', r"P2\s+135\+500", "Schedule B pavement table"), loc('DR', r"P2\s+135\+000", "Design report Table 6.3")])
OV[('MR', 'KM12', 'terr')] = 'Rolling'
add(XD, 'Minor', "Km 131+000-132+000 terrain: Main Report 'Rolling' vs 'Plain' elsewhere", "Kilometre inventory classifies the km as Rolling while design/schedules treat it as Plain.",
    "Terrain classification consistent", "Correct classification.", [loc('MR', r"131\+000\s+132\+000\s+Rolling", "Main Report km inventory"), loc('TS', r"131\+000\s+132\+000\s+Plain", "Schedule B km-wise table")])
t = sid_('TOLL-01'); OV[('TS', 'TOLL-01', 'ch')] = t['ch'] + 300
add(XD, 'Major', "Toll plaza chainage: Schedule vs drawings", f"Schedule C: {fch(t['ch'] + 300)}; drawings and BOQ: {fch(t['ch'])}.",
    "Consistency", "Reconcile chainage.", [loc('TS', rr('TOLL-01', fch(t['ch'] + 300)), "Schedule C"), loc('DW', rf"TOLL-01.{{0,80}}?{E(fch(t['ch']))}", "Toll plaza layout")])
for sid in ('MJB-04', 'MNB-12'):
    s = sid_(sid)
    for b in M['bh']:
        if b['sid'] == sid:
            b['depth'] = s['fdepth'] - 6
            b['layers'] = [l for l in b['layers'] if l[0] < b['depth']]
            b['layers'][-1] = (b['layers'][-1][0], b['depth'], b['layers'][-1][2], b['layers'][-1][3])
    add(XD, 'Major', f"{sid}: founding depth exceeds explored depth of boreholes", f"Design adopts {s['found']} to {s['fdepth']} m; boreholes explored only {s['fdepth'] - 6} m.",
        "Foundation design must be supported by investigation below founding level", "Carry out deeper investigation.",
        [loc('DR', rf"{sid}.{{0,450}}?Foundation depth \(m\) = {s['fdepth']}\b", f"Design report {sid}: founding depth {s['fdepth']} m"), loc('SI', rf"BH-{sid}-1.{{0,300}}?Depth of boring \(m\)\s*=\s*{s['fdepth'] - 6}", f"Borehole log {sid}")])
for sid in ('MJB-02', 'MNB-10'):
    s = sid_(sid); OV[('DR', sid, 'hfl')] = round(s['hfl'] + 0.85, 2)
    add(XD, 'Major', f"{sid}: HFL differs between hydrology and design report", f"Hydrology: {s['hfl']:.2f} m; design report {s['hfl'] + 0.85:.2f} m.",
        "Design HFL must equal hydrology HFL", "Reconcile HFL and re-check freeboard.",
        [loc('DR', rr(sid, f"{s['hfl'] + 0.85:.2f}"), f"Design report HFL {s['hfl'] + 0.85:.2f}"), loc('SI', rf"Hydrology sheet {sid}.{{0,600}}?HFL \(m\)\s*=\s*{s['hfl']:.2f}", f"Hydrology HFL {s['hfl']:.2f}")])
cvs = [x for x in M['structs'] if x['type'] == 'CV' and x['kind'] != 'Pipe']
for sid in ('CV-012', 'CV-066', 'CV-101'):
    s = sid_(sid)
    other = '2 x 3.0 x 3.0' if s['size'] != '2 x 3.0 x 3.0' else '1 x 4.0 x 3.0'
    OV[('TS', sid, 'size')] = other
    add(XD, 'Major', f"{sid}: culvert size differs between Schedule and design/BOQ", f"Schedule B: {other}; design report/BOQ: {s['size']}.",
        "Consistency", "Reconcile culvert size.", [loc('TS', rr(sid, other), f"Schedule B {sid}: {other}"), loc('DR', rr(sid, s['size']), f"Design report {sid}: {s['size']}")])
for jid, nt in (('JN-14', None), ('JN-51', None)):
    j = next(x for x in M['junctions'] if x['id'] == jid); w = 'X' if j['typ'] != 'X' else 'T'
    OV[('TS', jid, 'typ')] = w
    add(XD, 'Minor', f"{jid}: junction type differs (Schedule {w} vs drawing {j['typ']})", f"Schedule B lists type {w}; junction layout drawing shows {j['typ']}.",
        "Consistency", "Correct the schedule.", [loc('TS', rr(jid, fch(j['ch']), w), f"Schedule B {jid}"), loc('DW', rf"{jid}.{{0,80}}?TYPE {j['typ']}\b", f"Junction drawing {jid}")])
s = sid_('VUP-05'); OV[('TS', 'VUP-05', 'clear')] = round(s['clear'] + 0.3, 2)
add(XD, 'Minor', "VUP-05: vertical clearance differs between Schedule and design", f"Schedule: {s['clear'] + 0.3:.2f} m; design: {s['clear']:.2f} m.", "Consistency", "Reconcile.",
    [loc('TS', rr('VUP-05', f"{s['clear'] + 0.3:.2f}"), "Schedule B"), loc('DR', rr('VUP-05', f"{s['clear']:.2f}"), "Design report")])
for sid in ('MNB-04', 'MJB-02', 'MNB-13'):
    s = sid_(sid); wn = s['nspan'] + 1
    OV[('DW', sid, 'spans')] = f"{wn} x {s['span']:.1f}"
    add(XD, 'Major', f"{sid}: GAD span arrangement differs from design report", f"GAD annotation: {wn} x {s['span']:.1f} m; design report: {spans_str(s)} m.", "Drawings must agree with design", "Correct the GAD / design.",
        [loc('DW', rf"{sid}.{{0,200}}?SPANS {wn} x {s['span']:.1f}", f"GAD {sid}"), loc('DR', rr(sid, spans_str(s)), f"Design report {sid}")])
for cid in ('HC-12', 'HC-22', 'HC-33'):
    c = curve(cid); OV[('DW', cid, 'R')] = c['R'] + 50
    add(XD, 'Major', f"{cid}: radius on plan sheet differs from curve schedule", f"Plan-profile sheet shows R = {c['R'] + 50} m; curve schedule: {c['R']} m.", "Drawings must agree with design", "Correct drawing.",
        [loc('DW', rf"{cid}\s+R={c['R'] + 50}\b", f"Plan sheet R={c['R'] + 50}"), loc('DR', rf"{cid}\s+\S+\s+\S+\s+{c['R']}\b", f"Curve schedule R={c['R']}")])
for vid in ('VIP-020', 'VIP-052'):
    v = vip(vid); OV[('DW', vid, 'z')] = round(v['z'] + 0.45, 3)
    add(XD, 'Major', f"{vid}: FRL at VIP differs between profile drawing and design report", f"Profile sheet FRL {v['z'] + 0.45:.3f} m; design report {v['z']:.3f} m.", "Drawings must agree with design", "Reconcile FRL; re-check earthwork.",
        [loc('DW', rf"{vid}.{{0,120}}?FRL {v['z'] + 0.45:.3f}", f"Profile sheet {vid}"), loc('DR', rf"{vid}\s+{E(fch(v['ch']))}\s+{v['z']:.3f}", f"Design report VIP table {vid}")])

# ================================================================ C. COMPLETENESS
for sid, sev in (('MNB-06', 'Major'), ('ROB-02', 'Critical')):
    M['bh'] = [b for b in M['bh'] if b['sid'] != sid]
    add(CP, sev, f"{sid}: borehole log not provided", f"Boring plan / index lists boreholes for {sid} but no log is included in Volume IV.", "Geotechnical data required for every structure foundation", "Furnish borehole logs.",
        [loc('SI', rf"{sid}\s+\S+.{{0,80}}?Not provided", f"Borehole index row {sid}")])
M['gad_missing'] = ['MNB-10']
add(CP, 'Major', "MNB-10: GAD not included in drawing set", "Schedule and design report include MNB-10 but the drawing index has no GAD for it.", "GAD required for every structure", "Furnish GAD.",
    [loc('TS', r"MNB-10", "Schedule B"), loc('DW', r"MNB-10.{0,80}?Not provided", "Drawing index entry")])
M['hyd_missing'] = ['MNB-04']
add(CP, 'Major', "MNB-04: hydrology / waterway calculation missing", "No hydrology sheet for MNB-04 in Volume IV although the design report relies on it.", "Hydraulic design must be supported by calculations", "Furnish hydrology sheet.",
    [loc('SI', r"MNB-04\s+.{0,60}?Not provided", "Hydrology index row")])
M['boq'] = [r for r in M['boq'] if r['ref'] not in ('LVUP-02', 'PUP-03')]
for sid, sev in (('LVUP-02', 'Critical'), ('PUP-03', 'Major')):
    add(CP, sev, f"{sid}: structure missing from BOQ", f"{sid} is in Schedule B and drawings but there are no BOQ items; cost omitted.", "All scheduled structures must be costed", "Add BOQ items and revise estimate.",
        [loc('TS', rr(sid, 'x') if False else rf"{sid}\b", f"Schedule B lists {sid}"), loc('BQ', rf"{sid}\s+\S+\s+\S+\s+No BOQ items", f"BOQ cross-check lists {sid} without items")])
M['dr_cv_skip'] = ['CV-088']
add(CP, 'Major', "CV-088: not included in culvert design table", "CV-088 appears in Schedule B and BOQ but is absent from Table 9.1 of the design report.", "Design for every culvert", "Add design.",
    [loc('TS', r"CV-088", "Schedule B"), loc('DR', r"CV-089", "Table 9.1 jumps from CV-087 to CV-089 (CV-088 absent)")])
miss_soil = min(M['soil'], key=lambda s: abs(s['ch'] - 147250))
M['soil_missing'] = miss_soil['id']
M['soil'] = [x for x in M['soil'] if x['id'] != miss_soil['id']]
add(CP, 'Minor', f"Subgrade sample at {fch(miss_soil['ch'])} missing", f"Sampling plan requires a sample every 500 m; {miss_soil['id']} at {fch(miss_soil['ch'])} has no test data.", "Complete subgrade investigation", "Furnish test sheet.",
    [loc('SI', rf"{miss_soil['id']}\s+{E(fch(miss_soil['ch']))}.{{0,40}}?Not tested", "Soil sample index")])
M['tc_missing'] = ('TC-04', 7)
add(CP, 'Minor', "TC-04: 7-day count incomplete (day 7 missing)", "Traffic survey plan requires 7 days at each station; Day-7 sheet for TC-04 is absent.", "Complete 7-day volume count", "Furnish day-7 data.",
    [loc('SI', r"TC-04\s+Day 7\s+Not available", "Traffic survey index")])
OV[('BQ', 'utility', 'missing')] = True
add(CP, 'Major', "Utility shifting cost not included in cost estimate", "Abstract of cost carries 'To be furnished' for utility shifting although Vol VII lists 720 utilities with costs.", "Complete cost estimate", "Include utility shifting estimate.",
    [loc('BQ', r"Utility shifting.{0,80}?To be furnished", "Abstract of cost"), loc('ES', r"Total estimated utility shifting cost", "Vol VII utility cost")])
OV[('ES', 'forest', 'tbd')] = True
add(CP, 'Major', "Forest / environmental clearance status not stated", "Vol VII clearance status table shows 'TBD'.", "Statutory clearance status required in DPR", "Furnish status.",
    [loc('ES', r"Forest clearance.{0,80}?TBD", "Vol VII clearance table")])
OV[('SI', 'BA-17', 'blank')] = True
add(CP, 'Minor', "Material source BA-17: test results blank", "BA-17 row has no test results.", "Complete material survey", "Furnish results.",
    [loc('SI', r"BA-17.{0,160}?--\s+--", "Material source table")])
M['lap_missing'] = ['V-37']
v37 = next(v for v in M['villages'] if v['id'] == 'V-37')
add(CP, 'Major', f"Land plan for village {v37['name']} (V-37) missing", "Schedule A lists V-37 but no land plan sheet is provided.", "Land plan for each village", "Furnish LAP sheet.",
    [loc('DW', rf"V-37.{{0,100}}?Not provided", "Drawing index entry")])
OV[('MR', 'approval', 'blank')] = True
add(AD, 'Advisory', "Approval / certification page unsigned", "Main report approval block has blank 'Checked by' and 'Approved by' fields.", "Documents should be certified", "Complete certification.",
    [loc('MR', r"Checked by\s*:\s*_{5,}", "Main Report page iii")])

# ================================================================ D. BOQ / COST
rows = M['boq']
def pick(code, ref=None, n=0):
    c = [r for r in rows if r['code'] == code and (ref is None or r['ref'] == ref)]
    return c[n]

# model-level changes first (duplicates / unit / rate / qty)
def dup(code, ref, n=0):
    r = pick(code, ref, n); i = rows.index(r)
    d = dict(r); d['rid'] = r['rid'] + 'D'; d['dup_of'] = r['rid']; rows.insert(i + 1, d); return r

for code, ref in (('RW-302', 'Road'), ('ST-704', 'VUP-02'), ('ST-703', 'CV-050')):
    r = dup(code, ref)
    add(BQ_, 'Major', f"Duplicate BOQ item {code} ({ref})", f"Item {code} for {ref} appears twice with identical quantity ({r['qty']:,.2f} {r['unit']}); amount Rs {inr(r['amt'])} double-counted.", "No duplicate pay items", "Delete duplicate.",
        [loc('BQ', rf"{r['rid']}\s+{code}\b", f"BOQ row {r['rid']}"), loc('BQ', rf"{r['rid']}D\s+{code}\b", f"BOQ duplicate row {r['rid']}D")])
for code, ref in (('RW-303', 'Road'), ('ST-713', 'MJB-04')):
    r = pick(code, ref); r['unit'] = 'cum' if r['ra_unit'] == 'sqm' else 'sqm'
    add(BQ_, 'Major', f"Unit mismatch BOQ vs rate analysis: {code} ({ref})", f"BOQ unit '{r['unit']}' vs rate analysis unit '{r['ra_unit']}'.", "Units must match rate analysis", "Correct unit / quantity.",
        [loc('BQ', rf"{r['rid']}\s+{code}\b.{{0,200}}?{r['unit']}\b", f"BOQ row {r['rid']} unit {r['unit']}"), loc('BQ', rf"Rate analysis {code}.{{0,200}}?Unit : {r['ra_unit']}", f"Rate analysis {code}")])
for code, ref, f in (('RW-401', 'Road', 1.06), ('ST-705', 'MJB-03', 0.95), ('RW-502', 'Road', 0.96)):
    r = pick(code, ref); r['rate'] = round(r['ra_rate'] * f); r['amt'] = round(r['qty'] * r['rate'])
    add(BQ_, 'Major', f"Rate mismatch BOQ vs rate analysis: {code} ({ref})", f"BOQ rate Rs {inr(r['rate'])} vs analysed rate Rs {inr(r['ra_rate'])}.", "BOQ rates must equal analysed rates", "Correct rate.",
        [loc('BQ', rf"{r['rid']}\s+{code}\b.{{0,250}}?{inr(r['rate'])}", f"BOQ row {r['rid']}"), loc('BQ', rf"Rate analysis {code}.{{0,1500}}?Rate per unit \(Rs\)\s*:\s*{inr(r['ra_rate'])}", f"Rate analysis {code}")])
M['takeoff_true'] = {}
for code, f in (('RW-202', 1.12), ('RW-402', 1.08), ('RW-503', 0.93)):
    r = pick(code, 'Road'); M['takeoff_true'][code] = r['qty']
    r['qty'] = round(r['qty'] * f, 2); r['amt'] = round(r['qty'] * r['rate'])
    add(BQ_, 'Major', f"BOQ quantity differs from take-off: {code}", f"BOQ qty {r['qty']:,.2f} {r['unit']} vs km-wise take-off total {M['takeoff_true'][code]:,.2f}.", "BOQ must equal measured quantities", "Reconcile.",
        [loc('BQ', rf"{r['rid']}\s+{code}\b.{{0,200}}?{r['qty']:,.2f}", f"BOQ row {r['rid']}"), loc('BQ', rf"Km-wise take-off summary.{{0,3000}}?{code}.{{0,60}}?{M['takeoff_true'][code]:,.2f}", f"Take-off total {code}")])
# render-time overrides (arithmetic / subtotal / abstract)
big = [r for r in rows if r['amt'] > 600000 and r['dup_of'] is None and r['chap'] in ('CH-2', 'CH-3', 'CH-4', 'CH-6', 'CH-7', 'CH-8', 'CH-9')]
for k, r in enumerate(big[8::len(big) // 8][:8]):
    w = r['amt'] + [150000, -230000, 87500, 420000, -64000, 310000, 55000, -180000][k]
    OV[('BQ', r['rid'], 'amt')] = w
    add(BQ_, 'Critical' if abs(w - r['amt']) > 300000 else 'Major', f"Arithmetic error: amount != qty x rate ({r['rid']}, {r['code']})",
        f"{r['qty']:,.2f} x {inr(r['rate'])} = {inr(r['amt'])}, but BOQ shows {inr(w)}.", "Amount = quantity x rate", "Correct the amount.",
        [loc('BQ', rf"{r['rid']}\s+{r['code']}\b.{{0,250}}?{inr(w)}", f"BOQ row {r['rid']} amount {inr(w)}")])
tot = {c: sum(r['amt'] for r in rows if r['chap'] == c) for c in CHAP_NAMES}
for ch, dlt, sev in (('CH-3', 463250, 'Major'), ('CH-6', -1287400, 'Major'), ('CH-8', 4921000, 'Critical')):
    OV[('BQ', ch, 'sub')] = tot[ch] + dlt
    add(BQ_, sev, f"Chapter subtotal {ch} does not equal sum of items", f"Printed subtotal {inr(tot[ch] + dlt)}; sum of items {inr(tot[ch])} (diff {inr(dlt)}).", "Subtotals must be arithmetically correct", "Correct subtotal.",
        [loc('BQ', rf"Sub-total {ch}\b.{{0,120}}?{inr(tot[ch] + dlt)}", f"Subtotal {ch}")])
civil = sum(r['amt'] for r in rows)
OV[('BQ', 'abstract', 'civil')] = civil + 2370000
add(BQ_, 'Critical', "Abstract of cost: civil cost differs from sum of chapter totals", f"Abstract shows {inr(civil + 2370000)}; chapters sum to {inr(civil)}.", "Abstract must equal chapter totals", "Correct abstract.",
    [loc('BQ', rf"A\. Civil construction cost.{{0,100}}?{inr(civil + 2370000)}", "Abstract of cost line A")])
OV[('BQ', 'contingency', 'amt')] = round((civil + 2370000) * 0.02)
add(BQ_, 'Major', "Contingency stated as 3% but computed at 2%", "Abstract line B states 3.0% but the amount equals 2.0% of civil cost.", "Percentage lines must be computed correctly", "Correct amount.",
    [loc('BQ', r"B\. Contingency @ 3\.0%", "Abstract of cost line B")])
OV[('BQ', 'escalation', 'amt')] = round(civil * 0.05 * 0.5)
add(BQ_, 'Minor', "Escalation computed for 6 months instead of stated 12 months", "Line shows escalation @5% p.a. for 1 year but amount equals half-year escalation.", "Computation consistent with stated basis", "Correct amount.",
    [loc('BQ', r"Escalation @ 5\.0% p\.a\. for 1\.0 year", "Abstract of cost")])
OV[('MR', 'cost_per_km', 'v')] = True
OV[('MR', 'tpc', 'v')] = True
add(BQ_, 'Critical', "Total project cost: Main Report differs from Abstract of Cost", "Main report Table 1.1 TPC does not equal the total in Volume V.", "Consistency", "Reconcile.",
    [loc('MR', r"Total project cost \(Rs crore\)", "Main Report Table 1.1"), loc('BQ', r"TOTAL PROJECT COST", "Abstract of Cost")])
add(BQ_, 'Minor', "Cost per km misstated in Main Report", "Cost per km in the Main Report is not TPC / length.", "Derived figures must be consistent", "Correct.",
    [loc('MR', r"Cost per km \(Rs crore\)", "Main Report Table 1.1")])

# ================================================================ E. ADVISORY
add(AD, 'Advisory', "Superseded code edition cited (IRC:37-2012)", "Main report cites IRC:37-2012 for flexible pavement design; the 2018 edition supersedes it.", "Cite current editions", "Update references.",
    [loc('MR', r"IRC:37-2012", "Main Report Ch.6")])
add(AD, 'Advisory', "Superseded code edition cited (IRC:SP:84-2009)", "Schedule D cites IRC:SP:84-2009; later revision applies.", "Cite current editions", "Update references.",
    [loc('TS', r"IRC:SP:84-2009", "Schedule D")])
add(AD, 'Advisory', "Submission date precedes survey dates", "Report dated 14-Jun-2026 but investigations were done Aug-Oct 2026.", "Dates must be consistent", "Correct dates.",
    [loc('MR', r"14-Jun-2026", "Main Report cover")])
OV[('SI', 'proj', 'name')] = 'NH-48F'
add(AD, 'Minor', "Project / highway number inconsistent (NH-48F vs NH-48E)", "Volume IV cover shows NH-48F; other volumes NH-48E.", "Project identity consistent", "Correct.",
    [loc('SI', r"NH-48F", "Vol IV cover"), loc('MR', r"NH-48E", "Vol I cover")])

with open(WORK_DIR / 'model2.pkl', 'wb') as _f:
    pickle.dump((M, OV, D), _f)
from collections import Counter
print(len(D), Counter(d['sev'] for d in D), Counter(d['cat'] for d in D))
print('boq rows', len(M['boq']), 'civil', civil / 1e7)
