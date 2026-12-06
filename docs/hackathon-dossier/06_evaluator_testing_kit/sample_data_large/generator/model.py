"""Synthetic DPR data model (NH-48E, Khed - Shirur). EVERYTHING HERE IS FICTITIOUS - for software testing only."""
import random, math, pickle, statistics
from pathlib import Path

WORK_DIR = Path(__file__).resolve().parent / '_build'

R = random.Random(20261206)
START, END = 120000, 168500
SECT = [(120000, 135000, 'Plain', 100), (135000, 152000, 'Rolling', 80),
        (152000, 160000, 'Hilly', 60), (160000, 168500, 'Plain', 100)]

# Simplified reference requirements register (synthetic - NOT a substitute for the real codes)
REG = {
    'min_radius': {100: 360, 80: 230, 60: 130},
    'max_e': 7.0,
    'max_grade': {'Plain': 3.3, 'Rolling': 3.3, 'Hilly': 6.0},
    'ruling_grade': {'Plain': 2.5, 'Rolling': 2.5, 'Hilly': 5.0},
    'K_crest': {100: 74, 80: 33, 60: 18},
    'K_sag': {100: 42, 80: 25, 60: 17},
    'VUP_clear': 5.5, 'LVUP_clear': 3.5, 'PUP_clear': 2.5, 'min_pipe': 1.2,
    'min_median': 4.5, 'std_row': 60.0, 'min_bridge_w': 12.0,
}

FIRST = ['Ram', 'Shiv', 'Hari', 'Kishan', 'Laxmi', 'Madan', 'Naya', 'Bada', 'Chhota', 'Pipal', 'Neem', 'Aam', 'Bargad',
         'Sonai', 'Deva', 'Gopal', 'Nand', 'Kamal', 'Tilak', 'Mohan']
SUFF = ['pur', 'garh', 'nagar', 'ganj', 'khera', 'pura', 'wada', 'palli', 'kot', 'gaon']
NAMES = ['Ramesh', 'Suresh', 'Mahesh', 'Dinesh', 'Rajesh', 'Sunita', 'Geeta', 'Savitri', 'Mohan', 'Sohan', 'Kailash', 'Prakash',
         'Anil', 'Vijay', 'Ashok', 'Lata', 'Kamla', 'Bhola', 'Raju', 'Hira']
SURN = ['Verma', 'Yadav', 'Patel', 'Singh', 'Kumar', 'Meena', 'Gupta', 'Sharma', 'Jatav', 'Chauhan', 'Thakur', 'Pal']


def fch(m):
    m = int(round(m))
    return f"{m // 1000}+{m % 1000:03d}"


def inr(n):
    n = int(round(n))
    s = str(abs(n))
    if len(s) > 3:
        head, tail = s[:-3], s[-3:]
        parts = []
        while len(head) > 2:
            parts.insert(0, head[-2:]); head = head[:-2]
        if head: parts.insert(0, head)
        s = ','.join(parts + [tail])
    return ('-' if n < 0 else '') + s


def sect(ch):
    for a, b, t, v in SECT:
        if a <= ch < b: return a, b, t, v
    return SECT[-1]


# ---------------------------------------------------------------- horizontal alignment
def curve_geom(Rr, d, V, pos):
    C = min(0.8, max(0.5, 80 / (75 + V)))
    Ls = max(0.0215 * V ** 3 / (C * Rr), 2.7 * V * V / Rr, 30)
    Ls = math.ceil(Ls / 5) * 5
    th = Ls / (2 * Rr)
    dr = math.radians(d)
    while Rr * (dr - 2 * th) < 80:
        d += 1; dr = math.radians(d)
    S = Ls ** 2 / (24 * Rr)
    Ts = (Rr + S) * math.tan(dr / 2) + Ls / 2
    Lc = Rr * (dr - 2 * th)
    e_req = V * V / (4 * Rr)
    e = min(7.0, max(2.5, math.ceil(e_req / 0.5) * 0.5))
    TS = pos; SC = TS + Ls; CS = SC + Lc; ST = CS + Ls
    return dict(R=Rr, delta=round(d, 2), Ls=Ls, Ls_req=Ls, e=e, e_req=e_req, TS=TS, SC=SC, CS=CS, ST=ST,
                PI=TS + Ts, Lc=Lc, Ts=Ts, shift=S, C=C)


def gen_curves():
    curves, pos, n = [], START + 900, 1
    cnt = {'Plain': 0, 'Rolling': 0, 'Hilly': 0}
    forced = {('Plain', 3): 300, ('Rolling', 4): 190, ('Hilly', 2): 100}
    while True:
        a, b, terr, V = sect(pos)
        cnt[terr] += 1
        if terr == 'Plain':
            Rr = R.choice([450, 500, 600, 800, 1000, 1200, 1500, 2000]); d = R.uniform(8, 32)
        elif terr == 'Rolling':
            Rr = R.choice([300, 350, 400, 500, 600, 800, 1000]); d = R.uniform(10, 42)
        else:
            Rr = R.choice([160, 180, 200, 250, 300, 400, 500]); d = R.uniform(15, 60)
        flag = None
        if (terr, cnt[terr]) in forced:
            Rr = forced[(terr, cnt[terr])]; flag = 'low_radius'
        c = curve_geom(Rr, round(d, 2), V, pos)
        if c['ST'] > END - 400: break
        c.update(id=f"HC-{n:02d}", V=V, terr=terr, dirn=R.choice(['LHS', 'RHS']), flag=flag)
        curves.append(c)
        n += 1; pos = c['ST'] + R.uniform(450, 1100)
    return curves


