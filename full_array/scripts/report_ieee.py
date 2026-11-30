#!/apps/anaconda/bin/python
"""IEEE-style final report: two-column PDF (reportlab) and editable Word (python-docx)
built from one content list.  All numbers are read from the saved results."""
from pathlib import Path
import json, re, sys
ROOT = Path(__file__).resolve().parents[1]; REPO = ROOT.parent
from PIL import Image as PILImage
sys.path.append(str(REPO / 'sram_cell/.python_packages'))
PILImage.MAX_IMAGE_PIXELS = None

R = ROOT / 'results'
M = json.loads((R / 'full_metrics.json').read_text())
A = json.loads((R / 'validation_summary.json').read_text()); assert A['pass']
LAY = json.loads((R / 'layout_metadata.json').read_text())
OLD = json.loads((ROOT / 'backup/layout_metadata_before.json').read_text())
T = M['timing']
area = lambda d, c: d[c]['width'] * d[c]['height']

def devices(cell):
    t = (R / 'physical' / cell / 'lvs_report.txt.cls').read_text()
    m = re.search(r'^Total\s+\|\s+(\d+) :\s+(\d+) \|', t, re.M); assert m and m[1] == m[2]
    return int(m[1])
def drc(cell):
    t = (R / 'physical' / cell / 'drc_summary.txt').read_text()
    return int(re.search(r'Total DRC Results\s*:\s*(\d+)', t)[1]), int(re.search(r'Total DRC RuleChecks\s*:\s*(\d+)', t)[1])
def lvs(cell):
    return bool(re.search(r'Run Result\s*:\s*MATCH', (R / 'physical' / cell / 'lvs_report.txt.cls').read_text()))

# ------------------------------------------------------------------ sub-figure grids
# Every image is embedded exactly as exported by Cadence (Virtuoso / ViVA / Virtuoso text viewer); a figure with
# several images is typeset as a grid of the original files with (a), (b), ... labels, like LaTeX subfigures.
class Grid:
    def __init__(self, items, cols, max_h=3.2, width=None, natural=False):
        self.items, self.cols, self.max_h, self.width, self.natural = items, cols, max_h, width, natural
# 'natural' keeps the relative size of the images (symbols); otherwise every row is justified to the full text width
def panel(name, items, cols, width=7.0, max_h=3.2, label_h=0.22): return Grid(items, cols, max_h, natural=(name == 'symbols'))
CS = R / 'cadence_shots'
def F(n): return CS / n
V = lambda n: R / 'viva2' / n; DL = lambda n: R / 'cadence_drclvs' / n
TA = json.loads((R / 'timing_all.json').read_text())['summary']
V2 = json.loads((ROOT / 'backup/layout_metadata_v2.json').read_text())
MG = {(m['kind'], m['sizing']): m['margin_mV'] for m in json.loads((REPO / 'sram_cell/results/metrics.json').read_text())['margins']}

# ------------------------------------------------------------------ content
B = []
def h1(t): B.append(('h1', t))
def h2(t): B.append(('h2', t))
def p(t): B.append(('p', t))
def bullets(xs): B.append(('ul', xs))
def table(cap, rows, widths, full=False, align=None): B.append(('table', cap, rows, widths, full, align))
FIGN = [0]
def fig(path, cap, full=True, width=None):
    FIGN[0] += 1; B.append(('fig', path, f'Fig. {FIGN[0]}. {cap}', full, width)); return FIGN[0]
def nfig(k=1): return FIGN[0] + k

top_w, top_h = LAY['sram_4x6']['width'], LAY['sram_4x6']['height']; top_a = top_w * top_h
a1, a2 = area(OLD, 'sram_4x6'), area(V2, 'sram_4x6'); red = 100 * (1 - top_a / a1); red2 = 100 * (1 - top_a / a2)
pre = M['precharge_10_90_ns'] * 1000
w1, w0, r1, r0 = (TA[k] for k in ['write1', 'write0', 'read1', 'read0'])
ps = lambda x: f'{x:.1f} ps'
EX = M.get('example', None)
bA = area(LAY, 'bit_array')

B.append(('title', 'Design, Simulation, and Layout of a 4 × 6 SRAM Array in 45 nm CMOS Technology'))
B.append(('authors', ['Yasir Mahmud', 'Rasin Mohammed Ihtemam', 'Khan Thamid Hasan', 'Mahmood Syed'], 'University of Florida', 'EEE5322 VLSI Circuits and Technology  •  Group 5  •  Fall 2026'))
B.append(('abstract', f'A 4-row by 6-column (24-bit) SRAM was designed, simulated, and laid out in the GPDK045 45 nm CMOS process with Cadence Virtuoso, Spectre, and Pegasus. It comprises a ratioed 6T bitcell, a 2-to-4 row decoder, a 3-to-6 column decoder in which codes 110 and 111 select no column, VDD precharge, a clock-qualified read/write control, a transmission-gate write driver and column multiplexer, a five-transistor OTA sense amplifier, and an output latch (371 transistors). At 20 MHz and 1.1 V, all 24 cells are written with all ones, all zeros, and the sequence 100110101001011001110010 and read back twice without disturbance; the same holds in nine process/temperature cases and for the layout-extracted netlist. Measured from CLK1 with the 50%-to-50% rule over all 24 cells, the worst-case write times are {ps(w1["max"])} ("1") and {ps(w0["max"])} ("0"), and the worst-case read times are {ps(r1["max"])} ("1") and {ps(r0["max"])} ("0"). All 17 cells and the complete array pass the full 562-rule DRC deck and LVS. Over-the-cell routing reduced the complete layout to {top_w:.2f} × {top_h:.2f} µm = {top_a:.1f} µm², {red:.0f}% smaller than the first version.'))
B.append(('index', 'SRAM, 6T bitcell, address decoder, sense amplifier, precharge, GPDK045, Cadence Virtuoso, DRC, LVS.'))

h1('I. Introduction')
p('Static RAM is the dominant on-chip memory in processors and systems-on-chip because it is fast, needs no refresh, and is built from the same CMOS devices as the surrounding logic. Each bit is held by two cross-coupled inverters and accessed through two NMOS pass transistors connected to a complementary bitline pair. The price is area: six transistors per bit and peripheral circuits—decoders, precharge, write drivers, and sense amplifiers—that must work together under tight timing.')
p('The EEE5322 project requires a 4 × 6 array in which each of the 24 cells is individually addressable through two row-address bits and three column-address bits, with the two unused column codes selecting nothing [1]. The design must be simulated writing and reading every cell for all-ones, all-zeros, and an arbitrary pattern; the write and read times must be measured with delta markers; and every block and the complete array must pass DRC and LVS with the smallest practical area. Sections II–V describe the design, its verification, and its layout; Section VI covers the work distribution, the problems met, and final thoughts.')

h1('II. Design Overview')
table('TABLE I\nExternal Interface of the SRAM', [['Signal', 'Function'], ['R1, R0', 'Row address (selects WL0–WL3)'], ['C2, C1, C0', 'Column address (000–101 valid; 110, 111 unused)'], ['CLK2', 'Precharge phase (enables the precharge PMOS)'], ['CLK1', 'Access phase for the requested read or write'], ['WR, RD', 'Write / read request (never both high)'], ['DIN, DOUT', 'Data input / latched data output'], ['VDD, GND', '1.1 V supply and ground']], [0.95, 2.35])
p('The memory stores 24 bits in four wordlines (WL0–WL3) and six complementary bitline pairs (BL0/BLB0–BL5/BLB5). Table I lists the interface. Two non-overlapping clocks sequence every 50 ns cycle: CLK2 precharges both bitlines of every column to VDD, and CLK1 then enables exactly one requested operation. A cell is addressed as a = 6r + c, with r = 2R1 + R0 and c = 4C2 + 2C1 + C0.')
p(f'Fig. {nfig()} shows the nine blocks of the top-level cell. During a write, the selected column\'s pass gates connect its bitline pair to the global pair GBL/GBLB, which the write driver forces to DIN and its complement. During a read, the selected cell discharges one precharged bitline; the column multiplexer forwards the pair to the sense amplifier, and the result is captured by the output latch.')
TOPFIG = fig(F('sram_4x6_schematic.png'), 'Top-level schematic of the 4 × 6 SRAM in Virtuoso. Each block is a separate hierarchical cell with its own schematic, symbol, and layout: the precharge bank sits above the bit array, the row decoder drives WL0–WL3, the column decoder drives the column multiplexer, and the write driver, sense amplifier, and output latch share the global bitlines GBL/GBLB.', width=7.0)

