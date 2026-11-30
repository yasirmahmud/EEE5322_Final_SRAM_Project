#!/apps/anaconda/bin/python
"""Redraw readable, fully wired Virtuoso schematics and gate-style symbols.

Connectivity (instance names, port order, net names, device sizes) is taken
unchanged from design.C.  Only the drawing changes: transistor-level cells are
laid out like textbook schematics with VDD/GND rails, logic blocks use gate
symbols with real wires/buses, and anything not drawn as a wire is a short
labelled stub.  A geometric checker rejects accidental shorts before any SKILL
is emitted, and the SKILL verifies every placed pin position.
"""
from pathlib import Path
from collections import defaultdict
import sys, math
ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(Path(__file__).resolve().parent))
from design import C

LIB = 'sram_project'
EPS = 1e-6

def q(s): return '"' + str(s) + '"'
def f(v): return f'{v:.4f}'.rstrip('0').rstrip('.') if abs(v) > EPS else '0.0'
def P(p): return f'list({f(p[0])} {f(p[1])})'

# ---------------------------------------------------------------- transforms
def tf(orient, x, y):
    return {'R0': (x, y), 'R90': (-y, x), 'R180': (-x, -y), 'R270': (y, -x),
            'MY': (-x, y), 'MX': (x, -y), 'MYR90': (-y, -x), 'MXR90': (y, x)}[orient]

DIRV = {'L': (-1, 0), 'R': (1, 0), 'T': (0, 1), 'B': (0, -1)}

# ---------------------------------------------------------------- symbols
SYM = {}          # cell -> {'pins': {name: (x, y, side)}, 'code': [...]}
MOS = {'n': {'D': (.25, .1875, 'T'), 'S': (.25, -.1875, 'B'), 'B': (.25, 0, 'R'), 'G': (0, 0, 'L')},
       'p': {'S': (.25, .1875, 'T'), 'D': (.25, -.1875, 'B'), 'B': (.25, 0, 'R'), 'G': (0, 0, 'L')}}

def direction(cell, pin):
    return C[cell]['directions'].get(pin, 'input')

class Symbol:
    def __init__(self, cell):
        self.cell = cell; self.pins = {}
        self.code = [f's=dbOpenCellViewByType({q(LIB)} {q(cell)} "symbol" "schematicSymbol" "w")']
    def line(self, *pts):
        self.code.append(f"dbCreateLine(s '(\"device\" \"drawing\") list({' '.join(P(p) for p in pts)}))")
    def rect(self, a, b):
        self.code.append(f"dbCreateRect(s '(\"device\" \"drawing\") list({P(a)} {P(b)}))")
    def circle(self, c, r):
        self.code.append(f"dbCreateEllipse(s '(\"device\" \"drawing\") list({P((c[0]-r, c[1]-r))} {P((c[0]+r, c[1]+r))}))")
    def text(self, p, t, h=.1, just='centerCenter', orient='R0'):
        self.code.append(f"dbCreateLabel(s '(\"device\" \"label\") {P(p)} {q(t)} {q(just)} {q(orient)} \"stick\" {h})")
    def pin(self, name, x, y, side, lead_to, label=None, h=.07):
        d = direction(self.cell, name)
        st = 'power' if name == 'VDD' else 'ground' if name == 'GND' else 'signal'
        self.code.append(f'schCreateSymbolPin(s dbOpenCellViewByType("basic" "sympin" "symbol" "" "r") {q(name)} {q(d)} {P((x, y))} "R0" t nil nil {q(st)})')
        self.line((x, y), lead_to)
        self.pins[name] = (x, y, side)
        if label:
            lx, ly = lead_to
            if side == 'L': self.text((lx + .06, ly), name, h, 'centerLeft')
            elif side == 'R': self.text((lx - .06, ly), name, h, 'centerRight')
            elif side == 'T': self.text((lx, ly - .06), name, h, 'centerRight', 'R90')
            else: self.text((lx, ly + .06), name, h, 'centerLeft', 'R90')
    def finish(self):
        self.code.append("bb=s~>bBox dbCreateRect(s '(\"instance\" \"drawing\") bb)")
        self.code.append("l=dbCreateLabel(s '(\"annotate\" \"drawing7\") list(xCoord(lowerLeft(bb)) yCoord(upperRight(bb))+0.05) \"[@instanceName]\" \"lowerLeft\" \"R0\" \"stick\" 0.07) l~>labelType=\"NLPLabel\"")
        self.code.append('dbSave(s) dbClose(s)')
        SYM[self.cell] = self

def arc_pts(cx, cy, r, a0, a1, n=16):
    return [(cx + r * math.cos(math.radians(a0 + (a1 - a0) * k / n)), cy + r * math.sin(math.radians(a0 + (a1 - a0) * k / n))) for k in range(n + 1)]

def gate_symbol(cell, kind, inputs):
    s = Symbol(cell)
    if kind == 'inv':
        s.line((.25, .375), (.25, -.375), (1.0, 0), (.25, .375)); s.circle((1.0625, 0), .0625)
        s.pin('IN', 0, 0, 'L', (.25, 0)); s.pin('OUT', 1.5, 0, 'R', (1.125, 0))
        s.pin('VDD', .5, .625, 'T', (.5, .25)); s.pin('GND', .5, -.625, 'B', (.5, -.25))
    else:
        s.line((.5, .5), (.25, .5), (.25, -.5), (.5, -.5)); s.line(*arc_pts(.5, 0, .5, 90, -90))
        out_x = 1.0
        if kind == 'nand': s.circle((1.0625, 0), .0625); out_x = 1.125
        ys = [.25, -.25] if len(inputs) == 2 else [.25, 0, -.25]
        for n, y in zip(inputs, ys): s.pin(n, 0, y, 'L', (.25, y))
        s.pin('Y', 1.5, 0, 'R', (out_x, 0))
        s.pin('VDD', .5, .75, 'T', (.5, .5)); s.pin('GND', .5, -.75, 'B', (.5, -.5))
    s.finish()

