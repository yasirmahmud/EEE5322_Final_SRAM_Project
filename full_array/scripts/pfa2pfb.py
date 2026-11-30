#!/apps/anaconda/bin/python
"""Convert URW Type-1 PFA fonts to PFB so reportlab can embed them in the PDF."""
import struct, re, sys, binascii, shutil
from pathlib import Path
src = Path('/usr/share/fonts/urw-base35'); dst = Path(__file__).resolve().parents[1] / 'fonts'
for name in ['NimbusRoman-Regular', 'NimbusRoman-Bold', 'NimbusRoman-Italic', 'NimbusRoman-BoldItalic', 'StandardSymbolsPS']:
    data = (src / f'{name}.t1').read_bytes()
    i = data.index(b'eexec') + len(b'eexec')
    if data[i:i + 2] == b'\r\n': i += 2
    elif data[i:i + 1] in (b'\r', b'\n'): i += 1
    clear = data[:i]
    rest = data[i:]
    j = rest.rindex(b'0' * 64); j = rest.rindex(b'cleartomark')
    k = j
    while rest[k - 1:k] in (b'0', b'\r', b'\n'): k -= 1
    binary = rest[:k]; j = k
    trailer = rest[j:]
    seg = lambda t, b: b'\x80' + bytes([t]) + struct.pack('<I', len(b)) + b
    (dst / f'{name}.pfb').write_bytes(seg(1, clear) + seg(2, binary) + seg(1, trailer) + b'\x80\x03')
    shutil.copy(src / f'{name}.afm', dst / f'{name}.afm')
print('ok', sorted(p.name for p in dst.iterdir()))
