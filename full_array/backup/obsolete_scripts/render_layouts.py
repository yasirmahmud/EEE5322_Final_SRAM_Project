#!/apps/anaconda/bin/python
"""High-resolution layout plots rendered from the verified GDS (results/physical/<cell>/layout.gds)."""
from pathlib import Path
import sys
import numpy, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Patch
ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT.parent / 'sram_cell/.python_packages'))
import gdstk
OUT = ROOT / 'results/figures_layout'; OUT.mkdir(exist_ok=True)
# (gds layer, name, face color, face alpha, edge color, line width)
LAYERS = [(2, 'Nwell', '#1f6f3f', 0.18, '#3fcf6f', 0.8), (5, 'Pimp', 'none', 0, '#ffb000', 0.6), (4, 'Nimp', 'none', 0, '#d8d800', 0.6),
          (1, 'Oxide', '#21c35a', 0.55, '#5dff8e', 0.6), (3, 'Poly', '#ff2a2a', 0.80, '#ff7a7a', 0.6), (6, 'Cont', '#ffffff', 0.95, '#ffffff', 0.3),
          (7, 'Metal1', '#2f7bff', 0.55, '#7fb0ff', 0.6), (8, 'Via1', '#e0f0ff', 0.95, '#ffffff', 0.3), (9, 'Metal2', '#ff4fd8', 0.45, '#ff9cec', 0.6),
          (10, 'Via2', '#e0f0ff', 0.95, '#ffffff', 0.3), (11, 'Metal3', '#19e0b0', 0.42, '#8fffe4', 0.6), (30, 'Via3', '#ffffff', 0.9, '#ffffff', 0.3),
          (31, 'Metal4', '#ffd400', 0.40, '#ffe97a', 0.6), (32, 'Via4', '#ffffff', 0.9, '#ffffff', 0.3), (33, 'Metal5', '#ff8c1a', 0.40, '#ffc07a', 0.6),
          (34, 'Via5', '#ffffff', 0.9, '#ffffff', 0.3), (35, 'Metal6', '#b26bff', 0.40, '#d6b0ff', 0.6), (37, 'Via6', '#ffffff', 0.9, '#ffffff', 0.3),
          (38, 'Metal7', '#3ce0ff', 0.40, '#a6f2ff', 0.6)]

def render(cell, width_px=3000, legend=False):
    lib = gdstk.read_gds(str(ROOT / 'results/physical' / cell / 'layout.gds'))
    top = lib.top_level()[0]
    (x0, y0), (x1, y1) = top.bounding_box()
    w, h = x1 - x0, y1 - y0; pad = 0.04 * max(w, h)
    figw = 10.0; figh = figw * (h + 2 * pad) / (w + 2 * pad) + (0.55 if legend else 0)
    f = plt.figure(figsize=(figw, figh), facecolor='black')
    ax = f.add_axes([0, (0.55 / figh) if legend else 0, 1, 1 - ((0.55 / figh) if legend else 0)]); ax.set_facecolor('black')
    used = []
    for lay, name, fc, fa, ec, lw in LAYERS:
        polys = [p.points for p in top.get_polygons(layer=lay, datatype=0)]
        if not polys: continue
        used.append((name, fc if fc != 'none' else ec))
        scale = max(w, h)
        lwp = lw * (12 / scale) ** 0.35 if scale > 12 else lw
        ax.add_collection(PolyCollection(polys, facecolors=(matplotlib.colors.to_rgba(fc, fa) if fc != 'none' else 'none'), edgecolors=ec, linewidths=lwp))
    ax.add_patch(plt.Rectangle((x0, y0), w, h, fill=False, ec='#9a9a9a', lw=0.8, ls='--'))
    ax.set_xlim(x0 - pad, x1 + pad); ax.set_ylim(y0 - pad, y1 + pad); ax.set_aspect('equal'); ax.axis('off')
    # scale bar
    nice = [0.5, 1, 2, 5, 10, 20]; sb = min(nice, key=lambda s: abs(s - w / 5))
    bx, by = x0, y0 - pad * 0.55
    ax.plot([bx, bx + sb], [by, by], color='white', lw=2.5, solid_capstyle='butt')
    ax.text(bx + sb / 2, by + pad * 0.12, f'{sb:g} µm', color='white', ha='center', va='bottom', fontsize=11)
    ax.text(x1, by + pad * 0.12, f'{w:.2f} × {h:.2f} µm', color='white', ha='right', va='bottom', fontsize=11)
    if legend:
        lax = f.add_axes([0, 0, 1, 0.55 / figh]); lax.axis('off')
        lax.legend(handles=[Patch(fc=c, ec=c, label=n) for n, c in used if not n.startswith('Via') and n != 'Cont'] + [Patch(fc='white', ec='white', label='Cont/Via')],
                   loc='center', ncol=8, frameon=False, labelcolor='white', fontsize=10, handlelength=1.4)
    f.savefig(OUT / f'{cell}.png', dpi=width_px / figw, facecolor='black'); plt.close(f)

if __name__ == '__main__':
    cells = sys.argv[1:] or ['inv', 'nand2', 'nand3', 'and3', 'tg', 'precharge_unit', 'sense_amp', 'read_latch', 'row_decoder', 'column_decoder',
                             'rw_control', 'write_driver', 'column_mux', 'precharge', 'bitcell', 'bit_array', 'sram_4x6']
    for c in cells: render(c, 4200 if c == 'sram_4x6' else 3000, legend=(c in ('sram_4x6', 'bitcell')))
    print('rendered', len(cells))
