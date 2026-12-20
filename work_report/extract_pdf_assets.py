from pathlib import Path

import fitz


source = Path(r"D:\BTP_Project\work_report\BTP_Report.pdf")
output = Path(r"D:\BTP_Project\work_report\extracted-images")
output.mkdir(parents=True, exist_ok=True)

document = fitz.open(source)
for page_number, page in enumerate(document, 1):
    for image_number, image in enumerate(page.get_images(full=True), 1):
        xref = image[0]
        data = document.extract_image(xref)
        path = output / f"page-{page_number:02d}-image-{image_number:02d}.{data['ext']}"
        path.write_bytes(data["image"])
        print(page_number, image_number, image[2], image[3], path.name)
