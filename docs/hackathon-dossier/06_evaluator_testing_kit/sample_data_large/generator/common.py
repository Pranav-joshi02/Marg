import pickle, math, re, sys, random, zlib
from pathlib import Path
BASE_DIR = Path(__file__).resolve().parent
sys.path.insert(0, str(BASE_DIR))
from model import *
from reportlab.lib.pagesizes import A4, A3, landscape
from reportlab.lib import colors
from reportlab.lib.units import mm
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_JUSTIFY, TA_CENTER, TA_LEFT
from reportlab.platypus import (BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Table, TableStyle, PageBreak,
                                KeepTogether, CondPageBreak)
from reportlab.platypus.tableofcontents import TableOfContents

OUT_DIR = BASE_DIR.parent
(WORK_DIR / 'out').mkdir(parents=True, exist_ok=True)
with open(WORK_DIR / 'model2.pkl', 'rb') as _f:
    M, OV, DEFECTS = pickle.load(_f)
STR = M['structs']
NONCV = [s for s in STR if s['type'] != 'CV']
CVS = [s for s in STR if s['type'] == 'CV']
LEN = END - START


def g(doc, key, field, true):
    return OV.get((doc, key, field), true)


def spans_str(s): return f"{s['nspan']} x {s['span']:.1f}" if s['nspan'] else '-'


def clr_str(s, doc=None):
    if 'clear' not in s: return '-'
    return f"{g(doc, s['id'], 'clear', s['clear']):.2f}"


def bh_planned(s):
    t = s['type']
    if t == 'MJB': return min(s['nspan'] + 1, 8)
    if t == 'ROB': return 3
    if t == 'FLY': return 4
    if t in ('MNB', 'VUP'): return 2
    if t in ('LVUP', 'PUP'): return 1
    return 0


TYPE_NAME = {'MJB': 'Major bridge', 'MNB': 'Minor bridge', 'ROB': 'Road over rail bridge', 'FLY': 'Flyover', 'VUP': 'Vehicular underpass',
             'LVUP': 'Light vehicle underpass', 'PUP': 'Pedestrian underpass', 'TOLL': 'Toll plaza', 'CV': 'Culvert'}

# ----------------------------------------------------------------- cost abstract
def cost_abstract():
    rows = M['boq']
    civil_true = sum(r['amt'] for r in rows)
    A = g('BQ', 'abstract', 'civil', civil_true)
    B = g('BQ', 'contingency', 'amt', round(A * 0.03))
    C = round(A * 0.03); Dd = round(A * 0.025)
    util_true = sum(p['cost'] for p in M['poles'])
    la_ha = round(sum(v['area'] for v in M['villages']), 2)
    F = round(la_ha * 1.2e7)
    G_ = g('BQ', 'escalation', 'amt', round(A * 0.05))
    tpc = A + B + C + Dd + F + G_      # utility shifting not included (defect)
    return dict(A=A, B=B, C=C, D=Dd, E=util_true, F=F, G=G_, tpc=tpc, civil_true=civil_true, la_ha=la_ha, util=util_true)


CA = cost_abstract()

# ----------------------------------------------------------------- styles
NAVY = colors.HexColor('#1f3864')
BODY = ParagraphStyle('B', fontName='Helvetica', fontSize=8.8, leading=11.8, alignment=TA_JUSTIFY, spaceAfter=5)
H1S = ParagraphStyle('H1', fontName='Helvetica-Bold', fontSize=15, leading=19, spaceAfter=10, textColor=NAVY)
H2S = ParagraphStyle('H2', fontName='Helvetica-Bold', fontSize=11, leading=14, spaceBefore=7, spaceAfter=4, textColor=NAVY)
H3S = ParagraphStyle('H3', fontName='Helvetica-Bold', fontSize=9.2, leading=12, spaceBefore=4, spaceAfter=2)
SHEET = ParagraphStyle('SH', fontName='Helvetica-Bold', fontSize=11.5, leading=14, spaceAfter=6, textColor=NAVY)
LINE = ParagraphStyle('LN', fontName='Helvetica', fontSize=8.4, leading=11)
CAP = ParagraphStyle('CAP', fontName='Helvetica-Bold', fontSize=8.2, leading=10, spaceBefore=6, spaceAfter=2)
COV = ParagraphStyle('COV', fontName='Helvetica-Bold', fontSize=20, leading=26, alignment=TA_CENTER, textColor=NAVY, spaceAfter=10)
COV2 = ParagraphStyle('COV2', fontName='Helvetica', fontSize=11, leading=15, alignment=TA_CENTER, spaceAfter=6)
WARN = ParagraphStyle('W', fontName='Helvetica-Bold', fontSize=10, leading=13, alignment=TA_CENTER, textColor=colors.HexColor('#c00000'), spaceAfter=8)


def P(t, st=BODY): return Paragraph(t, st)
def H1(t): return [PageBreak(), Paragraph(t, H1S)]
def H2(t): return Paragraph(t, H2S)
def CAPT(t): return Paragraph(t, CAP)
def sheet(t): return [PageBreak(), Paragraph(t, SHEET)]
def SP(h=4): return Spacer(1, h)


