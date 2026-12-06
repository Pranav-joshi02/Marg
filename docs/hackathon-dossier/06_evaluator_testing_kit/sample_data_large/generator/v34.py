from common import *

CURVES, VIPS, PV, TC_ = M['curves'], M['vips'], M['pave'], M['traffic']
CNT = {}
for _s in STR: CNT[_s['type']] = CNT.get(_s['type'], 0) + 1


def ts(s_, f, true):
    return g('TS', s_['id'], f, true)


# ======================================================================= VOLUME III
def vol3():
    s = cover('III', 'TECHNICAL SCHEDULES', 'Schedule A (Site) - Schedule B (Development of the Project Highway) - Schedule C (Facilities) - Schedule D (Specifications and Standards) - Schedule E (Maintenance)')
    s += toc()
    end = g('TS', 'SUMMARY', 'end', END)
    # ---------------- Schedule A
    s += H1('SCHEDULE A: THE SITE')
    s.append(P("The site of the project comprises the existing national highway and the additional land required for four-laning, as described below. The land is to be made available "
               "to the contractor in accordance with the contract terms."))
    s.append(CAPT('A-1: Description of the project highway'))
    s.append(tbl([['Item', 'Particulars'], ['Project highway', 'NH-48E (fictitious)'], ['Project start chainage', fch(START)], ['Project end chainage', fch(end)],
                  ['Project length (km)', f"{(end - START) / 1000:.3f}"], ['Right of way (standard)', '60 m'], ['Number of villages affected', str(len(M['villages']))],
                  ['Number of plots', str(len(M['plots']))]], [70, 110], fs=8.5))
    s.append(CAPT('A-2: Village-wise land to be acquired'))
    rows = [['Village ID', 'Village', 'From Ch', 'To Ch', 'Plots', 'Area (ha)']]
    for v in M['villages']:
        rows.append([v['id'], v['name'], fch(v['ch0']), fch(v['ch1']), str(v['plots']), f"{v['area']:.4f}"])
    rows.append(['Total', '', '', '', str(sum(v['plots'] for v in M['villages'])), f"{CA['la_ha']:.2f}"])
    s.append(tbl(rows, [25, 50, 30, 30, 20, 25], fs=7.2, right=(4, 5)))

    # ---------------- Schedule B
    s += H1('SCHEDULE B: DEVELOPMENT OF THE PROJECT HIGHWAY')
    s.append(P("The project highway shall be developed as a four-lane divided carriageway with paved shoulders as per the typical cross-sections, with the structures and facilities listed below."))
    s.append(CAPT('B-1: Summary of structures and facilities'))
    ncv = g('TS', 'SUMMARY', 'ncv', CNT['CV'])
    s.append(tbl([['Description', 'Number'], ['Major bridges', str(CNT['MJB'])], ['Minor bridges', str(CNT['MNB'])], ['Culverts (all types)', str(ncv)], ['Vehicular underpasses', str(CNT['VUP'])],
                  ['Light vehicle underpasses', str(CNT['LVUP'])], ['Pedestrian underpasses', str(CNT['PUP'])], ['Road over rail bridges', str(CNT['ROB'])], ['Flyovers', str(CNT['FLY'])],
                  ['Toll plaza', str(CNT['TOLL'])], ['At-grade junctions', str(len(M['junctions']))]], [90, 40], fs=8.5))
    s.append(CAPT('B-2: Schedule of bridges, grade separators, underpasses and toll plaza'))
    rows = [['ID', 'Type', 'Chainage', 'Spans (m)', 'Length (m)', 'Width (m)', 'Clear (m)']]
    for b in NONCV:
        rows.append([b['id'], b['type'], fch(ts(b, 'ch', b['ch'])), str(ts(b, 'spans', spans_str(b))), f"{ts(b, 'length', b['length']):.1f}",
                     f"{ts(b, 'width', b['width']):.1f}", clr_str(b, 'TS')])
    s.append(tbl(rows, [22, 16, 26, 32, 26, 24, 22], fs=7.2))
    s.append(CAPT('B-3: Schedule of culverts'))
    rows = [['ID', 'Chainage', 'Type', 'Size (m)', 'Barrel length (m)']]
    for c in CVS:
        rows.append([c['id'], fch(ts(c, 'ch', c['ch'])), c['kind'], ts(c, 'size', c['size']), f"{c['barrel']:.1f}"])
    s.append(tbl(rows, [22, 28, 22, 60, 30], fs=7.2))
    s.append(CAPT('B-4: Schedule of at-grade junctions'))
    rows = [['ID', 'Chainage', 'Side', 'Type', 'Category', 'Connecting road', 'Treatment']]
    for j in M['junctions']:
        rows.append([j['id'], fch(j['ch']), j['side'], g('TS', j['id'], 'typ', j['typ']), j['cat'], j['road'][:26], j['treat'][:30]])
    s.append(tbl(rows, [16, 22, 14, 12, 18, 48, 50], fs=7))
    s.append(CAPT('B-5: Typical cross-sections'))
    s.append(tbl([['TCS', 'Description', 'Carriageway (m)', 'Paved shldr (m)', 'Median (m)', 'Earthen shldr (m)', 'ROW (m)']] +
                 [[t['id'], t['desc'][:42], f"{t['cw']:.1f}", f"{t['ps']:.1f}", f"{t['med']:.1f}", f"{t['es']:.1f}", f"{t['row']:.1f}"] for t in M['tcs']],
                 [15, 64, 18, 18, 15, 18, 14], fs=7))
    s.append(CAPT('B-6: Pavement composition'))
    rows = [['Section', 'From', 'To', 'BC (mm)', 'DBM (mm)', 'WMM (mm)', 'GSB (mm)', 'Total (mm)']]
    for p in PV:
        dbm = g('TS', p['id'], 'dbm', p['DBM'])
        st_ = g('TS', p['id'], 'start', p['ch0'])
        rows.append([p['id'], fch(st_), fch(p['ch1']), p['BC'], dbm, p['WMM'], p['GSB'], p['BC'] + dbm + p['WMM'] + p['GSB']])
    s.append(tbl(rows, [18, 24, 24, 22, 22, 22, 22, 22], fs=7.5))

    s += H1('SCHEDULE B-ANNEX 1: KILOMETRE-WISE TECHNICAL SCHEDULE')
    s.append(P("This annexure specifies kilometre-by-kilometre technical requirements from Km 120+000 to Km 168+500, linking terrain class, design speed, Typical Cross-Section (TCS), "
               "pavement composition, earthwork quantities, horizontal curves, junctions, drainage, crash barriers, and cross-drainage structures. Where local site variations arise, "
               "the provisions of Schedule B tables B-1 through B-6 and approved Volume VI drawings shall govern."))
    s.append(CAPT('Annex 1 Summary: Corridor stretch-wise design parameters'))
    s.append(tbl([['Stretch', 'Terrain', 'Speed (km/h)', 'Km Count', 'Total Fill (cum)', 'Total Cut (cum)', 'Primary TCS']] +
                 [[f"{fch(a)}–{fch(b)}", t, str(v),
                   str(sum(1 for k in M['km'] if a <= k['ch0'] < b)),
                   f"{sum(k['fill'] for k in M['km'] if a <= k['ch0'] < b):,.0f}",
                   f"{sum(k['cut'] for k in M['km'] if a <= k['ch0'] < b):,.0f}",
                   'TCS-3 (Hill)' if t == 'Hilly' else 'TCS-1 / TCS-2']
                  for a, b, t, v in SECT],
                 [30, 22, 22, 18, 28, 28, 32], fs=7.8, right=(3, 4, 5)))
    for k in M['km']:
        cs = [c for c in CURVES if k['ch0'] <= c['PI'] < k['ch1']]
        ss = [x for x in STR if k['ch0'] <= x['ch'] < k['ch1']]
        js = [j for j in M['junctions'] if k['ch0'] <= j['ch'] < k['ch1']]
        p = next(q for q in PV if q['id'] == k['pave'])
        s += sheet(f"Kilometre {k['i']}: Km {fch(k['ch0'])} to {fch(k['ch1'])}")
        s.append(tbl([['From', 'To', 'Terrain', 'Design speed (km/h)']] + [[fch(k['ch0']), fch(k['ch1']), k['terr'], str(k['V'])]], [35, 35, 40, 45], fs=8.5, zebra=False))
        s.append(SP(6))
        s.append(tbl([['Component', 'Specification'], ['Typical cross-section', k['tcs']], ['Pavement section', f"{k['pave']} (BC {p['BC']} / DBM {p['DBM']} / WMM {p['WMM']} / GSB {p['GSB']} mm)"],
                      ['Formation width (m)', f"{B_FORM:.1f}"], ['Earthwork (cum)', f"fill {k['fill']:,.0f} / cut {k['cut']:,.0f}"],
                      ['Curves', ', '.join(c['id'] for c in cs) or 'None'], ['Junctions', ', '.join(j['id'] for j in js) or 'None'],
                      ['Drainage', 'RCC lined drains both sides in built-up and cutting; unlined elsewhere'], ['Crash barrier', 'Embankment > 3 m and at structures'],
                      ['Road marking', 'Thermoplastic, edge and centre line']], [50, 130], fs=8))
        s.append(SP(6))
        rows = [['ID', 'Type', 'Chainage', 'Description']] + [[x['id'], x['type'], fch(ts(x, 'ch', x['ch'])), (x.get('size') or spans_str(x))[:40]] for x in ss]
        s.append(CAPT('Structures in this kilometre'))
        s.append(tbl(rows, [25, 20, 30, 80], fs=7.5))

    s += H1('SCHEDULE B-ANNEX 2: STRUCTURE DATA SHEETS')
    s.append(P("Individual structure data sheets follow for every major bridge, minor bridge, road over bridge, flyover, vehicular underpass, light vehicle underpass, and pedestrian underpass "
               "(excluding culverts, which are covered in Annex 3). Each sheet specifies chainage, span arrangement, overall length, carriageway clear width, vertical clearance, foundation type, "
               "superstructure system, skew angle, and crossing feature."))
    s.append(CAPT('Annex 2 Index: Non-culvert structure categories'))
    s.append(tbl([['Code', 'Structure Category', 'Count', 'Total Length (m)', 'Standard Width (m)', 'Governing Codes']] +
                 [[t, TYPE_NAME[t], str(sum(1 for b in NONCV if b['type'] == t)),
                   f"{sum(b['length'] for b in NONCV if b['type'] == t):,.1f}",
                   '2 x 12.0 m' if t != 'TOLL' else '8-Lane Plaza', 'IRC:5, IRC:6, IRC:112, IRC:78']
                  for t in ('MJB', 'MNB', 'ROB', 'FLY', 'VUP', 'LVUP', 'PUP', 'TOLL')],
                 [16, 46, 16, 28, 30, 44], fs=7.8, right=(2, 3)))
    for b in NONCV:
        if b['type'] == 'TOLL': continue
        s += sheet(f"Data sheet: {b['id']} ({TYPE_NAME[b['type']]})")
        s.append(tbl([['Parameter', 'Value'], ['Chainage', fch(ts(b, 'ch', b['ch']))], ['Span arrangement (m)', str(ts(b, 'spans', spans_str(b)))], ['Overall length (m)', f"{ts(b, 'length', b['length']):.1f}"],
                      ['Clear width per carriageway (m)', f"{ts(b, 'width', b['width']):.2f}"], ['Vertical clearance (m)', clr_str(b, 'TS')], ['Foundation', b['found']],
                      ['Superstructure', b['super_']], ['Skew (deg)', str(b['skew'])], ['Crossing', b['name']]], [70, 110], fs=8.5))
        s.append(SP(8))
        s.append(P("Works shall be executed in accordance with the drawings in Volume VI and the MoRTH Specifications. Any variation requires the approval of the Independent Engineer."))


    s += H1('SCHEDULE B-ANNEX 3: CULVERT DATA SHEETS')
    s.append(P("Individual culvert data sheets are provided below (two culverts per sheet) for all cross-drainage culverts listed in Schedule B-3. All box and slab culverts shall be constructed "
               "in RCC M25 with minimum 300 mm cushion/wearing surface and apron/curtain wall scour protection per IRC:SP:13; pipe culverts shall use NP4 heavy-duty RCC pipes over granular bedding."))
    _cv_by_kind = {}
    for _c in CVS:
        _cv_by_kind.setdefault(_c['kind'], []).append(_c)
    s.append(CAPT('Annex 3 Summary: Culverts by structural type'))
    s.append(tbl([['Culvert Type', 'Count', 'Cells / Rows Range', 'Barrel Length Range (m)', 'Foundation / Bedding']] +
                 [[k, str(len(v)), f"{min(x['cells'] for x in v)}–{max(x['cells'] for x in v)}",
                   f"{min(x['barrel'] for x in v):.1f}–{max(x['barrel'] for x in v):.1f}",
                   'Granular cradle bedding (MoRTH 2500)' if k == 'Pipe' else 'RCC raft / PCC M15 levelling course']
                  for k, v in sorted(_cv_by_kind.items())],
                 [28, 18, 30, 40, 64], fs=7.8, right=(1,)))
    for i in range(0, len(CVS), 2):
        pair = CVS[i:i + 2]
        s += sheet(f"Culvert data sheets: {' and '.join(c['id'] for c in pair)}")
        for c in pair:
            s.append(CAPT(f"Data sheet: {c['id']}"))
            s.append(tbl([['Parameter', 'Value'], ['Chainage', fch(ts(c, 'ch', c['ch']))], ['Type', c['kind']], ['Size (m)', ts(c, 'size', c['size'])], ['Barrel length (m)', f"{c['barrel']:.1f}"],
                          ['Skew (deg)', str(c['skew'])], ['Foundation', 'Raft / open as per design']], [70, 110], fs=8))
            s.append(SP(10))
    # ---------------- Schedule C
    s += H1('SCHEDULE C: PROJECT FACILITIES')
    s.append(P("The following project facilities shall be provided and maintained by the contractor."))
    tp = sid_ = next(b for b in STR if b['type'] == 'TOLL')
    s.append(CAPT('C-1: Toll plaza'))
    s.append(tbl([['ID', 'Type', 'Chainage', 'Lanes'], [tp['id'], 'Toll plaza', fch(ts(tp, 'ch', tp['ch'])), '8']], [25, 50, 35, 25], fs=8.5, zebra=False))
    rr_ = random.Random(77)
    bb = sorted(rr_.sample(range(START + 800, END - 800, 100), 22))
    s.append(CAPT('C-2: Bus bays with shelters'))
    s.append(tbl([['Bay', 'Chainage', 'Side']] + [[f"BB-{i + 1:02d}", fch(c), 'LHS' if i % 2 == 0 else 'RHS'] for i, c in enumerate(bb)], [25, 35, 25], fs=8))
    s.append(CAPT('C-3: Truck lay-bys'))
    s.append(tbl([['Lay-by', 'Chainage', 'Side']] + [[f"TL-{i + 1:02d}", fch(c), 'LHS' if i % 2 == 0 else 'RHS'] for i, c in enumerate(sorted(rr_.sample(range(START + 3000, END - 3000, 500), 4)))], [25, 35, 25], fs=8))
    s.append(CAPT('C-4: Street lighting locations'))
    s.append(tbl([['Location', 'Chainage', 'Poles']] + [[j['id'], fch(j['ch']), '4'] for j in M['junctions'] if j['cat'] == 'Major'], [25, 35, 25], fs=8))
    s.append(P("Other facilities: traffic aid post, ambulance, crane, route patrol vehicles and a highway management centre shall be provided as per Schedule-C of the concession terms."))

    # ---------------- Schedule D
    s += H1('SCHEDULE D: SPECIFICATIONS AND STANDARDS')
    s.append(P("The project highway shall conform to the standards listed below. Where a standard is amended, the amended version shall apply unless otherwise stated."))
    s.append(CAPT('D-1: Applicable standards'))
    std = [['Geometric design', 'IRC:SP:84-2009; IRC:73'], ['Pavement design', 'IRC:37'], ['Bridges - loads', 'IRC:6'], ['Bridges - concrete', 'IRC:112'], ['Foundations', 'IRC:78'],
           ['Culverts', 'IRC:SP:13'], ['Road furniture', 'IRC:67, IRC:35'], ['Works', 'MoRTH Specifications for Road and Bridge Works']]
    s.append(tbl([['Subject', 'Standard']] + std, [60, 120], fs=8.5))
    s.append(CAPT('D-2: Design speed'))
    rows = [['From', 'To', 'Terrain', 'Design speed (km/h)']]
    for a, b, t, v in SECT:
        vv = g('TS', 'DS', 'rolling', v) if t == 'Rolling' else v
        rows.append([fch(a), fch(b), t, str(vv)])
    s.append(tbl(rows, [35, 35, 40, 40], fs=8.5))
    s.append(CAPT('D-3: Principal specifications'))
    sp_ = [(c, f"MoRTH clause {c}") for c in ('200 Site clearance', '300 Earthwork', '400 Granular courses', '500 Bituminous courses', '800 Traffic signs and markings', '1200 Piling',
                                              '1500 Formwork', '1600 Steel reinforcement', '1700 Structural concrete', '1800 Prestressing', '2000 Bearings', '2500 Culverts')]
    s.append(tbl([['Item', 'Reference']] + [list(x) for x in sp_], [70, 80], fs=8.5))
    for t_ in ["Materials shall be tested at the frequency prescribed in the MoRTH Specifications and the quality assurance manual.",
               "Compaction of embankment and subgrade shall be not less than 97 per cent of maximum dry density as per IS:2720 (Part 8).",
               "Bituminous mixes shall be designed by the Marshall method and the job mix formula approved before production."]:
        s.append(P(t_))

    # ---------------- Schedule E
    s += H1('SCHEDULE E: MAINTENANCE REQUIREMENTS')
    s.append(tbl([['Parameter', 'Threshold', 'Rectification period'], ['Roughness (IRI)', '<= 3.5 m/km', '30 days'], ['Rutting', '<= 5 mm', '30 days'], ['Cracking', '<= 5 % area', '15 days'],
                  ['Pothole', 'None', '24 hours'], ['Shoulder drop', '<= 25 mm', '15 days'], ['Road marking retro-reflectivity', '>= 100 mcd/lux/m2', '30 days'],
                  ['Signs', 'Legible, no damage', '7 days']], [70, 50, 50], fs=8.5))
    s.append(P("Routine and periodic maintenance shall be carried out in accordance with the maintenance manual; renewal coat shall be applied at intervals not exceeding the thresholds above."))
    build(str(WORK_DIR / 'out' / 'vol3.pdf'), 'III', 'Technical Schedules', s)


