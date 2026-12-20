from copy import deepcopy
from pathlib import Path
from shutil import copy2

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import (
    WD_ALIGN_PARAGRAPH,
    WD_BREAK,
    WD_LINE_SPACING,
    WD_TAB_ALIGNMENT,
    WD_TAB_LEADER,
)
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from zipfile import ZipFile


ROOT = Path(r"D:\BTP_Project")
TEMPLATE = ROOT / "work_report" / "Report_template.docx"
FIGURE = ROOT / "work_report" / "extracted-images" / "figure-2-1.png"
LOGO = ROOT / "work_report" / "extracted-images" / "iitp-logo.png"
OUTPUT = ROOT / "Final_BTP_Report_with_Front_Matter.docx"


def set_run_font(run, name="Times New Roman", size=12, bold=None, italic=None):
    run.font.name = name
    run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold
    if italic is not None:
        run.italic = italic
    run.font.color.rgb = RGBColor(0, 0, 0)
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), name)


def configure_style(style, font, size, bold=False, italic=False):
    style.font.name = font
    style.font.size = Pt(size)
    style.font.bold = bold
    style.font.italic = italic
    style.font.color.rgb = RGBColor(0, 0, 0)
    style.element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), font)


def ensure_style(doc, name, font, size, bold=False, italic=False):
    try:
        style = doc.styles[name]
    except KeyError:
        style = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    configure_style(style, font, size, bold, italic)
    return style


def clear_document_body(doc):
    body = doc._element.body
    section_properties = body.sectPr
    for child in list(body):
        if child is not section_properties:
            body.remove(child)


def add_page_number(paragraph):
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    run = paragraph.add_run()
    begin = OxmlElement("w:fldChar")
    begin.set(qn("w:fldCharType"), "begin")
    instruction = OxmlElement("w:instrText")
    instruction.set(qn("xml:space"), "preserve")
    instruction.text = " PAGE "
    separate = OxmlElement("w:fldChar")
    separate.set(qn("w:fldCharType"), "separate")
    display = OxmlElement("w:t")
    display.text = "1"
    end = OxmlElement("w:fldChar")
    end.set(qn("w:fldCharType"), "end")
    run._r.extend([begin, instruction, separate, display, end])
    set_run_font(run, size=10)


def set_page_number_format(section, number_format, start=1):
    section_properties = section._sectPr
    page_number_type = section_properties.find(qn("w:pgNumType"))
    if page_number_type is None:
        page_number_type = OxmlElement("w:pgNumType")
        section_properties.append(page_number_type)
    page_number_type.set(qn("w:fmt"), number_format)
    page_number_type.set(qn("w:start"), str(start))


def configure_section(section):
    section.page_width = Inches(8.2677)
    section.page_height = Inches(11.6929)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.5)
    section.footer_distance = Inches(0.5)


def clear_story(story):
    for paragraph in story.paragraphs:
        paragraph.clear()


def add_bottom_border(paragraph):
    p_pr = paragraph._p.get_or_add_pPr()
    borders = p_pr.find(qn("w:pBdr"))
    if borders is None:
        borders = OxmlElement("w:pBdr")
        p_pr.append(borders)
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:space"), "4")
    bottom.set(qn("w:color"), "808080")
    borders.append(bottom)


