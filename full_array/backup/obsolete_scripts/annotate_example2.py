#!/apps/anaconda/bin/python
"""Slide-style annotations on the ViVA example-timing plot (bit Q12, neighbour Q11)."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
src = ROOT / 'results/viva2/example.png'; dst = ROOT / 'results/viva2/example_annotated.png'
im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(int); H, W = a.shape[:2]
r, g, b = a[..., 0], a[..., 1], a[..., 2]
gray = (abs(r - g) < 12) & (abs(g - b) < 12) & (r > 110)
s = gray[int(H * .1):int(H * .9)].sum(0)
cols = sorted(int(i) for i in np.argsort(s)[::-1][:12] if s[i] > 0.5 * s.max() * 0.7 and i > W * .3)
xs = []
for c in cols:
    if not xs or c - xs[-1][-1] > 5: xs.append([c])
    else: xs[-1].append(c)
xs = [np.mean(x) for x in xs][:4]; assert len(xs) == 4, xs
k, b0 = np.polyfit([70.05, 120.05, 170.05, 220.05], xs, 1); px = lambda t: k * t + b0
F = lambda sz: ImageFont.truetype('/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf', sz)
top = 130
out = Image.new('RGB', (W, H + top), 'black'); out.paste(im, (0, top)); d = ImageDraw.Draw(out)
purple = (200, 90, 255)
for t0, title, val in [(70, 'Write 1 to Q12', 't1'), (120, 'Read 1 from Q12', 't2'), (170, 'Write 0 to Q12', 't3'), (220, 'Read 0 from Q12', 't4')]:
    x0, x1 = px(t0 - 1), px(t0 + 21)
    d.rectangle([x0, top + 80, x1, top + 2335], outline=purple, width=6)
    d.text(((x0 + x1) / 2, 45), title, fill='white', font=F(27), anchor='mm')
d.text((px(30), 45), 'Read address 0', fill=(180, 180, 180), font=F(25), anchor='mm')
y0, y1 = top + 85, top + 2330; sh = (y1 - y0) / 8
def note(strip, t, text, color=(255, 235, 120)):
    d.text((px(t), y0 + sh * (strip + 0.55)), text, fill=color, font=F(24), anchor='mm', stroke_width=4, stroke_fill='black')
note(1, 160, 'WR / RD never both high', 'white')
note(3, 160, 'select the bit: R1R0 = 01, C2C1C0 = 010')
note(4, 95, 'write', 'white'); note(4, 145, 'read', 'white')
note(5, 145, 'Q12 written 1, then 0')
note(6, 95, 'neighbor Q11 undisturbed (< 0.13 V)')
note(7, 85, 'read output DOUT')
out.save(dst); print('saved', dst, out.size)