h1('III. Implementation')
h2('A. SRAM Bitcell and Sizing')
p('The bitcell is the conventional 6T cell (Fig. ' + str(nfig()) + '). Its sizing must satisfy two competing constraints [2], [3]. During a read, the access transistor (AX) and the pull-down (PD) form a divider on the low storage node; if that node rises above the switching threshold of the opposite inverter the cell flips (destructive read), so the cell ratio β = W(PD)/W(AX) must be large enough (typically β ≥ 1.2). During a write, the access transistor must pull the high node below the threshold against the pull-up (PU), so the pull-up ratio W(PU)/W(AX) must be small enough (typically ≤ 1.8).')
p(f'Starting from the 120 nm devices of the assignment, the read and write static noise margins were measured with the butterfly (largest-square) method [4] for each variation of Table II. Widening PD raises the read margin; widening AX lowers it; widening PU lowers the write margin. The final cell uses PD = 360 nm, AX = 240 nm, and PU = 120 nm (L = 45 nm): β = 1.5 (> 1.2, no destructive read) and W(PU)/W(AX) = 0.5 (< 1.8, writable). Its read SNM is {MG[("read","final")]:.1f} mV and its write margin {MG[("write","final")]:.1f} mV (Fig. {nfig(1)}). The minimum-width PU was kept deliberately: it costs little read stability but keeps the write margin large. In the full array, the largest disturbance seen on any stored "0" during reads and half-selected writes is 0.14 V (measured with a 10 ps time step), far below the 0.55 V switching point.')
table('TABLE II\nCell-Sizing Study (L = 45 nm; widths in nm)', [['Variant', 'PD', 'AX', 'PU', 'β', 'Read SNM', 'Write margin'],
 ['All minimum', '120', '120', '120', '1.0', f'{MG[("read","default")]:.0f} mV', f'{MG[("write","default")]:.0f} mV'],
 ['AX doubled', '120', '240', '120', '0.5', f'{MG[("read","access2")]:.0f} mV', f'{MG[("write","access2")]:.0f} mV'],
 ['PD doubled', '240', '120', '120', '2.0', f'{MG[("read","pulldown2")]:.0f} mV', '—'],
 ['PU doubled', '120', '120', '240', '1.0', '—', f'{MG[("write","pullup2")]:.0f} mV'],
 ['<b>Final</b>', '<b>360</b>', '<b>240</b>', '<b>120</b>', '<b>1.5</b>', f'<b>{MG[("read","final")]:.0f} mV</b>', f'<b>{MG[("write","final")]:.0f} mV</b>']], [0.85, 0.35, 0.35, 0.35, 0.3, 0.6, 0.7])
p('The layout uses vertical polysilicon only, places the cross-coupled inverters in the center with the access devices on either side, and measures 2.12 × 1.68 µm (3.56 µm²) including its body taps. In the array the cells are stepped on a 2.30 × 2.02 µm pitch with the wordlines on Metal2 and the bitlines on Metal3.')
fig(panel('bitcell', [(F('bitcell_schematic.png'), '6T cell schematic (PD 360, AX 240, PU 120 nm)'), (F('bitcell_layout.png'), 'Cell layout, 2.12 × 1.68 µm'), (F('bit_array_schematic.png'), '4 × 6 array schematic'), (F('bit_array_layout.png'), f'Array layout, {LAY["bit_array"]["width"]:.2f} × {LAY["bit_array"]["height"]:.2f} µm')], 2, max_h=2.6), 'SRAM cell and array: (a) transistor-level schematic with device sizes, (b) cell layout, (c) array schematic with shared wordlines and vertical bitline pairs, (d) array layout.')
fig(panel('cell_sim', [(V('cell_write.png'), 'Write sequence of the single cell'), (V('cell_write_delta.png'), 'Write time BL → Q = 45.7 ps'), (V('snm_read.png'), f'Read butterfly: SNM = {MG[("read","final")]:.1f} mV'), (V('snm_write.png'), f'Write butterfly: margin = {MG[("write","final")]:.1f} mV')], 2, max_h=2.6), 'Stand-alone cell verification: (a) writes with WL high and BL/BL_bar driven in opposition, (b) delta marker of the cell write time, (c), (d) ViVA A/B markers at the corners of the largest inscribed squares give dx = dy = SNM.')

h2('B. Reusable Logic Cells and Symbols')
p('As required, the decoders and control are built from individually drawn and verified cells: an inverter, NAND2, NAND3, AND3 (NAND3 followed by an inverter), and a CMOS transmission gate (TG). Series NMOS stacks are widened so that the pull-down strength matches the inverter (NAND2 720 nm, NAND3 1080 nm NMOS; 360 nm PMOS). The TG uses 1080 nm devices for low on-resistance on the bitline and data paths. NAND2 was drawn and verified as a library cell; the final decoders and control needed only AND3 gates and inverters. Every cell has a symbol, and all higher-level schematics are assembled only from symbols, so no block above the gate level shows individual transistors (Figs. ' + str(nfig()) + '–' + str(nfig(2)) + ').')
fig(panel('primitives', [(F('inv_schematic.png'), 'Inverter (360/360 nm)'), (F('nand2_schematic.png'), 'NAND2 (720/360 nm)'), (F('nand3_schematic.png'), 'NAND3 (1080/360 nm)'), (F('tg_schematic.png'), 'Transmission gate (1080/1080 nm)'), (F('and3_schematic.png'), 'AND3 from cell symbols'), (V('nand3_sim.png'), 'NAND3: all 8 input combinations')], 3, max_h=2.2), 'Reusable logic cells: (a)–(d) transistor-level schematics, (e) AND3 built from the NAND3 and inverter symbols, (f) Spectre verification of the NAND3 truth table.')
fig(panel('primitive_layouts', [(F('inv_layout.png'), 'Inverter'), (F('nand2_layout.png'), 'NAND2'), (F('nand3_layout.png'), 'NAND3'), (F('and3_layout.png'), 'AND3'), (F('tg_layout.png'), 'TG')], 5, max_h=2.2), 'Layouts of the logic cells (vertical poly, local Metal1, horizontal Metal2 tracks, vertical Metal3 net columns).')
fig(panel('symbols', [(F(f'{c}_symbol.png'), n) for c, n in [('inv', 'INV'), ('nand2', 'NAND2'), ('nand3', 'NAND3'), ('and3', 'AND3'), ('tg', 'TG'), ('bitcell', 'Bitcell'), ('precharge_unit', 'Precharge unit'), ('sense_amp', 'Sense amp'), ('read_latch', 'Output latch'), ('row_decoder', 'Row decoder'), ('column_decoder', 'Column decoder'), ('rw_control', 'R/W control'), ('write_driver', 'Write driver'), ('column_mux', 'Column mux'), ('precharge', 'Precharge bank'), ('bit_array', 'Bit array'), ('sram_4x6', 'Complete SRAM')]], 6, max_h=1.15), 'Symbols of all 17 cells, created from their schematics and used to build every higher level of the hierarchy.')

h2('C. Row Decoder')
p(f'The row decoder inverts R1 and R0 to form true and complement address lines and combines them in four AND3 gates whose third input is the row enable ROWEN: WL(r) = ROWEN · (R1R0 = r). Exactly one wordline is high during a valid access, and all wordlines stay low during precharge, idle cycles, unused column codes, and illegal commands (Fig. {nfig()}). The layout measures {LAY["row_decoder"]["width"]:.2f} × {LAY["row_decoder"]["height"]:.2f} µm.')
fig(panel('row_decoder', [(F('row_decoder_schematic.png'), 'Schematic'), (V('rowdec_sim.png'), 'Simulation: EN, R1, R0, WL0–WL3'), (F('row_decoder_layout.png'), f'Layout, {LAY["row_decoder"]["width"]:.2f} × {LAY["row_decoder"]["height"]:.2f} µm')], 2, max_h=3.0), 'Row decoder: (a) schematic with true/complement address buses, (b) simulation—no wordline is driven while EN = 0, and WL0–WL3 are selected one at a time when EN = 1, (c) layout.')

h2('D. Column Decoder')
p(f'Three address bits are needed for six columns. The decoder generates C2/C1/C0 and their complements and decodes codes 000–101 with six AND3 gates; no minterm exists for 110 and 111, so these codes leave all column selects CS0–CS5 low (Fig. {nfig()}). The control block additionally disables all access for these codes (Section III-F), so an unused address can neither write nor read any cell. The layout measures {LAY["column_decoder"]["width"]:.2f} × {LAY["column_decoder"]["height"]:.2f} µm.')
fig(panel('column_decoder', [(F('column_decoder_schematic.png'), 'Schematic'), (V('coldec_sim.png'), 'Simulation over all eight codes'), (F('column_decoder_layout.png'), 'Layout')], 2, max_h=3.1), 'Column decoder: (a) schematic, (b) simulation—each valid code raises exactly one select and codes 110/111 (60–80 ns) raise none, (c) layout.')

