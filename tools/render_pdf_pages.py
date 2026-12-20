"""Render a PDF into page PNGs and compact contact sheets for visual QA."""

from __future__ import annotations

import math
import sys
from pathlib import Path

import pypdfium2 as pdfium
from PIL import Image, ImageDraw


pdf_path = Path(sys.argv[1])
output_dir = Path(sys.argv[2])
output_dir.mkdir(parents=True, exist_ok=True)
pdf = pdfium.PdfDocument(str(pdf_path))
pages: list[Path] = []
for index in range(len(pdf)):
    image = pdf[index].render(scale=1.7).to_pil().convert("RGB")
    path = output_dir / f"page-{index + 1:02d}.png"
    image.save(path, optimize=True)
    pages.append(path)

thumb_w = 320
thumb_h = 452
cols = 3
per_sheet = 9
for sheet_index in range(math.ceil(len(pages) / per_sheet)):
    selected = pages[sheet_index * per_sheet : (sheet_index + 1) * per_sheet]
    rows = math.ceil(len(selected) / cols)
    sheet = Image.new("RGB", (cols * (thumb_w + 24) + 24, rows * (thumb_h + 44) + 20), "white")
    draw = ImageDraw.Draw(sheet)
    for i, path in enumerate(selected):
        image = Image.open(path).convert("RGB")
        image.thumbnail((thumb_w, thumb_h))
        x = 24 + (i % cols) * (thumb_w + 24)
        y = 35 + (i // cols) * (thumb_h + 44)
        sheet.paste(image, (x, y))
        draw.text((x, 12 + (i // cols) * (thumb_h + 44)), path.stem, fill="black")
    sheet.save(output_dir / f"contact-{sheet_index + 1}.jpg", quality=88)

print(f"Rendered {len(pages)} pages to {output_dir}")