# ---------------------------------------------------------------- vertical alignment
def gen_vertical():
    vips = [dict(ch=START, z=round(R.uniform(190, 250), 3))]
    forced_seg = {}  # seg index -> gradient
    ch = START
    cnt = {'Plain': 0, 'Rolling': 0, 'Hilly': 0}
    segs = []
    while ch < END - 100:
        a, b, terr, V = sect(ch + 250)
        cnt[terr] += 1
        ln = R.uniform(420, 560)
        if terr == 'Plain': g = R.uniform(0.2, 1.6)
        elif terr == 'Rolling': g = R.uniform(0.4, 2.3)
        else: g = R.uniform(1.2, 4.6)
        g *= R.choice([-1, 1])
        flag = None
        if (terr, cnt[terr]) in {('Plain', 6): 3.8, ('Rolling', 7): -4.2, ('Hilly', 4): 6.8}:
            g = {('Plain', 6): 3.8, ('Rolling', 7): -4.2, ('Hilly', 4): 6.8}[(terr, cnt[terr])]
            ln = 800; flag = 'steep'
        ln = min(ln, END - ch)
        segs.append(dict(g=round(g, 2), ln=ln, flag=flag, terr=terr))
        ch += ln
    if END - vips[0]['ch'] and abs(sum(s['ln'] for s in segs) - (END - START)) > 1:
        segs[-1]['ln'] += (END - START) - sum(s['ln'] for s in segs)
    ch = START; z = vips[0]['z']
    for i, s in enumerate(segs):
        ch += s['ln']; z += s['g'] / 100 * s['ln']
        vips.append(dict(ch=ch, z=round(z, 3)))
    for i, v in enumerate(vips):
        v['g_in'] = segs[i - 1]['g'] if i > 0 else None
        v['g_out'] = segs[i]['g'] if i < len(segs) else None
        v['seg_flag_out'] = segs[i]['flag'] if i < len(segs) else None
        v['id'] = f"VIP-{i + 1:03d}"
    kcnt = {('crest', 'Plain'): 0, ('crest', 'Rolling'): 0}
    for i, v in enumerate(vips):
        if 0 < i < len(vips) - 1:
            a, b, terr, V = sect(v['ch'])
            A = abs(v['g_in'] - v['g_out'])
            typ = 'crest' if v['g_in'] > v['g_out'] else 'sag'
            kmin = REG['K_crest' if typ == 'crest' else 'K_sag'][V]
            K = math.ceil(kmin * R.uniform(1.12, 1.3))
            flag = None
            if typ == 'crest' and terr in ('Plain', 'Rolling'):
                kcnt[(typ, terr)] += 1
                if (terr, kcnt[(typ, terr)]) == ('Plain', 3): K = 52; flag = 'low_K'
                if (terr, kcnt[(typ, terr)]) == ('Rolling', 2): K = 21; flag = 'low_K'
            L = max(60, math.ceil(K * A / 10) * 10) if A > 0.05 else 60
            v.update(A=round(A, 2), typ=typ, K=K, L=L, V=V, terr=terr, kflag=flag, K_min=kmin)
        else:
            v.update(A=0, typ='end', K=None, L=0, V=sect(v['ch'])[3], terr=sect(v['ch'])[2], kflag=None)
    return vips


def frl(vips, ch):
    for i in range(len(vips) - 1):
        if vips[i]['ch'] <= ch <= vips[i + 1]['ch']:
            g = vips[i]['g_out'] / 100
            for j in (i, i + 1):
                L = vips[j]['L']
                if L and vips[j]['g_in'] is not None and vips[j]['g_out'] is not None:
                    b = vips[j]['ch'] - L / 2; e = vips[j]['ch'] + L / 2
                    if b <= ch <= e:
                        g1, g2 = vips[j]['g_in'] / 100, vips[j]['g_out'] / 100
                        zb = vips[j]['z'] - g1 * L / 2
                        x = ch - b
                        return zb + g1 * x + (g2 - g1) / (2 * L) * x * x
            return vips[i]['z'] + g * (ch - vips[i]['ch'])
    return vips[-1]['z']


# ---------------------------------------------------------------- structures
RIVERS = ['Ramgad Nadi', 'Sonbhadri Nala', 'Jamuniya Nadi', 'Dhaulgiri Nala', 'Pachmari Nadi', 'Kalikhol Nala', 'Banas Feeder Canal',
          'Mahuwa Nala', 'Tilaiya Nadi', 'Sarpan Nala', 'Chambal Branch Canal', 'Devri Nala', 'Kosi Link Drain', 'Bhairav Nala',
          'Gaurav Nadi', 'Neelgiri Nala', 'Kesar Nadi', 'Sukhi Nadi', 'Pipariya Nala']
RAILS = ['Single line BG, electrified', 'Double line BG, electrified']