def set_cell_margins(cell, top=70, start=80, bottom=70, end=80):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for margin, value in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{margin}"))
        if node is None:
            node = OxmlElement(f"w:{margin}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(value))
        node.set(qn("w:type"), "dxa")


copy2(TEMPLATE, OUTPUT)
doc = Document(OUTPUT)
clear_document_body(doc)

section = doc.sections[-1]
configure_section(section)
section.different_first_page_header_footer = False
section.header.is_linked_to_previous = False
section.footer.is_linked_to_previous = False
clear_story(section.header)
clear_story(section.footer)

with ZipFile(TEMPLATE) as archive:
    LOGO.write_bytes(archive.read("word/media/image1.png"))

normal = doc.styles["Normal"]
configure_style(normal, "Times New Roman", 12)
normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
normal.paragraph_format.space_before = Pt(0)
normal.paragraph_format.space_after = Pt(0)

body_style = ensure_style(doc, "Report Body", "Times New Roman", 12)
body_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
body_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
body_style.paragraph_format.space_before = Pt(0)
body_style.paragraph_format.space_after = Pt(0)

chapter_label_style = ensure_style(doc, "Report Chapter Label", "Book Antiqua", 22, bold=True)
chapter_label_style.paragraph_format.space_after = Pt(8)
chapter_label_style.paragraph_format.keep_with_next = True

chapter_title_style = ensure_style(doc, "Report Chapter Title", "Book Antiqua", 18, bold=True)
chapter_title_style.paragraph_format.space_after = Pt(12)
chapter_title_style.paragraph_format.keep_with_next = True

section_style = ensure_style(doc, "Report Section", "Times New Roman", 16, bold=True)
section_style.paragraph_format.space_before = Pt(12)
section_style.paragraph_format.space_after = Pt(6)
section_style.paragraph_format.keep_with_next = True

subsection_style = ensure_style(doc, "Report Subsection", "Times New Roman", 14, bold=True)
subsection_style.paragraph_format.space_before = Pt(10)
subsection_style.paragraph_format.space_after = Pt(5)
subsection_style.paragraph_format.keep_with_next = True

item_title_style = ensure_style(doc, "Report Item Title", "Times New Roman", 12, bold=True)
item_title_style.paragraph_format.space_before = Pt(8)
item_title_style.paragraph_format.space_after = Pt(0)
item_title_style.paragraph_format.keep_with_next = True

caption_style = ensure_style(doc, "Report Caption", "Times New Roman", 10)
caption_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
caption_style.paragraph_format.line_spacing = 1.0
caption_style.paragraph_format.space_before = Pt(3)
caption_style.paragraph_format.space_after = Pt(6)
caption_style.paragraph_format.keep_with_previous = True

reference_style = ensure_style(doc, "Report Reference", "Times New Roman", 12)
reference_style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
reference_style.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
reference_style.paragraph_format.left_indent = Inches(0.35)
reference_style.paragraph_format.first_line_indent = Inches(-0.35)


def paragraph(text, indent=True, style="Report Body"):
    p = doc.add_paragraph(style=style)
    p.paragraph_format.first_line_indent = Inches(0.5) if indent else Inches(0)
    p.paragraph_format.keep_together = False
    run = p.add_run(text)
    set_run_font(run)
    return p


def labeled_paragraph(label, text, indent=False):
    p = doc.add_paragraph(style="Report Body")
    p.paragraph_format.first_line_indent = Inches(0.5) if indent else Inches(0)
    r1 = p.add_run(label)
    set_run_font(r1, bold=True)
    r2 = p.add_run(text)
    set_run_font(r2)
    return p


def heading(text, level):
    style = "Report Section" if level == 1 else "Report Subsection"
    return doc.add_paragraph(text, style=style)


def chapter(number, title, first=False):
    if not first:
        doc.add_page_break()
    p1 = doc.add_paragraph(f"Chapter {number}", style="Report Chapter Label")
    p2 = doc.add_paragraph(title, style="Report Chapter Title")
    add_bottom_border(p2)
    return p1, p2


def numbered_item(number, text):
    p = doc.add_paragraph(style="Report Body")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.keep_together = True
    r = p.add_run(f"{number}. {text}")
    set_run_font(r)
    return p


def bullet_item(text):
    p = doc.add_paragraph(style="Report Body")
    p.paragraph_format.left_indent = Inches(0.5)
    p.paragraph_format.first_line_indent = Inches(-0.25)
    p.paragraph_format.keep_together = True
    r = p.add_run(f"• {text}")
    set_run_font(r)
    return p


def front_paragraph(text="", align=WD_ALIGN_PARAGRAPH.LEFT, size=12, bold=False, italic=False):
    p = doc.add_paragraph()
    p.alignment = align
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(0)
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    r = p.add_run(text)
    set_run_font(r, size=size, bold=bold, italic=italic)
    return p


def front_heading(text):
    p = front_paragraph(text, WD_ALIGN_PARAGRAPH.CENTER, 16, bold=True)
    p.paragraph_format.space_after = Pt(18)
    for run in p.runs:
        run.underline = True
    return p


def spacer(lines=1):
    for _ in range(lines):
        doc.add_paragraph()


def toc_entry(text, page, level=0, bold=False):
    p = doc.add_paragraph()
    p.paragraph_format.left_indent = Inches(0.25 * level)
    p.paragraph_format.right_indent = Inches(0)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    p.paragraph_format.tab_stops.add_tab_stop(
        Inches(6.2), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS
    )
    r = p.add_run(f"{text}\t{page}")
    set_run_font(r, size=10, bold=bold)
    return p


REPORT_TITLE = "Automated Analysis of Vapour-Plug and Liquid-Slug Dynamics in Pulsating Heat Pipes"

# Cover page: the supplied template's first-page layout, intentionally unnumbered.
cover_title = front_paragraph(REPORT_TITLE, WD_ALIGN_PARAGRAPH.CENTER, 18, bold=True)
cover_title.paragraph_format.space_before = Pt(6)
cover_title.paragraph_format.space_after = Pt(20)
front_paragraph("B.Tech Project Report submitted", WD_ALIGN_PARAGRAPH.CENTER, 11, italic=True)
front_paragraph("in partial fulfillment of the requirements", WD_ALIGN_PARAGRAPH.CENTER, 11)
front_paragraph("for the degree of", WD_ALIGN_PARAGRAPH.CENTER, 11)
spacer(1)
front_paragraph("Bachelor of Technology", WD_ALIGN_PARAGRAPH.CENTER, 14, bold=True)
front_paragraph("in", WD_ALIGN_PARAGRAPH.CENTER, 11)
front_paragraph("Mechanical Engineering", WD_ALIGN_PARAGRAPH.CENTER, 14, bold=True)
spacer(1)
front_paragraph("by", WD_ALIGN_PARAGRAPH.CENTER, 11)
front_paragraph("Name of the student(s)", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True)
front_paragraph("____________________________", WD_ALIGN_PARAGRAPH.CENTER, 12)
front_paragraph("under the guidance of", WD_ALIGN_PARAGRAPH.CENTER, 11)
front_paragraph("Name of the supervisor", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True)
front_paragraph("____________________________", WD_ALIGN_PARAGRAPH.CENTER, 12)
logo_p = doc.add_paragraph()
logo_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
logo_p.paragraph_format.space_before = Pt(8)
logo_p.paragraph_format.space_after = Pt(6)
logo_p.add_run().add_picture(str(LOGO), width=Inches(1.15))
front_paragraph("DEPARTMENT OF MECHANICAL ENGINEERING", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True)
front_paragraph("INDIAN INSTITUTE OF TECHNOLOGY PATNA", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True)
front_paragraph("December, 2026", WD_ALIGN_PARAGRAPH.CENTER, 11)

# Roman-numbered front matter, pages i-ix.
front_section = doc.add_section(WD_SECTION.NEW_PAGE)
configure_section(front_section)
front_section.header.is_linked_to_previous = False
front_section.footer.is_linked_to_previous = False
clear_story(front_section.header)
clear_story(front_section.footer)
set_page_number_format(front_section, "lowerRoman", 1)
add_page_number(front_section.footer.paragraphs[0])

front_heading("Certificate")
certificate = (
    f'This is to certify that the work contained in this thesis titled “{REPORT_TITLE}” '
    "is a bonafide research work of Name of the Student(s), carried out in the Department "
    "of Mechanical Engineering, Indian Institute of Technology Patna, under my supervision "
    "and that it has not been submitted elsewhere for a degree."
)
p = front_paragraph(certificate, WD_ALIGN_PARAGRAPH.JUSTIFY, 12, italic=True)
p.paragraph_format.first_line_indent = Inches(0.5)
spacer(5)
front_paragraph("Supervisor", WD_ALIGN_PARAGRAPH.RIGHT, 12)
spacer(2)
front_paragraph("Date", WD_ALIGN_PARAGRAPH.LEFT, 12)
front_paragraph("Place", WD_ALIGN_PARAGRAPH.LEFT, 12)

doc.add_page_break()
front_heading("Declaration")
front_paragraph("Name of the Student(s): ______________________________________________", size=12)
spacer(1)
front_paragraph("Signature of the Student(s): __________________________________________", size=12)
spacer(1)
front_paragraph(f"B.Tech. Project Title: {REPORT_TITLE}", size=12)
spacer(1)
front_paragraph("This is to certify that Mr/Ms _________________________________________", size=12)
for number, item in enumerate(
    (
        "has/have sincerely worked on their project,",
        "has/have contacted me regularly to update on the progress of the assigned project,",
        "has/have received my comments on the preliminary version of the report and presentation and will address those prior to final submission/presentation,",
        "may be allowed to present/defend the project before the department.",
    ),
    1,
):
    p = front_paragraph(f"{number}.  {item}", size=11)
    p.paragraph_format.left_indent = Inches(0.35)
    p.paragraph_format.first_line_indent = Inches(-0.2)
spacer(1)
front_paragraph("Remarks (if any):", size=12)
spacer(2)
front_paragraph(
    "Name of the Project Guide(s)                         Signature of the Project Guide(s)",
    size=11,
)
spacer(2)
front_paragraph("Date", size=12)

doc.add_page_break()
spacer(12)
front_paragraph("Dedicated to", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True, italic=True)
front_paragraph("ABC", WD_ALIGN_PARAGRAPH.CENTER, 12, bold=True, italic=True)

doc.add_page_break()
front_heading("Acknowledgements")
front_paragraph(
    "Express your acknowledgements to all those people whom you want to thank.",
    WD_ALIGN_PARAGRAPH.JUSTIFY,
    12,
)
front_paragraph(
    "If facilities of laboratories of the Department of Mechanical Engineering or other departments, financial aid by external agencies, or equipment procured under such funding have been used for this work, they should be acknowledged.",
    WD_ALIGN_PARAGRAPH.JUSTIFY,
    12,
)
spacer(8)
front_paragraph("NAME OF THE STUDENT(S)", WD_ALIGN_PARAGRAPH.RIGHT, 12, bold=True)

doc.add_page_break()
front_heading("Abstract")
abstract_text = (
    "This report presents the development of an automated computer-vision and machine-learning "
    "framework for quantitatively characterizing vapour-plug and liquid-slug dynamics in pulsating "
    "heat pipes from flow-visualization videos. The implemented baseline localizes the tube, excludes "
    "clamps and hidden regions, constructs a time-tube intensity map, applies persistence filtering, "
    "extracts individual vapour plugs, calculates size and shape metrics, and tracks plug motion across "
    "frames. The workflow processes all frames in the supplied videos and produces frame-wise metrics, "
    "representative annotations, processing figures, and dashboard-ready outputs. A future deep-learning "
    "stage is proposed after expert-corrected masks and a larger experimental dataset become available."
)
p = front_paragraph(abstract_text, WD_ALIGN_PARAGRAPH.JUSTIFY, 12)
p.paragraph_format.first_line_indent = Inches(0.5)
spacer(7)
p = doc.add_paragraph()
p.paragraph_format.line_spacing = 1.0
r = p.add_run("Key words: ")
set_run_font(r, size=11, bold=True, italic=True)
r = p.add_run(
    "Pulsating heat pipe; Flow visualization; Vapour plug; Liquid slug; Computer vision; Machine learning."
)
set_run_font(r, size=11)

doc.add_page_break()
front_heading("Contents")
toc_entry("List of Figures", "vii")
toc_entry("List of Tables", "viii")
toc_entry("Nomenclature", "ix")
toc_entry("1  Introduction", "1", bold=True)
toc_entry("1.1  Introduction", "1", level=1)
toc_entry("1.2  Literature Review", "1", level=1)
toc_entry("1.3  Research Gap", "3", level=1)
toc_entry("1.4  Objectives", "3", level=1)
toc_entry("1.4.1  Main Objective", "3", level=2)
toc_entry("1.4.2  Specific Objectives", "3", level=2)
toc_entry("1.5  Proposed Timeline", "3", level=1)
toc_entry("2  Procedure Followed for Bubble Detection", "5", bold=True)
toc_entry("2.1  Introduction", "5", level=1)
toc_entry("2.2  Input Video Data", "5", level=1)
toc_entry("2.3  Tools and Technologies", "5", level=1)
toc_entry("2.4  Detailed Processing Procedure", "7", level=1)
toc_entry("2.5  Output Files", "9", level=1)
toc_entry("2.6  Preparation of Training Data", "10", level=1)
toc_entry("2.7  Proposed Deep-Learning Stage", "10", level=1)
toc_entry("References", "11", bold=True)

doc.add_page_break()
front_heading("List of Figures")
toc_entry(
    "Figure 2.1  Tube centreline and excluded clamp regions",
    "8",
)

doc.add_page_break()
front_heading("List of Tables")
toc_entry("Table 2.1  Properties of the initial sample videos", "5")

doc.add_page_break()
front_heading("Nomenclature")
front_paragraph("Acronyms", size=14, bold=True)
for acronym, meaning in (
    ("PHP", "Pulsating Heat Pipe"),
    ("ROI", "Region of Interest"),
    ("MP4", "MPEG-4 video file format"),
    ("CSV", "Comma-Separated Values"),
    ("JPEG", "Joint Photographic Experts Group image format"),
    ("SAM", "Segment Anything Model"),
    ("YOLO", "You Only Look Once"),
):
    p = doc.add_paragraph()
    p.paragraph_format.tab_stops.add_tab_stop(Inches(1.1), WD_TAB_ALIGNMENT.LEFT)
    p.paragraph_format.space_before = Pt(0)
    p.paragraph_format.space_after = Pt(4)
    r = p.add_run(f"{acronym}\t{meaning}")
    set_run_font(r, size=12)

# Arabic-numbered report body starts at 1.
body_section = doc.add_section(WD_SECTION.NEW_PAGE)
configure_section(body_section)
body_section.header.is_linked_to_previous = False
body_section.footer.is_linked_to_previous = False
clear_story(body_section.header)
clear_story(body_section.footer)
set_page_number_format(body_section, "decimal", 1)
add_page_number(body_section.footer.paragraphs[0])

chapter(1, "Introduction", first=True)
heading("1.1 Introduction", 1)
paragraph("A pulsating heat pipe (PHP) is a passive two-phase heat-transfer device in which heat is transported through repeated evaporation, condensation and motion of a working fluid inside a capillary tube.", indent=False)
paragraph("During operation, the working fluid is distributed as liquid slugs and vapour plugs. Heating in the evaporator produces vapour generation and pressure fluctuations, while cooling in the condenser causes condensation and vapour-plug collapse. These coupled processes produce oscillatory or circulating movement of the two phases.")
paragraph("PHP behaviour is influenced by filling ratio, heat input, inclination angle, working fluid, initial pressure and channel geometry. Small changes in these parameters can alter start-up time, plug velocity, flow direction, phase distribution and thermal resistance. Flow visualization is consequently required because temperature measurements alone cannot completely describe the internal dynamics.")
paragraph("Conventional visualization videos are commonly examined manually to identify vapour-plug formation, growth, movement, coalescence and breakup. Manual analysis is time-consuming, observer-dependent and difficult to repeat over thousands of frames. An automated computer-vision and machine-learning framework is therefore being developed to convert experimental videos into quantitative time-series measurements.")
paragraph("The two short videos initially available are sufficient for demonstrating the processing pipeline but not for training a publication-ready deep-learning model. A tube-constrained classical computer-vision baseline has therefore been implemented first. Expert-corrected masks and a trained instance-segmentation model will be introduced after the larger experimental dataset becomes available.")

heading("1.2 Literature Review", 1)
paragraph("Anand Kumar's project report [1] has been adopted as the main reference for the present work. Flow visualization and thermal-performance evaluation were performed using a single-loop borosilicate-glass pulsating heat pipe with a hybrid spiral-straight wire insert. The spiral portion was placed in the evaporator to increase working-fluid interaction with the heated surface, while the straight portion was intended to provide stability and reduce undesirable wire-wall contact.", indent=False)
paragraph("The experiments in [1] included filling ratios of 30%, 50% and 70%, inclination angles of 30 degrees, 45 degrees and 90 degrees, and heat inputs from approximately 10 W to 100 W. Formation and oscillatory movement of liquid slugs and vapour plugs were observed. A 30% filling ratio provided insufficient liquid and increased the possibility of unstable oscillations and dry-out. At 70%, additional liquid delayed start-up. A 50% filling ratio produced a more balanced phase distribution and comparatively stable circulation. Vertical operation generally produced earlier start-up and lower thermal resistance because gravity and buoyancy assisted the motion.")
paragraph("Shukla et al. [2] investigated an asymmetric dual-loop PHP made from borosilicate glass. An alternating internal-diameter arrangement of 2.5 mm and 1.8 mm was compared with a uniform-diameter configuration. Start-up was observed to occur through bubble nucleation followed by rapid expansion or through expansion of an existing vapour plug. Initial fluid distribution influenced the start-up mechanism and pressure behaviour. Geometrical asymmetry promoted start-up at lower wall superheat and supported directional circulation at comparatively low heat loads.")
paragraph("Shukla and Kumar [3] examined initial pressure and non-condensable gases in a single-loop glass PHP using water at a 50% filling ratio. Initial pressures of 3.172, 3.741, 6.263 and 20.112 kPa were investigated. Non-condensable gases produced a subcooling effect and hindered internal fluid motion, although the adverse influence reduced as heat input increased. The lowest initial pressure produced the best equivalent thermal resistance, whereas higher initial pressures increased maximum heat-load capacity by approximately 16%.")
paragraph("Wire-induced asymmetry was studied by Shukla and Kumar [4]. A uniform 2.5 mm PHP, a dual-diameter PHP and configurations with 0.7, 1.2 and 1.7 mm copper wires were compared. The 1.2 mm wire produced a thermal resistance of 1.27 K/W at a 60% filling ratio, while the 1.7 mm wire configuration produced an early start-up time of approximately 35 s. The insert altered flow distribution, provided nucleation sites and delayed dry-out under selected conditions, although excessive blockage could increase flow resistance.")
paragraph("The supplied studies establish that PHP performance is directly related to the formation, size, shape, distribution and movement of vapour plugs and liquid slugs. Visualization was used extensively, but a reusable automated procedure for extracting frame-wise plug characteristics was not reported. The present project addresses this methodological requirement by converting visualization videos into quantitative and reproducible measurements.")

heading("1.3 Research Gap", 1)
paragraph("Although the reviewed studies successfully used flow visualization to explain PHP behaviour, their primary focus was the effect of geometry and operating conditions on thermal performance. A general automated framework for detecting, measuring and tracking individual vapour plugs throughout complete videos was not presented. Manual or experiment-specific analysis can become time-consuming and may introduce observer-dependent variation when a large video dataset is considered.", indent=False)

heading("1.4 Objectives", 1)
heading("1.4.1 Main Objective", 2)
paragraph("The main objective is to develop and validate an automated computer-vision and machine-learning framework for investigating and quantitatively characterizing vapour-plug and liquid-slug dynamics in pulsating heat pipes using experimental flow-visualization videos.", indent=False)
heading("1.4.2 Specific Objectives", 2)
numbered_item(1, "To identify the visible tube and restrict image analysis to its interior.")
numbered_item(2, "To detect compact, deformed and elongated vapour plugs while suppressing false detections caused by the background, tube walls, clamps, wires and reflections.")
numbered_item(3, "To calculate plug length, projected area, equivalent diameter, aspect ratio, circularity and phase occupancy.")
numbered_item(4, "To track vapour plugs and calculate path velocity, signed vertical velocity and direction reversals.")
numbered_item(5, "To generate interpretable graphs and representative annotated frames through a web dashboard.")

heading("1.5 Proposed Timeline", 1)
labeled_paragraph("Up to November: ", "Literature review and bubble-detection framework")
paragraph("Review the selected research papers, define the project objectives, analyse the sample videos, localize the tube, exclude clamps and background objects, and develop a stable vapour-plug detection system.", indent=False)
labeled_paragraph("Expected output: ", "Completed literature review, defined methodology, working bubble-detection framework and preliminary visualization dashboard.")
labeled_paragraph("December: ", "Bubble tracking and motion detection")
paragraph("Stabilize detections across frames, assign persistent identities to bubbles, handle temporary disappearance behind clamps, and identify upward, downward, oscillatory and stationary motion.", indent=False)
labeled_paragraph("Expected output: ", "Reliable bubble trajectories and bubble-position-versus-time plots.")
labeled_paragraph("January: ", "Velocity and oscillation-amplitude measurement")
paragraph("Calculate instantaneous and average velocity, signed vertical velocity, direction reversals, maximum displacement and oscillation amplitude. Introduce pixel-to-millimetre calibration where scale information is available.", indent=False)
labeled_paragraph("Expected output: ", "Velocity-versus-time, displacement-versus-time and oscillation-amplitude plots.")
labeled_paragraph("February: ", "Slug-plug motion characterization")
paragraph("Calculate vapour-plug length, liquid-slug length, phase occupancy, plug spacing and shape variation. Investigate oscillatory motion, directional circulation, coalescence, breakup and stagnation where reliable detection is possible.", indent=False)
labeled_paragraph("Expected output: ", "Quantitative characterization of slug-plug motion and preliminary identification of flow regimes.")
labeled_paragraph("March: ", "Validation and final integration")
paragraph("Compare automated measurements with manually verified frames, calculate detection and measurement errors, improve the tracking pipeline, compare experimental videos, and finalize the dashboard and documentation.", indent=False)
labeled_paragraph("Expected output: ", "Validated analysis framework, final graphs, comparative results, completed project report and presentation.")

chapter(2, "Procedure Followed for Bubble Detection")
heading("2.1 Introduction", 1)
paragraph("A complete video-analysis pipeline has been developed to convert raw flow-visualization videos into quantitative measurements. The tube centreline is defined, clamps and hidden regions are excluded, and intensity variation along the tube is recorded for every frame. A spatiotemporal persistence method is then used to retain coherent phase regions. Accepted vapour plugs are measured and tracked, and their characteristics are presented through a dashboard.", indent=False)

heading("2.2 Input Video Data", 1)
paragraph("The supplied videos were recorded using a fixed camera and show a transparent single-loop tube. All frames are processed during quantitative analysis. Five representative annotated frames are extracted only for presentation and must not be confused with the number of analysed frames.", indent=False)
doc.add_paragraph("Table 2.1: Properties of the initial sample videos", style="Report Caption")
table = doc.add_table(rows=3, cols=5)
table.alignment = WD_TABLE_ALIGNMENT.CENTER
table.style = "Table Grid"
widths = [Inches(1.65), Inches(1.45), Inches(1.15), Inches(0.75), Inches(0.9)]
data = [
    ["Video", "Resolution", "Frame rate", "Frames", "Duration"],
    ["Sample experiment 01", "1280 x 720 pixels", "30 frames/s", "403", "13.43 s"],
    ["Sample experiment 02", "1280 x 720 pixels", "30 frames/s", "417", "13.90 s"],
]
for row_index, row in enumerate(table.rows):
    row.cells[0].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    for column_index, cell in enumerate(row.cells):
        cell.width = widths[column_index]
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cell)
        p = cell.paragraphs[0]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(0)
        p.paragraph_format.line_spacing = 1.0
        r = p.add_run(data[row_index][column_index])
        set_run_font(r, size=10, bold=(row_index == 0))

