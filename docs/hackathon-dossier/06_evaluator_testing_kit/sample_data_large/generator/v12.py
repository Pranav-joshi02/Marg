from common import *

TC_ = M['traffic']
CNT = {}
for _s in STR: CNT[_s['type']] = CNT.get(_s['type'], 0) + 1
CURVES, VIPS = M['curves'], M['vips']
PV = M['pave']


def tstat(ch0, ch1):
    return [c for c in CURVES if ch0 <= c['PI'] < ch1], [s for s in STR if ch0 <= s['ch'] < ch1], [j for j in M['junctions'] if ch0 <= j['ch'] < ch1]


# ======================================================================= VOLUME I
def vol1():
    s = cover('I', 'MAIN REPORT', 'Executive summary - Project description - Surveys - Design summary - Cost - Implementation',
              extra=[P('Date of submission: 14-Jun-2026', COV2)])
    # approval page
    blank = OV.get(('MR', 'approval', 'blank'), False)
    s += [PageBreak(), P('DOCUMENT CONTROL AND APPROVAL', H1S),
          tbl([['Role', 'Name / Designation', 'Signature / Date'], ['Prepared by', 'Team Leader, Fictitious Consultants Pvt. Ltd.', 'signed 12-Jun-2026'],
               ['Reviewed by', 'Highway Engineer (synthetic)', 'signed 13-Jun-2026']], [40, 90, 50], fs=8.5, zebra=False),
          SP(14), P('Checked by : ____________________________   Date : ____________'), P('Approved by : ____________________________   Date : ____________'),
          SP(10), P('Disclaimer: this volume forms part of a synthetic sample DPR created solely to test automated DPR review and validation tools. '
                    'No real project, authority decision or engineering design is represented.')] if blank else []
    s += toc()
    # abbreviations
    s += H1('ABBREVIATIONS')
    ab = [('AADT', 'Annual Average Daily Traffic'), ('BOQ', 'Bill of Quantities'), ('BC', 'Bituminous Concrete'), ('CBR', 'California Bearing Ratio'),
          ('CVPD', 'Commercial Vehicles Per Day'), ('DBM', 'Dense Bituminous Macadam'), ('DPR', 'Detailed Project Report'), ('FRL', 'Finished Road Level'),
          ('GAD', 'General Arrangement Drawing'), ('GSB', 'Granular Sub-Base'), ('HFL', 'High Flood Level'), ('IRC', 'Indian Roads Congress'),
          ('LVUP', 'Light Vehicle Underpass'), ('MoRTH', 'Ministry of Road Transport and Highways'), ('MSA', 'Million Standard Axles'),
          ('PCU', 'Passenger Car Unit'), ('PUP', 'Pedestrian Underpass'), ('ROB', 'Road Over Bridge'), ('ROW', 'Right of Way'), ('TCS', 'Typical Cross Section'),
          ('VDF', 'Vehicle Damage Factor'), ('VUP', 'Vehicular Underpass'), ('WMM', 'Wet Mix Macadam')]
    s.append(tbl([['Abbreviation', 'Expansion']] + [list(a) for a in ab], [40, 140], fs=8.5))

    # ---- Ch 1
    nmnb = g('MR', 'SUMMARY', 'nmnb', CNT['MNB'])
    la = g('MR', 'SUMMARY', 'la', CA['la_ha'])
    tpc_cr = CA['tpc'] / 1e7
    mr_tpc = round(tpc_cr + 18.45, 2)
    mr_cpk = round(tpc_cr / (LEN / 1000) * 1.08, 2)
    s += H1('1. EXECUTIVE SUMMARY')
    s.append(P(f"This Detailed Project Report (DPR) covers the four-laning with paved shoulders of the Khed - Shirur section of NH-48E (a fictitious highway) "
               f"from Km 120+000 to Km 168+500, a length of {LEN / 1000:.3f} km. The corridor traverses plain, rolling and hilly terrain and carries mixed traffic with a "
               f"significant share of commercial vehicles. The report is organised in seven volumes: main report, design report, technical schedules, survey and investigation "
               f"reports, bill of quantities and cost estimate, drawings, and environmental, social and utility reports."))
    s.append(P("The existing two-lane road has deteriorated in several stretches and cannot cater to the projected traffic. Capacity augmentation to four lanes with a 4.5 m median, "
               "2.5 m paved shoulders and a 60 m right of way is proposed, together with grade separators at major crossings, bypass-free alignment improvements and project facilities."))
    s.append(CAPT('Table 1.1: Salient features of the project'))
    sal = [['Project highway', 'NH-48E (fictitious)'], ['Section', 'Khed - Shirur'], ['Start chainage', '120+000'], ['End chainage', '168+500'],
           ['Length (km)', f"{LEN / 1000:.3f}"], ['Terrain', 'Plain 23.5 km / Rolling 17.0 km / Hilly 8.0 km (approx.)'],
           ['Design speed (km/h)', 'Plain 100 / Rolling 80 / Hilly 60'], ['Carriageway configuration', '4-lane divided, 2 x 7.0 m, paved shoulder 2.5 m, median 4.5 m'],
           ['Right of way (m)', '60.0'], ['Major bridges', str(CNT['MJB'])], ['Minor bridges', str(nmnb)], ['Culverts', str(CNT['CV'])],
           ['Vehicular underpasses', str(CNT['VUP'])], ['Light vehicle underpasses', str(CNT['LVUP'])], ['Pedestrian underpasses', str(CNT['PUP'])],
           ['Road over rail bridges', str(CNT['ROB'])], ['Flyovers', str(CNT['FLY'])], ['Toll plazas', str(CNT['TOLL'])],
           ['At-grade junctions', str(len(M['junctions']))], ['Horizontal curves', str(len(CURVES))],
           ['Land to be acquired (ha)', f"{la:.2f}"], ['Civil cost (Rs crore)', f"{CA['civil_true'] / 1e7:.2f}"],
           ['Total project cost (Rs crore)', f"{mr_tpc:.2f}"], ['Cost per km (Rs crore)', f"{mr_cpk:.2f}"]]
    s.append(tbl([['Parameter', 'Value']] + sal, [70, 110], fs=8))

    # ---- Ch 2
    s += H1('2. PROJECT BACKGROUND AND OBJECTIVES')
    for t in [
        "The Khed - Shirur section forms a link in the national highway network connecting agricultural hinterland, industrial clusters and two railway junctions. "
        "Over the last decade traffic on the corridor has grown steadily, and the present two-lane carriageway operates beyond its design service volume during peak periods.",
        "The objectives of the project are to improve mobility and safety, reduce vehicle operating costs and travel time, remove bottlenecks at railway level crossings and "
        "major junctions, and provide a uniform four-lane standard with paved shoulders along the entire length.",
        "The scope of the DPR comprises traffic surveys and demand forecast, topographic and geotechnical investigations, geometric and pavement design, design of structures, "
        "drainage and hydrology, road safety and furniture, environmental and social impact assessment, utility identification, cost estimation, economic and financial analysis, "
        "and preparation of tender drawings and technical schedules.",
        "The consultant carried out reconnaissance, a detailed corridor survey and a series of field investigations between August and October 2026. Draft findings were "
        "presented to the authority and the observations received have been incorporated.",
    ]:
        s.append(P(t))
    s.append(H2('2.1 Methodology'))
    for t in ["The study followed a structured approach: inventory of existing facilities, traffic characteristics, identification of improvement proposals, design, quantification and costing, "
              "followed by economic and financial appraisal. Each step is documented in the relevant volume with calculation sheets, tables and drawings.",
              "Data used in this report were collected from field surveys, published records and design calculations. Where assumptions have been made these are stated in the "
              "respective chapters and annexures."]:
        s.append(P(t))

    # ---- Ch 3
    s += H1('3. PROJECT CORRIDOR AND EXISTING ROAD')
    s.append(P("The corridor starts at Km 120+000 and runs generally from south-west to north-east. Villages and small settlements are located along the road, with "
               f"{len(M['villages'])} revenue villages affected by land acquisition. The existing carriageway width varies between 5.5 m and 10.0 m with earthen shoulders in most stretches."))
    s.append(CAPT('Table 3.1: Terrain classification and design speed'))
    s.append(tbl([['From', 'To', 'Terrain', 'Design speed (km/h)', 'Length (m)']] + [[fch(a), fch(b), t, str(v), f"{b - a:,}"] for a, b, t, v in SECT], [30, 30, 40, 40, 30], fs=8))
    s.append(CAPT('Table 3.2: Villages along the corridor'))
    s.append(tbl([['Village ID', 'Village', 'From Ch', 'To Ch', 'Tehsil']] + [[v['id'], v['name'], fch(v['ch0']), fch(v['ch1']), v['tehsil']] for v in M['villages']],
                 [25, 50, 30, 30, 40], fs=7))
    s.append(H2('3.1 Existing pavement condition'))
    iri = [i['iri'] for i in M['inv']]
    poor = sum(1 for i in M['inv'] if i['cond'] == 'Poor')
    s.append(P(f"Roughness measurements on the existing carriageway (100 m segments) range from {min(iri):.2f} to {max(iri):.2f} m/km IRI, with an average of {sum(iri) / len(iri):.2f} m/km. "
               f"{poor} of {len(M['inv'])} segments were classified as poor on visual and structural evaluation. Kilometre-wise inventory sheets are given in Annexure A."))

    # ---- Ch 4
    s += H1('4. TRAFFIC SURVEYS AND DEMAND FORECAST')
    s.append(P("Classified volume counts were conducted for seven consecutive days at six locations, supplemented by origin-destination and axle load surveys. Hourly counts are given in Volume IV."))
    s.append(CAPT('Table 4.1: Summary of classified volume counts (average of survey days)'))
    s.append(tbl([['Station', 'Chainage', 'ADT (veh/day)', 'ADT (PCU/day)', 'CVPD']] +
                 [[t['id'], fch(t['ch']), f"{sum(t['adt']):,.0f}", f"{t['pcu']:,.0f}", f"{t['cvpd']:,.0f}"] for t in TC_], [28, 30, 38, 38, 30], fs=8, right=(2, 3, 4)))
    s.append(CAPT('Table 4.2: Projected commercial vehicles per day (growth 6.5% p.a.)'))
    yrs = list(range(2026, 2050))
    s.append(tbl([['Year'] + [p['id'] for p in PV]] + [[str(y)] + [f"{p['cvpd'] * 1.065 ** (y - 2026):,.0f}" for p in PV] for y in yrs], [25, 35, 35, 35], fs=7.5, right=(1, 2, 3)))

    # ---- Ch 5
    s += H1('5. ENGINEERING SURVEYS AND INVESTIGATIONS')
    for t in [f"A topographic survey using total station and GNSS control was carried out along the corridor. Ground levels were recorded at 50 m intervals along the centreline "
              f"with offsets of 10, 20 and 30 m on either side ({len(M['xs'])} cross-sections). Temporary benchmarks were established at 500 m intervals.",
              f"Subgrade soil samples were collected at every 500 m ({len(M['soil']) + 1} locations) and tested for gradation, Atterberg limits, standard Proctor density and soaked CBR. "
              f"The 10th percentile soaked CBR for the three homogeneous pavement sections ranges from {min(p['cbr'] for p in PV)} to {max(p['cbr'] for p in PV)} per cent.",
              f"Geotechnical investigations were carried out at all major structures; {len(M['bh'])} boreholes are reported in Volume IV. Hydrological investigations were "
              f"carried out for each bridge and culvert.",
              f"Material surveys identified {len(M['sources'])} quarries and borrow areas within 40 km of the corridor; test results are tabulated in Volume IV."]:
        s.append(P(t))

    # ---- Ch 6
    s += H1('6. DESIGN STANDARDS AND PAVEMENT DESIGN')
    s.append(P("The project highway is designed in accordance with IRC:SP:84 (manual for four-laning of highways), IRC:73 (geometric design standards for rural highways), "
               "IRC:37-2012 (guidelines for the design of flexible pavements), IRC:6 (loads and load combinations), IRC:112 (concrete road bridges), IRC:78 (foundations) "
               "and the MoRTH Specifications for Road and Bridge Works."))
    s.append(CAPT('Table 6.1: Adopted pavement composition'))
    s.append(tbl([['Section', 'From', 'To', 'MSA', 'BC (mm)', 'DBM (mm)', 'WMM (mm)', 'GSB (mm)']] +
                 [[p['id'], fch(p['ch0']), fch(p['ch1']), f"{p['msa']:.1f}", p['BC'], p['DBM'], p['WMM'], p['GSB']] for p in PV], [18, 24, 24, 22, 22, 22, 22, 22], fs=8))
    s.append(P("Pavement design traffic has been computed from the base-year commercial vehicle counts, a growth rate of 6.5% per annum, a design life of 20 years, a lane distribution "
               "factor of 0.75 and section-specific vehicle damage factors. Detailed computations are in Volume II."))

    # ---- Ch 7
    s += H1('7. GEOMETRIC DESIGN SUMMARY')
    s.append(P(f"The horizontal alignment comprises {len(CURVES)} circular curves with transition curves; the radii range from {min(c['R'] for c in CURVES)} m to {max(c['R'] for c in CURVES)} m. "
               f"The vertical profile has {len(VIPS)} points of intersection with gradients between {min(abs(v['g_out']) for v in VIPS[:-1]):.2f}% and {max(abs(v['g_out']) for v in VIPS[:-1]):.2f}%. "
               "Design values for each curve are given in Volume II, Table 2.1 and Table 3.1."))
    s.append(CAPT('Table 7.1: Typical cross-sections'))
    s.append(tbl([['TCS', 'Description', 'Carriageway (m)', 'Paved shldr (m)', 'Median (m)']] + [[t['id'], t['desc'][:58], f"{t['cw']:.1f}", f"{t['ps']:.1f}", f"{t['med']:.1f}"] for t in M['tcs']],
                 [18, 92, 24, 24, 22], fs=7.5))

    # ---- Ch 8
    s += H1('8. STRUCTURES')
    s.append(P("Structures include bridges, grade separators, underpasses and culverts. Major bridges are founded on bored cast-in-situ piles and carry twin PSC girder superstructures. "
               "A summary of structures is given below; complete data are in Volume II and in the technical schedules."))
    s.append(CAPT('Table 8.1: Summary of structures'))
    s.append(tbl([['Type', 'Number']] + [[TYPE_NAME[k], str(v)] for k, v in CNT.items()], [80, 30], fs=8))
    s.append(CAPT('Table 8.2: Major and minor bridges'))
    s.append(tbl([['ID', 'Chainage', 'Crossing', 'Spans (m)', 'Length (m)', 'Foundation']] +
                 [[b['id'], fch(b['ch']), b['name'][:22], spans_str(b), f"{b['length']:.1f}", b['found']] for b in STR if b['type'] in ('MJB', 'MNB')],
                 [20, 24, 46, 28, 24, 38], fs=7.5))
    s.append(CAPT('Table 8.3: Grade separators and underpasses'))
    s.append(tbl([['ID', 'Type', 'Chainage', 'Span (m)', 'Clearance (m)']] +
                 [[b['id'], TYPE_NAME[b['type']], fch(b['ch']), spans_str(b), f"{b.get('clear', 0):.2f}"] for b in STR if b['type'] in ('ROB', 'FLY', 'VUP', 'LVUP', 'PUP')],
                 [20, 55, 28, 30, 30], fs=7.5))

    # ---- Ch 9-11
    s += H1('9. DRAINAGE AND HYDROLOGY')
    s.append(P(f"Cross drainage across the {LEN / 1000:.3f} km corridor is provided by {CNT['CV']} culverts at an average spacing of {LEN / CNT['CV']:.0f} m, in addition to "
               f"{CNT['MJB']} major bridges and {CNT['MNB']} minor bridges across perennial and seasonal streams. Hydrological design discharges have been estimated using the rational method "
               "for small catchments (< 25 sq km) and the synthetic unit hydrograph method for larger catchments, adopting a 50-year return period for culverts/minor bridges and a 100-year "
               "return period for major bridges with a minimum freeboard of 1.2 m above Design High Flood Level (HFL)."))
    s.append(P("Surface runoff from the 4-lane carriageway and paved shoulders is collected via trapezoidal RCC M20 lined side drains (0.6 m base width, 0.75 m depth, Manning's n = 0.015) "
               "in built-up stretches and cutting sections, and unlined earthen toe drains in rural embankment stretches, discharging into nearby cross-drainage structures through chutes and catch pits."))
    cv_types = {}
    for _c in CVS:
        cv_types.setdefault(_c['kind'], []).append(_c)
    s.append(CAPT('Table 9.1: Summary of cross-drainage structures'))
    s.append(tbl([['Structure / Culvert Type', 'Count', 'Size / Span Range', 'Typical Barrel / Deck Width', 'Design Basis']] +
                 [[k, str(len(v)), f"{min(x['cells'] for x in v)}–{max(x['cells'] for x in v)} cell/row",
                   f"{min(x['barrel'] for x in v):.0f}–{max(x['barrel'] for x in v):.0f} m", 'IRC:SP:13 (50-yr flood)']
                  for k, v in sorted(cv_types.items())] +
                 [['Minor Bridges (MNB)', str(CNT['MNB']), '10–75 m total length', '2 x 12.0 m twin', 'IRC:5 / IRC:78 (50-yr flood)'],
                  ['Major Bridges (MJB)', str(CNT['MJB']), '150–540 m total length', '2 x 12.0 m twin', 'IRC:5 / IRC:78 (100-yr flood)']],
                 [44, 16, 40, 38, 42], fs=7.8))
    s.append(CAPT('Table 9.2: Longitudinal drainage provisions'))
    s.append(tbl([['Corridor Stretch / TCS', 'Drain Type', 'Lining / Material', 'Design Capacity', 'Outfall Arrangement'],
                  ['Built-up stretches (TCS-5)', 'Covered rectangular RCC drain', 'RCC M20 with precast slab cover', '5-yr urban storm', 'Connected to nearest culvert/nala'],
                  ['Cutting sections (TCS-2)', 'Open trapezoidal lined drain', 'RCC M20, 100 mm thick', '10-yr storm', 'Chutes & energy dissipaters at outfalls'],
                  ['Hill section (TCS-3)', 'Hill-side catchwater & lined toe drain', 'RCC M20 + stone pitching', '10-yr storm', 'Cross-culvert inlet chambers'],
                  ['Rural embankment (TCS-1)', 'Unlined trapezoidal toe drain', 'Turfed earthen section', '10-yr storm', 'Natural drainage channels']],
                 [40, 38, 36, 26, 40], fs=7.5))

    s += H1('10. ROAD SAFETY AND ROAD FURNITURE')
    s.append(P("Road safety engineering has been integrated across the corridor in accordance with IRC:SP:84, IRC:67 (Road Signs), IRC:35 (Road Markings), and MoRTH Section 800 specifications. "
               "W-beam metal crash barriers are provided continuously on embankments higher than 3.0 m, along steep horizontal curves, and on all bridge/flyover approaches; RCC crash barriers "
               "are provided on all bridge decks and grade separators."))
    s.append(P("Traffic calming measures including rumble strips, solar blinkers, pedestrian guard rails, zebra crossings, and overhead gantry signs are proposed at built-up stretches, schools, "
               "and major junctions. An independent Stage-2 Road Safety Audit (48 formal observations across alignment, junctions, pedestrian facilities, and signage) was conducted and all observations "
               "have been addressed in the final design (Volume VII, Section 8)."))
    rf_rows = {r['code']: r for r in M['boq'] if r['chap'] == 'CH-10' and r['dup_of'] is None}
    s.append(CAPT('Table 10.1: Summary of road safety and furniture provisions'))
    s.append(tbl([['Code', 'Safety Element / Furniture Item', 'Unit', 'Quantity', 'Specification / Standard'],
                  ['RF-601', 'Metal beam crash barrier (W-beam)', rf_rows['RF-601']['unit'], f"{rf_rows['RF-601']['qty']:,.0f}", 'MoRTH Cl. 811 / IRC:119'],
                  ['RF-602', 'Retro-reflective cautionary, regulatory & informatory signs', rf_rows['RF-602']['unit'], f"{rf_rows['RF-602']['qty']:,.0f}", 'IRC:67 Type XI sheeting'],
                  ['RF-603', 'Thermoplastic road markings (lane, edge, arrows)', rf_rows['RF-603']['unit'], f"{rf_rows['RF-603']['qty']:,.0f}", 'IRC:35 / MoRTH Cl. 803'],
                  ['RF-604', 'Kilometre, 5th-km and hectometre stones', rf_rows['RF-604']['unit'], f"{rf_rows['RF-604']['qty']:,.0f}", 'IRC:8 / MoRTH Cl. 801'],
                  ['RF-605', 'Raised pavement markers (road studs) & delineators', rf_rows['RF-605']['unit'], f"{rf_rows['RF-605']['qty']:,.0f}", 'IRC:35 / MoRTH Cl. 804'],
                  ['MS-804', 'High-mast & highway street lighting poles', 'no', '140', 'Schedule-C / IS:1944']],
                 [18, 68, 14, 28, 52], fs=7.8, right=(3,)))

    s += H1('11. ENVIRONMENTAL AND SOCIAL ASPECTS')
    n_fell = sum(1 for t in M['trees'] if t['act'] == 'Fell')
    n_trans = sum(1 for t in M['trees'] if t['act'] == 'Transplant')
    emp_tot = sum(r['amt'] for r in M['boq'] if r['chap'] == 'CH-12')
    s.append(P(f"An Environmental Impact Assessment (EIA) and Social Impact Assessment (SIA) have been carried out along the {LEN / 1000:.3f} km corridor. No national park, wildlife sanctuary, "
               "or biosphere reserve falls within a 10 km radial buffer of the alignment. Baseline air quality (PM10, PM2.5, NO2, SO2), ambient noise (day/night), surface/groundwater, and soil "
               "samples were monitored at 24 locations."))
    s.append(P(f"The project requires felling of {n_fell} trees and transplantation of {n_trans} trees (total {len(M['trees'])} trees within the proposed formation). Compensatory avenue and median "
               f"plantation of 17,500 saplings (exceeding 1:10 ratio) with 3-year maintenance is included in the EMP. Land acquisition of {CA['la_ha']:.2f} ha affects {len(M['villages'])} revenue villages "
               f"and {len(M['plots'])} land parcels, and {len(M['poles'])} utility assets require shifting. Full schedules and R&R entitlements are documented in Volume VII."))
    s.append(CAPT('Table 11.1: Environmental, social and utility impact summary'))
    s.append(tbl([['Aspect / Component', 'Key Metric / Scope', 'Mitigation / Management Measure', 'Reference'],
                  ['Roadside vegetation', f"{len(M['trees'])} trees ({n_fell} fell, {n_trans} transplant)", '17,500 compensatory trees + 3-yr maintenance', 'Vol VII, Sec 3'],
                  ['Land acquisition (LA)', f"{CA['la_ha']:.2f} ha across {len(M['villages'])} villages ({len(M['plots'])} plots)", 'RFCTLARR Act 2013 compensation & solatium', 'Vol VII, Sec 4'],
                  ['Resettlement & rehab (R&R)', '110 affected structures surveyed', 'Replacement cost + R&R assistance package', 'Vol VII, Sec 6'],
                  ['Utility shifting', f"{len(M['poles'])} utility items (11kV/33kV/LT/water/OFC)", f"Estimated shifting cost Rs {CA['util'] / 1e7:.2f} crore", 'Vol VII, Sec 5'],
                  ['Baseline environmental monitoring', '24 air & noise stations; 12 water stations', 'Quarterly air/noise & half-yearly water audits', 'Vol VII, Sec 1-2'],
                  ['EMP budget allocation', f"Rs {emp_tot / 1e7:.2f} crore (Chapter 12 BOQ)", 'Plantation, transplantation & noise barriers', 'Vol V, Ch 12']],
                 [42, 48, 56, 34], fs=7.5))

    # ---- Ch 12-14
    s += H1('12. COST ESTIMATE')
    s.append(P(f"The capital cost estimate has been prepared from detailed engineering quantities derived from the Volume II designs and Volume VI drawings, priced using item-wise Rate Analysis "
               "(Volume V, Section 6) built from current Schedule of Rates / market basic rates for materials, machinery, and labour plus 15% contractor overheads and 10% contractor profit. "
               f"The total civil construction cost (Chapters 1 to 12) is Rs {CA['civil_true'] / 1e7:.2f} crore."))
    s.append(P("Non-civil project components comprise contingency (3.0%), agency charges (3.0%), independent supervision consultancy (2.5%), land acquisition compensation assessed at Rs 1.20 crore/ha, "
               "escalation during construction, and utility shifting. Complete BOQ line items, measurement sheets, bar bending schedules, and rate analyses are presented in Volume V."))
    s.append(CAPT('Table 12.1: Chapter-wise civil cost summary'))
    ch_rows = [['Chapter', 'Description', 'BOQ Items', 'Amount (Rs)', 'Amount (Rs crore)', '% Share']]
    for ch_code, ch_name in CHAP_NAMES.items():
        ch_items = [r for r in M['boq'] if r['chap'] == ch_code]
        ch_amt = sum(r['amt'] for r in ch_items)
        ch_rows.append([ch_code, ch_name, str(len(ch_items)), inr(ch_amt), f"{ch_amt / 1e7:.2f}", f"{ch_amt / CA['civil_true'] * 100:.1f}%"])
    ch_rows.append(['TOTAL', 'Civil Construction Cost (Chapters 1–12)', str(len(M['boq'])), inr(CA['civil_true']), f"{CA['civil_true'] / 1e7:.2f}", '100.0%'])
    s.append(tbl(ch_rows, [18, 66, 18, 34, 26, 18], fs=7.5, right=(2, 3, 4, 5)))
    s += H1('13. ECONOMIC AND FINANCIAL ANALYSIS')
    s.append(P("Economic analysis has been carried out for a 30-year period using vehicle operating cost and value of time savings, discounted at 12%. The economic internal rate of return is computed for "
               "the base case and sensitivity scenarios."))
    rows = [['Year', 'Capital cost', 'O&M cost', 'VOC savings', 'Time savings', 'Net benefit']]
    capc = CA['civil_true'] / 1e7
    for y in range(0, 31):
        cap = capc * (0.4 if y == 1 else 0.6 if y == 2 else 0)
        om = 0 if y < 3 else capc * 0.012
        voc = 0 if y < 3 else capc * 0.052 * 1.05 ** (y - 3)
        ts_ = 0 if y < 3 else capc * 0.021 * 1.05 ** (y - 3)
        rows.append([str(2026 + y), f"{cap:,.2f}", f"{om:,.2f}", f"{voc:,.2f}", f"{ts_:,.2f}", f"{voc + ts_ - cap - om:,.2f}"])
    s.append(CAPT('Table 13.1: Economic cash flow (Rs crore)'))
    s.append(tbl(rows, [20, 30, 30, 30, 30, 30], fs=7.5, right=(1, 2, 3, 4, 5)))
    s.append(P("The EIRR for the base case exceeds the threshold of 12% required for national highway projects. Sensitivity analysis for a 15% increase in cost and a 15% decrease in benefits "
               "also yields an EIRR above the threshold."))
    s += H1('14. IMPLEMENTATION PLAN')
    s.append(P("The project is proposed to be implemented over 30 months from the Appointed Date, divided into three balanced civil construction packages to facilitate concurrent execution and "
               "timely completion. Pre-construction activities—including 3D/3G land acquisition notifications, utility shifting estimates/deposits, tree felling permissions, Stage-I forest clearance, "
               "and railway GAD/CRS approvals for ROB-01 and ROB-02—are scheduled for completion prior to the Appointed Date."))
    s.append(CAPT('Table 14.1: Construction packaging summary'))
    s.append(tbl([['Package', 'From', 'To', 'Length (km)', 'Duration (months)', 'Key Major Structures']] +
                 [['Package-1', '120+000', '136+000', '16.000', '30', 'TOLL-01, MJB-01, MNB-01 to MNB-06'],
                  ['Package-2', '136+000', '152+000', '16.000', '30', 'MJB-02, MJB-03, FLY-01, ROB-01, MNB-07 to MNB-10'],
                  ['Package-3', '152+000', '168+500', '16.500', '30', 'MJB-04, MJB-05, FLY-02, ROB-02, MNB-11 to MNB-14']],
                 [24, 22, 22, 24, 28, 60], fs=7.8))
    s.append(SP(6))
    s.append(CAPT('Table 14.2: Phased project milestone schedule (from Appointed Date)'))
    s.append(tbl([['Milestone', 'Target Timeline', 'Physical Progress Target', 'Key Deliverables / Gate'],
                  ['Pre-construction', 'M-6 to M0', 'LA >= 80%, clearances', '3G awards, utility shifting start, ROB GAD approval'],
                  ['Milestone I', 'M0 + 6 months', '10% cumulative', 'Site clearance, culvert substructures, piling start'],
                  ['Milestone II', 'M0 + 15 months', '35% cumulative', 'Subgrade 60%, GSB/WMM 40%, bridge piers & abutments'],
                  ['Milestone III', 'M0 + 24 months', '75% cumulative', 'DBM/BC 70%, PSC girder launching, ROB/flyover decks'],
                  ['Substantial Completion', 'M0 + 30 months', '100% cumulative', 'Wearing coat, safety furniture, toll plaza commissioning, COD']],
                 [34, 28, 38, 80], fs=7.5))
    s.append(P("Quality assurance and quality control will be governed by a three-tier inspection mechanism: contractor field laboratory testing per MoRTH Section 900, Independent Engineer "
               "verification audits, and periodic third-party NQM/NHAI quality inspections."))

    # ---- Annexure A: km-wise inventory
    s += H1('ANNEXURE A: KILOMETRE-WISE ROAD INVENTORY')
    s.append(P("This annexure presents one detailed inventory sheet for each of the 49 kilometres from Km 120+000 to Km 168+500. Each sheet records the terrain classification, design speed, "
               "proposed Typical Cross-Section (TCS), pavement section, structures, horizontal curves, junctions, earthwork quantities (from Volume IV cross-sections), and 100 m sub-segment "
               "condition parameters including existing carriageway width, pavement distress rating, left/right wheelpath International Roughness Index (IRI), cracking percentage, shoulder type, "
               "adjacent land use, and drainage status."))
    s.append(CAPT('Table A.1: Corridor-wide existing pavement condition and terrain summary'))
    sum_rows = [['Terrain Zone', 'Km Count', 'Good (100 m)', 'Fair (100 m)', 'Poor (100 m)', 'Mean IRI (m/km)', 'Total Fill (cum)', 'Total Cut (cum)']]
    for _terr in ('Plain', 'Rolling', 'Hilly'):
        _kms = [k for k in M['km'] if k['terr'] == _terr]
        _segs = [i for i in M['inv'] if i['terr'] == _terr]
        sum_rows.append([
            _terr, str(len(_kms)),
            str(sum(1 for x in _segs if x['cond'] == 'Good')),
            str(sum(1 for x in _segs if x['cond'] == 'Fair')),
            str(sum(1 for x in _segs if x['cond'] == 'Poor')),
            f"{sum(x['iri'] for x in _segs) / max(len(_segs), 1):.2f}",
            f"{sum(k['fill'] for k in _kms):,.0f}",
            f"{sum(k['cut'] for k in _kms):,.0f}",
        ])
    sum_rows.append([
        'All Terrain', str(len(M['km'])),
        str(sum(1 for x in M['inv'] if x['cond'] == 'Good')),
        str(sum(1 for x in M['inv'] if x['cond'] == 'Fair')),
        str(sum(1 for x in M['inv'] if x['cond'] == 'Poor')),
        f"{sum(x['iri'] for x in M['inv']) / len(M['inv']):.2f}",
        f"{sum(k['fill'] for k in M['km']):,.0f}",
        f"{sum(k['cut'] for k in M['km']):,.0f}",
    ])
    s.append(tbl(sum_rows, [24, 18, 20, 20, 20, 24, 27, 27], fs=7.5, right=(1, 2, 3, 4, 5, 6, 7)))
    for k in M['km']:
        terr = g('MR', f"KM{k['i']}", 'terr', k['terr'])
        cs, ss, js = tstat(k['ch0'], k['ch1'])
        s += sheet(f"Km {fch(k['ch0'])} to {fch(k['ch1'])} (Kilometre {k['i']})")
        s.append(tbl([['From', 'To', 'Terrain', 'Design speed (km/h)', 'TCS', 'Pavement section']] + [[fch(k['ch0']), fch(k['ch1']), terr, str(k['V']), k['tcs'], k['pave']]],
                     [28, 28, 28, 38, 24, 34], fs=8, zebra=False))
        s.append(SP(4))
        s.append(P(f"Structures: {', '.join(x['id'] + ' (' + fch(x['ch']) + ')' for x in ss) or 'none'}."))
        s.append(P(f"Horizontal curves: {', '.join(c['id'] for c in cs) or 'none'}. Junctions: {', '.join(j['id'] for j in js) or 'none'}."))
        s.append(P(f"Earthwork (from cross-sections): fill {k['fill']:,.0f} cum, cut {k['cut']:,.0f} cum."))
        rows = [['From', 'To', 'Exist. width (m)', 'Condition', 'IRI-L', 'IRI-R', 'Crack (%)', 'Shoulder', 'Land use', 'Drain']]
        for i in M['inv']:
            if k['ch0'] <= i['ch0'] < k['ch1']:
                rows.append([fch(i['ch0']), fch(i['ch1']), f"{i['ew']:.1f}", i['cond'], f"{i['iri']:.2f}", f"{i['iri_r']:.2f}", f"{i['crack']:.1f}", i['sh'], i['land'], i['drain']])
        s.append(tbl(rows, [19, 19, 20, 17, 14, 14, 15, 24, 24, 14], fs=7))
    build(str(WORK_DIR / 'out' / 'vol1.pdf'), 'I', 'Main Report', s)


