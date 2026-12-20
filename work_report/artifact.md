# Template execution contract

## Reference

- Retained reference: `D:\BTP_Project\work_report\Report_template.docx`
- SHA-256: `22190424B9495C7F56AB8BF49BF2BFD330926DCF9B6FB0FDFCD45F4D2233C1C0`
- Render: `D:\BTP_Project\work_report\template-render\Report_template.pdf` and the 18 `page-*.png` files in that directory.
- Evidence: `D:\BTP_Project\work_report\evidence\template-style-evidence.json`; section, style, image, and content audits captured during this task.
- Page count: 18. Section count: 2 in the source; only the final A4 page-system section is needed for the PDF report content.

## Page system

- A4 portrait, 8.26 x 11.69 in.
- Margins: 1.00 in on all sides.
- Header/footer distances and first-page behavior remain sourced from the retained reference. The report body has no running header.
- Page numbers are bottom-centered Arabic numerals, matching the chapter pages in the reference.
- Each chapter starts on a new page.

## Typography and paragraph rhythm

- Main body: Times New Roman, 12 pt, justified, 1.5-line spacing, zero points before and after.
- First-line indent: 0.5 in for ordinary new paragraphs; omit it for the first paragraph after a heading and for list items, captions, and table text.
- Chapter label: Book Antiqua, 22 pt, bold, left aligned.
- Chapter name: Book Antiqua, 18 pt, bold, left aligned, with the source's horizontal rule below.
- Section heading: Times New Roman, 16 pt, bold.
- Subsection heading: Times New Roman, 14 pt, bold. The reference says not to create deeper than the displayed subsection level; the source PDF's numbered 2.4.x headings are retained as supplied and styled at this level.
- Tool labels and timeline labels: Times New Roman, 12 pt, bold for the label span only.
- Captions: Times New Roman, 10 pt, centered, single-spaced.
- References: Times New Roman, 12 pt, hanging indent, 1.5-line spacing.

## Lists, tables, and figures

- Numbered and bulleted lists use 0.25 in hanging indents and the body font.
- Tables are centered within the text width. Table captions appear above the table. Use the reference's simple grid, centered header row, and legible 10-11 pt Times New Roman text.
- Figures are inline and centered. Figure captions appear immediately below, centered and single-spaced.

## Content flow and slot map

- The PDF begins at Chapter 1 and contains no front matter. Do not invent or copy template placeholders for cover, certificate, declaration, dedication, acknowledgements, abstract, contents, lists, or nomenclature.
- Replace the template's instructional body with the PDF's ordered report content only: Chapter 1, sections 1.1-1.5; Chapter 2, sections 2.1-2.7; Table 2.1; Figure 2.1; and References.
- Preserve all source wording, numerical values, citations, list order, table values, figure image, and caption.
- Remove all template instructional prose and sample references. No unsupported slots remain.

## Package preservation and fidelity gates

- The original reference stays unchanged and is never overwritten.
- Build from a working copy so the template's styles, theme, and page geometry remain the design source.
- Replacing the entire instructional body is intentional. Preserve the template's styles/theme/settings; omit unused source drawings and sample content.
- Final checks: A4 geometry, 1 in margins, specified fonts/sizes, 1.5 body spacing, justified body text, chapter page breaks, table/figure placement, bottom-centered page numbers, no clipping/overlap, and complete content coverage against all 12 PDF pages.