heading("2.3 Tools and Technologies", 1)

tool_items = [
    ("1. Reading the video", "Tool: ", "OpenCV", "The first task is to read the videos and for that we use OpenCV, it reads frame rate, total frame count, video resolution and individual video frames. Both supplied videos are processed completely."),
    ("2. Tube localization", "Tool: ", "OpenCV and calibrated tube geometry", "A continuous path is defined through the left tube leg, U-bend and right tube leg. Only pixels located along this path are analysed. Everything outside the tube is ignored. This prevents background objects, wires and laboratory equipment from being detected as bubbles."),
    ("3. Clamp exclusion", "Tools: ", "SciPy peak detection and Gaussian filtering", "A temporal-median intensity signal is calculated. Then bright stationary peaks produced by clamps are detected. Tube regions hidden behind the clamps are marked as ignored. No bubble is estimated inside a completely hidden region."),
    ("4. Frame preprocessing", "Tools: ", "OpenCV and NumPy", "Every frame is converted to grayscale, processed using a median filter, and sampled along the tube centreline. This produces one intensity signal for every frame."),
    ("5. Time-tube map construction", "Tool: ", "NumPy", "The signals from all frames are combined into a two-dimensional matrix where the X-axis represents the position along the tube, the Y-axis represents elapsed video time, and colour indicates intensity change. A moving vapour plug appears as a connected structure across several frames."),
    ("6. Robust intensity-change calculation", "Tools: ", "NumPy and SciPy", "A temporal baseline is calculated at every tube position, and the difference between the current intensity and baseline is measured. Median absolute deviation normalization is applied and Gaussian filtering suppresses isolated noise. This produces a robust vapour-plug candidate score."),
    ("7. Automatic sensitivity selection", "Tool: ", "Python/NumPy optimization logic", "Several detection thresholds between 0.65 and 1.15 are tested. The selected threshold attempts to remain consistent with approximately 5-10 visible vapour plugs, avoid unrealistically high detection counts, minimize sudden count changes between frames, and preserve persistent regions. The number of bubbles is not forcibly fixed at 5-10; that range is used only as a physical sensitivity guide."),
    ("8. Persistence filtering", "Tools: ", "SciPy binary morphology and connected components", "Binary closing and opening are applied in the combined time-tube domain. A candidate is retained only if it contains at least 35 time-position pixels, remains visible for at least five frames, and covers at least four tube positions. This removes one-frame reflections and short detection flashes."),
    ("9. Vapour-plug extraction", "Tool: ", "Python and NumPy", "Continuous detected regions along the tube are extracted as individual vapour plugs. The phase definitions include: vapour plug (any compact, deformed or elongated vapour region), Liquid slug (valid tube region not occupied by a vapour plug), and ignore (background, clamps and fully hidden tube sections). An elongated vapour plug is not classified as a liquid slug."),
    ("10. Size and shape calculation", "Tools: ", "NumPy and mathematical geometry", "Each plug is approximated as a tube-confined capsule. The calculated quantities include plug length, projected area, equivalent diameter, aspect ratio, circularity, confidence, and compact or elongated morphology. In terms of interpretation, an aspect ratio near 1 indicates a compact plug while a higher aspect ratio indicates an elongated plug; circularity near 1 indicates a round or compact plug whereas lower circularity indicates an elongated or irregular plug. The present compact/elongated classification is a geometric rule, not a trained classification model."),
]