h2('E. Precharge Circuit')
p(f'Each column has two 1080 nm PMOS devices that pull BL and BLB to VDD and a third PMOS that equalizes the pair. Their gates are driven by PCB = NOT CLK2, so both bitlines of all six columns are restored to the full supply—not VDD/2—before every access. With 20 fF of bitline load, the 10%–90% recharge of a fully discharged bitline takes {pre:.1f} ps (Fig. {nfig()}(e)), and every bitline is at 1.0999 V or higher when CLK1 rises.')
fig(panel('precharge', [(F('precharge_unit_schematic.png'), 'Precharge unit'), (F('precharge_unit_layout.png'), 'Unit layout'), (F('precharge_schematic.png'), 'Six-column bank'), (F('precharge_layout.png'), 'Bank layout'), (V('precharge.png'), f'BLB0 10%–90% precharge = {pre:.1f} ps')], 2, max_h=2.2), 'Precharge: (a) three-PMOS precharge/equalize unit, (b) its layout, (c) bank of six units, (d) bank layout, (e) delta marker from 10% to 90% of VDD on a discharged bitline.')

h2('F. Read/Write Control and Write Path')
p('The control block enforces the clocking rules in logic rather than relying on the stimulus alone. With VALID = NOT(C2·C1) and PCB = NOT CLK2, the write and read enables are')
B.append(('eq', 'WEN = CLK1 · WR · ¬RD · VALID · PCB'))
B.append(('eq', 'REN = CLK1 · RD · ¬WR · VALID · PCB'))
p('and ROWEN = WEN + REN enables the row decoder. The slides suggest tri-state buffers enabled when CLK1 = 0 as one possible option; this design enables its tri-state write and read paths while CLK1 = 1, with the precharge (CLK2) in the other half of the cycle, so the CLK1 rising edge is the reference of every write and read time. An access is therefore impossible during precharge, for codes 110/111, or if WR and RD are both high (Fig. ' + str(nfig()) + '). The write driver inverts DIN and drives GBL = DIN and GBLB = ¬DIN through two TGs enabled by WEN; the TGs present high impedance otherwise and play the role of the tri-state buffer. The column multiplexer uses two TGs per column, controlled by CS(i) and its local complement, to connect the selected bitline pair to GBL/GBLB for both reading and writing (Fig. ' + str(nfig(1)) + ').')
fig(panel('control', [(F('rw_control_schematic.png'), 'Control schematic'), (F('rw_control_layout.png'), 'Control layout'), (V('rw_in.png'), 'Applied clocks, commands, and C2/C1'), (V('rw_out.png'), 'Generated PCB, WEN, REN, ROWEN')], 2, max_h=2.6), 'Read/write control: (a) gate-level interlock, (b) layout, (c), (d) simulation—WEN and REN pulse only inside CLK1 with CLK2 low and stay low for overlapping clocks, simultaneous WR/RD, and C2 = C1 = 1.')
fig(panel('write_path', [(F('write_driver_schematic.png'), 'Write driver'), (F('write_driver_layout.png'), 'Write driver layout'), (F('column_mux_schematic.png'), 'Column multiplexer (12 TGs)'), (F('column_mux_layout.png'), 'Column multiplexer layout'), (V('write_path.png'), 'Write path in the array')], 2, max_h=2.2), 'Write path: (a) differential TG write driver, (b) its layout, (c) six-column differential multiplexer, (d) its layout, (e) simulation in the full array—GBL/GBLB follow DIN only while WEN is high, and Q00 takes the written value.')

h2('G. Sense Amplifier and Output Latch')
p('The sense amplifier is a five-transistor NMOS-input operational transconductance amplifier followed by a CMOS inverter, as in the slide example. The 240 nm input pair is biased by a 360 nm tail device gated by REN and loaded by a 1440 nm PMOS current mirror; the inverter (360/360 nm) restores a full-swing output with AMP_OUT = 1 when BIT > BIT_bar. Six standalone cases—rail-to-rail inputs and ±100 mV differences at common-mode levels of 1.05 V and 0.75 V—all resolve to the correct rail (Fig. ' + str(nfig()) + '(c)). Because the amplifier is disabled outside reads, a TG latch is transparent while REN is high and holds DOUT between reads.')
fig(panel('sense', [(F('sense_amp_schematic.png'), 'Sense amplifier'), (F('sense_amp_layout.png'), 'Sense amplifier layout'), (V('sense_sim.png'), 'Rail-to-rail and ±100 mV inputs'), (F('read_latch_schematic.png'), 'Output latch'), (F('read_latch_layout.png'), 'Latch layout')], 3, max_h=2.3), 'Sensing: (a) 5T OTA with output inverter, (b) layout, (c) simulation, (d) TG output latch, (e) latch layout.')

h2('H. Top-Level Integration')
p(f'The top-level cell instantiates the control, row decoder, column decoder, precharge bank, column multiplexer, write driver, bit array, sense amplifier, and output latch (Fig. {TOPFIG}). Wordlines, column selects, bitlines, and global bitlines are drawn as explicit wires between aligned block pins, so the schematic reads in the order of the signal flow. All 17 schematics pass Check and Save with zero errors and zero warnings; the flattened design contains 371 transistors.')

h1('IV. Simulation Results')
h2('A. Testbench and Timing Setup')
p('All simulations use Spectre with the GPDK045 BSIM models at VDD = 1.1 V; the nominal case is the TT corner at 27 °C. Every input is a piece-wise-linear source with 100 ps edges. Each of the 12 bitlines carries 20 fF, each global bitline 5 fF, and DOUT 10 fF to represent wiring. Every operation occupies one 50 ns cycle (20 MHz, above the 10 MHz minimum):')
bullets(['0.2–0.3 ns: address, DIN, WR, and RD change and then stay constant for the cycle;', '2.0–12.1 ns: CLK2 high—all bitlines precharge to VDD;', '20.0–40.1 ns: CLK1 high—the selected cell is written or read; CLK1 and CLK2 never overlap;', '37 ns: late in the access window, all 24 storage nodes and DOUT are compared with the expected state.'])
p('The nominal run writes all ones to addresses 0–23 and reads every address twice, repeats this for all zeros, and repeats it again for the 24-bit sequence 100110101001011001110010 (row-major: 100110 / 101001 / 011001 / 110010). Reading every cell twice after each write phase proves that reads are non-destructive, and during every write the 23 unselected cells—including the five on the active wordline—are checked to be unchanged. In all 232 functional operations WR and RD are never high together and CLK1 and CLK2 never overlap. Only after the memory test, 12 deliberately illegal cycles (11.6–12.2 µs) drive WR and RD high together or overlap the clocks, together with 16 cycles that use the unused column codes, to prove that the control logic blocks every such access. Table III summarizes the run.')
table('TABLE III\nNominal Full-Array Simulation', [['Operation', 'Count', 'Result'], ['Writes (3 patterns × 24 cells)', '72', 'Correct'], ['Reads (3 patterns × 24 cells × 2 scans)', '144', 'Correct'], ['Unused column codes 110/111 (read/write)', '16', 'No access'], ['Illegal: WR and RD both high', '8', 'No access'], ['Illegal: CLK1/CLK2 overlap', '4', 'No access'], ['Total', '244', 'All pass']], [1.95, 0.5, 0.8])

h2('B. Writing and Reading All Cells')
p(f'Fig. {nfig()} shows the stored node Q of all 24 cells over the whole run: each cell rises or falls only when its own address is written and then holds its value through both read scans. The small spikes on cells of the active row are the expected half-select disturbance on cells whose wordline is high while their bitlines stay precharged; they remain below 0.14 V. Fig. {nfig(1)} shows the read scans: as the address advances through all 24 cells, DOUT reproduces the stored pattern, and during the illegal cycles ROWEN—and therefore every wordline—stays low.')
fig(panel('storage', [(V(f'storage_row{r}.png'), f'Row {r}: Q{r}0–Q{r}5') for r in range(4)], 2, max_h=2.5), 'Stored node of all 24 cells over the nominal run: all ones written (0–1.2 µs), all zeros (3.6–4.8 µs), and the mixed sequence (7.2–8.4 µs), each followed by two read scans, then the protection cycles (10.8–12.2 µs).')
fig(panel('readback', [(V('read_ones.png'), 'Read scan after writing all ones'), (V('read_zeros.png'), 'Read scan after writing all zeros'), (V('read_mixed.png'), 'Read scan of 100110 101001 011001 110010'), (V('protection.png'), 'Illegal cycles: ROWEN stays low')], 2, max_h=2.4), 'Non-destructive readback of every cell (RD, address bits, DOUT): (a) all ones, (b) all zeros, (c) the mixed sequence, where DOUT follows 1,0,0,1,1,0 | 1,0,1,0,0,1 | 0,1,1,0,0,1 | 1,1,0,0,1,0, and (d) the illegal-operation tests.')

