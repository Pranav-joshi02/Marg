"""Read printed horizontal curve schedules and dimensioned plan annotations."""
import re

from .repository import uid

COLUMNS = {'curve':'asset_id', 'pi ch':'pi_station', 'delta (deg)':'deflection_deg',
           'r (m)':'radius_m', 'ls (m)':'transition_m', 'e (%)':'superelevation_pct',
           'ts':'ts_station', 'sc':'sc_station', 'cs':'cs_station', 'st':'st_station',
           'lc (m)':'circular_length_m', 'dir':'direction'}
NUMBER = r'[+-]?\d+(?:\.\d+)?'
PLAN = re.compile(rf'(?P<asset_id>[A-Z][A-Z0-9]*-\d+)\s+R\s*=\s*(?P<radius_m>{NUMBER})\s*m\s+'
                  rf'Ls\s*=\s*(?P<transition_m>{NUMBER})\s*m\s+e\s*=\s*(?P<superelevation_pct>{NUMBER})\s*%'
                  rf'\s+PI\s+(?P<pi_station>\d+\+\d{{3}}(?:\.\d+)?)\b', re.I)


def curve_records(runs, page):
    lines = {}
    revisions = []
    for x,y,text,box in runs:
        text = text.strip()
        lines.setdefault(round(y), []).append((x,text,box))
        revision = re.search(r'(?:\bDoc\.\s*No\..*?\bRev\s+|\bREV\s*:\s*)([\w.-]+)\s*$',text,re.I)
        if revision:
            revisions.append((revision[1],box))
    def record(values,role):
        if len(revisions)==1:
            values['printed_revision'] = revisions[0]
        where = f"Page {page} / {role} / {values['asset_id'][0]}"
        fields = {key:dict(id=uid(),raw=text,field=key,method='native_pdf',bbox=box,
                           locator=f'{where} / {key}',section_role=role) for key,(text,box) in values.items()}
        return dict(locator=where,fields=fields,section_role=role)
    output = []
    columns = []
    for y in sorted(lines,reverse=True):
        cells = sorted(lines[y])
        keys = [COLUMNS.get(text.casefold()) for _,text,_ in cells]
        if len(keys)==len(COLUMNS) and set(keys)==set(COLUMNS.values()):
            columns = [(x,key) for (x,_,_),key in zip(cells,keys)]
            continue
        if columns and len(cells)==len(columns) and all(x>=left-3 and (i+1==len(columns) or x<columns[i+1][0]-2)
                for i,((x,_,_),(left,_)) in enumerate(zip(cells,columns))):
            values = {key:(text,box) for (_,key),(_,text,box) in zip(columns,cells)}
            if re.fullmatch(r'[A-Z][A-Z0-9]*-\d+',values['asset_id'][0],re.I):
                output.append(record(values,'curve_schedule'))
        for _,text,box in cells:
            match = PLAN.fullmatch(text) or PLAN.match(text)
            if match:
                output.append(record({k:(v,box) for k,v in match.groupdict().items()},'curve_plan'))
    return output