for index, (title, tool_label, tool_name, description) in enumerate(tool_items):
    doc.add_paragraph(title, style="Report Item Title")
    labeled_paragraph(tool_label, tool_name)
    paragraph(description, indent=False)
    if index == 0:
        bullet_item("Video 1: 403 frames.")
        bullet_item("Video 2: 417 frames.")
        bullet_item("Frame rate: 30 frames/s.")

heading("2.4 Detailed Processing Procedure", 1)
heading("2.4.1 Video Selection and Metadata Extraction", 2)
paragraph("The selected MP4 file is opened using OpenCV. Frame rate, frame count, image width and image height are read before processing. Elapsed time is obtained by dividing the frame index by the frame rate. These values are also used to initialize the output files and select representative frames.", indent=False)

heading("2.4.2 Definition of the Tube Region of Interest", 2)
paragraph("Analysis of the complete image initially produced false detections because reflections, clamps, wires and background objects were interpreted as bubbles. A continuous centreline is therefore defined through the left leg, U-bend and right leg. Only intensities sampled along this path are analysed, incorporating the physical condition that vapour plugs can exist only inside the tube.", indent=False)
figure_paragraph = doc.add_paragraph()
figure_paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
figure_paragraph.paragraph_format.keep_with_next = True
figure_paragraph.add_run().add_picture(str(FIGURE), width=Inches(6.25))
doc.add_paragraph("Figure 2.1: Tube centreline and excluded clamp regions. The teal line represents the analysed tube path, while the red sections represent occluded regions excluded from measurement.", style="Report Caption")