def tg_symbol():
    s = Symbol('tg')
    s.line((.375, .375), (.375, -.375), (1.125, .375), (1.125, -.375), (.375, .375))
    s.circle((.75, -.25), .0625)
    s.pin('A', 0, 0, 'L', (.375, 0)); s.pin('B', 1.5, 0, 'R', (1.125, 0))
    s.pin('EN', .75, .75, 'T', (.75, .1875)); s.pin('ENB', .75, -.75, 'B', (.75, -.3125))
    s.pin('VDD', .25, .75, 'T', (.25, .5)); s.pin('GND', .25, -.75, 'B', (.25, -.5))
    s.line((.25, .5), (.375, .5)); s.line((.25, -.5), (.375, -.5))
    s.finish()

def box_symbol(cell, w, h, pins, title=None, extra=None):
    s = Symbol(cell)
    s.rect((0, 0), (w, h))
    for name, x, y, side in pins:
        lead = {'L': (0, y), 'R': (w, y), 'T': (x, h), 'B': (x, 0)}[side]
        s.pin(name, x, y, side, lead, label=True)
    s.text((w / 2, h / 2), title or cell, .14)
    if extra: extra(s)
    s.finish()

def bitcell_art(s):
    # two small cross-coupled inverters inside the cell symbol
    for x0, flip in ((.7, 1), (1.8, -1)):
        pass

gate_symbol('inv', 'inv', ['IN'])
gate_symbol('nand2', 'nand', ['A', 'B'])
gate_symbol('nand3', 'nand', ['A', 'B', 'E'])
gate_symbol('and3', 'and', ['A', 'B', 'E'])
tg_symbol()
box_symbol('precharge_unit', 2, 1.5, [('PCB', -.25, .75, 'L'), ('VDD', 1.0, 1.75, 'T'), ('BL', .5, -.25, 'B'), ('BLB', 1.5, -.25, 'B'), ('GND', 2.25, .75, 'R')], 'PRE')
box_symbol('sense_amp', 3, 2, [('BIT', 1.0, 2.25, 'T'), ('BIT_bar', 2.0, 2.25, 'T'), ('RE', -.25, 1.0, 'L'), ('AMP_OUT', 3.25, 1.0, 'R'), ('VDD', 1.0, -.25, 'B'), ('GND', 2.0, -.25, 'B')], 'sense_amp')
box_symbol('read_latch', 3, 2, [('D', -.25, 1.5, 'L'), ('EN', -.25, 1.0, 'L'), ('ENB', -.25, .5, 'L'), ('Q', 3.25, 1.0, 'R'), ('VDD', 1.5, 2.25, 'T'), ('GND', 1.5, -.25, 'B')], 'read_latch')
box_symbol('row_decoder', 3, 2.5, [('R1', -.25, 2.0, 'L'), ('R0', -.25, 1.5, 'L'), ('EN', -.25, .5, 'L')] + [(f'WL{i}', 3.25, 2.0 - .5 * i, 'R') for i in range(4)] + [('VDD', 1.5, 2.75, 'T'), ('GND', 1.5, -.25, 'B')], 'row_decoder')
box_symbol('column_decoder', 3, 3.5, [('C2', -.25, 3.0, 'L'), ('C1', -.25, 2.5, 'L'), ('C0', -.25, 2.0, 'L')] + [(f'CS{i}', 3.25, 3.0 - .5 * i, 'R') for i in range(6)] + [('VDD', 1.5, 3.75, 'T'), ('GND', 1.5, -.25, 'B')], 'column_decoder')
box_symbol('rw_control', 3.5, 3.5, [(n, -.25, 3.0 - .5 * i, 'L') for i, n in enumerate(['CLK1', 'CLK2', 'WR', 'RD', 'C2', 'C1'])] + [(n, 3.75, 3.0 - .5 * i, 'R') for i, n in enumerate(['WEN', 'WENB', 'REN', 'RENB', 'ROWEN', 'PCB'])] + [('VDD', 1.75, 3.75, 'T'), ('GND', 1.75, -.25, 'B')], 'rw_control')
box_symbol('write_driver', 3, 2, [('DIN', -.25, 1.5, 'L'), ('WEN', -.25, 1.0, 'L'), ('WENB', -.25, .5, 'L'), ('GBL', 1.0, 2.25, 'T'), ('GBLB', 2.0, 2.25, 'T'), ('VDD', 3.25, 1.5, 'R'), ('GND', 3.25, .5, 'R')], 'write_driver')
BLP = [(f'BL{i}', .5 + i) for i in range(6)] + [(f'BLB{i}', 1.0 + i) for i in range(6)]
box_symbol('column_mux', 6.5, 3.5, [(f'CS{i}', -.25, 3.0 - .5 * i, 'L') for i in range(6)] + [(n, x, 3.75, 'T') for n, x in BLP] + [('GBL', 2.5, -.25, 'B'), ('GBLB', 4.0, -.25, 'B'), ('VDD', 6.75, 2.5, 'R'), ('GND', 6.75, 1.0, 'R')], 'column_mux')
box_symbol('precharge', 6.5, 1.5, [(n, x, -.25, 'B') for n, x in BLP] + [('PCB', -.25, .75, 'L'), ('VDD', 2.0, 1.75, 'T'), ('GND', 4.5, 1.75, 'T')], 'precharge')
box_symbol('bit_array', 6.5, 2.5, [(f'WL{i}', -.25, 2.0 - .5 * i, 'L') for i in range(4)] + [(n, x, 2.75, 'T') for n, x in BLP] + [('VDD', 2.0, -.25, 'B'), ('GND', 4.5, -.25, 'B')], 'bit_array  4 x 6')
box_symbol('bitcell', 2.5, 1.25, [('BL', -.25, 1.0, 'L'), ('BL_bar', 2.75, 1.0, 'R'), ('WL', 1.25, -.25, 'B'), ('GND', 2.0, -.25, 'B'), ('VDD', .5, 1.5, 'T'), ('Q', 1.0, 1.5, 'T'), ('Q_bar', 1.5, 1.5, 'T')], '6T')
box_symbol('sram_4x6', 4, 5.5, [(n, -.25, 5.0 - .5 * i, 'L') for i, n in enumerate(['R1', 'R0', 'C2', 'C1', 'C0', 'CLK1', 'CLK2', 'WR', 'RD', 'DIN'])] + [('DOUT', 4.25, 2.75, 'R'), ('VDD', 2.0, 5.75, 'T'), ('GND', 2.0, -.25, 'B')], 'SRAM 4 x 6')

