import sys
from pathlib import Path

from PIL import Image, ImageOps


directory = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(r"D:\BTP_Project\work_report\pdf-render")
files = sorted(directory.glob("page-*.png"))

per_sheet = 6
for start in range(0, len(files), per_sheet):
    images = [Image.open(path).convert("RGB") for path in files[start : start + per_sheet]]
    thumbs = [ImageOps.contain(image, (340, 460)) for image in images]
    sheet = Image.new("RGB", (1050, 950), "#999999")
    for index, thumb in enumerate(thumbs):
        x = 10 + (index % 3) * 345
        y = 10 + (index // 3) * 470
        sheet.paste(thumb, (x, y))
    sheet.save(directory / f"contact-{start // per_sheet + 1}.png")