heading("2.4.3 Identification of Clamps and Occluded Regions", 2)
paragraph("The clamps produce stationary high-intensity regions. A temporal-median signal is calculated and smoothed along each straight tube leg. Prominent peaks are detected, and approximately 22 centreline pixels on either side of every clamp are marked invalid. No phase boundary is estimated inside a fully hidden region.", indent=False)

heading("2.4.4 Frame Pre-processing", 2)
paragraph("Every frame is converted to grayscale and filtered using a five-pixel median kernel. The filter suppresses camera noise while preserving phase boundaries. Grayscale intensity is then sampled at every point on the calibrated tube centreline.", indent=False)

heading("2.4.5 Construction of the Time-Tube Map", 2)
paragraph("The sampled intensities are assembled into a two-dimensional matrix. Each row represents a video frame, and each column represents a position along the tube. Moving vapour plugs form coherent or sloping structures, whereas brief reflections generally form isolated regions.", indent=False)

heading("2.4.6 Extraction of Individual Vapour Plugs", 2)
paragraph("Continuous active segments are extracted along the persistent mask in each frame. Every segment is treated as one vapour-plug candidate. Compact and elongated regions are both vapour plugs. Liquid slug is defined as the valid tube region outside all vapour-plug masks, while the exterior and fully hidden sections are ignored.", indent=False)

