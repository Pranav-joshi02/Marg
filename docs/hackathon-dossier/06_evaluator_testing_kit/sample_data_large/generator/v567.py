from common import *
from reportlab.pdfgen import canvas as cv_

CURVES, VIPS, PV = M['curves'], M['vips'], M['pave']
ROWS = M['boq']
TOT_CH = {c: sum(r['amt'] for r in ROWS if r['chap'] == c) for c in CHAP_NAMES}


# ======================================================================= VOLUME V
def vol5():
    s = cover('V', 'BILL OF QUANTITIES AND COST ESTIMATE', 'Abstract of cost - Bill of quantities - Quantity take-off - Rate analysis - Land acquisition cost')
    s += toc()
    s += H1('1. ABSTRACT OF COST')
    s.append(P("The cost estimate has been prepared on the basis of the quantities in this volume and the analysed rates. All amounts are in Indian rupees."))
    s.append(CAPT('Table 1.1: Chapter-wise summary of civil cost'))
    rows = [['Chapter', 'Description', 'Amount (Rs)']]
    for c, nm in CHAP_NAMES.items():
        rows.append([c, nm, inr(g('BQ', c, 'sub', TOT_CH[c]))])
    s.append(tbl(rows, [25, 100, 45], fs=8.5, right=(2,)))
    s.append(CAPT('Table 1.2: Abstract of project cost'))
    util = 'To be furnished' if OV.get(('BQ', 'utility', 'missing')) else inr(CA['E'])
    rows = [['Item', 'Basis', 'Amount (Rs)'],
            ['A. Civil construction cost', 'Chapters 1-12 of BOQ', inr(CA['A'])],
            ['B. Contingency @ 3.0%', 'On A', inr(CA['B'])],
            ['C. Agency charges @ 3.0%', 'On A', inr(CA['C'])],
            ['D. Supervision consultancy @ 2.5%', 'On A', inr(CA['D'])],
            ['E. Utility shifting (provisional)', 'Volume VII', util],
            ['F. Land acquisition', f"{CA['la_ha']:.2f} ha @ Rs 1.2 crore per ha", inr(CA['F'])],
            ['G. Escalation @ 5.0% p.a. for 1.0 year', 'On A', inr(CA['G'])],
            ['TOTAL PROJECT COST', 'A to G', inr(CA['tpc'])]]
    s.append(tbl(rows, [80, 55, 40], fs=8.5, right=(2,)))
    s.append(P(f"Total project cost = Rs {CA['tpc'] / 1e7:.2f} crore; cost per km = Rs {CA['tpc'] / 1e7 / (LEN / 1000):.2f} crore."))
    s.append(CAPT('Table 1.3: Year-wise phasing of expenditure'))
    s.append(tbl([['Year', 'Phasing (%)', 'Amount (Rs crore)']] + [[y, p, f"{CA['tpc'] / 1e7 * p / 100:.2f}"] for y, p in (('Year 1', 25), ('Year 2', 45), ('Year 3', 30))], [40, 40, 50], fs=8.5, right=(1, 2)))

    # ---- BOQ
    for c, nm in CHAP_NAMES.items():
        s += H1(f"BOQ {c}: {nm.upper()}")
        rows = [['Row', 'Item', 'Description', 'Ref', 'Unit', 'Quantity', 'Rate (Rs)', 'Amount (Rs)']]
        for r in [x for x in ROWS if x['chap'] == c]:
            rows.append([r['rid'], r['code'], r['desc'][:58], r['ref'], r['unit'], f"{r['qty']:,.2f}", inr(r['rate']), inr(g('BQ', r['rid'], 'amt', r['amt']))])
        rows.append([f"Sub-total {c}", '', '', '', '', '', '', inr(g('BQ', c, 'sub', TOT_CH[c]))])
        s.append(tbl(rows, [14, 15, 56, 17, 9, 26, 18, 25], fs=6.6, right=(5, 6, 7)))

    # ---- structure cross-check
    s += H1('2. STRUCTURE BOQ CROSS-CHECK')
    s.append(P("The table lists every structure in Schedule B with the number of BOQ items and the amount measured against it."))
    rows = [['Structure', 'Type', 'Chainage', 'BOQ items', 'Amount (Rs)']]
    for b in STR:
        rr = [r for r in ROWS if r['ref'] == b['id']]
        rows.append([b['id'], b['type'], fch(b['ch']), str(len(rr)) if rr else 'No BOQ items', inr(sum(r['amt'] for r in rr)) if rr else '-'])
    s.append(tbl(rows, [30, 20, 30, 40, 40], fs=7, right=(4,)))

    # ---- take-off
    s += H1('3. QUANTITY TAKE-OFF FOR ROADWORK')
    s.append(CAPT('Km-wise take-off summary'))
    codes = ['RW-201', 'RW-202', 'RW-203', 'RW-401', 'RW-402', 'RW-502', 'RW-503']
    rows = [['Item', 'Unit', 'Total quantity', 'Description']]
    for cd in codes:
        r = next(x for x in ROWS if x['code'] == cd and x['ref'] == 'Road')
        q = M['takeoff_true'].get(cd, r['qty'])
        rows.append([cd, r['unit'], f"{q:,.2f}", r['desc'][:60]])
    s.append(tbl(rows, [20, 15, 40, 100], fs=8, right=(2,)))
    s.append(P("Per-kilometre sheets follow. Fill and cut areas are taken from the cross-sections in Volume IV at 50 m intervals; volumes by average end area."))
    for k in M['km']:
        s += sheet(f"Take-off: Km {fch(k['ch0'])} to {fch(k['ch1'])}")
        rows = [['Chainage', 'FRL (m)', 'GL (m)', 'Height (m)', 'Fill area', 'Cut area', 'Fill vol (cum)', 'Cut vol (cum)']]
        for x in M['xs'][k['x0']:k['x1'] + 1]:
            rows.append([fch(x['ch']), f"{x['frl']:.3f}", f"{x['gl']:.3f}", f"{x['h']:+.2f}", f"{x['fill']:.2f}", f"{x['cut']:.2f}", f"{x['fill'] * 50:,.0f}", f"{x['cut'] * 50:,.0f}"])
        rows.append(['Total', '', '', '', '', '', f"{k['fill']:,.0f}", f"{k['cut']:,.0f}"])
        s.append(tbl(rows, [22, 22, 22, 20, 20, 20, 28, 26], fs=7, right=tuple(range(1, 8))))
        p = next(q for q in PV if q['id'] == k['pave'])
        L = k['L']
        s.append(SP(6)); s.append(CAPT('Pavement layer quantities'))
        s.append(tbl([['Layer', 'Thickness (mm)', 'Width (m)', 'Quantity (cum)'], ['GSB', p['GSB'], '25.0', f"{L * 25.0 * p['GSB'] / 1000:,.1f}"], ['WMM', p['WMM'], '24.0', f"{L * 24.0 * p['WMM'] / 1000:,.1f}"],
                      ['DBM', p['DBM'], '19.0', f"{L * 19.0 * p['DBM'] / 1000:,.1f}"], ['BC', p['BC'], '19.0', f"{L * 19.0 * p['BC'] / 1000:,.1f}"]], [30, 40, 35, 45], fs=8, right=(1, 2, 3)))

    # ---- culvert calcs
    s += H1('4. CULVERT MEASUREMENT SHEETS')
    rq_ = random.Random(555)
    rows = [['Culvert', 'Item', 'Nos', 'L (m)', 'B (m)', 'D (m)', 'Quantity']]
    for c in CVS:
        for r in [x for x in ROWS if x['ref'] == c['id'] and x['dup_of'] is None]:
            d = round(rq_.uniform(0.3, 3.0), 2); b_ = round(rq_.uniform(1.0, 6.0), 2)
            l_ = r['qty'] / (d * b_) if r['unit'] in ('cum',) else r['qty']
            rows.append([c['id'], r['code'], '1', f"{l_:.2f}", f"{b_:.2f}" if r['unit'] == 'cum' else '-', f"{d:.2f}" if r['unit'] == 'cum' else '-', f"{r['qty']:,.2f} {r['unit']}"])
    s.append(tbl(rows, [24, 24, 14, 28, 24, 24, 40], fs=6.8, right=(2, 3, 4, 5, 6)))

    # ---- structure sheets
    s += H1('5. STRUCTURE QUANTITY SHEETS')
    s.append(P("Detailed quantity schedules, dimension measurement sheets (L x B x D), and bar bending schedules for every non-culvert structure follow. Measurement conventions conform to "
               "MoRTH Specifications Sections 1200–2700: bored piles are measured in linear metres from cut-off level to founding toe; structural concrete (M15/M25/M30/M35/M40/M45) is measured "
               "in cubic metres net; and HYSD Fe 500D reinforcement is measured in metric tonnes using standard unit weights (d^2/162 kg/m)."))
    s.append(CAPT('Table 5.0: Structure BOQ summary by category'))
    _scat = []
    for _t in ('MJB', 'MNB', 'ROB', 'FLY', 'VUP', 'LVUP', 'PUP', 'TOLL'):
        _sids = {b['id'] for b in NONCV if b['type'] == _t}
        _rr = [r for r in ROWS if r['ref'] in _sids]
        _scat.append([_t, TYPE_NAME[_t], str(len(_sids)), str(len(_rr)), inr(sum(r['amt'] for r in _rr)),
                      f"{sum(r['amt'] for r in _rr) / 1e7:.2f}"])
    s.append(tbl([['Code', 'Structure Category', 'Count', 'BOQ Rows', 'Total Amount (Rs)', 'Amount (Rs crore)']] + _scat,
                 [16, 48, 16, 20, 44, 30], fs=7.8, right=(2, 3, 4, 5)))
    for b in NONCV:
        rr = [r for r in ROWS if r['ref'] == b['id']]
        if not rr: continue
        s += sheet(f"Quantity sheet: {b['id']} ({TYPE_NAME[b['type']]}) Ch {fch(b['ch'])}")
        s.append(tbl([['Item', 'Description', 'Unit', 'Quantity']] + [[r['code'], r['desc'][:70], r['unit'], f"{r['qty']:,.2f}"] for r in rr], [18, 108, 14, 34], fs=7.5, right=(3,)))
        s.append(SP(6))
        if b['type'] == 'TOLL':
            s.append(P("Toll plaza civil and building works cover 8 toll lanes (4 LHS + 4 RHS including dedicated FASTag/ETC lanes), 2.2 m wide RCC toll islands, structural steel toll canopy, "
                       "control room and administrative building, weigh-in-motion pads, and rigid pavement slab transitions per Schedule-C."))
        else:
            s.append(P(f"Overall length {b['length']:.1f} m, width 2 x {b['width']:.1f} m, foundation {b['found']} to {b['fdepth']} m. Quantities are taken from the GAD and structural drawings."))
        s += sheet(f"Measurement calculations: {b['id']}")
        rows = [['Item', 'Nos', 'L (m)', 'B (m)', 'D (m)', 'Quantity']]
        for r in rr:
            d = round(rq_.uniform(0.3, 3.0), 2); b_ = round(rq_.uniform(1.0, 6.0), 2)
            rows.append([r['code'], str(rq_.choice([1, 2, 4, 6])), f"{r['qty'] / (d * b_):.2f}", f"{b_:.2f}", f"{d:.2f}", f"{r['qty']:,.2f} {r['unit']}"])
        s.append(tbl(rows, [26, 16, 30, 28, 28, 45], fs=7.5, right=(1, 2, 3, 4, 5)))
        if b['type'] == 'TOLL':
            s.append(SP(6))
            s.append(CAPT('Toll plaza lane and facility allocation'))
            s.append(tbl([['Zone / Component', 'Configuration', 'Dimensions / Specification', 'Reference'],
                          ['Toll lanes (LHS & RHS)', '4 + 4 = 8 lanes', '3.5 m lane width (4.2 m oversized outer lanes)', 'VI/TOLL/01'],
                          ['Toll islands & booths', '10 islands, 8 booths', '2.2 m wide x 32 m long RCC islands', 'VI/TOLL/02'],
                          ['Overhead canopy & admin', '1 canopy + 2-storey block', 'Steel space-frame canopy, 6.0 m clear height', 'VI/TOLL/03']],
                         [42, 36, 72, 24], fs=7.5))
        if b['type'] in ('MJB', 'ROB', 'FLY'):
            s += sheet(f"Bar bending schedule (summary): {b['id']}")
            rows = [['Mark', 'Dia (mm)', 'Nos', 'Cutting length (m)', 'Total length (m)', 'Weight (kg)']]
            for i in range(28):
                dia = rq_.choice([8, 10, 12, 16, 20, 25, 32]); n = rq_.randint(40, 900); ln = rq_.uniform(1.2, 11.5)
                rows.append([f"B{i + 1:02d}", str(dia), str(n), f"{ln:.2f}", f"{n * ln:,.1f}", f"{n * ln * dia * dia / 162:,.1f}"])
            s.append(tbl(rows, [20, 22, 22, 40, 40, 36], fs=7.5, right=(1, 2, 3, 4, 5)))

    # ---- rate analysis
    s += H1('6. RATE ANALYSIS')
    s.append(CAPT('Basic rates of materials, labour and machinery'))
    seen = {}
    for cat in CAT_COMP.values():
        for nm, typ, ur, f in cat: seen[nm] = (typ, ur)
    s.append(tbl([['Resource', 'Type', 'Basic rate (Rs)']] + [[k, {'A': 'Material', 'M': 'Machinery', 'L': 'Labour'}[v[0]], f"{v[1]:,.2f}"] for k, v in seen.items()], [100, 35, 35], fs=8, right=(2,)))
    for code, ra in M['rates'].items():
        s += sheet(f"Rate analysis {code}")
        s += lines([('Item', ra['desc']), ('Unit', ra['unit']), ('Specification', ra['clause'])])
        s[-2] = Paragraph(f"Unit : {ra['unit']}", LINE)
        s[-3] = Paragraph(f"Item : {ra['desc']}", LINE)
        s[-1] = Paragraph(f"Specification : {ra['clause']}", LINE)
        s.append(SP(6))
        rows = [['Component', 'Type', 'Quantity', 'Basic rate (Rs)', 'Amount (Rs)']]
        for nm, typ, q, ur, amt in ra['comps']:
            rows.append([nm, {'A': 'Material', 'M': 'Machinery', 'L': 'Labour'}[typ], f"{q:,.4f}", f"{ur:,.2f}", f"{amt:,.2f}"])
        s.append(tbl(rows, [70, 25, 25, 30, 30], fs=7.8, right=(2, 3, 4)))
        s.append(SP(6))
        s.append(Paragraph(f"Direct cost (Rs) : {ra['direct']:,.2f}", LINE))
        s.append(Paragraph(f"Contractor's overheads @ 15% (Rs) : {ra['oh']:,.2f}", LINE))
        s.append(Paragraph(f"Contractor's profit @ 10% (Rs) : {ra['profit']:,.2f}", LINE))
        s.append(Paragraph(f"Rate per unit (Rs) : {inr(ra['rate'])}", LINE))

    # ---- LA cost
    s += H1('7. LAND ACQUISITION COST')
    rows = [['Village', 'Name', 'Area (ha)', 'Rate (Rs crore/ha)', 'Compensation (Rs)']]
    for v in M['villages']:
        rows.append([v['id'], v['name'], f"{v['area']:.4f}", '1.20', inr(v['area'] * 1.2e7)])
    rows.append(['Total', '', f"{CA['la_ha']:.2f}", '1.20', inr(CA['F'])])
    s.append(tbl(rows, [25, 55, 30, 35, 45], fs=7.5, right=(2, 3, 4)))
    s.append(P("Compensation includes land value, solatium, interest and assistance as per applicable law; the rate is an average assessed value for this synthetic exercise."))
    build(str(WORK_DIR / 'out' / 'vol5.pdf'), 'V', 'Bill of Quantities and Cost Estimate', s)


