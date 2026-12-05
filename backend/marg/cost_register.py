"""Native cost-register adapters. Column bands accept right-aligned numeric cells."""
import re
from decimal import Decimal
from .repository import uid

LABELS = {'row':'bill_row','item':'item_id','description':'description','ref':'scope',
          'unit':'pay_unit','quantity':'quantity','rate (rs)':'rate','amount (rs)':'amount'}
MONEY = re.compile(r'^[+-]?(?:\d+|\d{1,3}(?:,\d{3})+|\d{1,2}(?:,\d{2})+,\d{3})(?:\.\d+)?$')


def cost_records(runs, number):
    lines = {}
    for x,y,text,box in runs:
        lines.setdefault(round(y), []).append((x,text.strip(),box))
    bands = None
    rows = []
    analysis = {}
    components = []
    component_columns = ['component', 'type', 'quantity', 'basic rate (rs)', 'amount (rs)']
    component_header = None
    complete = False
    revisions = [(text.strip(), box) for _,_,text,box in runs if re.match(r'Doc\.\s*No\.\s+.+\bRev\s+\S+', text.strip(), re.I)]
    def record(values, role):
        if len(revisions) == 1:
            values = dict(values, document_revision=revisions[0])
        locator = f'Page {number} / {role}'
        subject = values.get('bill_row') or values.get('component') or values.get('item_id')
        if subject:
            locator += f' / {subject[0]}'
        fields = {}
        for key,(raw,box) in values.items():
            block = {'id':uid(),'raw':raw,'field':key,'bbox':box,'method':'native_pdf','section_role':role,
                     'locator':f'{locator} / {key}'}
            if key in ('rate','analysis_rate','amount','quantity','component_quantity','component_rate','component_amount','direct_cost'):
                if not MONEY.fullmatch(raw):
                    block['review_required'] = True
                else:
                    block['numeric_value'] = str(Decimal(raw.replace(',','')))
            fields[key] = block
        return {'locator':locator,'fields':fields,'section_role':role}
    for _,line in sorted(lines.items(), reverse=True):
        line.sort()
        if analysis and [v.casefold() for _,v,_ in line] == component_columns:
            component_header = [x for x,_,_ in line]
            components = []
            complete = True
            continue
        if component_header:
            direct = re.fullmatch(r'Direct cost \(Rs\)\s*:\s*(.+)', line[0][1], re.I) if len(line)==1 else None
            if direct:
                analysis['direct_cost'] = (direct[1].strip(), line[0][2])
                if complete and components:
                    analysis['component_count'] = (str(len(components)),line[0][2])
                component_header = None
            elif len(line)==5 and all(left-3 <= x and (i==4 or x < component_header[i+1]-2)
                     for i,((x,_,_),left) in enumerate(zip(line,component_header))) and all(MONEY.fullmatch(v) for _,v,_ in line[2:]):
                component = {key:(v,box) for key,(_,v,box) in zip(
                    ('component','resource_type','component_quantity','component_rate','component_amount'),line)}
                components.append(record(dict(component,item_id=analysis['item_id']), 'rate_component'))
            else:
                complete = False
        keys = ['specification' if v.casefold() == 'specification' else LABELS.get(v.casefold()) for _,v,_ in line]
        if len(keys)==len(set(keys)) and set(LABELS.values()).issubset(keys) and None not in keys:
            bands = [(x,key) for (x,_,_),key in zip(line,keys)]
            continue
        if bands and len(line)==len(bands) and all(x >= left-3 and (i+1==len(bands) or x < bands[i+1][0]-2)
                for i,((x,_,_), (left,_)) in enumerate(zip(line,bands))):
            fields = {key:(v,b) for (_,v,b),(_,key) in zip(line,bands)}
            if all(MONEY.fullmatch(fields[k][0]) for k in ('quantity','rate','amount')):
                rows.append(record(fields,'boq'))
        if len(line)==1:
            _,v,box = line[0]
            match = re.fullmatch(r'Rate analysis\s+([\w./-]+)',v,re.I)
            if match:
                analysis = {'item_id':(match[1],box)}
            elif analysis:
                for label,key in [('Item','description'),('Unit','pay_unit'),('Specification','specification'),('Rate per unit (Rs)','analysis_rate')]:
                    m = re.fullmatch(re.escape(label)+r'\s*:\s*(.+)',v,re.I)
                    if m:
                        analysis[key] = (m[1].strip(),box)
    if {'item_id','description','pay_unit','analysis_rate'} <= analysis.keys():
        rows.extend(components)
        rows.append(record(analysis,'rate_analysis'))
    return rows