heading("2.4.7 Calculation of Plug Size and Shape", 2)
paragraph("A detected region is approximated as a tube-confined capsule. Length is measured along the curved centreline. Projected area, equivalent diameter, aspect ratio and circularity are calculated from the measured length and tube diameter. Aspect ratio close to 1 indicates a compact region, while a higher value indicates elongation. Circularity close to 1 indicates a compact region. In the baseline, an aspect ratio of at least 2.4 is assigned the elongated morphology attribute.", indent=False)

heading("2.4.8 Tracking Between Frames", 2)
paragraph("The centre of every plug is expressed as a cumulative distance along the tube. The Hungarian global-assignment algorithm associates current detections with existing tracks. An association is accepted within 75 pixels, and a track may remain unmatched for up to six frames so that brief gaps do not immediately create a new identity.", indent=False)

heading("2.4.9 Phase Occupancy", 2)
paragraph("Vapour occupancy is calculated as the fraction of the valid visible tube path occupied by accepted vapour-plug regions. Liquid-slug occupancy is one minus the vapour occupancy. This quantity describes the visible path distribution and should not be interpreted as volumetric void fraction without additional optical and geometric calibration.", indent=False)

heading("2.4.10 Representative Annotation Frames", 2)
paragraph("Accepted regions are mapped onto selected original frames. Compact vapour plugs are shown in green or teal, while elongated vapour plugs are shown in orange. Each annotation includes a track identity, morphology label and confidence value. The main dashboard continues to display the unmodified source video; five annotated stills at approximately 10%, 30%, 50%, 70% and 90% of the duration are shown below it.", indent=False)