def gen_structs(vips):
    S, used = [], []

    def place(minsep, lo=START + 400, hi=END - 400):
        for _ in range(5000):
            c = round(R.uniform(lo, hi) / 5) * 5
            if all(abs(c - u) >= minsep for u in used):
                used.append(c); return c
        raise RuntimeError('place')

    spec = [('MJB', 5, 900), ('FLY', 2, 900), ('ROB', 2, 700), ('MNB', 14, 380), ('VUP', 8, 320), ('LVUP', 4, 280),
            ('PUP', 6, 240), ('TOLL', 1, 700)]
    for t, n, sep in spec:
        chs = sorted(place(sep) for _ in range(n))
        for i, c in enumerate(chs):
            S.append(dict(type=t, ch=c, id=f"{t}-{i + 1:02d}"))
    # culverts
    cv = []
    nC = 120
    step = (END - START - 400) / nC
    for i in range(nC):
        c = round((START + 200 + i * step + R.uniform(-90, 90)) / 5) * 5
        k = 0
        while any(abs(c - u) < 70 for u in used if True) and k < 40:
            c += 25 if k % 2 == 0 else -50; k += 1
        used.append(c); cv.append(c)
    for i, c in enumerate(sorted(cv)):
        S.append(dict(type='CV', ch=c, id=f"CV-{i + 1:03d}"))
    S.sort(key=lambda s: s['ch'])
    cnt = {}
    for s in S:
        t = s['type']; cnt[t] = cnt.get(t, 0) + 1
        z = frl(vips, s['ch'])
        s['frl'] = round(z, 2)
        s['skew'] = R.choice([0, 0, 0, 5, 10, 15, 20])
        s['width'] = 12.0          # clear width per carriageway (twin structures)
        if t == 'MJB':
            n = R.randint(5, 12); sp = R.choice([30, 35, 40, 45])
            s.update(name=R.choice(RIVERS), spans=[sp] * n, nspan=n, span=sp, length=n * sp, found='Pile 1.2 m dia',
                     fdepth=R.randint(24, 40), super_='PSC I-girder with RCC deck slab', hfl=round(z - R.uniform(8, 13), 2),
                     lwl=None, bearing='POT-PTFE')
        elif t == 'MNB':
            n = R.choice([1, 2, 3]); sp = R.choice([10, 12, 15, 20, 25])
            s.update(name=R.choice(RIVERS), spans=[sp] * n, nspan=n, span=sp, length=n * sp,
                     found=R.choice(['Open foundation', 'Pile 1.0 m dia']), fdepth=R.randint(8, 16),
                     super_='RCC T-beam & slab' if sp >= 15 else 'RCC solid slab', hfl=round(z - R.uniform(5, 9), 2),
                     bearing='Elastomeric')
        elif t == 'ROB':
            n = R.choice([3, 4, 5]); sp = 30
            s.update(name=R.choice(RAILS), spans=[sp] * n, nspan=n, span=sp, length=n * sp, found='Pile 1.2 m dia',
                     fdepth=R.randint(22, 30), super_='PSC I-girder with RCC deck slab', clear=6.55, hfl=None, bearing='POT-PTFE')
        elif t == 'FLY':
            n = R.randint(8, 12); sp = R.choice([25, 30])
            s.update(name='Grade separator at major junction', spans=[sp] * n, nspan=n, span=sp, length=n * sp,
                     found='Pile 1.2 m dia', fdepth=R.randint(22, 32), super_='PSC I-girder with RCC deck slab', clear=5.5,
                     hfl=None, bearing='POT-PTFE')
        elif t == 'VUP':
            s.update(name='Cross road underpass', spans=[12.0], nspan=1, span=12.0, length=12.0, found='Open foundation',
                     fdepth=R.randint(4, 6), super_='RCC box / PSC slab', clear=R.choice([5.5, 5.7, 5.8, 6.0]),
                     barrel=R.choice([46, 48, 50]), hfl=None)
        elif t == 'LVUP':
            s.update(name='Light vehicle underpass', spans=[9.0], nspan=1, span=9.0, length=9.0, found='Raft', fdepth=4,
                     super_='RCC box', clear=R.choice([3.5, 3.6, 3.8]), barrel=R.choice([46, 48]), hfl=None)
        elif t == 'PUP':
            s.update(name='Pedestrian underpass', spans=[3.0], nspan=1, span=3.0, length=3.0, found='Raft', fdepth=3,
                     super_='RCC box', clear=R.choice([2.5, 2.7, 3.0]), barrel=R.choice([46, 48]), hfl=None)
        elif t == 'TOLL':
            s.update(name='Toll plaza (8 lanes)', spans=[], nspan=0, span=0, length=0, found='-', fdepth=0, super_='-', hfl=None)
        elif t == 'CV':
            kind = R.choice(['Box', 'Box', 'Pipe', 'Pipe', 'Slab'])
            barrel = R.choice([50, 52, 54, 56, 58, 60])
            if kind == 'Box':
                cells = R.choice([1, 1, 2, 3]); sz = R.choice([(2.0, 2.0), (3.0, 3.0), (4.0, 3.0), (3.0, 2.5)])
                s.update(kind=kind, cells=cells, size=f"{cells} x {sz[0]:.1f} x {sz[1]:.1f}", bw=sz[0], bh=sz[1])
            elif kind == 'Pipe':
                rows = R.choice([1, 2, 3]); d = 1.2
                s.update(kind=kind, cells=rows, size=f"{rows} row NP4 {d:.1f} m dia", dia=d, bw=d, bh=d)
            else:
                cells = R.choice([1, 2]); sp = R.choice([3.0, 4.0, 5.0, 6.0])
                s.update(kind=kind, cells=cells, size=f"{cells} x {sp:.1f} span slab", bw=sp, bh=2.0)
            s.update(barrel=barrel, name='Cross drainage', spans=[], nspan=0, span=0, length=0, found='-', fdepth=2, super_='-')
    # intentionally non-compliant design values (seeded)
    def nth(t, k): return [s for s in S if s['type'] == t][k - 1]
    nth('VUP', 3)['clear'] = 5.0
    nth('VUP', 6)['clear'] = 4.8
    nth('LVUP', 2)['clear'] = 3.0
    nth('MNB', 8)['width'] = 10.5
    pipes = [s for s in S if s['type'] == 'CV' and s['kind'] == 'Pipe']
    for s in (pipes[5], pipes[17]):
        s['dia'] = 0.9; s['bw'] = s['bh'] = 0.9; s['size'] = f"{s['cells']} row NP4 0.9 m dia"
    for s in S:
        if s['type'] == 'MJB' and s['hfl'] is not None: s['lwl'] = round(s['hfl'] - R.uniform(3, 5), 2)
    return S


# ---------------------------------------------------------------- villages / land / junctions / trees / utilities
def gen_villages():
    V, pos, used = [], START - 100, set()
    i = 0
    while pos < END - 300:
        while True:
            nm = R.choice(FIRST) + R.choice(SUFF)
            if nm not in used: used.add(nm); break
        ln = R.uniform(600, 1100)
        a, b = pos, min(END + 100, pos + ln)
        acq = R.uniform(0.28, 0.55)
        area = round((b - a) * 60 * acq / 10000, 4)
        V.append(dict(id=f"V-{i + 1:02d}", name=nm, ch0=a, ch1=b, area=area, tehsil=R.choice(['Khed', 'Shirur', 'Ambegaon']),
                      plots=max(12, int(area / 0.11))))
        pos = b + R.uniform(0, 120); i += 1
    return V


def gen_plots(villages):
    P = []
    for v in villages:
        rem = v['area']; n = v['plots']
        for k in range(n):
            a = round(max(0.004, v['area'] / n * R.uniform(0.5, 1.5)), 4)
            P.append(dict(vid=v['id'], vname=v['name'], sno=f"{R.randint(1, 640)}/{R.randint(1, 9)}",
                          owner=f"{R.choice(NAMES)} {R.choice(SURN)}", area=a,
                          ltype=R.choice(['Agricultural', 'Agricultural', 'Agricultural', 'Barren', 'Residential', 'Commercial']),
                          ch=round(v['ch0'] + (v['ch1'] - v['ch0']) * (k + 0.5) / n), side=R.choice(['LHS', 'RHS'])))
    return P


