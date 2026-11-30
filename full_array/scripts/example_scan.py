#!/apps/anaconda/bin/python
"""Example timing in the style of the reference figure of the project slides:
write phase  - all 24 addresses written in order (0..23) with alternating data DIN = 1,0,1,0,...
read phase   - all 24 addresses read back in the same order (DIN keeps alternating but writing is disabled).
The highlighted bit is Q12 (row 1, column 2, address 8): written with 1 at t1 and read as 1 at t2."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parent))
from simulate_array import make_deck, run
data = [1 - (a % 2) for a in range(24)]
st = [0] * 24; ops = []
for a in range(24):
    st[a] = data[a]; ops.append(dict(kind='write', phase='scan', addr=a, bit=data[a], expected=st.copy()))
for a in range(24):
    ops.append(dict(kind='read', phase='scan', addr=a, bit=data[a], expected=st.copy()))
d = make_deck(custom_ops=ops, strobe=False).replace('maxstep=500p errpreset=moderate', 'maxstep=50p errpreset=moderate')
d = d.replace('ic Xchip.', 'ic DOUT=0 Xchip.XLATCH.n0=0 Xchip.XLATCH.nb=vdd Xchip.', 1)
run('array_example_scan', d, custom_ops=ops)
