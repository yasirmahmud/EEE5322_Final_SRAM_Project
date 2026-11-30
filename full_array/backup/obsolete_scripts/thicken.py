#!/apps/anaconda/bin/python
"""Thicken wires/symbol strokes of a black-on-white schematic export; text stays crisp."""
import sys
import numpy as np
from PIL import Image
from scipy import ndimage as ndi
def thicken(src, dst, L=36, grow=3):
    a = np.array(Image.open(src).convert('L'))
    ink = a < 128
    lines = ndi.binary_opening(ink, structure=np.ones((1, L))) | ndi.binary_opening(ink, structure=np.ones((L, 1)))
    lines = ndi.binary_dilation(lines, structure=np.ones((3, 3)), iterations=grow)
    out = np.where(ink | lines, 0, 255).astype(np.uint8)
    # crop to content with a small margin
    ys, xs = np.where(out < 128); m = 20
    out = out[max(ys.min() - m, 0):ys.max() + m, max(xs.min() - m, 0):xs.max() + m]
    Image.fromarray(out).save(dst)
if __name__ == '__main__':
    for s in sys.argv[1:]: thicken(s, s)