# ---------------------------------------------------------------- schematics
def on_seg(p, a, b, interior=True):
    (x, y), (x1, y1), (x2, y2) = p, a, b
    if abs((x2 - x1) * (y - y1) - (y2 - y1) * (x - x1)) > EPS: return False
    if not (min(x1, x2) - EPS <= x <= max(x1, x2) + EPS and min(y1, y2) - EPS <= y <= max(y1, y2) + EPS): return False
    if interior and (close(p, a) or close(p, b)): return False
    return True

def close(a, b): return abs(a[0] - b[0]) < EPS and abs(a[1] - b[1]) < EPS

class Sch:
    def __init__(self, cell):
        self.cell = cell; self.c = C[cell]
        self.insts = []          # (name, lib, master, x, y, orient, props, pinpts{pin:(pt,dirv,net)})
        self.wires = defaultdict(list)   # net -> list of polylines
        self.pins = {}           # port -> (pt, orient)
        self.noconn = []         # points
        self.stub_len = .25
        self.mosinfo = {m[0]: m for m in self.c['mos']}
        self.instinfo = {i[0]: i for i in self.c['inst']}

    def mos(self, name, x, y, orient='R0'):
        mn, d, g, s_, b, k, w, l = self.mosinfo[name]
        nets = {'D': d, 'G': g, 'S': s_, 'B': b}
        pts = {}
        for pn, (px, py, side) in MOS[k].items():
            dx, dy = tf(orient, px, py); vx, vy = tf(orient, *DIRV[side])
            pts[pn] = ((x + dx, y + dy), (vx, vy), nets[pn])
        self.insts.append((name, 'gpdk045', 'nmos1v' if k == 'n' else 'pmos1v', x, y, orient, {'w': f'{w}n', 'l': f'{l}n'}, pts))
        return {pn: v[0] for pn, v in pts.items()}

    def sub(self, name, x, y, orient='R0'):
        mn, ch, nodes = self.instinfo[name]
        nets = dict(zip(C[ch]['ports'], nodes)); pts = {}
        for pn, (px, py, side) in SYM[ch].pins.items():
            dx, dy = tf(orient, px, py); vx, vy = tf(orient, *DIRV[side])
            pts[pn] = ((x + dx, y + dy), (vx, vy), nets[pn])
        self.insts.append(('X' + name, LIB, ch, x, y, orient, {}, pts))
        return {pn: v[0] for pn, v in pts.items()}

    def w(self, net, *pts):
        self.wires[net].append([tuple(p) for p in pts])

    def pin(self, name, pt, orient='R0'):
        self.pins[name] = (tuple(pt), orient)

    # ---------------------------------------------------- finalize geometry
    def build(self):
        # connection points of each net: wire vertices + instance pins + schematic pins
        conn = defaultdict(list)
        for net, pls in self.wires.items():
            for pl in pls:
                conn[net] += pl
        ipins = defaultdict(list)
        for it in self.insts:
            for pn, (pt, v, net) in it[7].items():
                ipins[net].append(pt)
        for name, (pt, o) in self.pins.items():
            conn[name].append(pt)
        # auto stubs for unwired instance pins
        self.stubs = []
        wired = defaultdict(list)
        for net, pls in self.wires.items():
            for pl in pls: wired[net] += pl
        for it in self.insts:
            for pn, (pt, v, net) in it[7].items():
                hit = any(close(pt, p) for p in wired[net]) or any(on_seg(pt, a, b) for pl in self.wires[net] for a, b in zip(pl, pl[1:])) \
                      or (net in self.pins and close(self.pins[net][0], pt))
                if not hit:
                    end = (pt[0] + v[0] * self.stub_len, pt[1] + v[1] * self.stub_len)
                    self.wires[net].append([pt, end]); self.stubs.append((net, pt, end, v))
                    conn[net] += [pt, end]
        for net in ipins: conn[net] += ipins[net]
        # split segments at connection points of the same net
        segs = defaultdict(list)
        for net, pls in self.wires.items():
            for pl in pls:
                for a, b in zip(pl, pl[1:]):
                    if close(a, b): continue
                    if abs(a[0] - b[0]) > EPS and abs(a[1] - b[1]) > EPS: raise ValueError(f'{self.cell}: diagonal wire {net} {a}->{b}')
                    cut = sorted({p for p in conn[net] if on_seg(p, a, b)}, key=lambda p: (p[0] - a[0]) ** 2 + (p[1] - a[1]) ** 2)
                    chain = [a] + cut + [b]
                    segs[net] += [(u, v) for u, v in zip(chain, chain[1:])]
        self.segs = segs
        # short checks
        allpts = [(net, p) for net, ps in ipins.items() for p in ps] + [(n, pt) for n, (pt, o) in self.pins.items()]
        for net, ss in segs.items():
            for a, b in ss:
                for onet, p in allpts:
                    if onet != net and on_seg(p, a, b, interior=False): raise ValueError(f'{self.cell}: {net} wire {a}-{b} touches {onet} pin at {p}')
                for onet, oss in segs.items():
                    if onet == net: continue
                    for c_, d_ in oss:
                        for p in (c_, d_):
                            if on_seg(p, a, b, interior=False): raise ValueError(f'{self.cell}: {onet} endpoint {p} on {net} wire {a}-{b}')
        # pins of different nets at the same spot
        for i, (n1, p1) in enumerate(allpts):
            for n2, p2 in allpts[i + 1:]:
                if n1 != n2 and close(p1, p2): raise ValueError(f'{self.cell}: pins {n1}/{n2} coincide at {p1}')
        # components for labels
        self.labels = []
        stubend = {(net, end): v for net, pt, end, v in self.stubs}
        for net, ss in segs.items():
            parent = list(range(len(ss)))
            def find(i):
                while parent[i] != i: parent[i] = parent[parent[i]]; i = parent[i]
                return i
            for i in range(len(ss)):
                for j in range(i + 1, len(ss)):
                    if any(close(p, r) for p in ss[i] for r in ss[j]): parent[find(i)] = find(j)
            groups = defaultdict(list)
            for i in range(len(ss)): groups[find(i)].append(ss[i])
            for g in groups.values():
                if net in self.pins and any(close(self.pins[net][0], p) for s in g for p in s): continue
                st = [(s, stubend[(net, s[1])]) for s in g if (net, s[1]) in stubend]
                if st and len(g) == 1:
                    (a, b), v = st[0]; self.labels.append((net, (a, b), b, v, True))
                else:
                    a, b = max(g, key=lambda s: abs(s[0][0] - s[1][0]) + abs(s[0][1] - s[1][1]))
                    self.labels.append((net, (a, b), ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2), None, False))

    def skill(self):
        self.build()
        xs = [p[0] for ss in self.segs.values() for s in ss for p in s] + [i[3] for i in self.insts]
        span = max(xs) - min(xs) if xs else 4
        lh = max(.0625, round(span / 200 / .0125) * .0125)
        self.label_h = lh
        out = [f'cv=dbOpenCellViewByType({q(LIB)} {q(self.cell)} "schematic" "schematic" "w")']
        for name, lib, master, x, y, o, props, pts in self.insts:
            out.append(f'i=schCreateInst(cv dbOpenCellViewByType({q(lib)} {q(master)} "symbol" "" "r") {q(name)} {P((x, y))} {q(o)})')
            for k, v in props.items(): out.append(f'dbReplaceProp(i {q(k)} "string" {q(v)})')
            for pn, (pt, v, net) in pts.items(): out.append(f'chk(i {q(pn)} {f(pt[0])} {f(pt[1])})')
        wid = {}
        for net, ss in self.segs.items():
            for a, b in ss:
                out.append(f'w=car(schCreateWire(cv "draw" "direct" list({P(a)} {P(b)}) 0.0625 0.0625 0.0))')
                wid[(net, a, b)] = len(out)
        for net, (a, b), pt, v, isstub in self.labels:
            vert = abs(a[0] - b[0]) < EPS
            if isstub:
                just = {(1, 0): 'centerLeft', (-1, 0): 'centerRight', (0, 1): 'centerLeft', (0, -1): 'centerRight'}[tuple(int(round(c)) for c in v)]
                orient = 'R90' if vert else 'R0'; lp = (pt[0] + v[0] * .03, pt[1] + v[1] * .03)
            else:
                just, orient = 'lowerCenter', 'R90' if vert else 'R0'
                lp = (pt[0] - .02, pt[1]) if vert else (pt[0], pt[1] + .02)
            out.append(f'w=car(dbGetOverlaps(cv list({P(pt)} {P(pt)}) \'("wire" "drawing")))')
            out.append(f'schCreateWireLabel(cv w {P(lp)} {q(net)} {q(just)} {q(orient)} "stick" {lh} nil)')
        # pins: explicit first, then floating column
        if xs:
            ys = [p[1] for ss in self.segs.values() for s in ss for p in s] + [i[4] for i in self.insts]
            fx, fy = min(xs) - 1.5, max(ys)
        k = 0
        for p in self.c['ports']:
            d = self.c['directions'].get(p, 'input')
            master = 'ipin' if d == 'input' else 'opin' if d == 'output' else 'iopin'
            st = 'power' if p == 'VDD' else 'ground' if p == 'GND' else 'signal'
            if p in self.pins: pt, o = self.pins[p]
            else: pt, o = (fx, fy - .5 * k), 'R0'; k += 1
            out.append(f'schCreatePin(cv dbOpenCellViewByType("basic" {q(master)} "symbol" "" "r") {q(p)} {q(d)} nil {P(pt)} {q(o)} nil nil {q(st)})')
            if p == 'GND' and self.cell == 'precharge_unit':
                out.append(f'schCreateInst(cv dbOpenCellViewByType("basic" "noConn" "symbol" "" "r") "NC_GND" {P(pt)} "R0")')
        for nm, pt in self.noconn:
            out.append(f'schCreateInst(cv dbOpenCellViewByType("basic" "noConn" "symbol" "" "r") {q(nm)} {P(pt)} "R90")')
        out.append('dbSave(cv) dbClose(cv)')
        return out

