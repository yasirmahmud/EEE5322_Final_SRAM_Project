#!/apps/anaconda/bin/python
"""Add slide-style annotations (access windows, operation titles, selected address) to the ViVA example plot."""
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFont
ROOT = Path(__file__).resolve().parents[1]
src = ROOT / 'results/viva/example_timing.png'; dst = ROOT / 'results/viva/example_timing_annotated.png'
im = Image.open(src).convert('RGB'); a = np.asarray(im).astype(int); H, W = a.shape[:2]
# Plot area of the 2000-px-wide ViVA export: 0 ns at x = 259 px, 250 ns at x = 1968 px
# (checked against the ViVA marker at 70.05 ns, x = 738 px).
k, b = (1968 - 259) / 250, 259
px = lambda t: k * t + b
F = lambda s: ImageFont.truetype('/usr/share/fonts/dejavu/DejaVuSans-Bold.ttf', s)
top = Image.new('RGB', (W, 120), 'black'); im2 = Image.new('RGB', (W, H + 120), 'black'); im2.paste(top, (0, 0)); im2.paste(im, (0, 120))
d = ImageDraw.Draw(im2)
purple = (190, 80, 255)
for t0, title in [(70, 'Write 1 to Q[1,2]'), (120, 'Read 1 from Q[1,2]'), (170, 'Write 0 to Q[1,2]'), (220, 'Read 0 from Q[1,2]')]:
    x0, x1 = px(t0 - 1), px(t0 + 20.5)
    d.rectangle([x0, 165, x1, H + 120 - 70], outline=purple, width=6)
    d.text(((x0 + x1) / 2, 60), title, fill='white', font=F(27), anchor='mm')
d.text((px(20), 60), 'Read address 0', fill=(170, 170, 170), font=F(26), anchor='mm')
# strip rows: 9 equal strips between header and axis
y0, y1 = 120 + 55, 120 + H - 60; sh = (y1 - y0) / 9
def note(strip, t, text, color='white'):
    d.text((px(t), y0 + sh * (strip + 0.5)), text, fill=color, font=F(23), anchor='mm', stroke_width=4, stroke_fill='black')
note(2, 30, 'write disabled'); note(2, 155, 'write enabled'); note(3, 30, 'read enabled'); note(3, 155, 'read disabled')
note(3, 105, 'read enabled')
note(5, 105, 'row 1 (01)', (255, 230, 120)); note(6, 105, 'col 2 (010)', (255, 230, 120))
note(7, 30, 'select the bit', (255, 230, 120)); note(8, 155, 'read output', (255, 230, 120))
im2.save(dst); print('saved', dst, im2.size)