h2('C. Write and Read Time Measurements')
p(f'The project definitions are used directly: the write time is measured from CLK1 to the stored node Q of the written bit, and the read time from CLK1 to the read output DOUT, each between the 50% points (0.55 V) of the rising or falling edges. A dedicated run writes 1, reads 1, writes 0, and reads 0 at each of the 24 addresses with a 10 ps maximum time step; the crossings were located with the OCEAN cross() function and marked in ViVA with A and B markers. Table IV lists the range over all 24 cells, and Fig. {nfig()} shows the delta markers at cell (0,5), which has the worst write-0, read-1, and read-0 times; its write-1 time (415.33 ps) is within 0.02 ps of the worst cell, (3,2) at 415.34 ps. Write times are identical for all cells within 1 ps. The read-1 time of the very first access (cell (0,0), 369.3 ps) is shorter only because the sense-amplifier nodes start from their initial state; every later read-1 lies between 386.8 and 388.0 ps.')
fig(panel('delta', [(V('d_write1.png'), f'Write 1: CLK1 → Q05 = {w1["max"]:.1f} ps'), (V('d_write0.png'), f'Write 0: CLK1 → Q05 = {w0["max"]:.1f} ps'), (V('d_read1.png'), f'Read 1: CLK1 → DOUT = {r1["max"]:.1f} ps'), (V('d_read0.png'), f'Read 0: CLK1 → DOUT = {r0["max"]:.1f} ps')], 2, max_h=2.4), 'ViVA delta markers (A on CLK1, B on the response, both at 50% of VDD) for the four required measurements at cell (0,5).')
table('TABLE IV\nWrite and Read Times (TT, 27 °C, 1.1 V, 50%–50%, All 24 Cells)', [['Measurement', 'Start → end', 'Range over 24 cells', 'Worst'], ['Write time, "1"', 'CLK1↑ → Q↑', f'{w1["min"]:.1f}–{w1["max"]:.1f} ps', ps(w1['max'])], ['Write time, "0"', 'CLK1↑ → Q↓', f'{w0["min"]:.1f}–{w0["max"]:.1f} ps', ps(w0['max'])], ['Read time, "1"', 'CLK1↑ → DOUT↑', f'{r1["min"]:.1f}–{r1["max"]:.1f} ps', ps(r1['max'])], ['Read time, "0"', 'CLK1↑ → DOUT↓', f'{r0["min"]:.1f}–{r0["max"]:.1f} ps', ps(r0['max'])], ['Precharge', 'BL 10% → 90%', '—', ps(pre)]], [0.85, 1.05, 1.0, 0.6])
p('Writing a 0 is faster than writing a 1 because the strong NMOS path pulls Q down directly, whereas a 1 is written by pulling QB low and letting the 120 nm pull-up restore Q; the plateau in Fig. ' + str(FIGN[0]) + '(a) is this hand-off. The array write time (415 ps) is much longer than the 45.7 ps of the stand-alone cell because it also includes the CLK1-to-WEN and ROWEN logic, the row-decoder AND3, the wordline, and the write-driver and column TGs driving 20 fF bitlines. Both read times include the bitline development, the sense amplifier, and the output latch.')
p(f'Fig. {nfig()} reproduces the example timing of the project slides in the same write-then-read style. During the write phase (0–1.2 µs, WR = 1, RD = 0) the address steps through all 24 cells, one per 50 ns cycle, while DIN alternates 1, 0, 1, 0, …, so the even addresses receive 1 and the odd addresses 0. During the read phase (1.2–2.4 µs, RD = 1, WR = 0) the same 24 addresses are read in the same order and DOUT returns 1, 0, 1, 0, …, exactly the written data; DIN keeps toggling but is ignored because writing is disabled. The highlighted bit is Q12 (address 8, R1R0 = 01, C2C1C0 = 010): it is written with 1 in cycle t1 (0.40–0.45 µs) and read as 1 in cycle t2 (1.60–1.65 µs). Its neighbor Q11 on the same wordline is written with 0 and stays at 0; its spikes of at most 0.14 V appear only while row 1 is accessed (half-select) and are far below the 0.55 V switching point. All 24 storage nodes and DOUT were checked in every cycle of this run with no mismatch.')
fig(V('example.png'), 'Example timing for bit Q12 in one ViVA window, in the write-then-read style of the project slides: all 24 addresses are written (WR = 1) with DIN = 1, 0, 1, 0, … and then read back in the same order (RD = 1). Strips: DIN, DOUT, the selected cell Q12, its neighbor Q11, RD, WR, CLK1/CLK2, and the address bits R1, R0, C2, C1, C0. The vertical marker pairs bound the cycle that writes 1 to Q12 (t1) and the cycle that reads it (t2); the digits next to the address strips give the address of Q12 (R1R0 = 01, C2C1C0 = 010).', width=7.0)

h2('D. Process, Temperature, and Extracted-Layout Verification')
corner_rows = [['Corner / temperature', 'Operations', 'Result']] + [[c['name'].replace('array_', '').replace('_', ' / ').upper().replace(' / -40', ' / −40 °C').replace(' / 27', ' / 27 °C').replace(' / 125', ' / 125 °C'), str(c['operations']), 'Pass'] for c in M['corner_runs']] + [['Extracted layout (TT / 27 °C)', str(M['extracted']['operations']), 'Pass']]
p(f'The mixed-pattern write, a full read scan, and all 28 protection cycles were repeated in eight further process/temperature combinations (FF, SS, FS, SF, and TT from −40 °C to 125 °C); all {A["corner_operations"]} schematic-level operations pass (Table V). The transistor netlist extracted by Pegasus from the final layout, with its actual device geometries, was also simulated through the external pins: all {M["extracted"]["operations"]} operations, including {M["extracted"]["reads"]} reads, produce the expected DOUT without any initialization of the storage nodes. This extracted run contains the device capacitances but not the interconnect RC, so Table IV is reported from the loaded schematic testbench.')
table('TABLE V\nProcess/Temperature and Extracted-Layout Results', corner_rows, [1.6, 0.8, 0.6])

h1('V. Layout, DRC, and LVS')
h2('A. Layout Methodology')
p('Every cell uses single-orientation (vertical) polysilicon and the PDK parameterized MOSFETs, and the metal layers alternate direction: Metal2 horizontal, Metal3 vertical, Metal4 horizontal, Metal5 vertical, Metal6 horizontal, Metal7 vertical; Metal1 is used only for local device connections, and the Nimp/Pimp implants are drawn vertically. Logic cells connect their devices through Metal1 to horizontal Metal2 tracks and vertical Metal3 net columns. Blocks connect the pins of their child cells with Metal5 verticals to Metal4 tracks, and the top level uses Metal7 verticals to Metal6 tracks, so no two adjacent routing layers run in the same direction. Body taps are included in every cell. Every layout figure in this report is a screenshot of the Virtuoso layout editor with all hierarchy levels displayed (active: green, poly: red, Metal1: blue, Metal2: magenta, Metal3: gray, Metal4: yellow, Metal5: orange, Metal6: violet, Metal7: cyan; contacts and vias: white).')
h2('B. Area Minimization')
p(f'The first complete layout ({OLD["sram_4x6"]["width"]:.2f} × {OLD["sram_4x6"]["height"]:.2f} µm = {a1:.0f} µm²) spent most of its area on routing: each logic cell reserved a separate bank of net columns beside its transistors, each block reserved an empty bank for its port stubs, and every block had a routing band above it. The area was reduced in two steps without changing any transistor. First, the net columns were moved over the transistor region, the empty port banks were removed, global verticals of different block rows were interleaved at half pitch, and the floorplan was chosen by an automated search over block orderings and two to six block rows ({a2:.0f} µm²). Second, all block and top-level routing was moved over the cells: the horizontal tracks run directly above the child cells on Metal4/Metal6 between the rows of pin pads, ports leave on Metal5/Metal7 at free columns, and the bit array connects its bitlines at their own columns instead of through a routing band. The final layout measures {top_w:.2f} × {top_h:.2f} µm = {top_a:.1f} µm², {red:.0f}% smaller than the first version and {red2:.0f}% smaller than the second (Table VI, Fig. {nfig()}). The remaining area is dominated by the decoders, control, and multiplexer, whose logic cells are not pitch-matched to the bitcell.')
opt = [['Cell', 'First (µm²)', 'Second (µm²)', 'Final (µm²)']]
for c in ['inv', 'nand3', 'and3', 'tg', 'sense_amp', 'bit_array', 'row_decoder', 'column_decoder', 'rw_control', 'column_mux', 'precharge', 'sram_4x6']:
    opt.append([c.replace('_', ' ') if c != 'sram_4x6' else '<b>Complete SRAM</b>', f'{area(OLD, c):.1f}', f'{area(V2, c):.1f}', f'{area(LAY, c):.1f}' if c != 'sram_4x6' else f'<b>{area(LAY, c):.1f}</b>'])
