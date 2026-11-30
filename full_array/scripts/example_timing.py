#!/apps/anaconda/bin/python
"""Example-timing run in the style of the project slides: select bit (row 1, column 2),
write 1, read 1, write 0, read 0 (after one read of address 0 so the address change is visible)."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate_array import make_deck, run
st = [0] * 24; ops = []
for kind, addr, bit in [('read', 0, 0), ('write', 8, 1), ('read', 8, 1), ('write', 8, 0), ('read', 8, 0)]:
    if kind == 'write': st[addr] = bit
    ops.append(dict(kind=kind, phase='example', addr=addr, bit=bit, expected=st.copy()))
d = make_deck(custom_ops=ops, strobe=False).replace('maxstep=500p errpreset=moderate', 'maxstep=10p errpreset=conservative')
d = d.replace('ic Xchip.', 'ic DOUT=0 Xchip.XLATCH.n0=0 Xchip.XLATCH.nb=vdd Xchip.', 1)
run('array_example', d, custom_ops=ops)
