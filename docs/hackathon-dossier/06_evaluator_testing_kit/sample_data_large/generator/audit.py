import pickle, math
from model import *
with open(WORK_DIR / 'model.pkl', 'rb') as _f:
    M = pickle.load(_f)
v=[]
for c in M['curves']:
    if c['R']<REG['min_radius'][c['V']]: v.append(('radius',c['id'],c['R'],c['V']))
    if c['e']>REG['max_e']: v.append(('e',c['id']))
for i,p in enumerate(M['vips']):
    if p['g_out'] is not None and abs(p['g_out'])>REG['max_grade'][sect(p['ch']+250)[2]]: v.append(('grade',p['id'],p['g_out']))
    if p['typ'] in('crest','sag'):
        k=REG['K_crest' if p['typ']=='crest' else 'K_sag'][p['V']]
        if p['K']<k: v.append(('K',p['id'],p['typ'],p['K'],k))
        # check VC fits
        if i<len(M['vips'])-1 and p['L']/2+M['vips'][i+1]['L']/2>M['vips'][i+1]['ch']-p['ch']: v.append(('VCoverlap',p['id'],p['L']))
for s in M['structs']:
    t=s['type']
    if t=='VUP' and s['clear']<5.5: v.append(('VUP',s['id'],s['clear']))
    if t=='LVUP' and s['clear']<3.5: v.append(('LVUP',s['id'],s['clear']))
    if t=='PUP' and s['clear']<2.5: v.append(('PUP',s['id'],s['clear']))
    if t in('MNB','MJB') and s['width']<12: v.append(('width',s['id'],s['width']))
    if t=='CV' and s['kind']=='Pipe' and s['dia']<1.2: v.append(('pipe',s['id']))
for x in v: print(x)
# curve overlaps
cs=M['curves']
for a,b in zip(cs,cs[1:]):
    if a['ST']>b['TS']: print('curve overlap',a['id'])
print(sorted(set((t['id'],round(t['cvpd'])) for t in M['traffic'])))
