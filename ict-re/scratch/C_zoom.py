"""Scratch: magnify a region of a shot so small text can be inspected.
    python3 ict-re/scratch/C_zoom.py in.png x0 y0 x1 y1 scale out.png
"""
import sys
from PIL import Image
src, x0, y0, x1, y1, scale, out = sys.argv[1], *map(int, sys.argv[2:6]), int(sys.argv[6]), sys.argv[7]
im = Image.open(src).crop((x0, y0, x1, y1))
im = im.resize((im.width * scale, im.height * scale), Image.NEAREST)
im.save(out)