def lines(items, st=LINE):
    return [Paragraph(f"{k} = {v}", st) for k, v in items]


def tbl(data, widths=None, fs=7, hdr=1, right=(), center=(), zebra=True, hdrbg='#d9e2f3'):
    cw = [w * mm for w in widths] if widths else None
    t = Table(data, colWidths=cw, repeatRows=hdr)
    st = [('FONT', (0, 0), (-1, -1), 'Helvetica', fs), ('FONT', (0, 0), (-1, hdr - 1), 'Helvetica-Bold', fs),
          ('BACKGROUND', (0, 0), (-1, hdr - 1), colors.HexColor(hdrbg)), ('GRID', (0, 0), (-1, -1), 0.25, colors.HexColor('#8a8a8a')),
          ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 1.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.6),
          ('LEFTPADDING', (0, 0), (-1, -1), 2.5), ('RIGHTPADDING', (0, 0), (-1, -1), 2.5)]
    for c in right: st.append(('ALIGN', (c, hdr), (c, -1), 'RIGHT'))
    for c in center: st.append(('ALIGN', (c, 0), (c, -1), 'CENTER'))
    if zebra:
        for i in range(hdr + 1, len(data), 2): st.append(('BACKGROUND', (0, i), (-1, i), colors.HexColor('#f4f6fa')))
    t.setStyle(TableStyle(st))
    return t


def kvtable(rows, widths=(70, 110), fs=8):
    return tbl([['Item', 'Particulars']] + [list(r) for r in rows], list(widths), fs=fs)


class Doc(BaseDocTemplate):
    def __init__(self, fn, vol, vtitle, **kw):
        super().__init__(fn, pagesize=A4, leftMargin=15 * mm, rightMargin=15 * mm, topMargin=22 * mm, bottomMargin=18 * mm,
                         title=f"Synthetic DPR - Volume {vol} - {vtitle}", author='Synthetic DPR Generator (test data)')
        self.vol, self.vtitle = vol, vtitle
        fr = Frame(self.leftMargin, self.bottomMargin, self.width, self.height, id='f', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)
        self.addPageTemplates([PageTemplate(id='p', frames=[fr], onPage=self.deco)])

    def deco(self, c, doc):
        c.saveState()
        w, h = A4
        c.setFont('Helvetica', 7); c.setFillColor(colors.HexColor('#444444'))
        c.drawString(15 * mm, h - 12 * mm, "SYNTHETIC SAMPLE DPR - NH-48E (FICTITIOUS) - FOR SOFTWARE TESTING ONLY - NOT A REAL PROJECT")
        c.drawRightString(w - 15 * mm, h - 12 * mm, f"Volume {self.vol}: {self.vtitle}")
        c.setStrokeColor(colors.HexColor('#999999')); c.setLineWidth(0.4)
        c.line(15 * mm, h - 14 * mm, w - 15 * mm, h - 14 * mm); c.line(15 * mm, 14 * mm, w - 15 * mm, 14 * mm)
        c.drawString(15 * mm, 9.5 * mm, f"Doc. No. SDPR/NH48E/V-{self.vol}/2026  Rev 0")
        c.drawRightString(w - 15 * mm, 9.5 * mm, f"Vol {self.vol} - Page {doc.page}")
        c.restoreState()

    def afterFlowable(self, fl):
        if isinstance(fl, Paragraph) and fl.style.name == 'H1':
            self.notify('TOCEntry', (0, fl.getPlainText(), self.page))


def cover(vol, vtitle, sub, name=None, extra=None):
    nm = name or OV.get(('SI', 'proj', 'name'), 'NH-48E') if vol == 'IV' else 'NH-48E'
    out = [SP(60), P('NATIONAL HIGHWAYS AUTHORITY OF INDIA', COV2), P('(Fictitious client - synthetic test document)', COV2), SP(20),
           P(f'DETAILED PROJECT REPORT', COV), P(f'Four-Laning with Paved Shoulders of Khed - Shirur Section of {nm} (fictitious)<br/>from Km 120+000 to Km 168+500', COV2), SP(24),
           P(f'VOLUME {vol}', COV), P(vtitle, COV), SP(8), P(sub, COV2), SP(30),
           P('SYNTHETIC DOCUMENT - GENERATED FOR TESTING AI-BASED DPR REVIEW TOOLS', WARN),
           P('All places, people, structures, survey data, rates and quantities are fictitious. Technical thresholds are simplified for testing and must not be used for real design. This document deliberately contains seeded inconsistencies, omissions and calculation errors.', COV2)]
    if extra: out += extra
    out += [SP(20), P('Prepared by: Fictitious Consultants Pvt. Ltd. (synthetic)', COV2), P('Rev 0 - Draft for appraisal', COV2)]
    return out


def toc():
    t = TableOfContents()
    t.levelStyles = [ParagraphStyle('t0', fontName='Helvetica', fontSize=9, leading=13, leftIndent=8, firstLineIndent=-8)]
    return [PageBreak(), Paragraph('CONTENTS', H1S), t]


def build(fn, vol, vtitle, story):
    d = Doc(fn, vol, vtitle)
    d.multiBuild(story)
    print('built', fn)


def ff(x, n=2): return f"{x:,.{n}f}"
