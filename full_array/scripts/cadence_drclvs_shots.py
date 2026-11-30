#!/apps/anaconda/bin/python
"""Screenshots of the Pegasus DRC log and LVS comparison report of each cell, opened in the
Virtuoso text viewer (view()) and captured unmodified from the X server with ImageMagick import.
DRC window: end of drc.log (rule count, 'Total DRC Results : 0', 'Pegasus finished normally').
LVS window: the CELL COMPARISON result box and device/pin/net statistics of lvs_report.txt.cls."""
from pathlib import Path
import subprocess, os, re
ROOT = Path(__file__).resolve().parents[1]; PH = ROOT / 'results/physical'
out = ROOT / 'results/cadence_drclvs'; out.mkdir(exist_ok=True)
cells = ['sram_4x6', 'bitcell', 'sense_amp', 'row_decoder', 'column_decoder', 'rw_control', 'write_driver', 'column_mux', 'bit_array',
         'precharge', 'read_latch', 'bit_array']
cells = list(dict.fromkeys(cells))
LINE, CHROME = 14, 80          # logical pixels per text line, menu + scrollbar + status bar
def find(lines, pat, last=False):
    idx = [i + 1 for i, l in enumerate(lines) if re.search(pat, l)]
    assert idx, pat
    return idx[-1] if last else idx[0]
code, titles = [], []
for k, c in enumerate(cells):
    d = (PH / c / 'drc.log').read_text(errors='ignore').splitlines()
    a, b, hl = find(d, r'Generating summary'), find(d, r'Pegasus finished normally', True), find(d, r'Total DRC Results', True)
    l = (PH / c / 'lvs_report.txt.cls').read_text(errors='ignore').splitlines()
    la, lb, lh = find(l, r'MATCH\s+<<<') - 3, find(l, r'^Nets ') + 1, find(l, r'MATCH\s+<<<')
    col, row = k % 3, k // 3
    x0, y0 = 20 + col * 1240, 20 + row * 620
    for kind, f, s, e, h, w in [('DRC', f'results/physical/{c}/drc.log', a, b, hl, 560), ('LVS', f'results/physical/{c}/lvs_report.txt.cls', la, lb, lh, 640)]:
        t = f'{kind} {c}'; titles.append(t)
        H = CHROME + LINE * (e - s + 1)
        xx = x0 if kind == 'DRC' else x0 + 580
        code += [f'w=view("{f}" list({xx}:{y0} {xx + w}:{y0 + H}) "{t}")',
                 f'hiGoToLine(w {e} ?align \'bottom ?forceAlign t ?highlight nil)',
                 f'hiGoToLine(w {h} ?highlight t ?forceAlign nil)']
cap = ROOT / 'scripts/x_capture.sh'
cap.write_text('#!/bin/bash\n# x_capture.sh outdir title... : capture each named X window unmodified\nout=$1; shift; sleep 20\n'
               'for t in "$@"; do id=$(xwininfo -root -tree | grep "\\"$t\\"" | head -1 | awk \'{print $1}\'); '
               'import -window "$id" "$out/$(echo $t | tr \' \' \'_\').png"; done\n')
os.chmod(cap, 0o755)
code += ['sh("' + str(cap) + ' ' + str(out) + ' ' + ' '.join(f"'{t}'" for t in titles) + ' &")', 'hiRegTimer("exit()" 900)']
p = ROOT / 'scripts/cadence_drclvs_generated.il'; p.write_text('\n'.join(code) + '\n')
env = dict(os.environ, QT_SCALE_FACTOR='2')
subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 7600x8200x24', 'virtuoso', '-nocdsinit', '-replay', str(p), '-log', str(ROOT / 'results/cadence_drclvs.log')],
               cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
print(len(list(out.glob('*.png'))), 'of', len(titles))