# ======================================================================= VOLUME II
def vol2():
    s = cover('II', 'DESIGN REPORT', 'Geometric design - Pavement design - Drainage and culverts - Structures')
    s += toc()
    s += H1('1. DESIGN STANDARDS')
    s.append(P("This volume presents the design of the project highway. Design standards follow IRC:SP:84, IRC:73, IRC:37 and the other codes listed in Volume I. "
               "The key requirements adopted are summarised in Table 1.1."))
    s.append(CAPT('Table 1.1: Key geometric design requirements'))
    rq = [['Minimum radius (ruling), 100 / 80 / 60 km/h', '360 / 230 / 130 m', 'IRC:73'], ['Maximum superelevation', '7.0 %', 'IRC:73'],
          ['Limiting gradient plain/rolling/hilly', '3.3 / 3.3 / 6.0 %', 'IRC:SP:84'], ['Ruling gradient plain/rolling/hilly', '2.5 / 2.5 / 5.0 %', 'IRC:SP:84'],
          ['Minimum K crest 100 / 80 / 60 km/h', '74 / 33 / 18', 'SSD based'], ['Minimum K sag 100 / 80 / 60 km/h', '42 / 25 / 17', 'SSD based'],
          ['VUP / LVUP / PUP vertical clearance', '5.5 / 3.5 / 2.5 m', 'IRC:SP:84'], ['Minimum pipe culvert diameter', '1.2 m', 'IRC:SP:13'],
          ['Median width', '4.5 m (min.)', 'IRC:SP:84'], ['Right of way', '60 m', 'Schedule-B'], ['Bridge clear width per carriageway', '12.0 m (min.)', 'Schedule-B']]
    s.append(tbl([['Parameter', 'Value', 'Reference']] + rq, [90, 50, 40], fs=8))
    s.append(CAPT('Table 1.2: Design speed by terrain'))
    s.append(tbl([['From', 'To', 'Terrain', 'Design speed (km/h)']] + [[fch(a), fch(b), t, str(v)] for a, b, t, v in SECT], [35, 35, 40, 40], fs=8.5))

    # ---- horizontal
    s += H1('2. HORIZONTAL ALIGNMENT')
    s.append(P("The horizontal alignment has been designed with circular curves and clothoid transitions. Superelevation is computed for 75 per cent of the design speed and limited to 7 per cent. "
               "Table 2.1 lists the curve data; a design sheet for each curve follows."))
    s.append(CAPT('Table 2.1: Horizontal curve schedule'))
    rows = [['Curve', 'PI Ch', 'Delta (deg)', 'R (m)', 'Ls (m)', 'e (%)', 'TS', 'SC', 'CS', 'ST', 'Lc (m)', 'Dir']]
    for c in CURVES:
        rows.append([c['id'], fch(c['PI']), f"{c['delta']:.2f}", f"{c['R']:.0f}", f"{g('DR', c['id'], 'Ls', c['Ls']):.0f}", f"{g('DR', c['id'], 'e', c['e']):.1f}",
                     fch(c['TS']), fch(c['SC']), fch(c['CS']), fch(c['ST']), f"{c['Lc']:.1f}", c['dirn']])
    s.append(tbl(rows, [14, 17, 15, 12, 12, 11, 17, 17, 17, 17, 14, 10], fs=6.8))
    for c in CURVES:
        mn = REG['min_radius'][c['V']]
        s += sheet(f"Curve {c['id']} : Design Sheet")
        s += lines([('Design speed, V (km/h)', c['V']), ('Terrain', c['terr']), ('Radius of curve, R (m)', f"{c['R']:.0f}"), ('Deflection angle, Delta (deg)', f"{c['delta']:.2f}"),
                    ('Required superelevation, e_req (%)', f"{c['e_req']:.2f}"), ('Superelevation provided, e (%)', f"{g('DR', c['id'], 'e', c['e']):.1f}"),
                    ('Transition length required, Ls (m)', f"{c['Ls']:.0f}"), ('Transition length provided, Ls (m)', f"{g('DR', c['id'], 'Ls', c['Ls']):.0f}"),
                    ('Minimum radius for design speed (m)', mn), ('Direction of curve', c['dirn'])])
        s.append(SP(6))
        s.append(CAPT('Curve elements'))
        s.append(tbl([['Element', 'Chainage / value'], ['PI', fch(c['PI'])], ['TS (tangent to spiral)', fch(c['TS'])], ['SC (spiral to curve)', fch(c['SC'])],
                      ['CS (curve to spiral)', fch(c['CS'])], ['ST (spiral to tangent)', fch(c['ST'])], ['Circular curve length Lc (m)', f"{c['Lc']:.2f}"],
                      ['Total tangent length Ts (m)', f"{c['Ts']:.2f}"], ['Shift S (m)', f"{c['shift']:.3f}"]], [70, 60], fs=8))
        s.append(SP(6))
        s.append(CAPT('Superelevation development along transition'))
        n = int(c['Ls'] // 10) + 1
        rr_ = [['Chainage', 'Distance from TS (m)', 'Superelevation (%)']]
        for i in range(n + 1):
            d = min(c['Ls'], i * 10)
            rr_.append([fch(c['TS'] + d), f"{d:.0f}", f"{2.5 + (c['e'] - 2.5) * d / c['Ls']:.2f}" if d > c['Ls'] / 3 else '2.50 (adverse camber removed)' if d > 0 else '2.50'])
        s.append(tbl(rr_, [40, 45, 55], fs=7.5))
        s.append(SP(6))
        ssd = {100: 180, 80: 120, 60: 90}[c['V']]
        m = c['R'] - c['R'] * math.cos(ssd / (2 * c['R']))
        s.append(P(f"Sight distance check: stopping sight distance {ssd} m; clearance to obstruction required on inside of curve m = {m:.2f} m. The 60 m ROW provides adequate "
                   "lateral clearance for the typical cross-section."))

    # ---- vertical
    s += H1('3. VERTICAL ALIGNMENT')
    s.append(P("The profile has been designed to keep gradients within the ruling values as far as practicable and to provide vertical curves meeting stopping sight distance. "
               "Table 3.1 gives the schedule of points of intersection; a sheet with computation for each vertical curve follows."))
    s.append(CAPT('Table 3.1: Vertical alignment schedule'))
    rows = [['VIP', 'Chainage', 'FRL (m)', 'Grade in (%)', 'Grade out (%)', 'A (%)', 'Type', 'K', 'L (m)', 'Terrain']]
    for v in VIPS:
        rows.append([v['id'], fch(v['ch']), f"{v['z']:.3f}", '-' if v['g_in'] is None else f"{v['g_in']:+.2f}", '-' if v['g_out'] is None else f"{v['g_out']:+.2f}",
                     f"{v['A']:.2f}", v['typ'], '-' if v['K'] is None else str(v['K']), f"{v['L']}" if v['L'] else '-', v['terr']])
    s.append(tbl(rows, [17, 20, 20, 19, 20, 13, 14, 11, 13, 18], fs=6.8))
    for v in VIPS[1:-1]:
        s += sheet(f"Vertical curve {v['id']} : Design Sheet")
        s += lines([('Chainage of VIP', fch(v['ch'])), ('FRL at VIP (m)', f"{v['z']:.3f}"), ('Grade in (%)', f"{v['g_in']:+.2f}"), ('Grade out (%)', f"{v['g_out']:+.2f}"),
                    ('Algebraic difference A (%)', f"{v['A']:.2f}"), ('Curve type', v['typ']), ('K value', v['K']), ('Minimum K required', v['K_min']),
                    ('Length of vertical curve L (m)', v['L']), ('Design speed (km/h)', v['V'])])
        L = v['L']; b = v['ch'] - L / 2; e = v['ch'] + L / 2
        g1, g2 = v['g_in'] / 100, v['g_out'] / 100
        zb = v['z'] - g1 * L / 2
        s.append(P(f"BVC {fch(b)} (elev. {zb:.3f} m); EVC {fch(e)} (elev. {v['z'] + g2 * L / 2:.3f} m)."))
        rows = [['Chainage', 'Tangent level (m)', 'Offset y (m)', 'FRL (m)']]
        x = 0.0
        while x <= L + 1e-6:
            y = (g2 - g1) / (2 * L) * x * x
            rows.append([fch(b + x), f"{zb + g1 * x:.3f}", f"{y:+.3f}", f"{zb + g1 * x + y:.3f}"])
            x += 20 if x + 20 <= L else (L - x if L - x > 1e-6 else 1e9)
        s.append(tbl(rows, [35, 40, 35, 35], fs=7.5))

    # ---- cross-section
    s += H1('4. CROSS-SECTION ELEMENTS')
    s.append(P("Typical cross-sections have been developed for embankment, cutting, hill, junction, built-up, bridge approach, flyover and toll plaza situations. "
               "Table 4.1 lists the elements; Table 4.2 gives the section applicable in each kilometre."))
    s.append(CAPT('Table 4.1: Typical cross-section elements'))
    s.append(tbl([['TCS', 'Description', 'Carriageway (m)', 'Paved shoulder (m)', 'Median (m)', 'Earthen shldr (m)', 'ROW (m)']] +
                 [[t['id'], t['desc'][:44], f"{t['cw']:.1f}", f"{t['ps']:.1f}", f"{t['med']:.1f}", f"{t['es']:.1f}", f"{t['row']:.1f}"] for t in M['tcs']],
                 [15, 66, 17, 18, 15, 17, 14], fs=7))
    s.append(CAPT('Table 4.2: Applicable TCS by kilometre'))
    s.append(tbl([['Km', 'From', 'To', 'Terrain', 'TCS', 'Fill (cum)', 'Cut (cum)']] + [[str(k['i']), fch(k['ch0']), fch(k['ch1']), k['terr'], k['tcs'], f"{k['fill']:,.0f}", f"{k['cut']:,.0f}"] for k in M['km']],
                 [12, 25, 25, 25, 18, 28, 28], fs=7, right=(5, 6)))
    s.append(SP(6))
    s.append(P("Cross-fall of 2.5% is adopted on the main carriageway and 3.0% on paved and earthen shoulders in tangent stretches, transitioning smoothly over the spiral length at horizontal curves. "
               "Side slopes are 2H:1V in embankment up to 3 m height (protected with turfing) and 1H:1V or steeper with retaining/breast walls in hill/cutting stretches. Reinforced Earth (RE) wall "
               "approaches (TCS-6) are adopted at all VUPs, LVUPs, flyovers, and ROBs to minimise land acquisition."))

    # ---- pavement
    s += H1('5. PAVEMENT DESIGN')
    s.append(P("Flexible pavement design follows IRC:37. Design traffic is computed as N = 365 x A x [((1+r)^n - 1)/r] x D x F, where A is the initial commercial vehicle count in the year of opening, "
               "r the annual growth rate, n the design life, D the lane distribution factor and F the vehicle damage factor."))
    s.append(CAPT('Table 5.1: Base-year traffic at survey stations'))
    s.append(tbl([['Station', 'Chainage', 'ADT PCU', 'CVPD']] + [[t['id'], fch(t['ch']), f"{t['pcu']:,.0f}", f"{t['cvpd']:,.0f}"] for t in TC_], [30, 30, 35, 35], fs=8, right=(2, 3)))
    s.append(CAPT('Table 6.2: Design traffic computation'))
    rows = [['Section', 'CVPD (base)', 'A (opening)', 'r', 'n (yr)', 'D', 'VDF', 'Design MSA', 'Subgrade CBR (%)']]
    for p in PV:
        rows.append([p['id'], f"{p['cvpd']:.0f}", f"{p['A']:.0f}", f"{p['r']:.3f}", str(p['n']), f"{p['D']:.2f}", f"{p['vdf']:.1f}", f"{g('DR', p['id'], 'msa', round(p['msa'], 1))}", f"{p['cbr']:.1f}"])
    s.append(tbl(rows, [18, 22, 22, 14, 14, 12, 14, 26, 28], fs=7.5))
    s.append(CAPT('Table 6.3: Pavement crust composition'))
    rows = [['Section', 'From', 'To', 'Design MSA', 'BC (mm)', 'DBM (mm)', 'WMM (mm)', 'GSB (mm)', 'Total (mm)']]
    for p in PV:
        dbm = g('DR', p['id'], 'dbm', p['DBM'])
        rows.append([p['id'], fch(p['ch0']), fch(p['ch1']), f"{g('DR', p['id'], 'msa', round(p['msa'], 1))}", p['BC'], dbm, p['WMM'], p['GSB'], p['BC'] + dbm + p['WMM'] + p['GSB']])
    s.append(tbl(rows, [16, 20, 20, 22, 18, 18, 18, 18, 18], fs=7.5))
    s.append(SP(6))
    s.append(P("Design subgrade resilient modulus is derived from the 10th-percentile soaked CBR of each homogeneous section (IRC:37 correlation: Mr = 10 x CBR for CBR <= 5% and "
               "17.6 x CBR^0.64 for CBR > 5%). Bituminous layers adopt VG-40 binder (resilient modulus 3,000 MPa at 35 deg C), WMM base is compacted to 98% MDD over a 200 mm GSB drainage/filter layer, "
               "and fatigue/rutting strains at critical interfaces are checked for 90% reliability."))
    s.append(P("Overlay design for the existing pavement and design of widening are given in Annexure 5A (not reproduced in this synthetic sample)."))

    # ---- drainage / culverts
    s += H1('6. DRAINAGE AND CULVERT DESIGN')
    s.append(P("Design discharge for each culvert has been estimated by the rational method; the vent size is checked for headwater depth not exceeding the permissible value. "
               "Table 9.1 gives the design summary for every culvert."))
    s.append(CAPT('Table 9.1: Culvert design summary'))
    rows = [['ID', 'Chainage', 'Type', 'Size (m)', 'Barrel length (m)', 'Q design (cumec)', 'Vent area (sqm)']]
    for c in CVS:
        if c['id'] in M['dr_cv_skip']: continue
        rq_ = random.Random(int(c['id'][3:]))
        q = round(rq_.uniform(1.5, 14), 2)
        area = c['cells'] * c['bw'] * c['bh'] if c['kind'] != 'Pipe' else c['cells'] * 3.14159 * c['dia'] ** 2 / 4
        rows.append([c['id'], fch(c['ch']), c['kind'], c['size'], f"{c['barrel']:.1f}", f"{q:.2f}", f"{area:.2f}"])
    s.append(tbl(rows, [18, 22, 18, 50, 26, 26, 24], fs=7))

    # ---- structures
    s += H1('7. STRUCTURES')
    s.append(P("Design of structures has been carried out as per IRC:5, IRC:6, IRC:112 and IRC:78. Table 7.1 summarises the main parameters; structure design sheets follow."))
    s.append(CAPT('Table 7.1: Summary of structures (excluding culverts)'))
    rows = [['ID', 'Type', 'Chainage', 'Spans (m)', 'Length (m)', 'Width (m)', 'Clear. (m)', 'Foundation', 'Depth (m)', 'HFL (m)']]
    for b in NONCV:
        hfl = g('DR', b['id'], 'hfl', b['hfl']) if b.get('hfl') else None
        rows.append([b['id'], b['type'], fch(b['ch']), spans_str(b), f"{b['length']:.1f}", f"{b['width']:.2f}", clr_str(b, 'DR'), b['found'][:14], str(b['fdepth']), f"{hfl:.2f}" if hfl else '-'])
    s.append(tbl(rows, [14, 11, 18, 20, 15, 14, 14, 29, 14, 16], fs=6.6))
    for b in NONCV:
        if b['type'] == 'TOLL': continue
        hfl = g('DR', b['id'], 'hfl', b['hfl']) if b.get('hfl') else None
        s += sheet(f"Structure design sheet {b['id']} ({TYPE_NAME[b['type']]})")
        s += lines([('Chainage', fch(b['ch'])), ('Span arrangement (m)', spans_str(b)), ('Overall length (m)', f"{b['length']:.1f}"),
                    ('Clear width per carriageway (m)', f"{b['width']:.2f}"), ('Vertical clearance (m)', clr_str(b, 'DR')), ('Foundation type', b['found']),
                    ('Foundation depth (m)', b['fdepth']), ('HFL (m)', f"{hfl:.2f}" if hfl else 'Not applicable'), ('Superstructure', b['super_']), ('Skew (deg)', b['skew']),
                    ('Crossing / feature', b['name']), ('Bearings', b.get('bearing', 'Not applicable'))])
        s.append(SP(6))
        s.append(CAPT('Design basis'))
        s.append(tbl([['Item', 'Adopted'], ['Design codes', 'IRC:5, IRC:6, IRC:112, IRC:78'], ['Live load', 'Two lanes Class 70R / three lanes Class A (governing)'],
                      ['Seismic zone', 'Zone III (synthetic)'], ['Concrete grade (sub / super)', 'M30 / M35 (PSC girders M45)'], ['Reinforcement', 'Fe 500D'],
                      ['Exposure condition', 'Moderate'], ['Design life', '100 years']], [70, 110], fs=8))
        if b['type'] in ('MJB', 'ROB', 'FLY'):
            s += sheet(f"Structure design sheet {b['id']} - substructure summary")
            rq_ = random.Random(zlib.crc32(b['id'].encode()) % 10000)
            rows = [['Support', 'Vertical load (kN)', 'Longitudinal (kN)', 'Transverse (kN)', 'Moment (kNm)', 'Piles', 'Pile load (kN)']]
            for i in range(b['nspan'] + 1):
                rows.append([('A1' if i == 0 else 'A2' if i == b['nspan'] else f"P{i}"), f"{rq_.uniform(9000, 21000):,.0f}", f"{rq_.uniform(600, 1800):,.0f}",
                             f"{rq_.uniform(400, 1200):,.0f}", f"{rq_.uniform(5000, 16000):,.0f}", '6', f"{rq_.uniform(2500, 3400):,.0f}"])
            s.append(tbl(rows, [18, 28, 28, 28, 28, 14, 28], fs=7.5))
    build(str(WORK_DIR / 'out' / 'vol2.pdf'), 'II', 'Design Report', s)


if __name__ == '__main__':
    import sys
    {'1': vol1, '2': vol2}[sys.argv[1]]()