heading("2.5 Output Files", 1)
for item in (
    "analysis.json containing the summary, frame series and individual detections.",
    "metrics.csv containing one row for every analysed video frame.",
    "Five representative annotated JPEG images.",
    "Processing figures showing tube localization, the time-tube signal and persistence filtering.",
    "An internal annotated MP4 file and a dashboard containing time-series graphs.",
):
    bullet_item(item)

heading("2.6 Preparation of Training Data", 1)
paragraph("The baseline can generate initial pseudo-labels, but these outputs must not be accepted directly as ground truth. Representative frames should be sampled across experiments, heat inputs, filling ratios, inclinations, plug sizes and difficult reflections. SAM 2 or the present detector may generate initial masks, after which every instance must be corrected by a trained annotator.", indent=False)
paragraph("Complete videos must be allocated to training, validation or testing. Adjacent frames from one experiment must not be randomly divided between sets because this would cause temporal leakage. A 70:15:15 split by complete experiment is proposed. Approximately 200-300 corrected masks may support a pilot study, while 800-1,500 representative frames are used for the first useful model and more than 3,000 diverse frames are preferred for a stronger dataset.")

heading("2.7 Proposed Deep-Learning Stage", 1)
paragraph("YOLO11-seg will be fine-tuned using pretrained weights after the labelled dataset is available. Instance segmentation is required because precise boundaries are needed for physical measurements. SAM 2 will be used as an annotation accelerator rather than as the sole final detector. Mask R-CNN or Mask2Former may be compared if boundary accuracy is insufficient, and tracking may subsequently be improved using ByteTrack, BoT-SORT or a mask-aware tracker.", indent=False)