S = {}
def sch(cell):
    s = Sch(cell); S[cell] = s; return s

# ---- inverter
s = sch('inv'); P0 = s.mos('PM0', 0, .5); N0 = s.mos('NM0', 0, -.5)
s.w('VDD', (-1, 1), (1, 1)); s.w('VDD', P0['S'], (.25, 1)); s.pin('VDD', (-1, 1))
s.w('GND', (-1, -1), (1, -1)); s.w('GND', N0['S'], (.25, -1)); s.pin('GND', (-1, -1))
s.w('OUT', P0['D'], N0['D']); s.w('OUT', (.25, 0), (1.25, 0)); s.pin('OUT', (1.25, 0))
s.w('IN', P0['G'], (-.25, .5), (-.25, -.5), N0['G']); s.w('IN', (-.25, 0), (-1, 0)); s.pin('IN', (-1, 0))

# ---- nand2
s = sch('nand2'); p0 = s.mos('P0', 0, 1); p1 = s.mos('P1', 1.25, 1); n0 = s.mos('N0', 0, 0); n1 = s.mos('N1', 0, -.75)
s.w('VDD', (-1, 1.5), (2, 1.5)); s.w('VDD', p0['S'], (.25, 1.5)); s.w('VDD', p1['S'], (1.5, 1.5)); s.pin('VDD', (-1, 1.5))
s.w('Y', p0['D'], n0['D']); s.w('Y', p1['D'], (1.5, .5)); s.w('Y', (.25, .5), (2.25, .5)); s.pin('Y', (2.25, .5))
s.w('n0', n0['S'], n1['D'])
s.w('GND', (-1, -1.25), (2, -1.25)); s.w('GND', n1['S'], (.25, -1.25)); s.pin('GND', (-1, -1.25))
s.w('A', n0['G'], (-1, 0)); s.pin('A', (-1, 0)); s.w('B', n1['G'], (-1, -.75)); s.pin('B', (-1, -.75))

