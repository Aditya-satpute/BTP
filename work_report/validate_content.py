from collections import Counter
import re

import pdfplumber
from docx import Document


def tokens(text):
    return re.findall(r"[A-Za-z0-9]+(?:\.[0-9]+)?", text.lower())


with pdfplumber.open(r"D:\BTP_Project\work_report\BTP_Report.pdf") as pdf:
    pdf_text = "\n".join(page.extract_text() or "" for page in pdf.pages)

doc = Document(r"D:\BTP_Project\Final_BTP_Report.docx")
doc_text = "\n".join(paragraph.text for paragraph in doc.paragraphs)
doc_text += "\n" + "\n".join(
    cell.text for table in doc.tables for row in table.rows for cell in row.cells
)

pdf_counts = Counter(tokens(pdf_text))
doc_counts = Counter(tokens(doc_text))

missing = pdf_counts - doc_counts
extra = doc_counts - pdf_counts
print("pdf_tokens", sum(pdf_counts.values()))
print("doc_tokens", sum(doc_counts.values()))
print("missing", missing.most_common(30))
print("extra", extra.most_common(30))