doc.add_page_break()
heading("References", 1)
references = [
    "[1] A. Kumar, Research by Anand Kumar, unpublished project report.",
    "[2] A. K. Shukla, E. D. Patel and S. Kumar, Study of an asymmetric dual loop pulsating heat pipe: Visualization and parametric analysis, Applied Thermal Engineering, 245 (2024) 122842.",
    "[3] A. K. Shukla and S. Kumar, Influence of initial pressure on the flow dynamics and thermal behavior of a single loop pulsating heat pipe, International Journal of Thermal Sciences, 211 (2025) 109720.",
    "[4] A. K. Shukla and S. Kumar, A novel method for introducing asymmetry in pulsating heat pipes to enhance performance, International Journal of Heat and Mass Transfer, 238 (2025) 126436.",
]
for reference in references:
    p = doc.add_paragraph(style="Report Reference")
    r = p.add_run(reference)
    set_run_font(r)

settings = doc.settings._element
update_fields = settings.find(qn("w:updateFields"))
if update_fields is None:
    update_fields = OxmlElement("w:updateFields")
    settings.append(update_fields)
update_fields.set(qn("w:val"), "true")

doc.core_properties.title = "B.Tech Project Report"
doc.core_properties.subject = "Pulsating heat pipe visualization and automated vapour-plug analysis"
doc.save(OUTPUT)
print(OUTPUT)