def gen_junctions():
    J = []
    chs = sorted(round(R.uniform(START + 200, END - 200) / 5) * 5 for _ in range(70))
    for i, c in enumerate(chs):
        J.append(dict(id=f"JN-{i + 1:02d}", ch=c, side=R.choice(['LHS', 'RHS', 'Both']), typ=R.choice(['T', 'T', 'T', 'Y', 'X']),
                      cat=R.choice(['Major', 'Minor', 'Minor', 'Minor']), road=f"{R.choice(FIRST)}{R.choice(SUFF)} link road",
                      treat=R.choice(['At-grade with channelisation', 'At-grade with slip road', 'At-grade, simple'])))
    return J


def gen_trees():
    sp = ['Neem', 'Peepal', 'Mango', 'Babool', 'Sheesham', 'Banyan', 'Tamarind', 'Jamun', 'Eucalyptus']
    return [dict(ch=round(R.uniform(START, END)), side=R.choice(['LHS', 'RHS']), sp=R.choice(sp), girth=R.randint(30, 210),
                 act=R.choice(['Fell', 'Fell', 'Fell', 'Transplant'])) for _ in range(900)]


def gen_poles():
    kinds = [('11 kV electric pole', 'DISCOM'), ('LT electric pole', 'DISCOM'), ('33 kV electric pole', 'DISCOM'),
             ('Telecom pole', 'Telecom operator'), ('Water pipeline (150 mm DI)', 'PHED'), ('OFC duct', 'Telecom operator')]
    P = []
    for _ in range(720):
        k = R.choice(kinds)
        P.append(dict(ch=round(R.uniform(START, END)), side=R.choice(['LHS', 'RHS']), item=k[0], owner=k[1],
                      cost=R.choice([18000, 22000, 26000, 35000, 52000, 90000])))
    P.sort(key=lambda p: p['ch'])
    return P


# ---------------------------------------------------------------- traffic
VEH = ['Car/Jeep', '2-Wheeler', '3-Wheeler', 'LCV', 'Bus', '2-Axle Truck', '3-Axle Truck', 'MAV', 'Tractor', 'Cycle']
PCU = [1.0, 0.5, 1.0, 1.5, 3.0, 3.0, 3.0, 4.5, 4.5, 0.4]
BASE = [4200, 6500, 900, 900, 400, 800, 500, 400, 240, 300]
HOUR_W = [1, 0.7, 0.5, 0.5, 0.7, 1.4, 2.6, 4.0, 5.2, 5.4, 5.2, 5.0, 5.0, 5.0, 5.2, 5.4, 5.6, 5.6, 5.0, 4.0, 3.0, 2.2, 1.6, 1.2]
TC = [('TC-01', 122000), ('TC-02', 131000), ('TC-03', 143000), ('TC-04', 150000), ('TC-05', 158000), ('TC-06', 166000)]


def gen_traffic():
    T = []
    for sid, ch in TC:
        sc = R.uniform(0.85, 1.2)
        days = []
        for d in range(7):
            dfac = R.uniform(0.93, 1.07)
            rows = []
            for h in range(24):
                rows.append([max(0, int(BASE[k] * sc * dfac * HOUR_W[h] / sum(HOUR_W) * R.uniform(0.85, 1.15))) for k in range(10)])
            days.append(rows)
        T.append(dict(id=sid, ch=ch, days=days))
    for t in T:
        tot = [[sum(r[k] for r in dd) for k in range(10)] for dd in t['days']]
        t['daily'] = tot
        t['adt'] = [sum(tot[d][k] for d in range(7)) / 7 for k in range(10)]
        t['pcu'] = sum(t['adt'][k] * PCU[k] for k in range(10))
        t['cvpd'] = sum(t['adt'][k] for k in (3, 4, 5, 6, 7))
    return T


PAVE_BANDS = [(100, 90), (150, 110), (200, 130), (250, 150), (300, 170)]


def gen_pavement(traffic, soil):
    secs = [('P1', 120000, 135000), ('P2', 135000, 152000), ('P3', 152000, 168500)]
    out = []
    r, n, D = 0.065, 20, 0.75
    for (pid, a, b), vdf in zip(secs, (4.2, 4.6, 4.4)):
        near = [t for t in traffic if a - 4000 <= t['ch'] <= b + 4000]
        cv = statistics.mean(t['cvpd'] for t in near)
        A = cv * (1 + r) ** 3
        N = 365 * A * (((1 + r) ** n - 1) / r) * D * vdf / 1e6
        cbrs = sorted(s['cbr'] for s in soil if a <= s['ch'] < b)
        dcbr = cbrs[max(0, int(len(cbrs) * 0.1))]
        dbm = next(d for cap, d in PAVE_BANDS if N <= cap) if N <= 300 else 170
        out.append(dict(id=pid, ch0=a, ch1=b, cvpd=cv, A=A, vdf=vdf, r=r, n=n, D=D, msa=N, cbr=dcbr, BC=40, DBM=dbm, WMM=250, GSB=200,
                        total=40 + dbm + 250 + 200))
    return out


def gen_soil():
    S = []
    for i, ch in enumerate(range(START + 250, END, 500)):
        LL = R.uniform(28, 52); PL = LL - R.uniform(8, 20)
        S.append(dict(id=f"SS-{i + 1:03d}", ch=ch, LL=round(LL, 1), PL=round(PL, 1), PI=round(LL - PL, 1),
                      mdd=round(R.uniform(1.72, 2.05), 3), omc=round(R.uniform(9, 17), 1), cbr=round(R.uniform(5.5, 14), 1),
                      fsi=R.choice([10, 15, 20, 25, 30]), cls=R.choice(['CI', 'CL', 'SC', 'SM', 'GC', 'CH']),
                      date=f"{R.randint(1, 28):02d}-{R.choice(['Aug', 'Sep', 'Oct'])}-2026"))
    return S


# ---------------------------------------------------------------- ground / cross-sections / take-off
B_FORM = 26.5
SEQ = [('Plain', 1.6, 1.0), ('Rolling', 0.3, 2.4), ('Hilly', -1.2, 3.2)]


