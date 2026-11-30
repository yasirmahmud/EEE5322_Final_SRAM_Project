#!/apps/anaconda/bin/python
"""Report figures exported directly from Cadence Virtuoso (no image post-processing).
Schematics/symbols: hiExportImage, black background, bright thick lines, display packets from cadence_display/bright_schematic.drf.
Layouts: hiExportImage of the layout editor, all hierarchy levels, packets from cadence_display/bright_layout.drf."""
from pathlib import Path
import subprocess, os
ROOT = Path(__file__).resolve().parents[1]; out = ROOT / 'results/cadence_shots'; out.mkdir(exist_ok=True)
cells = ['inv','nand2','nand3','and3','tg','bitcell','row_decoder','column_decoder','rw_control','write_driver','column_mux',
         'precharge_unit','precharge','sense_amp','read_latch','bit_array','sram_4x6']
drf = 'drLoadDrf("cadence_display/bright_schematic.drf" nil) drLoadDrf("cadence_display/bright_layout.drf" nil)'
code = ['lc=cdfCreateUserLibCDF(ddGetObj("gpdk045")) lc->instDisplayMode="instName" lc->paramDisplayMode="parameter"',
        'foreach(c (list "nmos1v" "pmos1v") cc=cdfCreateUserCellCDF(ddGetObj("gpdk045" c)) cc->paramLabelSet="w l" cc->modelLabelSet="" cc->opPointLabelSet="")']
for c in cells:
    for v, vt in [('schematic', 'schematic'), ('symbol', 'schematicSymbol')]:
        code += [f'w=deOpenCellView("sram_project" "{c}" "{v}" "{vt}" nil "r") {drf} hiRedraw(w)',
                 f'printf("IMG {c}_{v} %L\\n" hiExportImage(?fileName "{out / f"{c}_{v}.png"}" ?window w ?exportRegion \'entireDesign ?scaleFactor {(3.0 if c in ("sram_4x6", "bit_array") else 2.0) if v == "schematic" else 1.0} ?bgColor "black" ?windowProps list(list("drawGridOn" nil) list("drawAxesOn" nil))))',
                 'hiCloseWindow(w)']
for c in cells:
    width = 4000 if c in ('bit_array', 'sram_4x6') else 2400
    code += [f'w=deOpenCellView("sram_project" "{c}" "layout" "maskLayout" nil "r") {drf}',
             'geSetAreaViewLevel(w w~>cellView~>bBox 0 32) hiRedraw(w)',
             f'printf("IMG {c}_layout %L\\n" hiExportImage(?fileName "{out / f"{c}_layout.png"}" ?window w ?exportRegion \'entireDesign ?width {width}))',
             'hiCloseWindow(w)']
code += ['exit()']; p = ROOT / 'scripts/cadence_shots_generated.il'; p.write_text('\n'.join(code) + '\n')
r = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 2560x1600x24', 'virtuoso', '-nocdsinit', '-replay', str(p), '-log', str(ROOT / 'results/cadence_shots.log')],
                   cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
log = (ROOT / 'results/cadence_shots.log').read_text(errors='ignore')
ok = [l for l in log.splitlines() if l.startswith('\\o IMG') and l.endswith(' t')]
print(r.returncode, len(ok), 'images of', 3 * len(cells))
