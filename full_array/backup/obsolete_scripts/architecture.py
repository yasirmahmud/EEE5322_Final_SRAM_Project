#!/apps/anaconda/bin/python
"""Clean block diagram of the 4x6 SRAM architecture (signals as implemented)."""
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch
ROOT = Path(__file__).resolve().parents[1]
plt.rcParams.update({'font.family': 'serif', 'font.serif': ['DejaVu Serif'], 'font.size': 9})
f, ax = plt.subplots(figsize=(7.2, 3.6)); ax.set(xlim=(0, 14.4), ylim=(0, 7.2)); ax.axis('off')

def box(x, y, w, h, title, sub='', fc='#eaf1f8'):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle='round,pad=0.02,rounding_size=0.12', fc=fc, ec='#1f4e79', lw=1.2))
    ax.text(x + w / 2, y + h / 2 + (0.17 if sub else 0), title, ha='center', va='center', fontsize=9, weight='bold', color='#102a43')
    if sub: ax.text(x + w / 2, y + h / 2 - 0.25, sub, ha='center', va='center', fontsize=7, color='#334e68')

def arrow(a, b, label='', lx=0, ly=0, both=False):
    ax.annotate('', xy=b, xytext=a, arrowprops=dict(arrowstyle='<->' if both else '->', lw=1.1, color='#243b53'))
    if label: ax.text((a[0] + b[0]) / 2 + lx, (a[1] + b[1]) / 2 + ly, label, fontsize=7, ha='center', va='center', color='#243b53')

box(5.2, 5.75, 4.4, 1.0, 'Precharge (6 pairs)', 'BL, BLB pulled to VDD while CLK2 = 1')
box(5.2, 3.15, 4.4, 2.1, 'Bit array  4 rows x 6 columns', '24 six-transistor cells')
box(1.4, 3.35, 2.8, 1.7, 'Row decoder', '2-to-4, enabled by ROWEN')
box(5.2, 1.65, 4.4, 1.0, 'Column mux (12 TGs)', 'selected pair -> GBL / GBLB')
box(1.4, 1.65, 2.8, 1.0, 'Column decoder', '3-to-6; 110/111 select none')
box(10.6, 3.6, 3.2, 1.6, 'R/W control', 'CLK1/CLK2, WR/RD interlock', fc='#fdf3e1')
box(4.4, 0.1, 2.6, 0.95, 'Write driver', 'DIN -> GBL / GBLB')
box(7.8, 0.1, 2.6, 0.95, 'Sense amp', '5T OTA + inverter')
box(11.2, 0.1, 2.6, 0.95, 'Output latch', 'holds DOUT')
arrow((4.2, 4.2), (5.2, 4.2), 'WL0-3', 0, .2)
arrow((7.4, 5.75), (7.4, 5.25), 'BL/BLB', .55, 0)
arrow((7.4, 3.15), (7.4, 2.65), 'BL/BLB', .55, 0, both=True)
arrow((4.2, 2.15), (5.2, 2.15), 'CS0-5', 0, .2)
arrow((5.6, 1.65), (5.6, 1.05), 'GBL/B', -.45, 0, both=True)
arrow((9.1, 1.65), (9.1, 1.05), 'GBL/B', .45, 0)
arrow((10.4, .57), (11.2, .57), 'SENSE', 0, .18)
arrow((13.8, .57), (14.35, .57)); ax.text(14.25, .9, 'DOUT', fontsize=8, ha='center')
for y, t in [(4.45, 'R1, R0'), (2.15, 'C2, C1, C0')]:
    arrow((0.2, y), (1.4, y), t, 0, .2)
def poly(pts, label='', lp=None):
    ax.plot([p[0] for p in pts[:-1]], [p[1] for p in pts[:-1]], color='#243b53', lw=1.1)
    ax.annotate('', xy=pts[-1], xytext=pts[-2], arrowprops=dict(arrowstyle='->', lw=1.1, color='#243b53'))
    if label: ax.text(lp[0], lp[1], label, fontsize=7, ha='center', va='center', color='#243b53')
poly([(10.9, 5.2), (10.9, 6.25), (9.6, 6.25)], 'PCB', (10.25, 6.45))
poly([(10.75, 5.2), (10.75, 7.05), (2.8, 7.05), (2.8, 5.05)], 'ROWEN', (6.8, 6.9))
poly([(11.0, 3.6), (11.0, 1.35), (6.2, 1.35), (6.2, 1.05)], 'WEN, WENB', (11.55, 2.5))
poly([(12.6, 3.6), (12.6, 1.05)], 'REN, RENB', (13.35, 2.3))
ax.text(12.6, 6.45, 'CLK1, CLK2, WR, RD, C2, C1', fontsize=7, ha='center'); arrow((12.6, 6.25), (12.6, 5.2))
ax.text(2.9, .55, 'DIN', fontsize=8, ha='center'); arrow((3.3, .57), (4.4, .57))
f.tight_layout(pad=0.1); f.savefig(ROOT / 'results/figures/architecture_ieee.png', dpi=300); print('ok')