def gen_ground(vips):
    ph = [R.uniform(0, 6.28) for _ in range(6)]

    def gh(ch):
        terr = sect(ch)[2]
        mu, amp = {'Plain': (1.6, 1.0), 'Rolling': (0.4, 2.2), 'Hilly': (-1.0, 3.0)}[terr]
        return mu + amp * (0.6 * math.sin(2 * math.pi * ch / 1700 + ph[0]) + 0.4 * math.sin(2 * math.pi * ch / 620 + ph[1]))
    xs = []
    for ch in range(START, END + 1, 50):
        f = frl(vips, ch)
        h = gh(ch) + R.uniform(-0.15, 0.15)
        gl = f - h
        off = {}
        cross = R.uniform(-0.02, 0.02)
        for o in (-30, -20, -10, 0, 10, 20, 30):
            off[o] = round(gl + cross * o + R.uniform(-0.12, 0.12), 2)
        if h > 0: fa, ca = (B_FORM + 2 * h) * h, 0.0
        else: fa, ca = 0.0, (B_FORM + abs(h)) * abs(h)
        xs.append(dict(ch=ch, frl=round(f, 3), gl=round(gl, 3), h=round(h, 3), fill=round(fa, 2), cut=round(ca, 2), off=off))
    return xs


def gen_inventory(vips, xs):
    inv = []
    for ch in range(START, END, 100):
        terr = sect(ch)[2]
        inv.append(dict(ch0=ch, ch1=min(END, ch + 100), terr=terr, ew=R.choice([7.0, 7.0, 10.0, 5.5]),
                        cond=R.choice(['Good', 'Fair', 'Fair', 'Poor']), iri=round(R.uniform(2.4, 7.8), 2),
                        iri_r=round(R.uniform(2.4, 7.8), 2), crack=round(R.uniform(0, 14), 1),
                        sh=R.choice(['Earthen', 'Earthen', 'Paved 1.0 m', 'Nil']),
                        land=R.choice(['Agricultural', 'Agricultural', 'Agricultural', 'Built-up', 'Barren', 'Forest edge']),
                        drain=R.choice(['Nil', 'Unlined', 'Lined', 'Unlined'])))
    return inv


def gen_km(xs, structs, curves, pave, inv):
    km = []
    i = 0
    ch = START
    while ch < END:
        b = min(END, ch + 1000)
        rows = [x for x in xs if ch <= x['ch'] < b] or [xs[-1]]
        step = 50
        fv = sum(r['fill'] for r in rows) * step
        cv = sum(r['cut'] for r in rows) * step
        L = b - ch
        terr = sect(ch)[2]
        tcs = 'TCS-3' if terr == 'Hilly' else ('TCS-2' if cv > fv * 1.3 else 'TCS-1')
        km.append(dict(i=i + 1, ch0=ch, ch1=b, L=L, terr=terr, V=sect(ch)[3], fill=fv, cut=cv, tcs=tcs,
                       pave=[p for p in pave if p['ch0'] <= ch < p['ch1']][0]['id'], x0=xs.index(rows[0]), x1=xs.index(rows[-1])))
        ch = b; i += 1
    # built-up stretches -> TCS-5
    for k in R.sample(range(3, len(km) - 3), 6): km[k]['tcs'] = 'TCS-5'
    return km