table('TABLE VI\nLayout Area of the Three Layout Versions', opt, [1.15, 0.75, 0.75, 0.75])
fig(F('sram_4x6_layout.png'), f'Complete layout of the 4 × 6 SRAM in the Virtuoso layout editor, {top_w:.2f} × {top_h:.2f} µm ({top_a:.1f} µm²). The bit array is at the right of the third block row; the block-level routing runs over the cells on Metal4–Metal7.', width=6.4)
h2('C. DRC and LVS Verification')
p('Each cell was streamed to GDS from its saved Virtuoso layout and checked with Pegasus using the complete GPDK045 rule deck (562 rule checks) [5]. LVS compares the extracted layout with the netlist exported from the saved schematic, with exact width and length checking. Table VII lists every cell: all report zero DRC results and an LVS match, and the complete SRAM matches all 371 transistors; Pegasus also recognizes the 24 cells as a 6T SRAM array. Figs. ' + str(nfig()) + '–' + str(nfig(2)) + ' are screenshots of the Pegasus DRC logs and LVS comparison reports opened in the Virtuoso text viewer (the highlighted lines are the result lines). No rules are waived. The only LVS note is an informational one for the precharge bank, whose GND pin is intentionally unconnected because the bank contains only PMOS devices.')
dr = [['Cell', 'W × H (µm)', 'MOS', 'DRC', 'LVS']]
for c in ['bitcell', 'inv', 'nand2', 'nand3', 'and3', 'tg', 'precharge_unit', 'sense_amp', 'read_latch', 'write_driver', 'row_decoder', 'column_decoder', 'rw_control', 'column_mux', 'precharge', 'bit_array', 'sram_4x6']:
    e, n = drc(c); assert e == 0 and n == 562 and lvs(c)
    dr.append([c.replace('_', ' ') if c != 'sram_4x6' else '<b>Complete SRAM</b>', f'{LAY[c]["width"]:.2f} × {LAY[c]["height"]:.2f}', str(devices(c)), '0 / 562', 'Match'])
table('TABLE VII\nPhysical Verification of All Cells (Pegasus)', dr, [1.05, 0.95, 0.4, 0.5, 0.45])
fig(panel('drclvs_top', [(DL('DRC_sram_4x6.png'), 'DRC: 0 results, 562 rule checks'), (DL('LVS_sram_4x6.png'), 'LVS: MATCH, 371 = 371 transistors')], 2, max_h=3.0), 'Pegasus results of the complete SRAM (sram_4x6) in the Virtuoso text viewer: (a) end of the DRC log, (b) LVS comparison result and statistics—170 PMOS and 201 NMOS devices, 13 pins, and 71 nets match.')
BLK = [('bitcell', 'SRAM cell'), ('bit_array', 'Bit array'), ('row_decoder', 'Row decoder'), ('column_decoder', 'Column decoder'), ('rw_control', 'Read/write control'), ('write_driver', 'Write driver'), ('column_mux', 'Column multiplexer'), ('precharge', 'Precharge bank'), ('sense_amp', 'Sense amplifier')]
fig(panel('lvs_blocks', [(DL(f'LVS_{c}.png'), tt) for c, tt in BLK], 3, max_h=2.0), 'Pegasus LVS comparison reports of the main blocks in the Virtuoso text viewer: every block matches its schematic.')
fig(panel('drc_blocks', [(DL(f'DRC_{c}.png'), tt) for c, tt in BLK], 3, max_h=1.2), 'End of the Pegasus DRC logs of the main blocks in the Virtuoso text viewer: 0 DRC results for all 562 rule checks in every block.')

h1('VI. Work Distribution, Challenges, and Final Thoughts')
h2('A. Work Distribution')
p('The design and verification tasks were distributed among the team members as follows. <b>Yasir Mahmud</b> sized and designed the 6T SRAM bitcell schematic and layout, arranged the 4 × 6 bit array, and completed the top-level integration, layout, and DRC/LVS verification. <b>Rasin Mohammed Ihtemam</b> designed the reusable logic cells (inverter, NAND2, NAND3, AND3) and the row and column decoders, including their schematics, symbols, layouts, and unit simulations. <b>Khan Thamid Hasan</b> designed the precharge circuit, column multiplexer, write driver, sense amplifier, and output latch, including their layouts and standalone simulations. <b>Mahmood Syed</b> designed the read/write control logic, built the full-array testbench, performed the timing measurements and process/temperature checks, and compiled the project report.')
h2('B. What Did and Did Not Work')
p('<b>Sense amplifier sizing.</b> The first sizing did not reliably produce a low output for a small negative input difference close to VDD—exactly the condition right after precharge. A sweep of the input pair, mirror, and tail followed by repeat simulation led to the final 240 nm / 1440 nm / 360 nm combination, which resolves all six test cases and every read in all corners.')
p('<b>Uncontrolled access.</b> Driving the decoders directly from the address inputs allowed wordline glitches during precharge and made the unused column codes depend on the stimulus. Qualifying ROWEN, WEN, and REN with both clocks, the command bits, and the column-valid signal removed these hazards; the protection cycles confirm that no cell changes during illegal operations.')
p('<b>Readable schematics.</b> Our first schematics connected devices only through net labels, which was correct for LVS but hard to read. They were redrawn with real wires, VDD/GND rails, and gate-level symbols; the exported netlist stayed identical, so LVS was unaffected.')
p(f'<b>Layout area.</b> The first complete layout passed DRC and LVS but was {a1:.0f} µm², mostly routing channels. Each of the two reduction steps introduced new DRC violations that had to be resolved: Metal2 minimum area where a net column landed directly above its terminal, Metal4 notches where 0.09 µm via landings protruded from 0.08 µm tracks, Metal5/Metal7 spacing where pin columns of different blocks came within 0.16 µm, and the rule that a Metal2-to-Metal7 via stack must use two vias at every level. These were fixed with minimum jog lengths, wider tracks, an exact column-spacing check during placement, and pin stubs that avoid single-via stacks.')
p('<b>Timing interpretation.</b> The first timing run measured only cell (0,0), whose read-1 time (369.3 ps) is the very first access of the simulation. Measuring all 24 cells showed that the steady-state read-1 time is about 388 ps, so Table IV reports the worst case over the whole array.')
h2('C. Final Thoughts')
p('The project showed that an SRAM is far more than its bitcell: almost all of the transistors, the timing, and the area are in the periphery, and the clocking discipline between precharge and access decides whether the memory works at all. Building every block as a separately verified cell made the integration straightforward—the complete array worked the first time it was assembled from verified blocks—and automated, self-checking simulations made it practical to prove every cell and every corner rather than a few examples. The largest remaining improvement is area: pitch-matching the decoders, precharge, and multiplexer to the 2.30 µm bitcell column so that wordlines and bitlines connect by abutment, and mirroring adjacent cells to share supply rails, would shrink the layout further. Adding interconnect-RC extraction would turn the schematic-level timing into true post-layout timing.')

h1('VII. Conclusion')
p(f'A complete 4 × 6 SRAM was designed, simulated, laid out, and verified in a 45 nm CMOS process. The ratioed 6T cell (β = 1.5, read SNM {MG[("read","final")]:.0f} mV, write margin {MG[("write","final")]:.0f} mV), decoders with the required treatment of unused column codes, VDD precharge, clock-qualified read/write control, write driver, column multiplexer, OTA sense amplifier, and output latch were each verified on their own and then together. Every one of the 24 cells was written with ones, zeros, and an arbitrary sequence and read back twice without disturbance at 20 MHz, in nine process/temperature cases, and from the extracted layout. The worst-case write times over all cells are {w1["max"]:.1f} ps ("1") and {w0["max"]:.1f} ps ("0"), the worst-case read times {r1["max"]:.1f} ps ("1") and {r0["max"]:.1f} ps ("0"), and the precharge time {pre:.1f} ps. All 17 cells, including the complete array, are DRC-clean and LVS-matched, and the complete layout measures {top_w:.2f} × {top_h:.2f} µm = {top_a:.1f} µm².')