# ======================================================================= VOLUME VII
def vol7():
    s = cover('VII', 'ENVIRONMENTAL, SOCIAL AND UTILITY REPORTS', 'EIA summary - Clearances - Tree inventory - Land acquisition schedule - Utility shifting - R&R - Safety audit')
    s += toc()
    rq_ = random.Random(707)
    s += H1('1. ENVIRONMENTAL IMPACT ASSESSMENT SUMMARY')
    paras = ["The project corridor passes through agricultural land, village settlements and scattered scrub forest. No national park, sanctuary or ecologically sensitive area lies within 10 km of the alignment.",
             "Baseline environmental data were collected for air quality, noise, surface and ground water, soil and ecology. Monitoring locations were selected to represent the settlement clusters and the ecologically sensitive stretches.",
             "Principal construction-stage impacts are dust and noise, loss of vegetation, disturbance to drainage and temporary traffic diversions. Operation-stage impacts include noise and emissions from increased traffic.",
             "Mitigation measures include dust suppression, noise barriers near schools and hospitals, compensatory plantation, protection of drainage channels and a traffic management plan during construction."]
    for t in paras: s.append(P(t))
    s.append(CAPT('Table 1.1: Statutory clearances'))
    tbd = OV.get(('ES', 'forest', 'tbd'), False)
    s.append(tbl([['Clearance', 'Authority', 'Status'], ['Forest clearance (Stage-I)', 'State Forest Department', 'TBD' if tbd else 'Applied'], ['Environmental clearance', 'MoEF&CC', 'Not required (exempt)'],
                  ['Tree felling permission', 'District Forest Officer', 'Applied'], ['Consent to establish', 'State Pollution Control Board', 'To be obtained by contractor'],
                  ['Wildlife clearance', 'NBWL', 'Not applicable']], [60, 70, 50], fs=8.5))
    s.append(CAPT('Table 1.2: Environmental monitoring locations and baseline'))
    rows = [['Location', 'Chainage', 'PM10 (ug/m3)', 'PM2.5 (ug/m3)', 'NO2 (ug/m3)', 'Noise day dB(A)', 'Noise night dB(A)']]
    for i in range(24):
        rows.append([f"EM-{i + 1:02d}", fch(START + 1000 + i * 2000), f"{rq_.uniform(48, 98):.0f}", f"{rq_.uniform(22, 55):.0f}", f"{rq_.uniform(14, 40):.0f}", f"{rq_.uniform(52, 72):.1f}", f"{rq_.uniform(42, 60):.1f}"])
    s.append(tbl(rows, [22, 24, 26, 26, 24, 28, 30], fs=7.5, right=tuple(range(2, 7))))
    s.append(CAPT('Table 1.3: Environmental management plan budget'))
    s.append(tbl([['Item', 'Unit', 'Quantity', 'Cost (Rs)']] + [[r['desc'][:60], r['unit'], f"{r['qty']:,.0f}", inr(r['amt'])] for r in ROWS if r['chap'] == 'CH-12'], [90, 15, 30, 40], fs=8, right=(2, 3)))
    s += H1('2. MONITORING PLAN')
    rows = [['Parameter', 'Frequency', 'Locations', 'Standard']]
    for p_, f_, l_, st_ in [('Ambient air (PM10, PM2.5, NO2, SO2)', 'Quarterly', '24', 'NAAQS'), ('Noise', 'Quarterly', '24', 'CPCB limits'), ('Surface water', 'Half-yearly', '12', 'IS:10500'),
                            ('Ground water', 'Half-yearly', '12', 'IS:10500'), ('Soil', 'Annual', '8', 'Baseline comparison'), ('Plantation survival', 'Annual', 'All', '90% survival')]:
        rows.append([p_, f_, l_, st_])
    s.append(tbl(rows, [80, 30, 25, 45], fs=8.5))
    monthly = [['Month', 'Location', 'PM10', 'PM2.5', 'NO2', 'SO2', 'Noise day', 'Noise night']]
    for m in range(12):
        for i in range(0, 24, 3):
            monthly.append([f"M{m + 1:02d}", f"EM-{i + 1:02d}", f"{rq_.uniform(45, 100):.0f}", f"{rq_.uniform(20, 56):.0f}", f"{rq_.uniform(12, 42):.0f}", f"{rq_.uniform(5, 18):.0f}", f"{rq_.uniform(50, 73):.1f}", f"{rq_.uniform(40, 61):.1f}"])
    s += H1('2A. PROPOSED POST-CONSTRUCTION MONITORING FORMAT AND DUMMY SCHEDULE')
    s.append(tbl(monthly, [20, 25, 22, 22, 22, 22, 28, 28], fs=7, right=tuple(range(2, 8))))

    s += H1('3. TREE INVENTORY')
    rows = [['S.No', 'Chainage', 'Side', 'Species', 'Girth (cm)', 'Action']]
    for i, t in enumerate(sorted(M['trees'], key=lambda x: x['ch'])):
        rows.append([str(i + 1), fch(t['ch']), t['side'], t['sp'], str(t['girth']), t['act']])
    s.append(tbl(rows, [18, 28, 18, 40, 25, 30], fs=7, right=(4,)))

    s += H1('3A. VILLAGE-WISE SOCIO-ECONOMIC PROFILE')
    s.append(P(f"Baseline socio-economic profiling was carried out across all {len(M['villages'])} revenue villages affected by land acquisition under the Right to Fair Compensation and "
               "Transparency in Land Acquisition, Rehabilitation and Resettlement (RFCTLARR) Act, 2013. Data capture covered household demographics, primary livelihood, landholding size, "
               "affected structures, and vulnerability status (SC/ST, BPL, women-headed households)."))
    _tehs = {}
    for _v in M['villages']:
        _tehs.setdefault(_v['tehsil'], []).append(_v)
    s.append(CAPT('Table 3A.0: Tehsil-wise summary of affected villages and land area'))
    s.append(tbl([['Tehsil', 'Affected Villages', 'Affected Plots', 'Land Area (ha)', 'Estimated Compensation (Rs crore)']] +
                 [[t, str(len(vs)), str(sum(x['plots'] for x in vs)), f"{sum(x['area'] for x in vs):.4f}",
                   f"{sum(x['area'] for x in vs) * 1.2:.2f}"] for t, vs in sorted(_tehs.items())] +
                 [['Total', str(len(M['villages'])), str(sum(x['plots'] for x in M['villages'])),
                   f"{CA['la_ha']:.2f}", f"{CA['la_ha'] * 1.2:.2f}"]],
                 [36, 30, 30, 36, 48], fs=7.8, right=(1, 2, 3, 4)))
    for v in M['villages']:
        s += sheet(f"Socio-economic profile: {v['id']} {v['name']} (Tehsil {v['tehsil']})")
        s += lines([('Chainage range', f"{fch(v['ch0'])} to {fch(v['ch1'])}"), ('Households in village', rq_.randint(180, 1400)), ('Households affected', rq_.randint(6, 90)),
                    ('Plots affected', v['plots']), ('Area to be acquired (ha)', f"{v['area']:.4f}"), ('Primary occupation', rq_.choice(['Agriculture', 'Agriculture and labour', 'Small trade'])),
                    ('Literacy rate (%)', f"{rq_.uniform(52, 86):.1f}")])
        s.append(SP(6))
        rows = [['HH id', 'Head of household', 'Family size', 'Occupation', 'Land lost (ha)', 'Structure affected']]
        for i in range(14):
            rows.append([f"{v['id']}-H{i + 1:02d}", f"{rq_.choice(NAMES)} {rq_.choice(SURN)}", str(rq_.randint(2, 9)), rq_.choice(['Farmer', 'Labourer', 'Shopkeeper', 'Driver', 'Service']),
                         f"{rq_.uniform(0.002, 0.09):.4f}", rq_.choice(['None', 'None', 'Boundary wall', 'Shed', 'House (part)', 'Hand pump'])])
        s.append(tbl(rows, [20, 48, 20, 30, 28, 34], fs=7.5, right=(2, 4)))
    s += H1('4. LAND ACQUISITION SCHEDULE (PLOT-WISE)')
    s.append(P(f"The schedule lists {len(M['plots'])} plots in {len(M['villages'])} villages. Total area to be acquired is {CA['la_ha']:.2f} ha."))
    rows = [['S.No', 'Village', 'Survey no.', 'Owner', 'Land type', 'Area (ha)', 'Chainage', 'Side']]
    for i, p in enumerate(M['plots']):
        rows.append([str(i + 1), p['vname'], p['sno'], p['owner'], p['ltype'], f"{p['area']:.4f}", fch(p['ch']), p['side']])
    s.append(tbl(rows, [14, 34, 22, 38, 26, 20, 20, 12], fs=6.8, right=(5,)))

    s += H1('5. UTILITY SHIFTING SCHEDULE')
    rows = [['S.No', 'Chainage', 'Side', 'Utility', 'Owner', 'Estimated cost (Rs)']]
    for i, p in enumerate(M['poles']):
        rows.append([str(i + 1), fch(p['ch']), p['side'], p['item'], p['owner'], inr(p['cost'])])
    rows.append(['', '', '', 'Total estimated utility shifting cost', '', inr(CA['util'])])
    s.append(tbl(rows, [14, 26, 14, 55, 36, 35], fs=7, right=(5,)))

    s += H1('6. RESETTLEMENT AND REHABILITATION')
    s.append(P("Structures affected by the project have been identified through a joint survey with revenue officials. Compensation and assistance are proposed in accordance with the applicable R&R policy."))
    rows = [['ID', 'Village', 'Chainage', 'Structure', 'Use', 'Area (sqm)', 'Owner category']]
    for i in range(110):
        v = rq_.choice(M['villages'])
        rows.append([f"RR-{i + 1:03d}", v['name'], fch(rq_.uniform(v['ch0'], v['ch1'])), rq_.choice(['Pucca house', 'Kutcha house', 'Shop', 'Boundary wall', 'Cattle shed', 'Temple', 'Hand pump']),
                     rq_.choice(['Residential', 'Commercial', 'Community']), f"{rq_.uniform(8, 120):.0f}", rq_.choice(['General', 'SC/ST', 'BPL', 'Women-headed'])])
    s.append(tbl(rows, [18, 40, 25, 35, 28, 22, 30], fs=7.2, right=(5,)))

    s += H1('7. PUBLIC CONSULTATION')
    rows = [['Meeting', 'Village', 'Date', 'Participants', 'Major concerns']]
    for i in range(36):
        v = M['villages'][i]
        rows.append([f"PC-{i + 1:02d}", v['name'], f"{rq_.randint(1, 28):02d}-{rq_.choice(['Aug', 'Sep', 'Oct'])}-2026", str(rq_.randint(25, 180)),
                     rq_.choice(['Compensation rate', 'Access to fields', 'Cattle crossing', 'Bus stop location', 'Noise near school', 'Drainage'])])
    s.append(tbl(rows, [22, 40, 28, 25, 65], fs=7.5))

    s += H1('8. ROAD SAFETY AUDIT FINDINGS')
    rows = [['Obs.', 'Chainage', 'Observation', 'Risk', 'Recommendation', 'Status']]
    obs = ['Inadequate sight distance at junction', 'Pedestrian crossing without refuge', 'Missing crash barrier at high embankment', 'Sign not visible due to vegetation', 'Abrupt change in median width',
           'No lighting at junction', 'Cattle crossing frequent']
    for i in range(48):
        rows.append([f"RS-{i + 1:02d}", fch(rq_.uniform(START, END)), rq_.choice(obs)[:40], rq_.choice(['High', 'Medium', 'Low']), 'Incorporated in design', 'Closed'])
    s.append(tbl(rows, [16, 24, 62, 16, 42, 18], fs=7.2))
    build(str(WORK_DIR / 'out' / 'vol7.pdf'), 'VII', 'Environmental, Social and Utility Reports', s)