# ---- nand3
s = sch('nand3'); pm = [s.mos(f'PM{i}', 1.25 * i, 1) for i in range(3)]; nm = [s.mos(f'NM{i}', 0, -.75 * i) for i in range(3)]
s.w('VDD', (-1, 1.5), (3.25, 1.5)); s.pin('VDD', (-1, 1.5))
for p in pm: s.w('VDD', p['S'], (p['S'][0], 1.5))
s.w('Y', pm[0]['D'], nm[0]['D']); s.w('Y', pm[1]['D'], (1.5, .5)); s.w('Y', pm[2]['D'], (2.75, .5)); s.w('Y', (.25, .5), (3.5, .5)); s.pin('Y', (3.5, .5))
s.w('n1', nm[0]['S'], nm[1]['D']); s.w('n2', nm[1]['S'], nm[2]['D'])
s.w('GND', (-1, -2), (3.25, -2)); s.w('GND', nm[2]['S'], (.25, -2)); s.pin('GND', (-1, -2))
for n, nn in zip('ABE', nm): s.w(n, nn['G'], (-1, nn['G'][1])); s.pin(n, (-1, nn['G'][1]))

# ---- transmission gate
s = sch('tg'); n = s.mos('N', 0, .75, 'R270'); p = s.mos('P', 0, -.75, 'R90')
s.w('A', n['S'], (-.5, .5), (-.5, -.5), p['S']); s.w('A', (-.5, 0), (-1.25, 0)); s.pin('A', (-1.25, 0))
s.w('B', n['D'], (.5, .5), (.5, -.5), p['D']); s.w('B', (.5, 0), (1.25, 0)); s.pin('B', (1.25, 0), 'R180')
s.w('EN', n['G'], (0, 1.0), (-1.25, 1.0)); s.pin('EN', (-1.25, 1.0))
s.w('ENB', p['G'], (0, -1.0), (-1.25, -1.0)); s.pin('ENB', (-1.25, -1.0))

# ---- precharge unit
s = sch('precharge_unit'); a = s.mos('P0', 1.0, 1.0, 'MY'); b = s.mos('P1', 1.5, 1.0); e = s.mos('PEQ', 1.25, .5, 'R270')
s.w('VDD', (0, 1.5), (2.5, 1.5)); s.w('VDD', a['S'], (.75, 1.5)); s.w('VDD', b['S'], (1.75, 1.5)); s.pin('VDD', (0, 1.5))
s.w('BL', a['D'], (.75, -.5)); s.w('BL', e['D'], (.75, .25)); s.pin('BL', (.75, -.5), 'R90')
s.w('BLB', b['D'], (1.75, -.5)); s.w('BLB', e['S'], (1.75, .25)); s.pin('BLB', (1.75, -.5), 'R90')
s.w('PCB', a['G'], b['G']); s.w('PCB', (1.25, 1.0), e['G'])

# ---- sense amplifier (5T OTA + inverter)
s = sch('sense_amp')
pm6 = s.mos('PM6', 1.0, 2.0, 'MY'); pm5 = s.mos('PM5', 2.0, 2.0); nm40 = s.mos('NM40', .5, .8125); nm41 = s.mos('NM41', 2.5, .8125, 'MY')
nm38 = s.mos('NM38', 1.25, 0); pm7 = s.mos('PM7', 3.5, 1.75); nm39 = s.mos('NM39', 3.5, 1.0)
s.w('VDD', (0, 2.5), (4.25, 2.5)); s.pin('VDD', (0, 2.5))
for m_ in (pm6, pm5, pm7): s.w('VDD', m_['S'], (m_['S'][0], 2.5))
s.w('GND', (0, -.5), (4.25, -.5)); s.pin('GND', (0, -.5))
for m_ in (nm38, nm39): s.w('GND', m_['S'], (m_['S'][0], -.5))
s.w('nd', pm6['D'], nm40['D']); s.w('nd', (.75, 1.5), (1.25, 1.5), (1.25, 2.0)); s.w('nd', pm6['G'], pm5['G'])
s.w('ns', pm5['D'], nm41['D']); s.w('ns', (2.25, 1.5), (3.25, 1.5)); s.w('ns', pm7['G'], (3.25, 1.75), (3.25, 1.0), nm39['G'])
s.w('tail', nm40['S'], (.75, .375), (2.25, .375), nm41['S']); s.w('tail', (1.5, .375), nm38['D'])
s.w('AMP_OUT', pm7['D'], nm39['D']); s.w('AMP_OUT', (3.75, 1.375), (4.5, 1.375)); s.pin('AMP_OUT', (4.5, 1.375))
s.w('RE', nm38['G'], (-.5, 0)); s.pin('RE', (-.5, 0))
s.w('BIT_bar', nm40['G'], (-.5, .8125)); s.pin('BIT_bar', (-.5, .8125))
s.w('BIT', nm41['G'], (3.0, .8125)); s.pin('BIT', (3.0, .8125), 'R180')