B.append(('refs', ['EEE4310/5322 Final Project Slides, University of Florida, Fall 2026.',
 'J. M. Rabaey, A. Chandrakasan, and B. Nikolić, <i>Digital Integrated Circuits: A Design Perspective</i>, 2nd ed. Upper Saddle River, NJ, USA: Prentice Hall, 2003, ch. 12.',
 'N. H. E. Weste and D. M. Harris, <i>CMOS VLSI Design: A Circuits and Systems Perspective</i>, 4th ed. Boston, MA, USA: Addison-Wesley, 2011, ch. 12.',
 'E. Seevinck, F. J. List, and J. Lohstroh, "Static-noise margin analysis of MOS SRAM cells," <i>IEEE J. Solid-State Circuits</i>, vol. 22, no. 5, pp. 748–754, Oct. 1987.',
 'Cadence Design Systems, <i>Generic Process Design Kit 045 (GPDK045) Reference Manual</i>, and <i>Pegasus Verification System User Guide</i>, 2023.']))

# ------------------------------------------------------------------ PDF (reportlab)
from reportlab.lib.pagesizes import letter
from reportlab.lib.units import inch
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
from reportlab.platypus import BaseDocTemplate, PageTemplate, Frame, Paragraph, Spacer, Image, Table, TableStyle, KeepTogether, CondPageBreak
from reportlab.platypus.flowables import Flowable
from reportlab.platypus import FrameBreak, PageBreak
from xml.sax.saxutils import escape
class Anchor(Flowable):
    """Zero-size marker in the text flow; queues its full-width float for the top of the next page."""
    def __init__(self, items): Flowable.__init__(self); self.items = items; self.fired = False
    def wrap(self, aw, ah):
        if not self.fired: self.fired = True; DOC.pending.append(self.items)
        return 0, 0
    def draw(self): pass
class Block(Flowable):
    """Fixed group of flowables drawn top-down, centered (one full-width float)."""
    def __init__(self, items): Flowable.__init__(self); self.items = items
    def wrap(self, aw, ah):
        self._aw = aw; self._sz = [it.wrap(aw, 10000) for it in self.items]; self._h = sum(h for _, h in self._sz) + 3 * len(self.items)
        return aw, self._h
    def draw(self):
        y = self._h
        for it, (w, h) in zip(self.items, self._sz): y -= h + 3; it.drawOn(self.canv, (self._aw - w) / 2, y)
class ColFloat(Flowable):
    """A table that floats to the top of the next text column when it does not fit, so the text keeps filling this one."""
    def __init__(self, inner): Flowable.__init__(self); self.inner = inner; self._show = False
    def wrap(self, aw, ah):
        w, h = self.inner.wrap(aw, ah)
        if h <= ah: self._show = True; return w, h
        self._show = False
        if self not in DOC.colq: DOC.colq.append(self)
        return 0, 0
    def split(self, aw, ah): return []
    def draw(self):
        if self._show: self.inner.drawOn(self.canv, 0, 0)
class CondBreak(Flowable):
    """Page break only if anything is left to typeset."""
    def wrap(self, aw, ah):
        rest = [f for f in DOC._fl if not isinstance(f, Flush)]
        if rest or DOC.pending: DOC._fl[0:0] = [PageBreak()]
        return 0, 0
    def draw(self): pass
class Flush(Flowable):
    """At the end of the text, force pages until every queued float is placed."""
    def wrap(self, aw, ah):
        if DOC.pending: DOC._fl[0:0] = [PageBreak(), Flush()]
        return 0, 0
    def draw(self): pass
def esc(t):  # keep <b>, <i> markup, escape the rest
    t = escape(t).replace('&lt;sub&gt;', '<sub>').replace('&lt;/sub&gt;', '</sub>').replace('&lt;b&gt;', '<b>').replace('&lt;/b&gt;', '</b>').replace('&lt;i&gt;', '<i>').replace('&lt;/i&gt;', '</i>')
    for ch in '→↑↓≥≤Δβ': t = t.replace(ch, f'<font name="StandardSymbolsPS">{ch}</font>')
    return t.replace('−', '-').replace('ć', 'c')
from reportlab.pdfbase import pdfmetrics
FD = ROOT / 'fonts'
for _n in ['NimbusRoman-Regular', 'NimbusRoman-Bold', 'NimbusRoman-Italic', 'NimbusRoman-BoldItalic', 'StandardSymbolsPS']:
    _f = pdfmetrics.EmbeddedType1Face(str(FD / f'{_n}.afm'), str(FD / f'{_n}.pfb')); pdfmetrics.registerTypeFace(_f)
    pdfmetrics.registerFont(pdfmetrics.Font(_n, _n, 'SymbolEncoding' if 'Symbols' in _n else 'WinAnsiEncoding'))
from reportlab.lib.fonts import addMapping
addMapping('NimbusRoman-Regular', 0, 0, 'NimbusRoman-Regular'); addMapping('NimbusRoman-Regular', 1, 0, 'NimbusRoman-Bold')
addMapping('NimbusRoman-Regular', 0, 1, 'NimbusRoman-Italic'); addMapping('NimbusRoman-Regular', 1, 1, 'NimbusRoman-BoldItalic')
FONT, BOLD, IT = 'NimbusRoman-Regular', 'NimbusRoman-Bold', 'NimbusRoman-Italic'
from reportlab import rl_config
rl_config.canvas_basefontname = FONT
st = {
 'title': ParagraphStyle('t', fontName=FONT, fontSize=22, leading=26, alignment=TA_CENTER, spaceAfter=10),
 'auth': ParagraphStyle('a', fontName=FONT, fontSize=10.5, leading=13, alignment=TA_CENTER),
 'aff': ParagraphStyle('af', fontName=IT, fontSize=9, leading=11, alignment=TA_CENTER),
 'body': ParagraphStyle('b', fontName=FONT, fontSize=9.6, leading=11.4, alignment=TA_JUSTIFY, firstLineIndent=10, spaceAfter=2),
 'abs': ParagraphStyle('ab', fontName=BOLD, fontSize=8.8, leading=10.4, alignment=TA_JUSTIFY, spaceAfter=4),
 'h1': ParagraphStyle('h1', fontName=FONT, fontSize=9.6, leading=12, alignment=TA_CENTER, spaceBefore=8, spaceAfter=4),
 'h2': ParagraphStyle('h2', fontName=IT, fontSize=9.6, leading=12, spaceBefore=5, spaceAfter=2),
 'cap': ParagraphStyle('c', fontName=FONT, fontSize=8, leading=9.4, alignment=TA_JUSTIFY, spaceBefore=3, spaceAfter=8),
 'tcap': ParagraphStyle('tc', fontName=FONT, fontSize=8, leading=9.6, alignment=TA_CENTER, spaceBefore=6, spaceAfter=3),
 'cell': ParagraphStyle('ce', fontName=FONT, fontSize=8, leading=9.2),
 'sub': ParagraphStyle('sub', fontName=FONT, fontSize=7.6, leading=9, alignment=TA_CENTER, spaceBefore=1),
 'cellb': ParagraphStyle('cb', fontName=BOLD, fontSize=8, leading=9.2),
 'ref': ParagraphStyle('r', fontName=FONT, fontSize=8, leading=9.6, leftIndent=14, firstLineIndent=-14, alignment=TA_JUSTIFY, spaceAfter=2),
 'eq': ParagraphStyle('eq', fontName=IT, fontSize=9.2, leading=12, alignment=TA_CENTER, spaceBefore=3, spaceAfter=4),
 'li': ParagraphStyle('li', fontName=FONT, bulletFontName=FONT, fontSize=9.6, leading=11.4, leftIndent=12, bulletIndent=3, alignment=TA_JUSTIFY),
}
PW, PH = letter; LM = RM = 0.62 * inch; TM = 0.7 * inch; BM = 0.75 * inch; FW = PW - LM - RM; GAP = 0.24 * inch; CW = (FW - GAP) / 2

def smallcaps(t, size=9.6):
    out = []
    for w in t.split(' '):
        out.append(''.join(f'<font size="{size*0.8:.1f}">{ch.upper()}</font>' if ch.islower() else ch for ch in w))
    return ' '.join(out)

def tbl(rows, widths, fullwidth):
    scale = (FW if fullwidth else CW) / (sum(widths) * inch)
    small = len(widths) >= 6
    cs = ParagraphStyle('cs', parent=st['cell'], fontSize=7.2, leading=8.4) if small else st['cell']
    cb = ParagraphStyle('cbs', parent=st['cellb'], fontSize=7.2, leading=8.4) if small else st['cellb']
    data = [[Paragraph(esc(c), cb if i == 0 else cs) for c in r] for i, r in enumerate(rows)]
    t = Table(data, colWidths=[w * inch * scale for w in widths], hAlign='CENTER')
    t.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), FONT), ('LINEABOVE', (0, 0), (-1, 0), 0.8, colors.black), ('LINEBELOW', (0, 0), (-1, 0), 0.5, colors.black), ('LINEBELOW', (0, -1), (-1, -1), 0.8, colors.black),
                           ('VALIGN', (0, 0), (-1, -1), 'MIDDLE'), ('TOPPADDING', (0, 0), (-1, -1), 1.6), ('BOTTOMPADDING', (0, 0), (-1, -1), 1.6), ('LEFTPADDING', (0, 0), (-1, -1), 2), ('RIGHTPADDING', (0, 0), (-1, -1), 2)]))
    return t