TCS = [
    dict(id='TCS-1', desc='Embankment section, 4-lane divided, paved shoulders', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
    dict(id='TCS-2', desc='Cutting section, 4-lane divided, paved shoulders', cw=7.0, ps=2.5, med=3.0, es=1.5, row=60.0),
    dict(id='TCS-3', desc='Hill section with retaining / breast wall', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
    dict(id='TCS-4', desc='Major junction approach', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
    dict(id='TCS-5', desc='Built-up stretch with service roads', cw=7.0, ps=2.5, med=4.5, es=1.5, row=40.0),
    dict(id='TCS-6', desc='Bridge approach section with RE wall', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
    dict(id='TCS-7', desc='Flyover / grade-separator section', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
    dict(id='TCS-8', desc='Toll plaza area', cw=7.0, ps=2.5, med=4.5, es=1.5, row=60.0),
]


# ---------------------------------------------------------------- boreholes
def gen_boreholes(structs):
    BH = []
    for s in structs:
        t = s['type']
        if t == 'MJB': n = min(s['nspan'] + 1, 8)
        elif t in ('ROB', 'FLY'): n = 3 if t == 'ROB' else 4
        elif t == 'MNB': n = 2
        elif t == 'VUP': n = 2
        elif t in ('LVUP', 'PUP'): n = 1
        else: continue
        for k in range(n):
            depth = s['fdepth'] + R.randint(5, 8)
            layers, d = [], 0
            while d < depth:
                th = R.choice([2, 3, 4, 5]); th = min(th, depth - d)
                layers.append((d, d + th, R.choice(['Silty clay, stiff', 'Clayey sand, medium dense', 'Sandy gravel, dense', 'Weathered rock',
                                                    'Silty sand, loose', 'Clay of intermediate plasticity']), R.randint(6, 50)))
                d += th
            BH.append(dict(id=f"BH-{s['id']}-{k + 1}", sid=s['id'], ch=s['ch'], depth=depth, layers=layers,
                           gwl=round(R.uniform(2.0, 9.0), 2), date=f"{R.randint(1, 28):02d}-{R.choice(['Aug', 'Sep', 'Oct'])}-2026"))
    return BH


def gen_sources():
    S = []
    for i in range(40):
        q = i % 2 == 0
        S.append(dict(id=f"{'QR' if q else 'BA'}-{i // 2 + 1:02d}", kind='Quarry' if q else 'Borrow area',
                      name=f"{R.choice(FIRST)}{R.choice(SUFF)} {'quarry' if q else 'borrow area'}", dist=R.randint(4, 38),
                      ch=R.randint(START, END), la=round(R.uniform(18, 32), 1), aiv=round(R.uniform(12, 28), 1),
                      flak=round(R.uniform(10, 28), 1), wa=round(R.uniform(0.4, 1.8), 2), cbr=round(R.uniform(6, 16), 1),
                      mdd=round(R.uniform(1.75, 2.05), 3), pi=round(R.uniform(4, 14), 1)))
    return S


# ---------------------------------------------------------------- items, rates, BOQ
ITEMS = {
    # code: (desc, unit, target rate, category, spec clause)
    'RW-101': ('Clearing and grubbing road land', 'ha', 85000, 'earth', 'MoRTH 201'),
    'RW-102': ('Dismantling of existing structures / pavement', 'cum', 420, 'earth', 'MoRTH 202'),
    'RW-201': ('Excavation for roadway in soil, reuse in embankment', 'cum', 165, 'earth', 'MoRTH 301'),
    'RW-202': ('Construction of embankment with approved borrow material', 'cum', 395, 'earth', 'MoRTH 305'),
    'RW-203': ('Construction of subgrade (top 500 mm), compacted', 'cum', 640, 'earth', 'MoRTH 305'),
    'RW-204': ('Preparation and compaction of original ground', 'sqm', 24, 'earth', 'MoRTH 305'),
    'RW-205': ('Rock excavation by controlled blasting', 'cum', 880, 'earth', 'MoRTH 301'),
    'RW-401': ('Granular sub-base (GSB) Grading II/III', 'cum', 1840, 'gran', 'MoRTH 401'),
    'RW-402': ('Wet mix macadam (WMM)', 'cum', 2320, 'gran', 'MoRTH 406'),
    'RW-403': ('Prime coat over granular surface', 'sqm', 58, 'bit', 'MoRTH 502'),
    'RW-501': ('Tack coat over bituminous surface', 'sqm', 26, 'bit', 'MoRTH 503'),
    'RW-502': ('Dense bituminous macadam (DBM) with VG-40', 'cum', 9350, 'bit', 'MoRTH 505'),
    'RW-503': ('Bituminous concrete (BC) with VG-40', 'cum', 11200, 'bit', 'MoRTH 507'),
    'RW-301': ('Lined side drain, RCC M20, trapezoidal', 'm', 2850, 'conc', 'MoRTH 300'),
    'RW-302': ('Toe wall / protection, stone masonry', 'cum', 4200, 'conc', 'MoRTH 2504'),
    'RW-303': ('Turfing of embankment slopes', 'sqm', 62, 'earth', 'MoRTH 307'),
    'RW-304': ('Median earth fill and kerb (raised median)', 'm', 1450, 'conc', 'MoRTH 300'),
    'RF-601': ('Metal beam crash barrier, W-beam', 'm', 3100, 'conc', 'MoRTH 811'),
    'RF-602': ('Retro-reflective road signs (all types)', 'no', 4200, 'conc', 'MoRTH 800'),
    'RF-603': ('Thermoplastic road marking', 'sqm', 520, 'bit', 'MoRTH 803'),
    'RF-604': ('Kilometre / hectometre stones', 'no', 1850, 'conc', 'MoRTH 801'),
    'RF-605': ('Road studs / delineators', 'no', 320, 'conc', 'MoRTH 804'),
    'ST-701': ('Excavation for structure foundation', 'cum', 285, 'earth', 'MoRTH 1200'),
    'ST-702': ('PCC M15 leveling / bedding course', 'cum', 5900, 'conc', 'MoRTH 1700'),
    'ST-703': ('RCC M25 in box culvert / headwall', 'cum', 8450, 'conc', 'MoRTH 1700'),
    'ST-704': ('RCC M30 in substructure (abutment, pier, cap)', 'cum', 9650, 'conc', 'MoRTH 1700'),
    'ST-705': ('RCC M35 in superstructure (deck slab)', 'cum', 10450, 'conc', 'MoRTH 1700'),
    'ST-706': ('Supply and fixing of HYSD reinforcement Fe 500D', 'MT', 78500, 'conc', 'MoRTH 1600'),
    'ST-707': ('Precast PSC I-girder M45 incl. launching', 'cum', 22400, 'conc', 'MoRTH 1800'),
    'ST-708': ('Prestressing steel (strands) incl. stressing', 'MT', 142000, 'conc', 'MoRTH 1800'),
    'ST-709': ('Bored cast-in-situ pile, 1200 mm dia, M35', 'm', 11800, 'conc', 'MoRTH 1200'),
    'ST-710': ('Bored cast-in-situ pile, 1000 mm dia, M35', 'm', 8900, 'conc', 'MoRTH 1200'),
    'ST-711': ('Supply and fixing of bearings (POT-PTFE / elastomeric)', 'no', 46500, 'conc', 'MoRTH 2000'),
    'ST-712': ('Expansion joint, strip seal type', 'm', 21500, 'conc', 'MoRTH 2600'),
    'ST-713': ('Wearing coat 65 mm (BC) on deck', 'sqm', 920, 'bit', 'MoRTH 2700'),
    'ST-714': ('RCC crash barrier on bridge, M40', 'm', 6800, 'conc', 'MoRTH 811'),
    'ST-715': ('Reinforced earth wall, panels and strips', 'sqm', 8600, 'conc', 'MoRTH 3100'),
    'ST-716': ('NP4 RCC pipe, 1200 mm dia, laid complete', 'm', 7600, 'conc', 'MoRTH 2500'),
    'ST-717': ('NP4 RCC pipe, 900 mm dia, laid complete', 'm', 5600, 'conc', 'MoRTH 2500'),
    'ST-718': ('Granular backfill behind abutments / culverts', 'cum', 1250, 'gran', 'MoRTH 2504'),
    'ST-719': ('Approach slab, RCC M30', 'cum', 9400, 'conc', 'MoRTH 2700'),
    'ST-720': ('Pile cap / foundation RCC M30', 'cum', 9400, 'conc', 'MoRTH 1700'),
    'MS-801': ('Toll plaza building and canopy (lump-sum per lane)', 'no', 18500000, 'conc', 'Schedule-C'),
    'MS-802': ('Bus bay with shelter', 'no', 740000, 'conc', 'Schedule-C'),
    'MS-803': ('Truck lay-by', 'no', 1850000, 'conc', 'Schedule-C'),
    'MS-804': ('Street lighting (high-mast / pole), complete', 'no', 118000, 'conc', 'Schedule-C'),
    'EM-901': ('Compensatory plantation incl. 3-year maintenance', 'no', 1250, 'earth', 'EMP'),
    'EM-902': ('Tree transplantation', 'no', 9800, 'earth', 'EMP'),
    'EM-903': ('Noise barrier / dust suppression provision', 'LS', 2500000, 'earth', 'EMP'),
}

CAT_COMP = {
    'earth': [('Excavator 1.0 cum (hr)', 'M', 2400, .30), ('Tipper 10 cum (hr)', 'M', 1100, .24), ('Dozer / grader (hr)', 'M', 1900, .12),
              ('Roller vibratory 10 t (hr)', 'M', 1600, .10), ('Unskilled labour (day)', 'L', 520, .12), ('Skilled labour (day)', 'L', 750, .07),
              ('Water tanker (hr)', 'M', 650, .05)],
    'gran': [('Aggregate (cum)', 'A', 1150, .50), ('Grader / paver (hr)', 'M', 1900, .12), ('Roller vibratory 10 t (hr)', 'M', 1600, .12),
             ('Water tanker (hr)', 'M', 650, .06), ('Unskilled labour (day)', 'L', 520, .12), ('Skilled labour (day)', 'L', 750, .08)],
    'bit': [('Bitumen VG-40 (MT)', 'A', 46000, .44), ('Aggregate 20/10 mm (cum)', 'A', 1450, .24), ('Hot-mix plant (hr)', 'M', 4200, .10),
            ('Paver finisher (hr)', 'M', 6500, .08), ('Roller (hr)', 'M', 1600, .06), ('Unskilled labour (day)', 'L', 520, .05),
            ('Skilled labour (day)', 'L', 750, .03)],
    'conc': [('Cement OPC 53 (kg)', 'A', 7.2, .24), ('HYSD steel / pipe / precast inputs (kg-eq)', 'A', 66, .22), ('Coarse aggregate 20 mm (cum)', 'A', 1450, .12),
             ('Sand (cum)', 'A', 1650, .06), ('Formwork & staging (sqm)', 'A', 420, .08), ('Batching plant & transit mixer (hr)', 'M', 4200, .08),
             ('Crane / pumping (hr)', 'M', 3800, .06), ('Mason (day)', 'L', 900, .06), ('Unskilled labour (day)', 'L', 520, .08)],
}


def gen_rates():
    rates = {}
    for code, (desc, unit, tgt, cat, clause) in ITEMS.items():
        D = tgt / 1.265
        comps, tot = [], 0.0
        fr = [c[3] for c in CAT_COMP[cat]]
        sf = sum(fr)
        for (nm, typ, ur, f) in CAT_COMP[cat]:
            f = f / sf * R.uniform(0.9, 1.1)
            q = round(f * D / ur, 4)
            amt = round(q * ur, 2)
            comps.append((nm, typ, q, ur, amt)); tot += amt
        oh = round(tot * 0.15, 2); pr = round((tot + oh) * 0.10, 2)
        rate = round(tot + oh + pr)
        rates[code] = dict(desc=desc, unit=unit, comps=comps, direct=round(tot, 2), oh=oh, profit=pr, rate=rate, clause=clause)
    return rates


def gen_boq(structs, km, pave, rates, trees):
    rows, chap = [], {}
    rid = [0]

    def add(ch, code, qty, ref='', desc=None, unit=None):
        rid[0] += 1
        r = rates[code]
        q = round(qty, 2)
        row = dict(rid=f"R{rid[0]:04d}", chap=ch, code=code, desc=desc or r['desc'], unit=unit or r['unit'], qty=q, rate=r['rate'],
                   amt=round(q * r['rate']), ref=ref, ra_unit=r['unit'], ra_rate=r['rate'], dup_of=None)
        rows.append(row); return row

    L = END - START
    fill = sum(k['fill'] for k in km); cut = sum(k['cut'] for k in km)
    BW = 19.0
    add('CH-1', 'RW-101', L * 60 / 10000, 'Road')
    add('CH-1', 'RW-102', 18500, 'Road')
    add('CH-2', 'RW-204', L * B_FORM, 'Road')
    add('CH-2', 'RW-201', cut, 'Road')
    add('CH-2', 'RW-205', cut * 0.04, 'Road')
    add('CH-2', 'RW-202', max(fill - 0.8 * cut, 0), 'Road')
    add('CH-2', 'RW-203', L * 25.0 * 0.5, 'Road')
    gsb = sum((p['ch1'] - p['ch0']) * 25.0 * p['GSB'] / 1000 for p in pave)
    wmm = sum((p['ch1'] - p['ch0']) * 24.0 * p['WMM'] / 1000 for p in pave)
    dbm = sum((p['ch1'] - p['ch0']) * BW * p['DBM'] / 1000 for p in pave)
    bc = sum((p['ch1'] - p['ch0']) * BW * p['BC'] / 1000 for p in pave)
    add('CH-3', 'RW-401', gsb, 'Road'); add('CH-3', 'RW-402', wmm, 'Road')
    add('CH-4', 'RW-403', L * 24.0, 'Road'); add('CH-4', 'RW-501', L * BW * 2, 'Road')
    add('CH-4', 'RW-502', dbm, 'Road'); add('CH-4', 'RW-503', bc, 'Road')
    add('CH-5', 'RW-301', L * 2 * 0.62, 'Road'); add('CH-5', 'RW-302', 5400, 'Road')
    add('CH-5', 'RW-303', fill / 1000 * 4.2, 'Road'); add('CH-5', 'RW-304', L * 2, 'Road')
    # culverts
    for s in [s for s in structs if s['type'] == 'CV']:
        ref = s['id']; Lb = s['barrel']
        if s['kind'] == 'Pipe':
            n = s['cells']
            add('CH-6', 'ST-701', Lb * 3.2 * (n * 1.6) , ref)
            add('CH-6', 'ST-702', Lb * (n * 1.6 + 0.4) * 0.15, ref)
            add('CH-6', 'ST-716' if s['dia'] >= 1.2 else 'ST-717', Lb * n, ref)
            add('CH-6', 'ST-718', Lb * (n * 1.6 + 0.8) * 1.0, ref)
            add('CH-6', 'ST-703', 9.5 + n * 1.2, ref)
            add('CH-6', 'ST-706', (9.5 + n * 1.2) * 0.11, ref)
        else:
            n = s['cells']; b = s['bw']; h = s['bh']
            W = n * b + (n + 1) * 0.3
            conc = Lb * (W * 0.3 * 2 + (n + 1) * 0.3 * h)
            add('CH-6', 'ST-701', Lb * (W + 1.0) * (h + 0.9), ref)
            add('CH-6', 'ST-702', Lb * (W + 0.4) * 0.15, ref)
            add('CH-6', 'ST-703', conc, ref)
            add('CH-6', 'ST-706', conc * 0.11, ref)
            add('CH-6', 'ST-718', Lb * 2 * (h + 0.5) * 1.2, ref)
            add('CH-6', 'ST-703', 6.0 + n * 1.5, ref, desc='RCC M25 in headwall and wing walls')
    # bridges
    for s in structs:
        t = s['type']; ref = s['id']
        if t in ('MNB', 'MJB', 'ROB', 'FLY'):
            tw = 24.0; Ld = s['length']; ch = {'MNB': 'CH-7', 'MJB': 'CH-8'}.get(t, 'CH-9')
            npier = s['nspan'] + 1
            if 'Pile' in s['found']:
                code = 'ST-709' if '1.2' in s['found'] else 'ST-710'
                npile = npier * (6 if t != 'MNB' else 4)
                add(ch, code, npile * s['fdepth'], ref)
                add(ch, 'ST-720', npier * 38.0 * (1 if t != 'MNB' else .5), ref)
            else:
                add(ch, 'ST-701', npier * 420, ref); add(ch, 'ST-702', npier * 26, ref)
                add(ch, 'ST-720', npier * 55, ref)
            add(ch, 'ST-704', npier * 62.0 * (0.8 if t == 'MNB' else 1.0), ref)
            add(ch, 'ST-705', Ld * tw * 0.26, ref)
            if s['span'] >= 20 and t != 'MNB' or t == 'MNB' and s['span'] >= 15:
                add(ch, 'ST-707', Ld * tw * 0.34, ref); add(ch, 'ST-708', Ld * tw * 0.34 * 0.0095, ref)
            add(ch, 'ST-706', (npier * 62.0 * 0.8 * 0.12 + Ld * tw * 0.26 * 0.14), ref)
            add(ch, 'ST-711', npier * 12 if t != 'MNB' else npier * 8, ref)
            add(ch, 'ST-712', npier * 25.0, ref)
            add(ch, 'ST-713', Ld * tw, ref)
            add(ch, 'ST-714', Ld * 4, ref)
            add(ch, 'ST-715', 2 * 220 * 7.5, ref)
            add(ch, 'ST-719', 2 * 8 * 12 * 0.35, ref)
        elif t in ('VUP', 'LVUP', 'PUP'):
            Lb = s['barrel']; sp = s['span']; h = s['clear'] + 0.6
            conc = Lb * (sp * 0.45 * 2 + 2 * 0.45 * h)
            add('CH-9', 'ST-701', Lb * (sp + 2) * (h + 1.6), ref)
            add('CH-9', 'ST-702', Lb * (sp + 1.0) * 0.15, ref)
            add('CH-9', 'ST-704', conc, ref)
            add('CH-9', 'ST-706', conc * 0.13, ref)
            add('CH-9', 'ST-715', 2 * 150 * 7.0, ref)
            add('CH-9', 'ST-718', Lb * 2 * h * 1.0, ref)
            add('CH-9', 'ST-714', Lb * 2, ref)
    add('CH-10', 'RF-601', L * 2 * 0.55, 'Road'); add('CH-10', 'RF-602', 620, 'Road')
    add('CH-10', 'RF-603', L * 2 * 0.62 * 0.45 * 8, 'Road'); add('CH-10', 'RF-604', 490, 'Road'); add('CH-10', 'RF-605', 9800, 'Road')
    add('CH-11', 'MS-801', 8, 'TOLL-01'); add('CH-11', 'MS-802', 22, 'Road'); add('CH-11', 'MS-803', 4, 'Road')
    add('CH-11', 'MS-804', 140, 'Road')
    add('CH-12', 'EM-901', 17500, 'Road'); add('CH-12', 'EM-902', sum(1 for t in trees if t['act'] == 'Transplant'), 'Road')
    add('CH-12', 'EM-903', 1, 'Road')
    return rows


CHAP_NAMES = {'CH-1': 'Site Clearance', 'CH-2': 'Earthwork', 'CH-3': 'Sub-base and Base Courses', 'CH-4': 'Bituminous Courses',
              'CH-5': 'Drainage and Protective Works', 'CH-6': 'Culverts', 'CH-7': 'Minor Bridges', 'CH-8': 'Major Bridges',
              'CH-9': 'ROB / Flyovers / Underpasses', 'CH-10': 'Road Furniture and Safety', 'CH-11': 'Toll Plaza and Project Facilities',
              'CH-12': 'Environmental Management Plan'}


def build():
    M = {}
    M['curves'] = gen_curves()
    M['vips'] = gen_vertical()
    M['structs'] = gen_structs(M['vips'])
    M['villages'] = gen_villages()
    M['plots'] = gen_plots(M['villages'])
    M['junctions'] = gen_junctions()
    M['trees'] = gen_trees()
    M['poles'] = gen_poles()
    M['traffic'] = gen_traffic()
    M['soil'] = gen_soil()
    M['pave'] = gen_pavement(M['traffic'], M['soil'])
    M['xs'] = gen_ground(M['vips'])
    M['inv'] = gen_inventory(M['vips'], M['xs'])
    M['km'] = gen_km(M['xs'], M['structs'], M['curves'], M['pave'], M['inv'])
    M['tcs'] = TCS
    M['bh'] = gen_boreholes(M['structs'])
    M['sources'] = gen_sources()
    M['rates'] = gen_rates()
    M['boq'] = gen_boq(M['structs'], M['km'], M['pave'], M['rates'], M['trees'])
    return M


if __name__ == '__main__':
    WORK_DIR.mkdir(parents=True, exist_ok=True)
    M = build()
    with open(WORK_DIR / 'model.pkl', 'wb') as f:
        pickle.dump(M, f)
    print({k: (len(v) if hasattr(v, '__len__') else v) for k, v in M.items()})
    from collections import Counter
    print(Counter(s['type'] for s in M['structs']))
    print('curves', len(M['curves']), 'vips', len(M['vips']))
    for p in M['pave']: print(p['id'], round(p['cvpd']), round(p['msa'], 1), p['cbr'], p['DBM'])
    tot = sum(r['amt'] for r in M['boq'])
    print('boq rows', len(M['boq']), 'civil cost Cr', tot / 1e7)
    print('villages', len(M['villages']), 'plots', len(M['plots']), 'area', sum(v['area'] for v in M['villages']))