# ---- 6T bitcell
s = sch('bitcell')
pm1 = s.mos('PM1', 1.25, 1.0, 'MY'); nm1 = s.mos('NM1', 1.25, 0, 'MY'); pm0 = s.mos('PM0', 2.75, 1.0); nm0 = s.mos('NM0', 2.75, 0)
nm3 = s.mos('NM3', .25, .25, 'R90'); nm2 = s.mos('NM2', 3.75, .25, 'R90')
s.w('VDD', (.5, 1.5), (3.5, 1.5)); s.w('VDD', pm1['S'], (1.0, 1.5)); s.w('VDD', pm0['S'], (3.0, 1.5)); s.pin('VDD', (.5, 1.5))
s.w('GND', (.75, -.5), (3.25, -.5)); s.w('GND', nm1['S'], (1.0, -.5)); s.w('GND', nm0['S'], (3.0, -.5)); s.pin('GND', (.75, -.5))
s.w('Q', pm1['D'], nm1['D']); s.w('Q', (1.0, .625), (2.5, .625)); s.w('Q', pm0['G'], (2.5, 1.0), (2.5, 0), nm0['G']); s.w('Q', nm3['S'], (1.0, .5))
s.w('Q_bar', pm0['D'], nm0['D']); s.w('Q_bar', (3.0, .375), (1.5, .375)); s.w('Q_bar', pm1['G'], (1.5, 1.0), (1.5, 0), nm1['G']); s.w('Q_bar', nm2['D'], (3.0, .5))
s.w('BL', (-.5, 1.75), (-.5, .5), nm3['D']); s.pin('BL', (-.5, 1.75), 'R270')
s.w('BL_bar', (4.5, 1.75), (4.5, .5), nm2['S']); s.pin('BL_bar', (4.5, 1.75), 'R270')
s.w('WL', nm3['G'], (.25, -.75), (3.75, -.75), nm2['G']); s.w('WL', (2.0, -.75), (2.0, -1.0)); s.pin('WL', (2.0, -1.0), 'R90')
s.w('Q', (1.75, .625), (1.75, 1.25)); s.pin('Q', (1.75, 1.25), 'R270')
s.w('Q_bar', (2.25, .375), (2.25, -.25)); s.pin('Q_bar', (2.25, -.25), 'R90')

# ---- and3 = nand3 + inv
s = sch('and3'); g = s.sub('NAND', 0, 0); i_ = s.sub('BUF', 2.25, 0)
s.w('nb', g['Y'], i_['IN'])
for n in 'ABE': s.w(n, g[n], (-1, g[n][1])); s.pin(n, (-1, g[n][1]))
s.w('Y', i_['OUT'], (4.5, 0)); s.pin('Y', (4.5, 0))

# ---- read latch
s = sch('read_latch'); t1 = s.sub('INPUT', 0, 0); i0 = s.sub('I0', 2.5, 0); i1 = s.sub('I1', 4.75, 0); fb = s.sub('FEEDBACK', 4.0, -2.0, 'R180')
s.w('D', t1['A'], (-1, 0)); s.pin('D', (-1, 0))
s.w('n0', t1['B'], i0['IN']); s.w('nb', i0['OUT'], i1['IN']); s.w('Q', i1['OUT'], (7.25, 0)); s.pin('Q', (7.25, 0))
s.w('Q', (6.75, 0), (6.75, -2.0), fb['A']); s.w('n0', fb['B'], (2.0, -2.0), (2.0, 0))
s.w('EN', (-1, 1.25), (.75, 1.25), t1['EN']); s.pin('EN', (-1, 1.25)); s.w('ENB', (-1, -1.25), (.75, -1.25), t1['ENB']); s.pin('ENB', (-1, -1.25))

# ---- write driver
s = sch('write_driver'); w0 = s.sub('W0', 2.0, 1.5); idv = s.sub('ID', 0, -1.0); w1 = s.sub('W1', 2.0, -1.0)
s.w('DIN', (-1, 1.5), w0['A']); s.w('DIN', (-.5, 1.5), (-.5, -1.0), idv['IN']); s.pin('DIN', (-1, 1.5))
s.w('DINB', idv['OUT'], w1['A'])
s.w('GBL', w0['B'], (4.5, 1.5)); s.pin('GBL', (4.5, 1.5), 'R180'); s.w('GBLB', w1['B'], (4.5, -1.0)); s.pin('GBLB', (4.5, -1.0), 'R180')
s.w('WEN', w0['EN'], (2.75, 2.75), (-1, 2.75)); s.pin('WEN', (-1, 2.75))