# ======================================================================= VOLUME IV
def vol4():
    s = cover('IV', 'SURVEY AND INVESTIGATION REPORTS', 'Traffic - Topography - Soils - Geotechnical - Hydrology - Materials - Pavement condition')
    s += toc()
    rr_ = random.Random(4242)
    # ---------------- Traffic
    s += H1('PART 1: TRAFFIC SURVEYS')
    s.append(P("Classified directional volume counts were conducted over seven days at six stations. Vehicles were classified into ten categories. Hourly counts are given for each station and day."))
    s.append(CAPT('Index of traffic count sheets'))
    rows = [['Station', 'Survey day', 'Status']]
    miss = M['tc_missing']
    for t in TC_:
        for d in range(7):
            rows.append([t['id'], f"Day {d + 1}", 'Not available' if (t['id'], d + 1) == miss else 'Available'])
    s.append(tbl(rows, [35, 35, 40], fs=7.5))
    for t in TC_:
        for d in range(7):
            if (t['id'], d + 1) == miss: continue
            s += sheet(f"Classified volume count - {t['id']} (Ch {fch(t['ch'])}) - Day {d + 1}")
            rows = [['Hour'] + ['Car', '2W', '3W', 'LCV', 'Bus', '2AT', '3AT', 'MAV', 'Trac', 'Cyc'] + ['Total']]
            for h in range(24):
                r = t['days'][d][h]
                rows.append([f"{h:02d}:00-{h + 1:02d}:00"] + [str(x) for x in r] + [str(sum(r))])
            tot = t['daily'][d]
            rows.append(['Daily total'] + [str(x) for x in tot] + [str(sum(tot))])
            s.append(tbl(rows, [26] + [13.5] * 10 + [19], fs=7, right=tuple(range(1, 12))))
            s.append(SP(6))
            s.append(P(f"PCU per day = {sum(tot[k] * PCU[k] for k in range(10)):,.0f}. Commercial vehicles = {sum(tot[k] for k in (3, 4, 5, 6, 7)):,}."))
    places = [f"{rr_.choice(FIRST)}{rr_.choice(SUFF)}" for _ in range(25)] + ['Khed', 'Shirur', 'Ambegaon']
    comm = ['Foodgrains', 'Cement', 'Fertiliser', 'Coal', 'Steel', 'Vegetables', 'Empty', 'Sand', 'Machinery', 'Consumer goods']
    for stn in ('TC-02', 'TC-04', 'TC-06'):
        s += H1(f"PART 1B: ORIGIN-DESTINATION SURVEY - {stn}")
        rows = [['S.No', 'Origin', 'Destination', 'Vehicle', 'Commodity', 'Load (t)', 'Trip purpose']]
        for i in range(240):
            vt = rr_.choice(VEH[:9])
            rows.append([str(i + 1), rr_.choice(places), rr_.choice(places), vt, rr_.choice(comm), f"{rr_.uniform(0, 28):.1f}" if vt in VEH[3:8] else '-', rr_.choice(['Work', 'Business', 'Shopping', 'Social', 'Freight'])])
        s.append(tbl(rows, [12, 38, 38, 26, 28, 16, 22], fs=6.8, right=(5,)))
    for stn in ('TC-01', 'TC-05'):
        s += H1(f"PART 1C: AXLE LOAD SURVEY - {stn}")
        rows = [['S.No', 'Vehicle', 'Front axle (t)', 'Axle-2 (t)', 'Axle-3 (t)', 'Total (t)', 'VDF']]
        for i in range(230):
            vt = rr_.choice(['2-Axle Truck', '3-Axle Truck', 'MAV', 'Bus', 'LCV'])
            a = [rr_.uniform(2.5, 7.0), rr_.uniform(6, 15), rr_.uniform(0, 15) if vt in ('3-Axle Truck', 'MAV') else 0]
            rows.append([str(i + 1), vt, f"{a[0]:.2f}", f"{a[1]:.2f}", f"{a[2]:.2f}", f"{sum(a):.2f}", f"{(a[0] / 6.6) ** 4 + (a[1] / 8.2) ** 4 + (a[2] / 14.8) ** 4:.2f}"])
        s.append(tbl(rows, [14, 34, 28, 26, 26, 26, 20], fs=6.8, right=(2, 3, 4, 5, 6)))

    # ---------------- Topography
    s += H1('PART 2: TOPOGRAPHIC SURVEY')
    s.append(P("Horizontal and vertical control was established using GNSS and precise levelling. Temporary benchmarks (TBM) were fixed at about 500 m intervals, outside the proposed ROW."))
    s.append(CAPT('Temporary benchmark register'))
    rows = [['TBM', 'Chainage', 'Side', 'Offset (m)', 'Elevation (m)', 'Description']]
    for i, ch in enumerate(range(START, END + 1, 500)):
        rows.append([f"TBM-{i + 1:03d}", fch(ch), 'LHS' if i % 2 == 0 else 'RHS', f"{rr_.uniform(32, 45):.1f}", f"{frl(VIPS, ch) - 2 + rr_.uniform(-1, 1):.3f}", rr_.choice(['Culvert wing wall', 'Km stone', 'Rock outcrop', 'Concrete pillar'])])
    s.append(tbl(rows, [22, 26, 16, 22, 28, 66], fs=7.2))
    s += H1('PART 2A: TRAVERSE STATIONS')
    rows = [['Station', 'Chainage', 'Easting (m)', 'Northing (m)', 'Elevation (m)']]
    for i, ch in enumerate(range(START, END + 1, 100)):
        rows.append([f"TS-{i + 1:04d}", fch(ch), f"{512000 + (ch - START) * 0.92 + rr_.uniform(-6, 6):.3f}", f"{2870000 + (ch - START) * 0.39 + rr_.uniform(-6, 6):.3f}", f"{frl(VIPS, ch) - 1.0 + rr_.uniform(-2, 2):.3f}"])
    s.append(tbl(rows, [26, 30, 38, 38, 32], fs=7.2, right=(2, 3, 4)))
    s += H1('PART 2B: CROSS-SECTION LEVELS AT 50 m INTERVAL')
    s.append(P("Ground levels (m) at offsets from the centreline (negative = LHS) together with the proposed FRL and computed cut/fill areas (sqm)."))
    rows = [['Chainage', 'FRL', 'GL (CL)', 'Height', 'Fill area', 'Cut area', '-30', '-20', '-10', '+10', '+20', '+30']]
    for x in M['xs']:
        o = x['off']
        rows.append([fch(x['ch']), f"{x['frl']:.3f}", f"{x['gl']:.3f}", f"{x['h']:+.2f}", f"{x['fill']:.2f}", f"{x['cut']:.2f}", f"{o[-30]:.2f}", f"{o[-20]:.2f}", f"{o[-10]:.2f}", f"{o[10]:.2f}", f"{o[20]:.2f}", f"{o[30]:.2f}"])
    s.append(tbl(rows, [18, 17, 17, 14, 16, 16, 15, 15, 15, 15, 15, 15], fs=6.6, right=tuple(range(1, 12))))

    # ---------------- Soils
    s += H1('PART 3: SUBGRADE SOIL INVESTIGATION')
    s.append(P("Disturbed soil samples were collected from test pits at about 500 m intervals along the alignment and tested in the laboratory. The summary and individual sheets follow."))
    s.append(CAPT('Index of soil samples'))
    s.append(tbl([['Sample', 'Chainage', 'Status']] + [[x['id'], fch(x['ch']), 'Tested'] for x in M['soil']] + [[f"{M['soil_missing']}", '', 'Not tested']], [30, 35, 35], fs=7.2) if False else
             tbl([['Sample', 'Chainage', 'Status']] + _soil_index(), [30, 35, 35], fs=7.2))
    s.append(CAPT('Summary of laboratory test results'))
    rows = [['Sample', 'Chainage', 'LL', 'PL', 'PI', 'MDD (g/cc)', 'OMC (%)', 'CBR (%)', 'FSI', 'Class']]
    for x in M['soil']:
        rows.append([x['id'], fch(x['ch']), f"{x['LL']}", f"{x['PL']}", f"{x['PI']}", f"{x['mdd']:.3f}", f"{x['omc']}", f"{x['cbr']}", str(x['fsi']), x['cls']])
    s.append(tbl(rows, [20, 24, 14, 14, 14, 22, 18, 18, 14, 14], fs=7, right=tuple(range(2, 9))))
    s += H1('PART 3A: LABORATORY TEST SHEETS')
    s.append(P(f"Individual laboratory test sheets for the {len(M['soil'])} tested subgrade soil samples follow. Each sheet reports Atterberg limits (IS:2720 Part 5), IS soil classification, "
               "5-point standard Proctor compaction curve (IS:2720 Part 7), 4-day soaked California Bearing Ratio load-penetration curve (IS:2720 Part 16), free swell index (IS:2720 Part 40), "
               "and dry/wet sieve grain-size distribution (IS:2720 Part 4)."))
    _cbrs = [x['cbr'] for x in M['soil']]; _mdds = [x['mdd'] for x in M['soil']]; _pis = [x['PI'] for x in M['soil']]
    s.append(CAPT('Table 3A.1: Statistical summary of subgrade laboratory test results'))
    s.append(tbl([['Parameter', 'Tested Samples', 'Minimum', 'Mean', 'Maximum', 'Test Standard'],
                  ['Soaked CBR at 2.5 mm (%)', str(len(_cbrs)), f"{min(_cbrs):.1f}", f"{sum(_cbrs)/len(_cbrs):.2f}", f"{max(_cbrs):.1f}", 'IS:2720 (Part 16)'],
                  ['Max Dry Density, MDD (g/cc)', str(len(_mdds)), f"{min(_mdds):.3f}", f"{sum(_mdds)/len(_mdds):.3f}", f"{max(_mdds):.3f}", 'IS:2720 (Part 7)'],
                  ['Plasticity Index, PI (%)', str(len(_pis)), f"{min(_pis):.1f}", f"{sum(_pis)/len(_pis):.1f}", f"{max(_pis):.1f}", 'IS:2720 (Part 5)']],
                 [52, 26, 22, 22, 22, 36], fs=7.8, right=(1, 2, 3, 4)))
    for x in M['soil']:
        s += sheet(f"Laboratory test sheet - {x['id']}")
        s += lines([('Chainage', fch(x['ch'])), ('Date of sampling', x['date']), ('Depth of sample (m)', '0.30 - 1.50'), ('IS classification', x['cls']),
                    ('Liquid limit (%)', x['LL']), ('Plastic limit (%)', x['PL']), ('Plasticity index (%)', x['PI']), ('Max dry density (g/cc)', f"{x['mdd']:.3f}"),
                    ('Optimum moisture content (%)', x['omc']), ('Soaked CBR at 2.5 mm (%)', x['cbr']), ('Free swell index (%)', x['fsi'])])
        s.append(SP(6)); s.append(CAPT('Proctor compaction points'))
        rows = [['Point', 'Moisture (%)', 'Dry density (g/cc)']]
        for i in range(5):
            m = x['omc'] - 4 + 2 * i
            rows.append([str(i + 1), f"{m:.1f}", f"{x['mdd'] - 0.0035 * (m - x['omc']) ** 2:.3f}"])
        s.append(tbl(rows, [25, 40, 45], fs=7.5))
        s.append(CAPT('CBR load-penetration (soaked)'))
        rows = [['Penetration (mm)', 'Load (kg)', 'Penetration (mm)', 'Load (kg)']]
        pens = [0.5, 1.0, 1.5, 2.0, 2.5, 4.0, 5.0, 7.5, 10.0, 12.5]
        for a, b in zip(pens[:5], pens[5:]):
            rows.append([f"{a}", f"{x['cbr'] * 13.4 * (a / 2.5) ** 0.8:.0f}", f"{b}", f"{x['cbr'] * 20.3 * (b / 5.0) ** 0.8:.0f}"])
        s.append(tbl(rows, [35, 35, 35, 35], fs=7.5))
        s.append(CAPT('Grain size distribution'))
        sv = [(75, 100), (53, 98), (26.5, 95), (4.75, 88), (2.36, 80), (0.425, 62), (0.075, 38)]
        s.append(tbl([['IS sieve (mm)', '% passing']] + [[str(a), f"{max(5, b - rr_.uniform(0, 6)):.1f}"] for a, b in sv], [40, 40], fs=7.5))

    # ---------------- Boreholes
    s += H1('PART 4: GEOTECHNICAL INVESTIGATIONS')
    s.append(P("Boreholes were drilled at each structure location using rotary rigs. Standard penetration tests were carried out at 1.5 m intervals in soil. Rock cores were recovered where encountered."))
    s.append(CAPT('Index of boreholes'))
    have = {b['sid'] for b in M['bh']}
    rows = [['Structure', 'Chainage', 'Planned', 'Borehole logs']]
    for b in NONCV:
        if bh_planned(b):
            rows.append([b['id'], fch(b['ch']), str(bh_planned(b)), 'Attached' if b['id'] in have else 'Not provided'])
    s.append(tbl(rows, [30, 30, 25, 40], fs=7.5))
    s += H1('PART 4A: BOREHOLE LOGS')
    s.append(P(f"Detailed borehole logs for {len(M['bh'])} exploratory boreholes across bridges, ROBs, flyovers, and underpasses are presented below. Drilling was executed by rotary wash boring "
               "(IS:1892) with Standard Penetration Tests (SPT, IS:2131) conducted at 1.5 m depth intervals and undisturbed/disturbed sampling; rock strata were cored using NX-size double-tube core "
               "barrels to determine Total Core Recovery (TCR) and Rock Quality Designation (RQD)."))
    _bh_by_type = {}
    for _b in M['bh']:
        _stype = next(q['type'] for q in NONCV if q['id'] == _b['sid'])
        _bh_by_type.setdefault(_stype, []).append(_b)
    s.append(CAPT('Table 4A.1: Summary of executed boreholes by structure category'))
    s.append(tbl([['Structure Type', 'Boreholes Logged', 'Depth Range (m)', 'GWL Range (m)', 'Investigation Standard']] +
                 [[TYPE_NAME[k], str(len(v)), f"{min(x['depth'] for x in v)}–{max(x['depth'] for x in v)}",
                   f"{min(x['gwl'] for x in v):.2f}–{max(x['gwl'] for x in v):.2f}", 'IS:1892 / IS:2131 / IRC:78']
                  for k, v in sorted(_bh_by_type.items())],
                 [46, 28, 30, 30, 46], fs=7.8, right=(1,)))
    for b in M['bh']:
        s += sheet(f"Borehole log {b['id']}")
        s += lines([('Structure', b['sid']), ('Chainage', fch(b['ch'])), ('Date of boring', b['date']), ('Depth of boring (m)', b['depth']), ('Ground water level (m)', f"{b['gwl']:.2f}"), ('Method', 'Rotary drilling with SPT')])
        s.append(SP(6))
        rows = [['From (m)', 'To (m)', 'Description', 'SPT N', 'Remarks']]
        for a, c_, d, n in b['layers']:
            rows.append([str(a), str(c_), d, str(n), 'Refusal' if n >= 50 else 'Good recovery' if n > 20 else 'Partial recovery'])
        s.append(tbl(rows, [20, 20, 80, 18, 40], fs=7.8))
        s.append(SP(6))
        s.append(P("Allowable bearing capacity and pile capacity have been estimated as per IS:6403 and IRC:78 and are used in the foundation design in Volume II."))

    # ---------------- Hydrology
    s += H1('PART 5: HYDROLOGICAL INVESTIGATIONS')
    hy = [b for b in NONCV if b['type'] in ('MJB', 'MNB')]
    s.append(CAPT('Index of hydrology sheets'))
    s.append(tbl([['Structure', 'Chainage', 'Status']] + [[b['id'], fch(b['ch']), 'Not provided' if b['id'] in M['hyd_missing'] else 'Attached'] for b in hy], [30, 30, 40], fs=7.8))
    for b in hy:
        if b['id'] in M['hyd_missing']: continue
        rq_ = random.Random(zlib.crc32(b['id'].encode()) % 99991)
        area = rq_.uniform(12, 180); tc = rq_.uniform(1.2, 5.5); inten = rq_.uniform(22, 55); q = 0.278 * 0.42 * inten * area * 0.2 + rq_.uniform(40, 200)
        s += sheet(f"Hydrology sheet {b['id']}")
        s += lines([('Crossing', b['name']), ('Chainage', fch(b['ch'])), ('Catchment area (sq km)', f"{area:.1f}"), ('Time of concentration (hr)', f"{tc:.2f}"),
                    ('Rainfall intensity (mm/hr)', f"{inten:.1f}"), ('Design discharge, 50-year (cumec)', f"{q:.1f}"), ('HFL (m)', f"{b['hfl']:.2f}"),
                    ('Design velocity (m/s)', f"{rq_.uniform(1.8, 3.5):.2f}")])
        s.append(SP(6))
        s.append(tbl([['Item', 'Required', 'Provided'], ['Linear waterway (m)', f"{q / 3.2 / 1.8:.1f}", f"{b['length']:.1f}"], ['Afflux (m)', '<= 0.30', f"{rq_.uniform(0.05, 0.25):.2f}"],
                      ['Freeboard (m)', '>= 1.2', f"{rq_.uniform(1.25, 1.9):.2f}"]], [60, 40, 40], fs=8))
        s += sheet(f"Hydrology sheet {b['id']} - scour depth")
        s.append(P(f"Normal scour depth computed by Lacey's method: {rq_.uniform(4, 11):.2f} m below HFL. Maximum scour depth (2.0 x normal at abutments, 2.0 x at piers): {rq_.uniform(9, 18):.2f} m. Foundation levels are fixed below the maximum scour level."))

    # ---------------- Materials
    s += H1('PART 6: MATERIAL SURVEY')
    s.append(P("Quarries and borrow areas were investigated for the supply of aggregates, sand and embankment fill."))
    rows = [['Source', 'Kind', 'Distance (km)', 'LA (%)', 'AIV (%)', 'Flaky (%)', 'WA (%)', 'CBR (%)', 'MDD (g/cc)', 'PI (%)']]
    for x in M['sources']:
        blank = OV.get(('SI', x['id'], 'blank'), False)
        q = x['kind'] == 'Quarry'
        if blank: rows.append([x['id'], x['kind'], str(x['dist']), '--', '--', '--', '--', '--', '--', '--'])
        else: rows.append([x['id'], x['kind'], str(x['dist']), f"{x['la']}" if q else 'NA', f"{x['aiv']}" if q else 'NA', f"{x['flak']}" if q else 'NA', f"{x['wa']}" if q else 'NA', 'NA' if q else f"{x['cbr']}", 'NA' if q else f"{x['mdd']:.3f}", 'NA' if q else f"{x['pi']}"])
    s.append(tbl(rows, [18, 24, 20, 15, 15, 17, 15, 17, 20, 15], fs=7.2))
    s += H1('PART 6A: MATERIAL SOURCE TEST SHEETS')
    _qs = [x for x in M['sources'] if x['kind'] == 'Quarry' and not OV.get(('SI', x['id'], 'blank'), False)]
    _bs = [x for x in M['sources'] if x['kind'] != 'Quarry' and not OV.get(('SI', x['id'], 'blank'), False)]
    s.append(P(f"Individual material source laboratory test sheets follow for all {len(M['sources'])} identified quarries and borrow areas within 40 km of the corridor. "
               "Coarse aggregates from quarries were tested under IS:2386 (Los Angeles abrasion <= 35%, aggregate impact value <= 30%, flakiness & elongation <= 35%, water absorption <= 2.0%), "
               "while borrow area soils were tested under IS:2720 (soaked CBR >= 5.0%, MDD >= 1.75 g/cc, PI <= 15%)."))
    s.append(CAPT('Table 6A.1: Summary of qualified material sources'))
    s.append(tbl([['Source Category', 'Count', 'Lead Range (km)', 'Key Qualification Criteria', 'Test Standard'],
                  ['Stone Quarries (QR-01 to QR-20)', str(len(_qs)),
                   f"{min(x['dist'] for x in _qs)}–{max(x['dist'] for x in _qs)}",
                   f"LA {min(x['la'] for x in _qs):.1f}–{max(x['la'] for x in _qs):.1f}%, AIV {min(x['aiv'] for x in _qs):.1f}–{max(x['aiv'] for x in _qs):.1f}%",
                   'IS:2386 Parts 1, 3, 4'],
                  ['Borrow Areas (BA-01 to BA-20)', f"{len(_bs)} (+1 blank)",
                   f"{min(x['dist'] for x in _bs)}–{max(x['dist'] for x in _bs)}",
                   f"CBR {min(x['cbr'] for x in _bs):.1f}–{max(x['cbr'] for x in _bs):.1f}%, MDD {min(x['mdd'] for x in _bs):.3f}–{max(x['mdd'] for x in _bs):.3f} g/cc",
                   'IS:2720 Parts 5, 7, 16']],
                 [48, 22, 24, 52, 34], fs=7.5))
    for x in M['sources']:
        s += sheet(f"Material source test sheet - {x['id']} ({x['kind']})")
        s += lines([('Name', x['name']), ('Nearest chainage', fch(x['ch'])), ('Lead from project (km)', x['dist'])])
        s.append(SP(6))
        blank = OV.get(('SI', x['id'], 'blank'), False)
        tests = [['Test', 'Method', 'Result', 'Limit']]
        for nm, m_, v, lim in [('Los Angeles abrasion (%)', 'IS:2386-4', x['la'], '<= 35'), ('Aggregate impact value (%)', 'IS:2386-4', x['aiv'], '<= 30'),
                               ('Flakiness + elongation (%)', 'IS:2386-1', x['flak'], '<= 35'), ('Water absorption (%)', 'IS:2386-3', x['wa'], '<= 2'),
                               ('Soaked CBR (%)', 'IS:2720-16', x['cbr'], '>= 5'), ('Max dry density (g/cc)', 'IS:2720-7', x['mdd'], '>= 1.75')]:
            tests.append([nm, m_, '--' if blank else str(v), lim])
        s.append(tbl(tests, [60, 35, 30, 30], fs=8))

    # ---------------- Pavement condition
    s += H1('PART 7: EXISTING PAVEMENT CONDITION SURVEY')
    s.append(CAPT('Roughness and distress survey (100 m segments)'))
    rows = [['From', 'To', 'IRI left', 'IRI right', 'Cracking (%)', 'Rutting (mm)', 'Condition']]
    for i in M['inv']:
        rows.append([fch(i['ch0']), fch(i['ch1']), f"{i['iri']:.2f}", f"{i['iri_r']:.2f}", f"{i['crack']:.1f}", f"{rr_.uniform(1, 14):.1f}", i['cond']])
    s.append(tbl(rows, [26, 26, 22, 22, 26, 26, 24], fs=7.2, right=(2, 3, 4, 5)))
    s += H1('PART 7A: BENKELMAN BEAM DEFLECTION SURVEY')
    rows = [['Chainage', 'Mean deflection (mm)', 'Std. dev. (mm)', 'Characteristic deflection (mm)', 'Pavement temp (C)']]
    for ch in range(START + 250, END, 500):
        m = rr_.uniform(0.6, 1.9); sd = rr_.uniform(0.1, 0.5)
        rows.append([fch(ch), f"{m:.2f}", f"{sd:.2f}", f"{m + 2 * sd:.2f}", f"{rr_.uniform(28, 41):.0f}"])
    s.append(tbl(rows, [28, 38, 32, 50, 32], fs=7.5, right=(1, 2, 3, 4)))

    # ---------------- Culvert site investigations
    s += H1('PART 8: CULVERT SITE INVESTIGATION SHEETS')
    s.append(P("A site investigation sheet was prepared for every cross-drainage culvert recording catchment, channel and bed data used for the hydraulic design in Volume II."))
    for c in CVS:
        r8 = random.Random(int(c['id'][3:]))
        q = round(r8.uniform(1.5, 14), 2)
        s += sheet(f"Culvert site investigation sheet {c['id']}")
        s += lines([('Chainage', fch(c['ch'])), ('Proposed type', c['kind']), ('Proposed size (m)', c['size']), ('Catchment area (ha)', f"{r8.uniform(8, 260):.1f}"),
                    ('Design discharge Q (cumec)', f"{q:.2f}"), ('Average stream bed width (m)', f"{r8.uniform(2, 14):.1f}"), ('Bed slope', f"1 in {r8.randint(80, 600)}"),
                    ('Foundation strata', r8.choice(['Silty clay', 'Clayey sand', 'Sandy gravel', 'Weathered rock'])), ('Existing structure', r8.choice(['None', 'Causeway', 'Old pipe culvert', 'Slab culvert']))])
        s.append(SP(6))
        rows = [['Offset (m)', 'Bed level (m)']] + [[f"{o}", f"{frl(VIPS, c['ch']) - 3.5 + r8.uniform(-0.6, 0.6):.2f}"] for o in range(-14, 15, 4)]
        s.append(tbl(rows, [40, 40], fs=7.8))
    build(str(WORK_DIR / 'out' / 'vol4.pdf'), 'IV', 'Survey and Investigation Reports', s)


def _soil_index():
    rows = []
    allx = {x['id']: x for x in M['soil']}
    # reconstruct full sequence including the missing sample
    for i, ch in enumerate(range(START + 250, END, 500)):
        sid = f"SS-{i + 1:03d}"
        rows.append([sid, fch(ch), 'Tested' if sid in allx else 'Not tested'])
    return rows


if __name__ == '__main__':
    import sys
    {'3': vol3, '4': vol4}[sys.argv[1]]()
