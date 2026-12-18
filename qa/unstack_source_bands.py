"""Rearrange two separated native-alpha bands into a single horizontal strip."""
import argparse
from pathlib import Path
from PIL import Image

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("source", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()

with Image.open(args.source) as encoded:
    source = encoded.convert("RGBA")
width, height = source.size
alpha = source.getchannel("A")
near_midpoint = range(round(height * 0.38), round(height * 0.62))
rows = ((alpha.crop((0, y, width, y + 1)).getextrema()[1], y) for y in near_midpoint)
peak, split = min(rows, key=lambda row: (row[0], abs(row[1] - height / 2)))
if peak > 8:
    raise SystemExit("The source has no clean alpha gutter between its two bands.")

upper = source.crop((0, 0, width, split))
lower = source.crop((0, split, width, height))
strip = Image.new("RGBA", (width * 2, max(upper.height, lower.height)))
strip.paste(upper, (0, 0))
strip.paste(lower, (width, 0))
args.output.parent.mkdir(parents=True, exist_ok=True)
strip.save(args.output)