# ---- decoders (inverters + true/complement buses + AND3 minterms)
def decoder(cell, sigs, gates, enable=None):
    s = sch(cell)
    names = []
    for sg in sigs: names += [sg, sg + 'B']
    if enable: names.append(enable)
    bx = {n: 3.0 + .5 * k for k, n in enumerate(names)}
    top = {}; y = 0.0
    for j, sg in enumerate(sigs):
        yin = -2.5 * j
        s.w(sg, (-.5, yin), (bx[sg], yin)); s.pin(sg, (-.5, yin))
        inv = s.sub(f'I{sg[-1]}' if cell == 'row_decoder' else f'I{sg[-1]}', 1.0, yin - 1.25)
        s.w(sg, (.5, yin), (.5, yin - 1.25), inv['IN'])
        s.w(sg + 'B', inv['OUT'], (bx[sg + 'B'], yin - 1.25))
        top[sg] = yin; top[sg + 'B'] = yin - 1.25
    if enable:
        yin = -2.5 * len(sigs); s.w(enable, (-.5, yin), (bx[enable], yin)); s.pin(enable, (-.5, yin)); top[enable] = yin
    y0 = -2.5 * len(sigs) - 1.75 - (1.0 if enable else 0)
    xg = 3.0 + .5 * len(names) + 1.0
    low = dict(top)
    for k, (gname, ins, out) in enumerate(gates):
        y = y0 - 2.5 * k; gp = s.sub(gname, xg, y)
        for pn, net in zip('ABE', ins):
            s.w(net, (bx[net], gp[pn][1]), gp[pn]); low[net] = min(low[net], gp[pn][1])
        s.w(out, gp['Y'], (xg + 2.5, y)); s.pin(out, (xg + 2.5, y))
    for n in names: s.w(n, (bx[n], top[n]), (bx[n], low[n]))
    return s

decoder('row_decoder', ['R1', 'R0'], [(f'R{i}', ['R1' if i & 2 else 'R1B', 'R0' if i & 1 else 'R0B', 'EN'], f'WL{i}') for i in range(4)], 'EN')
decoder('column_decoder', ['C2', 'C1', 'C0'], [(f'C{i}', ['C' + str(k) + ('' if i & (1 << k) else 'B') for k in (2, 1, 0)], f'CS{i}') for i in range(6)])

# ---- read/write control interlock
s = sch('rw_control')
R = 3.0
G = {n: s.sub(n, x, y) for n, x, y in [('IRD', 0, 0), ('IWR', 0, -R), ('BAD', 0, -2 * R), ('IPRE', 0, -3 * R), ('WA', 3.5, 0), ('RA', 3.5, -R), ('VALID', 3.5, -2 * R),
                                       ('WE', 7, 0), ('RE', 7, -R), ('IWE', 10.5, 0), ('IRE', 10.5, -R), ('IDLE', 14, -R / 2), ('ACTIVE', 17.5, -R / 2)]}
s.w('NRD', G['IRD']['OUT'], G['WA']['B']); s.w('NWR', G['IWR']['OUT'], G['RA']['B']); s.w('BADCOL', G['BAD']['Y'], G['VALID']['IN'])
s.w('WA', G['WA']['Y'], (6, 0), (6, .25), G['WE']['A']); s.w('RA', G['RA']['Y'], (6, -R), (6, -R + .25), G['RE']['A'])
s.w('VALID', G['VALID']['OUT'], (6.5, -2 * R), (6.5, 0), G['WE']['B']); s.w('VALID', (6.5, -R), G['RE']['B'])
s.w('WEN', G['WE']['Y'], G['IWE']['IN']); s.w('REN', G['RE']['Y'], G['IRE']['IN'])
s.w('WENB', G['IWE']['OUT'], (13, 0), (13, G['IDLE']['A'][1]), G['IDLE']['A']); s.w('RENB', G['IRE']['OUT'], (13.5, -R), (13.5, G['IDLE']['B'][1]), G['IDLE']['B'])
s.w('IDLE', G['IDLE']['Y'], G['ACTIVE']['IN']); s.w('ROWEN', G['ACTIVE']['OUT'], (20, -R / 2)); s.pin('ROWEN', (20, -R / 2))
for n, g_, pn in [('RD', 'IRD', 'IN'), ('WR', 'IWR', 'IN'), ('C2', 'BAD', 'A'), ('C1', 'BAD', 'B'), ('CLK2', 'IPRE', 'IN')]:
    s.w(n, G[g_][pn], (-1, G[g_][pn][1])); s.pin(n, (-1, G[g_][pn][1]))
s.w('PCB', G['IPRE']['OUT'], (3.0, -3 * R)); s.pin('PCB', (3.0, -3 * R))

# ---- column multiplexer
s = sch('column_mux')
for i in range(6):
    x = 7.0 * i
    mp = s.sub(f'M{i}P', x, -.5, 'R270'); mn = s.sub(f'M{i}N', x + 3.5, -.5, 'R270')
    s.w(f'BL{i}', (x, .5), mp['A']); s.pin(f'BL{i}', (x, .5), 'R270')
    s.w(f'BLB{i}', (x + 3.5, .5), mn['A']); s.pin(f'BLB{i}', (x + 3.5, .5), 'R270')
    s.w('GBL', mp['B'], (x, -2.75)); s.w('GBLB', mn['B'], (x + 3.5, -3.25))
    iv = s.sub(f'I{i}', x, -5.0)
    s.w(f'CS{i}', (x - .75, -5.0), iv['IN']); s.pin(f'CS{i}', (x - .75, -5.0))
s.w('GBL', (0, -2.75), (40.5, -2.75)); s.pin('GBL', (40.5, -2.75), 'R180')
s.w('GBLB', (3.5, -3.25), (40.5, -3.25)); s.pin('GBLB', (40.5, -3.25), 'R180')

# ---- precharge bank
s = sch('precharge')
for i in range(6):
    x = 4.5 * i; u = s.sub(f'P{i}', x, 0)
    s.w(f'BL{i}', u['BL'], (x + .5, -1.0)); s.pin(f'BL{i}', (x + .5, -1.0), 'R90')
    s.w(f'BLB{i}', u['BLB'], (x + 1.5, -1.0)); s.pin(f'BLB{i}', (x + 1.5, -1.0), 'R90')