# ======================================================================= VOLUME VI (drawings)
W, H = landscape(A3)
XS = {x['ch']: x for x in M['xs']}


def lat_off(ch):
    o = 0
    for c in CURVES:
        a, b = c['TS'] - 100, c['ST'] + 100
        if a <= ch <= b:
            t = (ch - a) / (b - a)
            o += (1 if c['dirn'] == 'LHS' else -1) * min(14, 3000 / c['R'] + c['delta'] / 6) * math.sin(math.pi * t) ** 2
    return o


def gl_at(ch):
    i = int((ch - START) // 50); i = min(i, len(M['xs']) - 2)
    a, b = M['xs'][i], M['xs'][i + 1]
    t = (ch - a['ch']) / 50
    return a['gl'] + (b['gl'] - a['gl']) * t


class Sheets:
    def __init__(self): self.items = []
    def add(self, no, title, fn, scale='NTS'): self.items.append(dict(no=no, title=title, fn=fn, scale=scale))


def frame(c, no, title, scale, n):
    c.setStrokeColor(colors.black); c.setLineWidth(1.4); c.rect(10 * mm, 10 * mm, W - 20 * mm, H - 20 * mm)
    c.setLineWidth(0.5); c.rect(14 * mm, 14 * mm, W - 28 * mm, H - 28 * mm)
    x0 = W - 14 * mm - 200 * mm; y0 = 14 * mm
    c.setLineWidth(0.8); c.rect(x0, y0, 200 * mm, 38 * mm)
    c.line(x0, y0 + 24 * mm, x0 + 200 * mm, y0 + 24 * mm); c.line(x0 + 130 * mm, y0, x0 + 130 * mm, y0 + 24 * mm)
    c.setFont('Helvetica-Bold', 7); c.drawString(x0 + 3 * mm, y0 + 33 * mm, 'NATIONAL HIGHWAYS AUTHORITY OF INDIA (FICTITIOUS) - 4-LANING OF NH-48E, KM 120+000 TO 168+500')
    c.setFont('Helvetica', 6.5); c.drawString(x0 + 3 * mm, y0 + 28 * mm, 'SYNTHETIC SAMPLE DPR - FOR SOFTWARE TESTING ONLY - NOT FOR CONSTRUCTION')
    c.setFont('Helvetica-Bold', 9); c.drawString(x0 + 3 * mm, y0 + 17 * mm, title[:78])
    c.setFont('Helvetica', 7); c.drawString(x0 + 3 * mm, y0 + 9 * mm, f"DRG NO: {no}"); c.drawString(x0 + 3 * mm, y0 + 3 * mm, f"SCALE: {scale}    REV: 0")
    c.drawString(x0 + 133 * mm, y0 + 17 * mm, 'Fictitious Consultants Pvt. Ltd.'); c.drawString(x0 + 133 * mm, y0 + 9 * mm, f"SHEET {n}")
    c.drawString(x0 + 133 * mm, y0 + 3 * mm, 'Volume VI - Drawings')


def T(c, x, y, t, fs=6.5, bold=False, anchor='l'):
    c.setFont('Helvetica-Bold' if bold else 'Helvetica', fs)
    {'l': c.drawString, 'c': c.drawCentredString, 'r': c.drawRightString}[anchor](x, y, t)


def draw_plan_profile(k):
    def fn(c):
        ch0, ch1 = k['ch0'], k['ch1']
        T(c, 40, H - 52, f"PLAN AND PROFILE - KM {fch(ch0)} TO {fch(ch1)}", 11, True)
        x0, wd = 120, W - 170
        sx = wd / 1000.0
        yc = H - 190
        cs = [q for q in CURVES if q['TS'] - 100 <= ch1 and q['ST'] + 100 >= ch0]
        ssx = [q for q in STR if ch0 <= q['ch'] < ch1]
        # curve annotations (top)
        for i, q in enumerate([q for q in CURVES if ch0 <= q['PI'] < ch1]):
            R_ = g('DW', q['id'], 'R', q['R'])
            T(c, x0 + 4, H - 70 - 9 * i, f"{q['id']}  R={R_} m  Ls={q['Ls']:.0f} m  e={q['e']:.1f}%  PI {fch(q['PI'])}  DELTA {q['delta']:.2f} DEG", 6.2)
        # plan strip
        c.setLineWidth(0.4)
        for off, dash in ((30, 1), (-30, 1), (11.75, 0), (-11.75, 0), (9.25, 0), (-9.25, 0), (2.25, 0), (-2.25, 0), (0, 2)):
            c.setDash([4, 3] if dash == 1 else [8, 3, 1, 3] if dash == 2 else [])
            p = c.beginPath()
            for i, ch in enumerate(range(int(ch0), int(ch1) + 1, 10)):
                x = x0 + (ch - ch0) * sx; y = yc + (off + lat_off(ch)) * 2.0
                (p.moveTo if i == 0 else p.lineTo)(x, y)
            c.drawPath(p, stroke=1, fill=0)
        c.setDash()
        T(c, x0, yc + 68, 'ROW BOUNDARY (60 m)', 5.5); T(c, x0, yc - 5, 'CENTRE LINE', 5.5)
        for ch in range(int(ch0), int(ch1) + 1, 100):
            x = x0 + (ch - ch0) * sx
            c.setLineWidth(0.3); c.line(x, yc - 66, x, yc - 72)
            T(c, x, yc - 80, fch(ch), 5.5, anchor='c')
        for i, b in enumerate(ssx):
            x = x0 + (b['ch'] - ch0) * sx
            c.setFillColor(colors.HexColor('#cfd8ea')); c.rect(x - 3, yc - 62, 6, 124, stroke=1, fill=1); c.setFillColor(colors.black)
            T(c, x, yc + 74 + (i % 4) * 8, f"{b['id']} {fch(b['ch'])}", 5.8, anchor='c')
        jj = [j for j in M['junctions'] if ch0 <= j['ch'] < ch1]
        for i, j in enumerate(jj):
            x = x0 + (j['ch'] - ch0) * sx
            c.setLineWidth(0.6); c.line(x, yc + 12, x, yc + 66 if j['side'] != 'RHS' else yc - 66)
            T(c, x, yc - 92 - (i % 3) * 8, f"{j['id']} TYPE {j['typ']}", 5.8, anchor='c')
        # profile
        pts = list(range(int(ch0), int(ch1) + 1, 10))
        fr = [frl(VIPS, ch) for ch in pts]; gl = [gl_at(ch) for ch in pts]
        zmin = min(min(fr), min(gl)) - 1.0; zmax = max(max(fr), max(gl)) + 1.0
        yb, hh = 190, 270
        spz = hh / (zmax - zmin)
        c.setLineWidth(0.25); c.setStrokeColor(colors.HexColor('#bbbbbb'))
        for i in range(6):
            yy = yb + hh * i / 5; c.line(x0, yy, x0 + wd, yy); T(c, x0 - 2, yy, f"{zmin + (zmax - zmin) * i / 5:.1f}", 5.5, anchor='r')
        for ch in range(int(ch0), int(ch1) + 1, 100):
            x = x0 + (ch - ch0) * sx; c.line(x, yb, x, yb + hh)
        c.setStrokeColor(colors.black)
        for series, col, w_ in ((gl, '#7a5230', 0.8), (fr, '#0b3d91', 1.2)):
            c.setStrokeColor(colors.HexColor(col)); c.setLineWidth(w_)
            p = c.beginPath()
            for i, (ch, z) in enumerate(zip(pts, series)):
                (p.moveTo if i == 0 else p.lineTo)(x0 + (ch - ch0) * sx, yb + (z - zmin) * spz)
            c.drawPath(p, stroke=1, fill=0)
        c.setStrokeColor(colors.black)
        T(c, x0 + 4, yb + hh + 6, 'PROFILE: BLUE = PROPOSED FRL, BROWN = EXISTING GROUND', 6.5, True)
        vv = [v for v in VIPS if ch0 <= v['ch'] < ch1 and v['g_out'] is not None]
        for i, v in enumerate(vv):
            x = x0 + (v['ch'] - ch0) * sx; zz = frl(VIPS, v['ch'])
            c.circle(x, yb + (zz - zmin) * spz, 2, stroke=1, fill=0)
            T(c, min(x, x0 + wd - 300), yb + 8 + (i % 3) * 8, f"{v['id']} CH {fch(v['ch'])} FRL {g('DW', v['id'], 'z', v['z']):.3f} m GRADE-OUT {v['g_out']:+.2f}%", 5.8)
        # data rows
        for lab, yy, fnc in (('GROUND LEVEL', 172, lambda ch: gl_at(ch)), ('FRL', 162, lambda ch: frl(VIPS, ch)), ('CUT(-)/FILL(+)', 152, lambda ch: frl(VIPS, ch) - gl_at(ch))):
            T(c, x0 - 2, yy, lab, 5.5, anchor='r')
            for ch in range(int(ch0), int(ch1) + 1, 100):
                T(c, x0 + (ch - ch0) * sx, yy, f"{fnc(ch):.2f}", 5.5, anchor='c')
    return fn


def draw_xs(chunk, kmi):
    def fn(c):
        T(c, 40, H - 50, f"CROSS-SECTIONS  CH {fch(chunk[0]['ch'])} TO {fch(chunk[-1]['ch'])}", 11, True)
        for idx, x in enumerate(chunk):
            col, row = idx % 5, idx // 5
            cx = 40 + col * 225 + 105; cy0 = H - 130 - row * 300 - 150
            offs = sorted(x['off'].items())
            zmin = min(min(v for _, v in offs), x['frl']) - 1.5
            sc_h, sc_v = 3.4, 12.0
            def P_(o, z): return cx + o * sc_h, cy0 + (z - zmin) * sc_v
            c.setStrokeColor(colors.HexColor('#7a5230')); c.setLineWidth(0.9)
            p = c.beginPath()
            for i, (o, z) in enumerate(offs):
                (p.moveTo if i == 0 else p.lineTo)(*P_(o, z))
            c.drawPath(p, stroke=1, fill=0)
            c.setStrokeColor(colors.HexColor('#0b3d91')); c.setLineWidth(1.1)
            hb = B_FORM / 2
            c.line(*P_(-hb, x['frl']), *P_(hb, x['frl']))
            for sgn in (-1, 1):
                gl_e = x['off'][int(sgn * 10)] if abs(hb) < 20 else x['gl']
                if x['frl'] > gl_e: xe = min(30, hb + 2 * (x['frl'] - gl_e))
                else: xe = min(30, hb + (gl_e - x['frl']))
                c.line(*P_(sgn * hb, x['frl']), *P_(sgn * xe, gl_e))
            c.setStrokeColor(colors.black)
            T(c, cx, cy0 + 150, f"CH {fch(x['ch'])}", 7, True, 'c')
            T(c, cx, cy0 + 141, f"FRL {x['frl']:.3f}  GL {x['gl']:.3f}", 6, anchor='c')
            T(c, cx, cy0 + 133, f"{'FILL' if x['h'] > 0 else 'CUT'} AREA {x['fill'] or x['cut']:.2f} SQM", 6, anchor='c')
    return fn


def draw_tcs(t):
    def fn(c):
        T(c, 60, H - 55, f"{t['id']} - {t['desc'].upper()}", 12, True)
        T(c, 60, H - 72, f"CARRIAGEWAY {t['cw']:.2f} | PAVED SHOULDER {t['ps']:.2f} | MEDIAN {t['med']:.2f} | EARTHEN SHOULDER {t['es']:.2f} | ROW {t['row']:.2f}", 8)
        cx, y0 = W / 2, H / 2 - 40; s_ = 14.0
        hw = t['med'] / 2
        def X(o): return cx + o * s_
        pieces = [(-hw - t['cw'] - t['ps'] - t['es'], -hw - t['cw'] - t['ps'], '#c9b08a', 'EARTHEN'), (-hw - t['cw'] - t['ps'], -hw - t['cw'], '#8c8c8c', 'PAVED'), (-hw - t['cw'], -hw, '#444444', 'CARRIAGEWAY'),
                  (-hw, hw, '#9bbf7a', 'MEDIAN'), (hw, hw + t['cw'], '#444444', 'CARRIAGEWAY'), (hw + t['cw'], hw + t['cw'] + t['ps'], '#8c8c8c', 'PAVED'),
                  (hw + t['cw'] + t['ps'], hw + t['cw'] + t['ps'] + t['es'], '#c9b08a', 'EARTHEN')]
        for a, b, col, nm in pieces:
            c.setFillColor(colors.HexColor(col)); c.rect(X(a), y0, (b - a) * s_, 18, stroke=1, fill=1)
            c.setFillColor(colors.black); T(c, (X(a) + X(b)) / 2, y0 - 12, f"{b - a:.2f}", 7, anchor='c'); T(c, (X(a) + X(b)) / 2, y0 + 24, nm, 5.5, anchor='c')
        T(c, cx, y0 - 40, f"TOTAL FORMATION WIDTH {sum(b - a for a, b, _, _ in pieces):.2f} M", 8, True, 'c')
        T(c, 60, 140, 'NOTES: 1. ALL DIMENSIONS IN METRES. 2. CAMBER 2.5% ON CARRIAGEWAY, 3.0% ON PAVED SHOULDER. 3. PAVEMENT COMPOSITION AS PER SCHEDULE B-6.', 7)
    return fn


def draw_gad(b, part=1):
    def fn(c):
        sp = g('DW', b['id'], 'spans', spans_str(b))
        T(c, 50, H - 52, f"{b['id']}  CH {fch(b['ch'])}  {b['name'].upper()}", 12, True)
        T(c, 50, H - 68, f"GENERAL ARRANGEMENT - SPANS {sp} M - OVERALL LENGTH {b['length']:.1f} M", 8)
        T(c, 50, H - 82, f"CLEAR WIDTH {b['width']:.2f} M PER CARRIAGEWAY" + (f" - VERTICAL CLEARANCE {b['clear']:.2f} M" if 'clear' in b else '') + f" - FOUNDATION {b['found'].upper()} - SKEW {b['skew']} DEG", 8)
        n = max(b['nspan'], 1); L = 1000.0; sx = L / (b['length'] if b['length'] else 1); x0 = 80; yd = H / 2 + 20
        if part == 1:
            c.setLineWidth(1); c.setFillColor(colors.HexColor('#d0d7e5'))
            c.rect(x0, yd, L, 22, stroke=1, fill=1); c.setFillColor(colors.black)
            for i in range(n + 1):
                xx = x0 + i * (L / n)
                c.rect(xx - 5, yd - 90, 10, 90, stroke=1, fill=0)
                if 'Pile' in b['found']:
                    for dx in (-8, 0, 8): c.line(xx + dx, yd - 90, xx + dx, yd - 150)
                T(c, xx, yd - 165, 'A1' if i == 0 else 'A2' if i == n else f'P{i}', 6.5, anchor='c')
                if i < n: T(c, xx + L / n / 2, yd + 30, f"{b['span']:.1f}", 6.5, anchor='c')
            if b.get('hfl'):
                c.setDash(6, 3); c.line(x0 - 20, yd - 70, x0 + L + 20, yd - 70); c.setDash(); T(c, x0 + L + 25, yd - 72, f"HFL {b['hfl']:.2f}", 6.5)
            T(c, x0, yd + 60, f"FRL {b['frl']:.2f} M", 7)
        else:
            T(c, 50, H - 106, f"{'PIER, PIER CAP AND PILE FOUNDATION DETAILS' if part == 2 else 'BEARING PEDESTAL AND EXPANSION JOINT DETAILS'} - {b['id']}", 10, True)
            if part == 2:
                # Left box: Pier + Pile cap + Bored Piles Elevation (Section A-A)
                bx, by, bw, bh_ = 80, 190, 480, 390
                c.setLineWidth(0.8); c.rect(bx, by, bw, bh_)
                c.setFillColor(colors.HexColor('#dde4f0'))
                c.rect(bx + 120, by + 275, 240, 36, stroke=1, fill=1)  # pier cap
                c.rect(bx + 205, by + 135, 70, 140, stroke=1, fill=1)  # pier stem
                c.rect(bx + 110, by + 95, 260, 40, stroke=1, fill=1)   # pile cap
                for px in (bx + 145, bx + 225, bx + 305):
                    c.rect(px, by + 25, 30, 70, stroke=1, fill=1)      # bored piles
                c.setFillColor(colors.black)
                T(c, bx + 240, by + 330, 'PIER CAP M35 (WIDTH 10.50 M)', 7, True, 'c')
                T(c, bx + 240, by + 205, 'CIRCULAR PIER 1.80 M DIA (M35)', 6.5, False, 'c')
                T(c, bx + 240, by + 112, f"PILE CAP 8.5 x 5.5 x 1.8 M | {b['found'].upper()}", 6.5, False, 'c')
                T(c, bx + 240, by + 12, f"SECTION A-A: SUBSTRUCTURE ELEVATION (FOUNDING DEPTH {b['fdepth']} M)", 7.5, True, 'c')
                # Right box: Cross-section & Reinforcement Schedule (Section B-B)
                rx, ry, rw, rh = 610, 190, 480, 390
                c.rect(rx, ry, rw, rh)
                c.setFillColor(colors.HexColor('#e6ecf5'))
                c.circle(rx + 240, ry + 245, 72, stroke=1, fill=1)
                c.setFillColor(colors.black)
                for ang_i in range(16):
                    ang = ang_i * 2 * math.pi / 16
                    c.circle(rx + 240 + 60 * math.cos(ang), ry + 245 + 60 * math.sin(ang), 2.5, stroke=1, fill=1)
                c.setDash(4, 2); c.circle(rx + 240, ry + 245, 60, stroke=1, fill=0); c.setDash()
                T(c, rx + 240, ry + 340, 'PIER / PILE REINFORCEMENT DETAIL', 7, True, 'c')
                T(c, rx + 240, ry + 140, 'MAIN BARS: 24 NOS T25 FE 500D | HELICAL LINKS: T10 @ 150 C/C', 6.5, False, 'c')
                T(c, rx + 240, ry + 120, f"CONCRETE COVER: 75 MM IN PILES, 50 MM IN PIER | CONCRETE M35", 6.5, False, 'c')
                T(c, rx + 240, ry + 12, 'SECTION B-B: CROSS-SECTION & REBAR CAGE', 7.5, True, 'c')
            else:
                # Part 3: Bearing Assembly & Strip Seal Expansion Joint
                bx, by, bw, bh_ = 80, 190, 480, 390
                c.setLineWidth(0.8); c.rect(bx, by, bw, bh_)
                c.setFillColor(colors.HexColor('#cfd8ea'))
                c.rect(bx + 120, by + 230, 240, 26, stroke=1, fill=1)  # top plate / girder soffit
                c.setFillColor(colors.HexColor('#8a9ab8'))
                c.rect(bx + 160, by + 185, 160, 45, stroke=1, fill=1)  # pot-ptfe / elastomeric pad
                c.setFillColor(colors.HexColor('#dde4f0'))
                c.rect(bx + 110, by + 125, 260, 60, stroke=1, fill=1)  # RCC pedestal M40
                c.setFillColor(colors.black)
                T(c, bx + 240, by + 275, f"BEARING TYPE: {b.get('bearing', 'ELASTOMERIC').upper()}", 7, True, 'c')
                T(c, bx + 240, by + 150, 'RCC BEARING PEDESTAL M40 + ANCHOR BOLTS', 6.5, False, 'c')
                T(c, bx + 240, by + 12, 'DETAIL A: BEARING & PEDESTAL ASSEMBLY', 7.5, True, 'c')
                rx, ry, rw, rh = 610, 190, 480, 390
                c.rect(rx, ry, rw, rh)
                c.setFillColor(colors.HexColor('#d0d7e5'))
                c.rect(rx + 60, ry + 190, 155, 70, stroke=1, fill=1)   # left deck slab
                c.rect(rx + 265, ry + 190, 155, 70, stroke=1, fill=1)  # right deck slab
                c.setFillColor(colors.HexColor('#444444'))
                c.rect(rx + 215, ry + 235, 50, 25, stroke=1, fill=1)   # strip seal joint
                c.setFillColor(colors.black)
                T(c, rx + 240, ry + 285, 'MODULAR STRIP SEAL EXPANSION JOINT (MOVEMENT +/- 40 MM)', 6.8, True, 'c')
                T(c, rx + 240, ry + 165, '65 MM BC WEARING COAT | LOOP ANCHORS @ 250 MM C/C', 6.5, False, 'c')
                T(c, rx + 240, ry + 12, 'DETAIL B: DECK EXPANSION JOINT & WEARING COAT', 7.5, True, 'c')
    return fn


def draw_generic(title, notes, boxes=3):
    def fn(c):
        T(c, 60, H - 55, title.upper(), 12, True)
        for i, n in enumerate(notes):
            T(c, 60, H - 78 - i * 11, n, 7.5)
        tu = title.upper()
        subtitles = ['TYPICAL PLAN / LAYOUT', 'CROSS-SECTIONAL ELEVATION', 'CONSTRUCTION & REINFORCEMENT NOTES']
        if 'DRAINAGE' in tu:
            subtitles = ['TRAPEZOIDAL LINED SIDE DRAIN (M20)', 'CATCH PIT & CHUTE ARRANGEMENT', 'STONE PITCHING & TOE WALL DETAIL']
        elif 'FURNITURE' in tu:
            subtitles = ['W-BEAM CRASH BARRIER ELEVATION', 'OVERHEAD GANTRY / SIGNAGE POST', 'THERMOPLASTIC MARKINGS & STUDS']
        elif 'PAVEMENT' in tu:
            subtitles = ['FLEXIBLE PAVEMENT CRUST LAYERS', 'WIDENING & SCARIFICATION JOINT', 'SUBGRADE & SHOULDER EDGE DETAIL']
        elif 'RETAINING' in tu or 'BREAST' in tu:
            subtitles = ['CANTILEVER RETAINING WALL SECTION', 'WEEP HOLE & FILTER MEDIA DETAIL', 'HILL BREAST WALL & CATCH DRAIN']
        elif 'CULVERT' in tu:
            subtitles = ['LONGITUDINAL BARREL SECTION', 'HEADWALL & FLARED WINGWALL PLAN', 'APRON & CURTAIN WALL SCOUR DETAIL']
        elif 'TOLL' in tu:
            subtitles = ['8-LANE TOLL PLAZA LAYOUT PLAN', 'TOLL BOOTH ISLAND & PROTECTION', 'CANOPY & OVERHEAD CLEARANCE (6.0 M)']
        elif 'JN-' in tu or 'TYPE' in tu:
            subtitles = ['JUNCTION GEOMETRY & SLIP ROAD PLAN', 'TRAFFIC ISLAND & CHANNELISATION', 'SIGHT TRIANGLE & SIGNAGE LAYOUT']

        for i in range(boxes):
            bx, by, bw, bh_ = 75 + i * 360, 210, 325, 345
            c.setLineWidth(0.9); c.setStrokeColor(colors.black); c.rect(bx, by, bw, bh_)
            c.setLineWidth(0.45)
            # Draw domain-specific vector geometry inside each detail frame
            if 'PAVEMENT' in tu and i == 0:
                layers = [('BC 40 mm', '#2e2e2e', 24), ('DBM 130 mm', '#555555', 42), ('WMM 250 mm', '#8f8f8f', 64), ('GSB 200 mm', '#b8a98e', 52), ('SUBGRADE 500 mm', '#d6c6a5', 70)]
                yy = by + bh_ - 55
                for lnm, col, hh in layers:
                    yy -= hh
                    c.setFillColor(colors.HexColor(col)); c.rect(bx + 35, yy, 255, hh, stroke=1, fill=1)
                    c.setFillColor(colors.white if col in ('#2e2e2e', '#555555') else colors.black)
                    T(c, bx + 162, yy + hh / 2 - 3, lnm, 7, True, 'c')
                c.setFillColor(colors.black)
            elif 'DRAINAGE' in tu and i == 0:
                p = c.beginPath()
                p.moveTo(bx + 45, by + 260); p.lineTo(bx + 95, by + 260); p.lineTo(bx + 125, by + 135); p.lineTo(bx + 200, by + 135); p.lineTo(bx + 230, by + 260); p.lineTo(bx + 280, by + 260)
                c.setLineWidth(1.4); c.drawPath(p, stroke=1, fill=0); c.setLineWidth(0.45)
                T(c, bx + 162, by + 115, 'BASE 600 MM | DEPTH 750 MM | M20 RCC', 6.5, False, 'c')
                T(c, bx + 162, by + 185, 'FLOW SECTION (n = 0.015)', 6.5, True, 'c')
            elif ('RETAINING' in tu or 'BREAST' in tu) and i == 0:
                c.setFillColor(colors.HexColor('#cfd8ea'))
                p = c.beginPath()
                p.moveTo(bx + 85, by + 70); p.lineTo(bx + 255, by + 70); p.lineTo(bx + 255, by + 100); p.lineTo(bx + 165, by + 100)
                p.lineTo(bx + 145, by + 290); p.lineTo(bx + 120, by + 290); p.lineTo(bx + 120, by + 100); p.lineTo(bx + 85, by + 100); p.close()
                c.drawPath(p, stroke=1, fill=1); c.setFillColor(colors.black)
                for wy in (140, 190, 240):
                    c.line(bx + 118, by + wy, bx + 162, by + wy)
                T(c, bx + 205, by + 195, 'FILTER MEDIA +', 6, False, 'c')
                T(c, bx + 205, by + 183, 'WEEP HOLES @ 1.5M', 6, False, 'c')
            elif 'FURNITURE' in tu and i == 0:
                for px in (bx + 70, bx + 160, bx + 250):
                    c.setFillColor(colors.HexColor('#9aa4b2')); c.rect(px - 6, by + 95, 12, 140, stroke=1, fill=1)
                c.setFillColor(colors.HexColor('#d0d7e5')); c.rect(bx + 35, by + 195, 255, 28, stroke=1, fill=1)
                c.setFillColor(colors.black)
                T(c, bx + 162, by + 245, 'W-BEAM RAIL (3 MM THICK) | POST @ 2.0 M C/C', 6.3, True, 'c')
                T(c, bx + 162, by + 75, 'HEIGHT ABOVE FRL: 750 MM | EMBEDMENT 1100 MM', 6.3, False, 'c')
            elif 'CULVERT' in tu and i == 0:
                c.setFillColor(colors.HexColor('#dde4f0')); c.rect(bx + 55, by + 115, 215, 130, stroke=1, fill=1)
                c.setFillColor(colors.white); c.rect(bx + 75, by + 135, 175, 90, stroke=1, fill=1)
                c.setFillColor(colors.black)
                T(c, bx + 162, by + 178, 'CLEAR VENT OPENING (M25 RCC)', 6.5, True, 'c')
                T(c, bx + 162, by + 95, '300 MM WALL / SLAB + PCC M15 BEDDING', 6.3, False, 'c')
            elif 'TOLL' in tu and i == 0:
                for ln_i in range(4):
                    ly = by + 95 + ln_i * 48
                    c.setFillColor(colors.HexColor('#e2e6ee')); c.rect(bx + 35, ly, 255, 24, stroke=1, fill=1)
                    c.setFillColor(colors.HexColor('#8a9ab8')); c.rect(bx + 125, ly + 26, 75, 14, stroke=1, fill=1)
                c.setFillColor(colors.black)
                T(c, bx + 162, by + 305, '4 + 4 TOLL LANES (3.5 M) & 2.2 M ISLANDS', 6.3, True, 'c')
            elif ('JN-' in tu or 'TYPE' in tu) and i == 0:
                c.setFillColor(colors.HexColor('#d8dee9'))
                c.rect(bx + 30, by + 150, 265, 65, stroke=1, fill=1)
                c.rect(bx + 135, by + 185, 55, 120, stroke=1, fill=1)
                c.setFillColor(colors.black)
                T(c, bx + 162, by + 180, 'MAIN NH-48E 4-LANE CARRIAGEWAY', 6.2, True, 'c')
                T(c, bx + 162, by + 115, 'TURNING RADII R >= 15 M | ACCEL/DECEL TAPER', 6.2, False, 'c')
            else:
                for j in range(1, 5):
                    yy = by + j * 62
                    c.line(bx + 20, yy, bx + bw - 20, yy)
                c.rect(bx + 45, by + 100, bw - 90, 150, stroke=1, fill=0)
                c.line(bx + 45, by + 100, bx + bw - 45, by + 250)
                c.line(bx + 45, by + 250, bx + bw - 45, by + 100)
                T(c, bx + bw / 2, by + 275, subtitles[i % len(subtitles)], 6.5, True, 'c')
                T(c, bx + bw / 2, by + 75, 'SPECIFICATIONS AS PER MORTH / IRC STANDARDS', 6.0, False, 'c')
            T(c, bx + bw / 2, by - 16, f"DETAIL {chr(65 + i)}: {subtitles[i % len(subtitles)]}", 7.2, True, 'c')
    return fn


def draw_lap(v):
    def fn(c):
        T(c, 50, H - 52, f"LAND PLAN - {v['id']} {v['name'].upper()} (TEHSIL {v['tehsil'].upper()})", 12, True)
        T(c, 50, H - 68, f"CH {fch(v['ch0'])} TO {fch(v['ch1'])} - AREA TO BE ACQUIRED {v['area']:.4f} HA - PLOTS {v['plots']}", 8)
        pl = [p for p in M['plots'] if p['vid'] == v['id']]
        cols = 16
        for i, p in enumerate(pl):
            x = 50 + (i % cols) * 69; y = H - 120 - (i // cols) * 40
            c.setFillColor(colors.HexColor('#f2efe4')); c.rect(x, y, 66, 36, stroke=1, fill=1); c.setFillColor(colors.black)
            T(c, x + 3, y + 25, f"SNO {p['sno']}", 5.8); T(c, x + 3, y + 16, f"{p['area']:.4f} HA", 5.8); T(c, x + 3, y + 7, p['side'] + ' ' + p['ltype'][:5], 5.2)
    return fn


def draw_key_plan(c):
    T(c, 60, H - 55, 'KEY PLAN - NH-48E KM 120+000 TO 168+500', 12, True)
    x0, wd = 80, W - 160; y = H / 2
    c.setLineWidth(2); c.line(x0, y, x0 + wd, y)
    for a, b, t, v in SECT:
        T(c, x0 + (a - START + b - START) / 2 / LEN * wd, y + 18, f"{t.upper()} ({v} KM/H)", 7, True, 'c')
    for ch in range(START, END + 1, 4000):
        xx = x0 + (ch - START) / LEN * wd; c.line(xx, y - 4, xx, y + 4); T(c, xx, y - 14, fch(ch), 6, anchor='c')
    for b in STR:
        if b['type'] in ('MJB', 'ROB', 'FLY', 'TOLL'):
            xx = x0 + (b['ch'] - START) / LEN * wd; c.circle(xx, y + 50 + (hash(b['id']) % 3) * 10 * 0, 3, stroke=1, fill=1)
            T(c, xx, y + 56 + (zlib.crc32(b['id'].encode()) % 4) * 9, b['id'], 6, anchor='c')


def vol6():
    S = Sheets()
    S.add('VI/KEY/01', 'KEY PLAN', draw_key_plan)
    for t in M['tcs']: S.add(f"VI/TCS/{t['id']}", f"TYPICAL CROSS SECTION {t['id']}", draw_tcs(t), '1:100')
    for k in M['km']: S.add(f"VI/PP/{k['i']:02d}", f"PLAN AND PROFILE KM {fch(k['ch0'])} - {fch(k['ch1'])}", draw_plan_profile(k), 'H 1:2500 V 1:250')
    xs = M['xs']
    for i in range(0, len(xs), 10):
        ch = xs[i:i + 10]
        S.add(f"VI/XS/{i // 10 + 1:03d}", f"CROSS SECTIONS CH {fch(ch[0]['ch'])} - {fch(ch[-1]['ch'])}", draw_xs(ch, i), '1:200')
    for b in NONCV:
        t = b['type']
        if t == 'TOLL':
            for j in range(3): S.add(f"VI/TOLL/{j + 1:02d}", f"TOLL PLAZA LAYOUT PART {j + 1} - {b['id']} CH {fch(b['ch'])}", draw_generic(f"{b['id']} CH {fch(b['ch'])} TOLL PLAZA 8 LANES - PART {j + 1}", ['TOLL PLAZA PLAN, CANOPY AND BOOTH DETAILS', 'ISLAND WIDTH 2.2 M, LANE WIDTH 3.5 M']))
            continue
        if b['id'] in M['gad_missing']: continue
        parts = 3 if t in ('MJB', 'FLY') else 2 if t == 'ROB' else 1
        for pt in range(1, parts + 1):
            S.add(f"VI/GAD/{b['id']}" + ('' if pt == 1 else f"-{pt}"), f"{'GENERAL ARRANGEMENT' if pt == 1 else 'DETAILS'} - {b['id']}" + ('' if pt == 1 else f" (PART {pt})"), draw_gad(b, pt), '1:200')
    for i in range(10): S.add(f"VI/CUL/{i + 1:02d}", f"STANDARD CULVERT DRAWING {i + 1}", draw_generic(f"STANDARD DRAWING OF {'BOX' if i < 6 else 'PIPE'} CULVERT - TYPE {i + 1}", ['LONGITUDINAL SECTION, CROSS SECTION AND REINFORCEMENT DETAILS', 'HEADWALL AND WINGWALL AS PER STANDARD']))
    majors = [j for j in M['junctions'] if j['cat'] == 'Major'][:12]
    for j in majors: S.add(f"VI/JN/{j['id']}", f"JUNCTION LAYOUT {j['id']}", draw_generic(f"{j['id']} TYPE {j['typ']} AT CH {fch(j['ch'])}", [f"CONNECTING ROAD: {j['road'].upper()}", f"TREATMENT: {j['treat'].upper()}"]))
    for i in range(8): S.add(f"VI/DR/{i + 1:02d}", f"DRAINAGE DETAILS {i + 1}", draw_generic(f"DRAINAGE DETAIL SHEET {i + 1}", ['LINED SIDE DRAIN, CATCH PIT, CHUTE AND TOE WALL DETAILS']))
    for i in range(8): S.add(f"VI/RF/{i + 1:02d}", f"ROAD FURNITURE DETAILS {i + 1}", draw_generic(f"ROAD FURNITURE SHEET {i + 1}", ['SIGNS, MARKINGS, CRASH BARRIER AND DELINEATOR DETAILS']))
    for i in range(4): S.add(f"VI/PV/{i + 1:02d}", f"PAVEMENT DETAILS {i + 1}", draw_generic(f"PAVEMENT COMPOSITION AND WIDENING DETAILS {i + 1}", ['CRUST LAYERS AS PER SCHEDULE B-6']))
    for i in range(4): S.add(f"VI/RW/{i + 1:02d}", f"RETAINING WALL DETAILS {i + 1}", draw_generic(f"RETAINING / BREAST WALL DETAILS {i + 1}", ['HILL SECTION PROTECTION WORKS']))
    for v in M['villages']:
        if v['id'] in M['lap_missing']: continue
        S.add(f"VI/LAP/{v['id']}", f"LAND PLAN - {v['id']} ({v['name']})", draw_lap(v), '1:2000')
    # index entries
    entries = [(it['no'], it['title'], i) for i, it in enumerate(S.items)]
    extra = [('VI/GAD/MNB-10', 'GENERAL ARRANGEMENT DRAWING - MNB-10', None)] + [(f"VI/LAP/{v}", f"LAND PLAN - {v}", None) for v in M['lap_missing']]
    rows_per = 62
    allrows = entries + extra
    n_idx = math.ceil(len(allrows) / rows_per)
    cv = cv_.Canvas(str(WORK_DIR / 'out' / 'vol6.pdf'), pagesize=(W, H))
    cv.setTitle('Synthetic DPR - Volume VI - Drawings')
    pg = 0
    for ip in range(n_idx):
        pg += 1
        frame(cv, f"VI/INDEX/{ip + 1:02d}", 'INDEX OF DRAWINGS', 'NTS', pg)
        T(cv, 50, H - 52, f"INDEX OF DRAWINGS (PAGE {ip + 1} OF {n_idx})", 12, True)
        T(cv, 50, H - 72, 'DRG NO', 7.5, True); T(cv, 250, H - 72, 'TITLE', 7.5, True); T(cv, 700, H - 72, 'SHEET', 7.5, True); T(cv, 760, H - 72, 'REMARKS', 7.5, True)
        for r, (no, title, idx) in enumerate(allrows[ip * rows_per:(ip + 1) * rows_per]):
            y = H - 86 - r * 10.8
            T(cv, 50, y, no, 7); T(cv, 250, y, title, 7)
            T(cv, 700, y, str(n_idx + idx + 1) if idx is not None else '-', 7); T(cv, 760, y, '' if idx is not None else 'Not provided', 7)
        cv.showPage()
    for i, it in enumerate(S.items):
        pg += 1
        it['fn'](cv)
        frame(cv, it['no'], it['title'], it['scale'], pg)
        cv.showPage()
    cv.save()
    print('built vol6', pg, 'pages')


if __name__ == '__main__':
    import sys
    {'5': vol5, '6': vol6, '7': vol7}[sys.argv[1]]()
