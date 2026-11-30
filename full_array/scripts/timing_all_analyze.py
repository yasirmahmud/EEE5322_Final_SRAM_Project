#!/apps/anaconda/bin/python
"""50%-50% write/read delays of all 24 cells from results/array_timing_all."""
from pathlib import Path
import sys, json, numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT / 'scripts'))
from analyze_array import read
d = read(ROOT / 'results/array_timing_all/psf/tran.tran.tran'); t = d['time']
def cross(sig, th, t0, t1, rising):
    m = (t >= t0) & (t <= t1); tt = t[m]; v = d[sig][m]
    for i in range(len(v) - 1):
        if (v[i] < th <= v[i + 1]) if rising else (v[i] > th >= v[i + 1]):
            return tt[i] + (th - v[i]) * (tt[i + 1] - tt[i]) / (v[i + 1] - v[i])
    return None
rows = []; errors = 0
for a in range(24):
    r, c = divmod(a, 6); q = f'Xchip.XMEM.Q{r}_{c}'; res = {'addr': a, 'row': r, 'col': c}
    for k, (name, node, rising) in enumerate([('write1', q, True), ('read1', 'DOUT', True), ('write0', q, False), ('read0', 'DOUT', False)]):
        base = (4 * a + k) * 50e-9; t0 = base + 20e-9
        a0 = cross('CLK1', .55, t0 - 1e-9, t0 + 2e-9, True); b0 = cross(node, .55, t0 - 1e-9, t0 + 18e-9, rising)
        if a0 is None or b0 is None: errors += 1; res[name] = None
        else: res[name] = (b0 - a0) * 1e12
    rows.append(res)
summ = {k: {'min': min(x[k] for x in rows), 'max': max(x[k] for x in rows), 'mean': float(np.mean([x[k] for x in rows])),
            'worst_addr': max(rows, key=lambda x: x[k])['addr']} for k in ['write1', 'write0', 'read1', 'read0']}
(ROOT / 'results/timing_all.json').write_text(json.dumps({'rows': rows, 'summary': summ, 'missing': errors}, indent=1))
print('missing', errors); [print(k, {kk: round(vv, 1) for kk, vv in v.items()}) for k, v in summ.items()]
