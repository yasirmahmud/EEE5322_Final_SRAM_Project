#!/apps/anaconda/bin/python
"""Write-1 / read-1 / write-0 / read-0 timing of every one of the 24 cells (5 ps-class accuracy)."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate_array import make_deck, run
st = [0] * 24; ops = []
for a in range(24):
    for kind, bit in [('write', 1), ('read', 1), ('write', 0), ('read', 0)]:
        if kind == 'write': st[a] = bit
        ops.append(dict(kind=kind, phase='timing_all', addr=a, bit=bit, expected=st.copy()))
d = make_deck(custom_ops=ops, strobe=False).replace('maxstep=500p errpreset=moderate', 'maxstep=10p errpreset=conservative')
d = '\n'.join(l for l in d.splitlines() if not l.startswith('save ')) + '\nsave CLK1 CLK2 WR RD DIN DOUT ' + ' '.join(f'Xchip.XMEM.Q{r}_{c}' for r in range(4) for c in range(6)) + '\n'
d = d.replace('ic Xchip.', 'ic DOUT=0 Xchip.XLATCH.n0=0 Xchip.XLATCH.nb=vdd Xchip.', 1)
run('array_timing_all', d, custom_ops=ops)