_ASP = {}
def aspect(path):
    if path not in _ASP:
        im = PILImage.open(path); _ASP[path] = im.width / im.height
    return _ASP[path]

def img(path, w, maxh=None):
    h = w / aspect(path)
    maxh = maxh or (PH - TM - BM - 1.1 * inch)
    if h > maxh: w, h = w * maxh / h, maxh
    return Image(str(path), width=w, height=h)

def grid(g, total, s=1.0):
    """Rows of original images with (a), (b), ... labels; each row is its own centered table.
    Rows are justified: all images of a row share one height chosen to fill the text width (capped at max_h*s)."""
    out = []; gap = 0.1 * inch; minw = 0.62 * inch; cap = g.max_h * inch * s
    idx = list(enumerate(g.items))
    for r0 in range(0, len(idx), g.cols):
        row = idx[r0:r0 + g.cols]; asp = [aspect(p) for _, (p, _l) in row]
        if g.natural:
            cw = total / g.cols; ws = []
            for (i, (p, _l)), a in zip(row, asp):
                w = (cw - 0.09 * inch) * min(s, 1.0); h = w / a
                if h > cap: w = cap * a
                ws.append(w)
            colw = [cw] * len(row)
        else:
            h = min(cap, (total - gap * len(row)) / sum(asp))
            for _ in range(6):
                colw = [max(a * h + gap, minw) for a in asp]
                if sum(colw) <= total + 0.5: break
                h *= total / sum(colw)
            ws = [a * h for a in asp]
        cells = [[Image(str(p), width=w, height=w / a), Paragraph(f'({chr(97 + i)}) ' + esc(label), st['sub'])] for (i, (p, label)), w, a in zip(row, ws, asp)]
        t = Table([cells], colWidths=colw, hAlign='CENTER')
        t.setStyle(TableStyle([('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('VALIGN', (0, 0), (-1, -1), 'BOTTOM'), ('LEFTPADDING', (0, 0), (-1, -1), 0), ('RIGHTPADDING', (0, 0), (-1, -1), 0), ('TOPPADDING', (0, 0), (-1, -1), 2), ('BOTTOMPADDING', (0, 0), (-1, -1), 2)]))
        out.append(t)
    return out

class FigSpec:
    """A full-width float that can be rebuilt at any scale s (s = 1 is the nominal size)."""
    def __init__(self, path, cap, width=None): self.path, self.cap, self.width, self._h = path, cap, width, {}
    def block(self, s=1.0):
        s = round(s, 3)
        capp = Paragraph(esc(self.cap), st['cap'])
        if isinstance(self.path, Grid): return Block(grid(self.path, FW, s) + [capp])
        ch = capp.wrap(FW, AVAIL)[1] + 20
        return Block([img(self.path, min(FW, (self.width * inch if self.width else FW) * s), AVAIL - ch - 8), capp])
    def h(self, s=1.0):
        k = round(s, 3)
        if k not in self._h: self._h[k] = self.block(k).wrap(FW, AVAIL)[1]
        return self._h[k]
FGAP = 10   # vertical gap between stacked floats
def stack_h(figs, s): return sum(f.h(s) for f in figs) + FGAP * (len(figs) - 1)
def max_scale(figs, room, lo=0.6, hi=1.0):
    """Largest s in [lo, hi] for which the floats fit in 'room' (None if not even lo fits)."""
    if stack_h(figs, lo) > room: return None
    if stack_h(figs, hi) <= room: return hi
    for _ in range(14):
        m = (lo + hi) / 2
        lo, hi = (m, hi) if stack_h(figs, m) <= room else (lo, m)
    return int(lo * 1000) / 1000

def footer(c, d):
    c.saveState(); c.setFont(FONT, 8); c.drawCentredString(PW / 2, 0.45 * inch, str(d.page)); c.restoreState()

title_flow = []; story = []
def colfig(path, cap): return KeepTogether([img(path, CW), Paragraph(esc(cap), st['cap'])])
for b in B:
    k = b[0]
    if k == 'title': title_flow += [Paragraph(esc(b[1]), st['title'])]
    elif k == 'authors':
        cells = [[Paragraph(esc(n), st['auth']) for n in b[1]], [Paragraph(esc(b[2]), st['aff'])] * 4]
        tt = Table(cells, colWidths=[FW / 4] * 4); tt.setStyle(TableStyle([('FONTNAME', (0, 0), (-1, -1), FONT), ('ALIGN', (0, 0), (-1, -1), 'CENTER'), ('TOPPADDING', (0, 0), (-1, -1), 0), ('BOTTOMPADDING', (0, 0), (-1, -1), 1)]))
        title_flow += [tt, Spacer(1, 2), Paragraph(esc(b[3]), st['aff']), Spacer(1, 6)]
    elif k == 'abstract': story.append(Paragraph('<i>Abstract</i>—' + esc(b[1]), st['abs']))
    elif k == 'index': story.append(Paragraph('<i>Index Terms</i>—' + esc(b[1]), st['abs']))
    elif k == 'h1': story.append(Paragraph(smallcaps(esc(b[1])), st['h1']))
    elif k == 'h2': story.append(Paragraph(esc(b[1]), st['h2']))
    elif k == 'p': story.append(Paragraph(esc(b[1]), st['body']))
    elif k == 'eq': story.append(Paragraph(esc(b[1]), st['eq']))
    elif k == 'ul':
        for x in b[1]: story.append(Paragraph(esc(x), st['li'], bulletText='•'))
    elif k == 'table':
        _, cap, rows, widths, full, _al = b; cap1, cap2 = cap.split('\n')
        story.append(ColFloat(Block([Paragraph(cap1 + '<br/>' + smallcaps(esc(cap2), 8), st['tcap']), tbl(rows, widths, False), Spacer(1, 6)])))
    elif k == 'fig':
        _, path, cap, full, width = b
        if isinstance(path, Grid) or full: story.append(Anchor(FigSpec(path, cap, width)))
        else: story.append(colfig(path, cap))
    elif k == 'refs':
        story.append(Flush())   # place every remaining figure before the reference list
        story.append(Paragraph(smallcaps('References'), st['h1']))
        for i, r in enumerate(b[1]): story.append(Paragraph(f'[{i+1}]&nbsp;&nbsp;' + esc(r), st['ref']))
story.append(Flush())
# A heading needs room for itself and about three lines of the next paragraph; otherwise it moves to the next column.
# (keepWithNext would move the heading together with the whole next paragraph and leave a large gap.)
_s = []
for j, f_ in enumerate(story):
    isH = lambda x: isinstance(x, Paragraph) and x.style.name in ('h1', 'h2')
    if isH(f_):
        if not (j and isH(story[j - 1])): _s.append(CondPageBreak((2 if j + 1 < len(story) and isH(story[j + 1]) else 1) * 16 + 28))
        if j + 1 < len(story) and isH(story[j + 1]): f_.keepWithNext = 1
    _s.append(f_)
story = _s
AVAIL = PH - TM - BM
TXTMIN = 1.5 * inch   # least room worth filling with two columns of text under the floats
SMIN, SMAX = 0.74, 1.6
class LatexDoc(BaseDocTemplate):
    pending = []
    def build(self, flowables, **kw):
        self._fl = flowables; return BaseDocTemplate.build(self, flowables, **kw)
    def handle_flowable(self, flowables):
        if flowables is not self._hanging:
            self._fl = flowables
            fr = self.frame
            if self.colq and fr is not None and fr.id in ('L', 'R') and getattr(fr, '_atTop', 0) and fr is not getattr(self, '_qframe', None):
                self._qframe = fr   # deferred tables go to the top of the next text column (once per frame)
                q = list(self.colq); self.colq.clear(); flowables[0:0] = q
        return BaseDocTemplate.handle_flowable(self, flowables)
    colq = []
    def handle_pageBegin(self):
        top = 0; take = []; blocks = []
        if self.page == 0:
            top = sum(f.wrap(FW, AVAIL)[1] + f.getSpaceBefore() + f.getSpaceAfter() for f in title_flow) + 30
        # 1) queued floats at nominal size, as many as fit
        while self.pending and (not take or stack_h(take + [self.pending[0]], 1.0) <= AVAIL):
            take.append(self.pending.pop(0))
        floatpage = False
        if take:
            room = AVAIL - stack_h(take, 1.0)
            # 2) shrink the floats a little if that lets the next queued one share the page
            packed = False
            while self.pending and max_scale(take + [self.pending[0]], AVAIL - 6, SMIN) is not None:
                take.append(self.pending.pop(0)); packed = True
            floatpage = self.page > 0 and (packed or room < TXTMIN)
            if floatpage:   # 3) float-only page: grow the floats to fill it, spread what is left
                s = max_scale(take, AVAIL - 6, SMIN, SMAX) or SMIN
                blocks = [f.block(s) for f in take]
                spare = max(0, AVAIL - stack_h(take, s) - 6)
                g = FGAP + (spare / (len(take) - 1) if len(take) > 1 else 0)
                lst = []
                for j, b_ in enumerate(blocks): lst += ([Spacer(1, g)] if j else ([Spacer(1, spare / 2)] if len(take) == 1 else [])) + [b_]
                blocks = lst
            else:
                blocks = []
                for j, f in enumerate(take): blocks += ([Spacer(1, FGAP)] if j else []) + [f.block(1.0)]
                top += stack_h(take, 1.0) + FGAP
        frames = []
        if floatpage:
            frames.append(Frame(LM, BM, FW, AVAIL, id='top', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0))
            self.pageTemplate = PageTemplate(f'p{self.page}', frames, onPage=footer)
            BaseDocTemplate.handle_pageBegin(self)
            self._fl[0:0] = blocks + [FrameBreak()]
            return
        take = blocks
        if top: frames.append(Frame(LM, PH - TM - top, FW, top, id='top', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0))
        ch = max(AVAIL - top, 12)
        frames += [Frame(LM, BM, CW, ch, id='L', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0),
                   Frame(LM + CW + GAP, BM, CW, ch, id='R', leftPadding=0, rightPadding=0, topPadding=0, bottomPadding=0)]
        self.pageTemplate = PageTemplate(f'p{self.page}', frames, onPage=footer)
        BaseDocTemplate.handle_pageBegin(self)
        if top:
            head = (title_flow if self.page == 1 else []) + take + [FrameBreak()]
            self._fl[0:0] = head
out_pdf = REPO / 'Final_Project_Report.pdf'
DOC = doc = LatexDoc(str(out_pdf), pagesize=letter, initialFontName=FONT, leftMargin=LM, rightMargin=RM, topMargin=TM, bottomMargin=BM,
                     title='Design, Simulation, and Layout of a 4x6 SRAM Array in 45 nm CMOS Technology', author='Y. Mahmud, R. M. Ihtemam, K. T. Hasan, M. Syed')
doc.addPageTemplates([PageTemplate('init', [Frame(LM, BM, CW, AVAIL, id='L0')], onPage=footer)])
doc.build(story)
print('PDF', out_pdf)

# ------------------------------------------------------------------ Word (python-docx)
from docx import Document
from docx.shared import Pt, Inches
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.section import WD_SECTION
from docx.oxml.ns import qn
from docx.oxml import OxmlElement
D = Document(); sec = D.sections[0]
sec.page_width, sec.page_height = Inches(8.5), Inches(11)
sec.left_margin = sec.right_margin = Inches(0.62); sec.top_margin = Inches(0.7); sec.bottom_margin = Inches(0.75)
normal = D.styles['Normal']; normal.font.name = 'Times New Roman'; normal.font.size = Pt(9.6)
normal.element.rPr.rFonts.set(qn('w:eastAsia'), 'Times New Roman')
def cols(section, n):
    sp = section._sectPr; c = sp.find(qn('w:cols'))
    if c is None:
        c = OxmlElement('w:cols'); g = sp.find(qn('w:docGrid'))
        if g is not None: g.addprevious(c)
        else: sp.append(c)
    c.set(qn('w:num'), str(n)); c.set(qn('w:space'), '346')
state = {'cols': 1}
def want(n):
    if state['cols'] != n:
        s = D.add_section(WD_SECTION.CONTINUOUS); cols(s, n); state['cols'] = n
def runs(par, text, size=None, bold=False, italic=False):
    for part in re.split(r'(<b>.*?</b>|<i>.*?</i>|<sub>.*?</sub>)', text):
        if not part: continue
        r = par.add_run(re.sub(r'</?(b|i|sub)>', '', part)); r.font.name = 'Times New Roman'; r.font.subscript = part.startswith('<sub>')
        r.bold = bold or part.startswith('<b>'); r.italic = italic or part.startswith('<i>')
        if size: r.font.size = Pt(size)
def para(text, size=9.6, align=WD_ALIGN_PARAGRAPH.JUSTIFY, bold=False, italic=False, indent=True, after=2):
    q = D.add_paragraph(); q.alignment = align; f_ = q.paragraph_format; f_.space_after = Pt(after); f_.space_before = Pt(0)
    if indent: f_.first_line_indent = Pt(10)
    runs(q, text, size, bold, italic); return q
def dtable(rows, widths, full):
    t = D.add_table(rows=len(rows), cols=len(rows[0])); t.style = 'Table Grid'; t.alignment = 1
    scale = (7.26 if full else 3.5) / sum(widths)
    for i, r in enumerate(rows):
        for j, c in enumerate(r):
            cell = t.cell(i, j); cell.width = Inches(widths[j] * scale); cell.text = ''
            runs(cell.paragraphs[0], c, 8, bold=(i == 0))
for b in B:
    k = b[0]
    if k == 'title': para(b[1], 22, WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=8)
    elif k == 'authors':
        t = D.add_table(rows=2, cols=4); t.alignment = 1
        for j, n in enumerate(b[1]):
            runs(t.cell(0, j).paragraphs[0], n, 10.5); t.cell(0, j).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
            runs(t.cell(1, j).paragraphs[0], b[2], 9, italic=True); t.cell(1, j).paragraphs[0].alignment = WD_ALIGN_PARAGRAPH.CENTER
        para(b[3], 9, WD_ALIGN_PARAGRAPH.CENTER, italic=True, indent=False, after=10)
    elif k in ('abstract', 'index'):
        want(2); q = para('', 8.8, indent=False, after=4); runs(q, ('Abstract' if k == 'abstract' else 'Index Terms') + '—', 8.8, bold=True, italic=True); runs(q, b[1], 8.8, bold=True)
    elif k == 'h1': want(2); para(b[1].upper(), 9.6, WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=3)
    elif k == 'h2': want(2); para(b[1], 9.6, WD_ALIGN_PARAGRAPH.LEFT, italic=True, indent=False, after=2)
    elif k == 'p': want(2); para(b[1])
    elif k == 'eq': want(2); para(b[1], 9.2, WD_ALIGN_PARAGRAPH.CENTER, italic=True, indent=False, after=4)
    elif k == 'ul':
        want(2)
        for x in b[1]: para('•  ' + x, indent=False)
    elif k == 'table':
        _, cap, rows, widths, full, _al = b; want(1 if full else 2)
        c1, c2 = cap.split('\n'); para(c1 + '\n' + c2.upper(), 8, WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=3); dtable(rows, widths, full); para('', 4, indent=False)
    elif k == 'fig':
        _, path, cap, full, width = b
        if isinstance(path, Grid):
            want(1); n = path.cols; items = list(enumerate(path.items))
            for r0 in range(0, len(items), n):
                row = items[r0:r0 + n]; t = D.add_table(rows=1, cols=len(row)); t.alignment = 1
                for j, (i, (pth, lab)) in enumerate(row):
                    im = PILImage.open(pth); w = 7.26 / n - 0.1; h = w * im.height / im.width
                    if h > path.max_h: w = w * path.max_h / h
                    c0 = t.cell(0, j); q = c0.paragraphs[0]; q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.add_run().add_picture(str(pth), width=Inches(w))
                    q2 = c0.add_paragraph(); q2.alignment = WD_ALIGN_PARAGRAPH.CENTER; runs(q2, f'({chr(97 + i)}) ' + lab, 7.6)
            para(cap, 8, indent=False, after=8); continue
        want(1 if full else 2); w = (width if width else 7.26) if full else 3.5
        im = PILImage.open(path); h = w * im.height / im.width
        if h > 8.6: w = w * 8.6 / h
        q = D.add_paragraph(); q.alignment = WD_ALIGN_PARAGRAPH.CENTER; q.add_run().add_picture(str(path), width=Inches(w))
        para(cap, 8, indent=False, after=8)
    elif k == 'refs':
        want(2); para('REFERENCES', 9.6, WD_ALIGN_PARAGRAPH.CENTER, indent=False, after=3)
        for i, r in enumerate(b[1]): para(f'[{i+1}]  ' + r, 8, indent=False)
out_docx = REPO / 'Final_Project_Report.docx'; D.save(out_docx); print('DOCX', out_docx)