s.w('PCB', S['precharge'].insts[0][7]['PCB'][0], (-1.0, .75)); s.pin('PCB', (-1.0, .75))

# ---- bit array (4 rows x 6 columns of 6T cells)
s = sch('bit_array')
for r in range(4):
    for c in range(6):
        x, y = 4.0 * c, -3.0 * r; b = s.sub(f'B{r}_{c}', x, y)
        s.w(f'BL{c}', b['BL'], (x - .5, y + 1.0)); s.w(f'BLB{c}', b['BL_bar'], (x + 3.0, y + 1.0))
        s.w(f'WL{r}', b['WL'], (x + 1.25, y - 1.0))
        for pn, net in (('Q', f'Q{r}_{c}'), ('Q_bar', f'QB{r}_{c}')):
            e_ = (b[pn][0], b[pn][1] + .25); s.w(net, b[pn], e_); s.noconn.append((f'NC_{r}_{c}_{pn}', e_))
for c in range(6):
    x = 4.0 * c
    s.w(f'BL{c}', (x - .5, 2.25), (x - .5, -9 + 1.0)); s.pin(f'BL{c}', (x - .5, 2.25), 'R270')
    s.w(f'BLB{c}', (x + 3.0, 2.25), (x + 3.0, -9 + 1.0)); s.pin(f'BLB{c}', (x + 3.0, 2.25), 'R270')
for r in range(4):
    y = -3.0 * r - 1.0; s.w(f'WL{r}', (-1.25, y), (21.25, y)); s.pin(f'WL{r}', (-1.25, y))

# ---- top level
s = sch('sram_4x6')
arr = s.sub('MEM', 0, 0); pre = s.sub('PRE', 0, 3.75); row = s.sub('ROW', -5, 0); mux = s.sub('MUX', 0, -7)
col = s.sub('COL', -5, -7); wr = s.sub('WRITE', -1.5, -11.5); sa = s.sub('SENSE', 4.5, -11.5); la = s.sub('LATCH', 9.5, -11.5); ct = s.sub('CTRL', -12, -12.5)
for n, _ in BLP: s.w(n, arr[n], pre[n])
for i in range(4): s.w(f'WL{i}', row[f'WL{i}'], arr[f'WL{i}'])
for i in range(6): s.w(f'CS{i}', col[f'CS{i}'], mux[f'CS{i}'])
s.w('GBL', mux['GBL'], (2.5, -8.0)); s.w('GBL', (-.5, -8.0), (5.5, -8.0)); s.w('GBL', wr['GBL'], (-.5, -8.0)); s.w('GBL', sa['BIT'], (5.5, -8.0))
s.w('GBLB', mux['GBLB'], (4.0, -8.5)); s.w('GBLB', (.5, -8.5), (6.5, -8.5)); s.w('GBLB', wr['GBLB'], (.5, -8.5)); s.w('GBLB', sa['BIT_bar'], (6.5, -8.5))
s.w('SENSE', sa['AMP_OUT'], (8.5, sa['AMP_OUT'][1]), (8.5, la['D'][1]), la['D'])
s.w('DOUT', la['Q'], (13.5, la['Q'][1])); s.pin('DOUT', (13.5, la['Q'][1]), 'R0')
for n in ('R1', 'R0'): s.w(n, row[n], (-6.5, row[n][1])); s.pin(n, (-6.5, row[n][1]))
for n in ('C2', 'C1', 'C0'): s.w(n, col[n], (-6.5, col[n][1])); s.pin(n, (-6.5, col[n][1]))
for n in ('CLK1', 'CLK2', 'WR', 'RD'): s.w(n, ct[n], (-13.5, ct[n][1])); s.pin(n, (-13.5, ct[n][1]))
s.w('DIN', wr['DIN'], (-2.75, wr['DIN'][1])); s.pin('DIN', (-2.75, wr['DIN'][1]))
s.pin('VDD', (-13.5, -7.25)); s.pin('GND', (-13.5, -7.75))

# ---------------------------------------------------------------- emit SKILL
ORDER = ['inv', 'nand2', 'nand3', 'tg', 'precharge_unit', 'sense_amp', 'bitcell', 'and3', 'read_latch', 'write_driver',
         'row_decoder', 'column_decoder', 'rw_control', 'column_mux', 'precharge', 'bit_array', 'sram_4x6']
assert set(ORDER) == set(C) == set(S) == set(SYM), (set(C) ^ set(S), set(C) ^ set(SYM))
code = ['''procedure(chk(inst pn x y)
 let((te pos)
  te=dbFindTermByName(inst~>master pn)
  pos=dbTransformPoint(centerBox(car(te~>pins)~>fig~>bBox) inst~>transform)
  when(abs(car(pos)-x)>1e-4 || abs(cadr(pos)-y)>1e-4
   printf("PINMISMATCH %s %s %s %L expected %L\\n" inst~>cellView~>cellName inst~>name pn pos list(x y)))))''']
for cell in ORDER: code += SYM[cell].code
for cell in ORDER: code += S[cell].skill()
for cell in ORDER:
    code.append(f'cv=dbOpenCellViewByType({q(LIB)} {q(cell)} "schematic" "" "a") printf("CHECK {cell} %L\\n" schCheck(cv)) dbSave(cv) dbClose(cv)')
code.append('exit()')
(ROOT / 'scripts/redraw_generated.il').write_text('\n'.join(code) + '\n')
print('generated', len(code), 'SKILL lines;', sum(len(v.labels) for v in S.values()), 'labels;', sum(len(v.stubs) for v in S.values()), 'stubs')
