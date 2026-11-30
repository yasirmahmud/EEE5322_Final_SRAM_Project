#!/apps/anaconda/bin/python
"""Export schematics and symbols on a white background without grid (report figures)."""
from pathlib import Path
import subprocess, os, sys
ROOT = Path(__file__).resolve().parents[1]; out = ROOT / 'results/figures_white'; out.mkdir(exist_ok=True)
names = ['inv','nand2','nand3','and3','tg','bitcell','row_decoder','column_decoder','rw_control','write_driver','column_mux','precharge_unit','precharge','sense_amp','read_latch','bit_array','sram_4x6']
mode = sys.argv[1] if len(sys.argv) > 1 else 'fullColor'
code = ['lc=cdfCreateUserLibCDF(ddGetObj("gpdk045")) lc->instDisplayMode="instName" lc->paramDisplayMode="parameter"',
        'foreach(c (list "nmos1v" "pmos1v") cc=cdfCreateUserCellCDF(ddGetObj("gpdk045" c)) cc->paramLabelSet="w l" cc->modelLabelSet="" cc->opPointLabelSet="")']
for c in names:
    for v, vt in [('schematic', 'schematic'), ('symbol', 'schematicSymbol')]:
        code += [f'w=deOpenCellView("sram_project" "{c}" "{v}" "{vt}" nil "r")',
                 f'hiExportImage(?fileName "{out / (c + "_" + v + ".png")}" ?window w ?exportRegion \'entireDesign ?scaleFactor 4.0 ?bgColor "white" ?colorType \'{mode} ?fgColor "black" ?windowProps list(list("drawGridOn" nil) list("drawAxesOn" nil)))']
code += ['exit()']; p = ROOT / 'scripts/sch_white_generated.il'; p.write_text('\n'.join(code) + '\n')
env = os.environ.copy()
r = subprocess.run(['xvfb-run', '-a', '-s', '-screen 0 2560x1600x24', 'virtuoso', '-nocdsinit', '-replay', str(p), '-log', str(ROOT / 'results/sch_white.log')], cwd=ROOT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT)
print(r.returncode, len(list(out.glob('*.png'))))
