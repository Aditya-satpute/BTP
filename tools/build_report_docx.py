"""Build the BTP report from the supplied IIT Patna DOCX template."""

from __future__ import annotations

import shutil
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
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
from docx.shared import Cm, Inches, Pt, RGBColor


ROOT = Path(__file__).resolve().parents[1]
TEMPLATE = Path(r"C:\Users\hp\Downloads\Report_template.docx")
OUTPUT = ROOT / "outputs" / "BTP_Bubble_Dynamics_Report.docx"
FIGURES = ROOT / "artifacts" / "report_figures"


def clear_document_body(doc: Document) -> None:
    body = doc._element.body
    for child in list(body):
        if child.tag != qn("w:sectPr"):
            body.remove(child)


def set_cell_margins(cell, top=90, start=110, bottom=90, end=110) -> None:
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


def shade_cell(cell, fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = tc_pr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tc_pr.append(shd)
    shd.set(qn("w:fill"), fill)


def set_cell_border(cell, color="D9D9D9", size="6") -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    borders = tc_pr.first_child_found_in("w:tcBorders")
    if borders is None:
        borders = OxmlElement("w:tcBorders")
        tc_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = f"w:{edge}"
        element = borders.find(qn(tag))
        if element is None:
            element = OxmlElement(tag)
            borders.append(element)
        element.set(qn("w:val"), "single")
        element.set(qn("w:sz"), size)
        element.set(qn("w:color"), color)


def set_page_number_format(section, fmt: str, start: int = 1) -> None:
    sect_pr = section._sectPr
    pg_num = sect_pr.find(qn("w:pgNumType"))
    if pg_num is None:
        pg_num = OxmlElement("w:pgNumType")
        sect_pr.append(pg_num)
    pg_num.set(qn("w:fmt"), fmt)
    pg_num.set(qn("w:start"), str(start))


def add_field(paragraph, instruction: str, placeholder: str = "") -> None:
    run = paragraph.add_run()
    fld_begin = OxmlElement("w:fldChar")
    fld_begin.set(qn("w:fldCharType"), "begin")
    instr = OxmlElement("w:instrText")
    instr.set(qn("xml:space"), "preserve")
    instr.text = instruction
    fld_sep = OxmlElement("w:fldChar")
    fld_sep.set(qn("w:fldCharType"), "separate")
    text = OxmlElement("w:t")
    text.text = placeholder
    fld_end = OxmlElement("w:fldChar")
    fld_end.set(qn("w:fldCharType"), "end")
    run._r.extend([fld_begin, instr, fld_sep, text, fld_end])


def add_footer_page_number(section) -> None:
    section.footer.is_linked_to_previous = False
    paragraph = section.footer.paragraphs[0]
    paragraph.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_field(paragraph, " PAGE ", "1")


def style_document(doc: Document) -> None:
    section = doc.sections[0]
    section.page_width = Cm(21.0)
    section.page_height = Cm(29.7)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.footer_distance = Cm(1.2)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    normal.font.size = Pt(12)
    normal.font.color.rgb = RGBColor(0, 0, 0)
    normal.paragraph_format.line_spacing_rule = WD_LINE_SPACING.ONE_POINT_FIVE
    normal.paragraph_format.space_before = Pt(0)
    normal.paragraph_format.space_after = Pt(0)
    normal.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    for style_name, size in (("Heading 1", 16), ("Heading 2", 14), ("Heading 3", 12)):
        style = doc.styles[style_name]
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(size)
        style.font.bold = True
        style.font.italic = False
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.space_before = Pt(12)
        style.paragraph_format.space_after = Pt(6)
        style.paragraph_format.keep_with_next = True

    caption = doc.styles["Caption"]
    caption.font.name = "Times New Roman"
    caption._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
    caption.font.size = Pt(11)
    caption.font.italic = False
    caption.font.bold = False
    caption.font.color.rgb = RGBColor(0, 0, 0)
    caption.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    caption.paragraph_format.line_spacing = 1.0
    caption.paragraph_format.space_before = Pt(4)
    caption.paragraph_format.space_after = Pt(9)

    for style_name in ("toc 1", "toc 2", "toc 3"):
        try:
            style = doc.styles[style_name]
        except KeyError:
            continue
        style.font.name = "Times New Roman"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Times New Roman")
        style.font.size = Pt(11)
        style.font.italic = False
        style.font.bold = style_name == "toc 1"
        style.font.color.rgb = RGBColor(0, 0, 0)
        style.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.LEFT
        style.paragraph_format.line_spacing = 1.0
        style.paragraph_format.space_before = Pt(0)
        style.paragraph_format.space_after = Pt(3)


def add_body(doc: Document, text: str, first: bool = False) -> None:
    p = doc.add_paragraph(text)
    p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    if not first:
        p.paragraph_format.first_line_indent = Inches(0.5)


def add_bullets(doc: Document, items: list[str], numbered: bool = False) -> None:
    for idx, item in enumerate(items, 1):
        p = doc.add_paragraph()
        p.paragraph_format.left_indent = Inches(0.35)
        p.paragraph_format.first_line_indent = Inches(-0.2)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
        p.add_run(f"{idx}. " if numbered else "• ").bold = True
        p.add_run(item)


def add_chapter(doc: Document, number: int, title: str, page_break: bool = True) -> None:
    if page_break and doc.paragraphs:
        doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    r = p.add_run(f"Chapter {number}")
    r.font.name = "Book Antiqua"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Book Antiqua")
    r.font.size = Pt(22)
    r.font.bold = True
    p2 = doc.add_paragraph()
    p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p2.paragraph_format.space_after = Pt(20)
    r2 = p2.add_run(title)
    r2.font.name = "Book Antiqua"
    r2._element.rPr.rFonts.set(qn("w:eastAsia"), "Book Antiqua")
    r2.font.size = Pt(18)
    r2.font.bold = True
    r2.font.color.rgb = RGBColor(0, 0, 0)


def add_section_heading(doc: Document, number: str, title: str, level: int = 1) -> None:
    p = doc.add_paragraph(style=f"Heading {level}")
    p.add_run(f"{number} {title}")


def add_table(doc: Document, caption: str, headers: list[str], rows: list[list[str]], widths: list[float] | None = None) -> None:
    cp = doc.add_paragraph(caption, style="Caption")
    cp.paragraph_format.keep_with_next = True
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    table.rows[0]._tr.get_or_add_trPr().append(OxmlElement("w:tblHeader"))
    for i, header in enumerate(headers):
        cell = table.rows[0].cells[i]
        cell.text = header
        shade_cell(cell, "D9EAF2")
        set_cell_margins(cell)
        set_cell_border(cell)
        cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        for p in cell.paragraphs:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
            p.paragraph_format.line_spacing = 1.0
            for run in p.runs:
                run.bold = True
                run.font.name = "Times New Roman"
                run.font.size = Pt(10.5)
    for row_index, values in enumerate(rows):
        cells = table.add_row().cells
        for i, value in enumerate(values):
            cells[i].text = value
            if row_index % 2 == 1:
                shade_cell(cells[i], "F5F9FB")
            set_cell_margins(cells[i])
            set_cell_border(cells[i])
            cells[i].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cells[i].paragraphs:
                p.paragraph_format.line_spacing = 1.0
                p.paragraph_format.space_after = Pt(0)
                p.alignment = WD_ALIGN_PARAGRAPH.LEFT if i in (1, 2) else WD_ALIGN_PARAGRAPH.CENTER
                for run in p.runs:
                    run.font.name = "Times New Roman"
                    run.font.size = Pt(10)
    if widths:
        for row in table.rows:
            for i, width in enumerate(widths):
                row.cells[i].width = Inches(width)
    doc.add_paragraph()


def add_figure(doc: Document, image: Path, caption: str, width: float = 6.25) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    p.add_run().add_picture(str(image), width=Inches(width))
    cp = doc.add_paragraph(caption, style="Caption")
    cp.paragraph_format.keep_together = True


def add_cover(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_before = Pt(24)
    p.paragraph_format.space_after = Pt(30)
    r = p.add_run("Automated Computer Vision Framework for Quantitative Analysis of Vapour Plug Dynamics in Pulsating Heat Pipes")
    r.font.name = "Book Antiqua"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Book Antiqua")
    r.font.size = Pt(20)
    r.font.bold = True

    for text, size, bold, gap in [
        ("B.Tech Project Report submitted", 12, False, 0),
        ("in partial fulfillment of the requirements for the degree of", 12, False, 12),
        ("Bachelor of Technology", 15, True, 0),
        ("in", 12, False, 0),
        ("Mechanical Engineering", 15, True, 28),
        ("by", 12, False, 10),
        ("[NAME OF THE STUDENT]", 14, True, 0),
        ("[ROLL NUMBER]", 12, False, 22),
        ("under the guidance of", 12, False, 8),
        ("[NAME OF THE SUPERVISOR]", 14, True, 36),
        ("DEPARTMENT OF MECHANICAL ENGINEERING", 13, True, 0),
        ("INDIAN INSTITUTE OF TECHNOLOGY PATNA", 13, True, 0),
        ("[MONTH, YEAR]", 12, False, 0),
    ]:
        q = doc.add_paragraph()
        q.alignment = WD_ALIGN_PARAGRAPH.CENTER
        q.paragraph_format.space_after = Pt(gap)
        run = q.add_run(text)
        run.font.name = "Times New Roman"
        run.font.size = Pt(size)
        run.font.bold = bold
    doc.add_page_break()


def add_front_matter(doc: Document) -> None:
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("Abstract")
    r.font.name = "Book Antiqua"
    r.font.size = Pt(18)
    r.font.bold = True
    add_body(doc, "Pulsating heat-pipe performance is governed by the coupled formation, deformation and motion of vapour plugs and liquid slugs. Manual examination of flow-visualization videos is time-consuming and makes frame-wise quantitative comparison difficult. An automated framework has therefore been developed to restrict analysis to the visible tube, suppress clamps and background artefacts, identify temporally persistent vapour regions, track their motion and calculate plug count, equivalent diameter, aspect ratio, circularity, velocity, direction reversal and phase occupancy. The present implementation uses OpenCV, NumPy and SciPy as a reproducible classical computer-vision baseline because only two short videos are initially available. All video frames are analysed, while representative annotated frames and processing-stage images are displayed through a FastAPI-based web dashboard. A subsequent phase is proposed in which SAM 2-assisted, expert-corrected instance masks will be used to train and validate a YOLO11-seg model on a larger experimental dataset. The framework provides a transparent route from raw visualization footage to interpretable time-series measurements while clearly separating preliminary pseudo-labels from scientifically validated ground truth.", first=True)
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(12)
    p.add_run("Key words: ").bold = True
    p.add_run("Pulsating Heat Pipe; Vapour Plug; Liquid Slug; Flow Visualization; Computer Vision; Instance Segmentation.")
    doc.add_page_break()

    t = doc.add_paragraph()
    t.alignment = WD_ALIGN_PARAGRAPH.CENTER
    rr = t.add_run("Contents")
    rr.font.name = "Book Antiqua"
    rr.font.size = Pt(18)
    rr.font.bold = True
    entries = [
        ("Chapter 1  Introduction", "1", 0),
        ("1.1 Introduction", "1", 1), ("1.2 Literature Review", "1", 1),
        ("1.3 Motivation and Research Gap", "3", 1), ("1.4 Objectives", "3", 1),
        ("1.4.1 Main Objective", "3", 2), ("1.4.2 Specific Objectives", "3", 2),
        ("1.5 Proposed Timeline", "4", 1),
        ("Chapter 2  Procedure Followed for Bubble Detection", "5", 0),
        ("2.1 Introduction", "5", 1), ("2.2 Input Video Data", "5", 1),
        ("2.3 Tools and Technologies", "5", 1), ("2.4 Detailed Processing Procedure", "6", 1),
        ("2.4.1 Video Selection and Metadata Extraction", "6", 2),
        ("2.4.2 Definition of the Tube Region of Interest", "6", 2),
        ("2.4.3 Identification of Clamps and Occluded Regions", "7", 2),
        ("2.4.4 Frame Pre-processing", "7", 2),
        ("2.4.5 Construction of the Time-Tube Map", "7", 2),
        ("2.4.6 Temporal Baseline and Robust Difference Score", "8", 2),
        ("2.4.7 Video-Level Threshold Selection", "8", 2),
        ("2.4.8 Spatiotemporal Persistence Filtering", "8", 2),
        ("2.4.9 Extraction of Individual Vapour Plugs", "9", 2),
        ("2.4.10 Calculation of Plug Size and Shape", "9", 2),
        ("2.4.11 Tracking Between Frames", "10", 2),
        ("2.4.12 Velocity and Direction Reversal", "10", 2),
        ("2.4.13 Phase Occupancy", "10", 2), ("2.4.14 Temporal Smoothing", "10", 2),
        ("2.4.15 Representative Annotation Frames", "10", 2),
        ("2.5 Interpretation of Dashboard Graphs", "11", 1),
        ("2.5.1 Motion and Velocity", "11", 2), ("2.5.2 Shape Evolution", "11", 2),
        ("2.5.3 Phase Occupancy", "11", 2), ("2.6 Output Files", "12", 1),
        ("2.7 Preparation of Training Data", "12", 1),
        ("2.8 Proposed Deep-Learning Stage", "12", 1),
        ("2.9 Validation Requirements", "12", 1), ("References", "14", 0),
    ]
    for title, page, level in entries:
        toc = doc.add_paragraph()
        toc.paragraph_format.left_indent = Inches(0.25 * level)
        toc.paragraph_format.right_indent = Inches(0)
        toc.paragraph_format.first_line_indent = Inches(0)
        toc.paragraph_format.line_spacing = 1.0
        toc.paragraph_format.space_after = Pt(2)
        toc.paragraph_format.tab_stops.add_tab_stop(Inches(6.1 - 0.25 * level), WD_TAB_ALIGNMENT.RIGHT, WD_TAB_LEADER.DOTS)
        run = toc.add_run(title)
        run.font.name = "Times New Roman"
        run.font.size = Pt(11)
        run.bold = level == 0
        toc.add_run("\t" + page)


def build() -> Path:
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(TEMPLATE, OUTPUT)
    doc = Document(OUTPUT)
    clear_document_body(doc)
    style_document(doc)
    doc.core_properties.title = "Automated Computer Vision Framework for Quantitative Analysis of Vapour Plug Dynamics in Pulsating Heat Pipes"
    doc.core_properties.subject = "B.Tech Project Report"
    doc.core_properties.keywords = "pulsating heat pipe, vapour plug, computer vision, flow visualization"

    add_cover(doc)
    add_front_matter(doc)
    front = doc.sections[0]
    front.different_first_page_header_footer = True
    set_page_number_format(front, "lowerRoman", 1)
    add_footer_page_number(front)

    main = doc.add_section(WD_SECTION.NEW_PAGE)
    main.page_width = Cm(21.0)
    main.page_height = Cm(29.7)
    main.top_margin = main.bottom_margin = main.left_margin = main.right_margin = Inches(1)
    main.footer_distance = Cm(1.2)
    set_page_number_format(main, "decimal", 1)
    add_footer_page_number(main)

    add_chapter(doc, 1, "Introduction", page_break=False)
    add_section_heading(doc, "1.1", "Introduction")
    add_body(doc, "A pulsating heat pipe (PHP) is a passive two-phase heat-transfer device in which heat is transported through repeated evaporation, condensation and motion of a working fluid inside a capillary tube.", first=True)
    add_body(doc, "During operation, the working fluid is distributed as liquid slugs and vapour plugs. Heating in the evaporator produces vapour generation and pressure fluctuations, while cooling in the condenser causes condensation and vapour-plug collapse. These coupled processes produce oscillatory or circulating movement of the two phases.")
    add_body(doc, "PHP behaviour is influenced by filling ratio, heat input, inclination angle, working fluid, initial pressure and channel geometry. Small changes in these parameters can alter start-up time, plug velocity, flow direction, phase distribution and thermal resistance. Flow visualization is consequently required because temperature measurements alone cannot completely describe the internal dynamics.")
    add_body(doc, "Conventional visualization videos are commonly examined manually to identify vapour-plug formation, growth, movement, coalescence and breakup. Manual analysis is time-consuming, observer-dependent and difficult to repeat over thousands of frames. An automated computer-vision and machine-learning framework is therefore being developed to convert experimental videos into quantitative time-series measurements.")
    add_body(doc, "The two short videos initially available are sufficient for demonstrating the processing pipeline but not for training a publication-ready deep-learning model. A tube-constrained classical computer-vision baseline has therefore been implemented first. Expert-corrected masks and a trained instance-segmentation model will be introduced after the larger experimental dataset becomes available.")

    add_section_heading(doc, "1.2", "Literature Review")
    add_body(doc, "Anand Kumar's project report [1] has been adopted as the main reference for the present work. Flow visualization and thermal-performance evaluation were performed using a single-loop borosilicate-glass pulsating heat pipe with a hybrid spiral-straight wire insert. The spiral portion was placed in the evaporator to increase working-fluid interaction with the heated surface, while the straight portion was intended to provide stability and reduce undesirable wire-wall contact.", first=True)
    add_body(doc, "The experiments in [1] included filling ratios of 30%, 50% and 70%, inclination angles of 30 degrees, 45 degrees and 90 degrees, and heat inputs from approximately 10 W to 100 W. Formation and oscillatory movement of liquid slugs and vapour plugs were observed. A 30% filling ratio provided insufficient liquid and increased the possibility of unstable oscillations and dry-out. At 70%, additional liquid delayed start-up. A 50% filling ratio produced a more balanced phase distribution and comparatively stable circulation. Vertical operation generally produced earlier start-up and lower thermal resistance because gravity and buoyancy assisted the motion.")
    add_body(doc, "Shukla et al. [2] investigated an asymmetric dual-loop PHP made from borosilicate glass. An alternating internal-diameter arrangement of 2.5 mm and 1.8 mm was compared with a uniform-diameter configuration. Start-up was observed to occur through bubble nucleation followed by rapid expansion or through expansion of an existing vapour plug. Initial fluid distribution influenced the start-up mechanism and pressure behaviour. Geometrical asymmetry promoted start-up at lower wall superheat and supported directional circulation at comparatively low heat loads.")
    add_body(doc, "Shukla and Kumar [3] examined initial pressure and non-condensable gases in a single-loop glass PHP using water at a 50% filling ratio. Initial pressures of 3.172, 3.741, 6.263 and 20.112 kPa were investigated. Non-condensable gases produced a subcooling effect and hindered internal fluid motion, although the adverse influence reduced as heat input increased. The lowest initial pressure produced the best equivalent thermal resistance, whereas higher initial pressures increased maximum heat-load capacity by approximately 16%.")
    add_body(doc, "Wire-induced asymmetry was studied by Shukla and Kumar [4]. A uniform 2.5 mm PHP, a dual-diameter PHP and configurations with 0.7, 1.2 and 1.7 mm copper wires were compared. The 1.2 mm wire produced a thermal resistance of 1.27 K/W at a 60% filling ratio, while the 1.7 mm wire configuration produced an early start-up time of approximately 35 s. The insert altered flow distribution, provided nucleation sites and delayed dry-out under selected conditions, although excessive blockage could increase flow resistance.")
    add_body(doc, "The supplied studies establish that PHP performance is directly related to the formation, size, shape, distribution and movement of vapour plugs and liquid slugs. Visualization was used extensively, but a reusable automated procedure for extracting frame-wise plug characteristics was not reported. The present project addresses this methodological requirement by converting visualization videos into quantitative and reproducible measurements.")

    add_section_heading(doc, "1.3", "Motivation and Research Gap")
    add_body(doc, "Representative images and manually measured velocities provide only limited descriptions of a long experiment. The following requirements were identified for an automated analysis framework:", first=True)
    add_bullets(doc, [
        "Detection must be restricted to the physical tube so that the background, clamps and fixtures are not interpreted as bubbles.",
        "Detections must remain temporally stable instead of fluctuating independently in every frame.",
        "Compact and elongated vapour plugs must be treated as one phase with different morphological attributes.",
        "Liquid slug must be defined as the valid tube region outside the detected vapour-plug masks.",
        "Plug size, shape and motion must be converted into quantities that can be plotted against time.",
        "A labelled dataset and an independent test set must ultimately be prepared for scientific validation.",
    ])

    add_section_heading(doc, "1.4", "Objectives")
    add_section_heading(doc, "1.4.1", "Main Objective", 2)
    add_body(doc, "The main objective is to develop and validate an automated computer-vision and machine-learning framework for investigating and quantitatively characterizing vapour-plug and liquid-slug dynamics in pulsating heat pipes using experimental flow-visualization videos.", first=True)
    add_section_heading(doc, "1.4.2", "Specific Objectives", 2)
    add_bullets(doc, [
        "To identify the visible tube and restrict image analysis to its interior.",
        "To detect compact, deformed and elongated vapour plugs while suppressing false detections caused by the background, tube walls, clamps, wires and reflections.",
        "To calculate plug length, projected area, equivalent diameter, aspect ratio, circularity and phase occupancy.",
        "To track vapour plugs and calculate path velocity, signed vertical velocity and direction reversals.",
        "To generate interpretable graphs and representative annotated frames through a web dashboard.",
        "To prepare expert-corrected segmentation labels and train YOLO11-seg after the larger dataset becomes available.",
        "To evaluate the final model on completely unseen experimental videos.",
    ], numbered=True)

    add_section_heading(doc, "1.5", "Proposed Timeline")
    add_table(doc, "Table 1.1: Proposed timeline for completion of the project", ["Period", "Activity", "Expected output", "Status"], [
        ["Weeks 1-2", "Literature study and measurement definitions", "Objectives and measurable characteristics", "Completed"],
        ["Weeks 3-5", "Video profiling and initial OpenCV pipeline", "Tube localization and baseline segmentation", "Completed"],
        ["Weeks 6-8", "False-positive reduction and dashboard", "Persistent detector and user interface", "Completed"],
        ["Weeks 9-11", "Expert review and annotation protocol", "Corrected pilot dataset and gold-standard frames", "Current"],
        ["Weeks 12-15", "Larger dataset collection and annotation", "Training, validation and test datasets", "Planned"],
        ["Weeks 16-18", "SAM 2 assistance and YOLO11-seg training", "Trained instance-segmentation model", "Planned"],
        ["Weeks 19-21", "Tracking, calibration and validation", "Accuracy and physical measurement errors", "Planned"],
        ["Weeks 22-24", "Experimental comparison and documentation", "Final results, report and presentation", "Planned"],
    ], [0.85, 2.25, 2.25, 0.85])

    add_chapter(doc, 2, "Procedure Followed for Bubble Detection")
    add_section_heading(doc, "2.1", "Introduction")
    add_body(doc, "A complete video-analysis pipeline has been developed to convert raw flow-visualization videos into quantitative measurements. Video metadata are first extracted, the tube centreline is defined, clamps and hidden regions are excluded, and intensity variation along the tube is recorded for every frame. A spatiotemporal persistence method is then used to retain coherent phase regions. Accepted vapour plugs are measured and tracked, and their characteristics are presented through a dashboard.", first=True)
    add_body(doc, "The present implementation is a classical computer-vision baseline rather than a trained YOLO model. Training with only two short videos would cause overfitting and would not demonstrate generalization to new experiments.")

    add_section_heading(doc, "2.2", "Input Video Data")
    add_body(doc, "The supplied videos were recorded using a fixed camera and show a transparent single-loop tube. All frames are processed during quantitative analysis. Five representative annotated frames are extracted only for presentation and must not be confused with the number of analysed frames.", first=True)
    add_table(doc, "Table 2.1: Properties of the initial sample videos", ["Video", "Resolution", "Frame rate", "Frames", "Duration"], [
        ["Sample experiment 01", "1280 x 720 pixels", "30 frames/s", "403", "13.43 s"],
        ["Sample experiment 02", "1280 x 720 pixels", "30 frames/s", "417", "13.90 s"],
    ], [1.65, 1.35, 1.15, 0.75, 0.85])

    add_section_heading(doc, "2.3", "Tools and Technologies")
    add_table(doc, "Table 2.2: Software tools used in the project", ["Technology", "Purpose", "Status"], [
        ["Python", "Main implementation language", "Implemented"],
        ["OpenCV", "Video decoding, preprocessing, drawing and export", "Implemented"],
        ["NumPy and SciPy", "Signal matrices, filtering, morphology, geometry and assignment", "Implemented"],
        ["FFmpeg", "Browser-compatible MP4 conversion", "Implemented"],
        ["FastAPI and Uvicorn", "Backend API and analysis jobs", "Implemented"],
        ["HTML, CSS and JavaScript", "Dashboard and graphs", "Implemented"],
        ["CSV and JSON", "Reproducible result export", "Implemented"],
        ["CVAT or Label Studio", "Expert correction and dataset management", "Proposed"],
        ["SAM 2", "Assisted mask generation", "Proposed"],
        ["PyTorch and YOLO11-seg", "Final instance-segmentation model", "Proposed"],
    ], [1.55, 3.55, 1.05])

    steps = [
        ("2.4.1", "Video Selection and Metadata Extraction", "The selected MP4 file is opened using OpenCV. Frame rate, frame count, image width and image height are read before processing. Elapsed time is obtained by dividing the frame index by the frame rate. These values are also used to initialize the output files and select representative frames."),
        ("2.4.2", "Definition of the Tube Region of Interest", "Analysis of the complete image initially produced false detections because reflections, clamps, wires and background objects were interpreted as bubbles. A continuous centreline is therefore defined through the left leg, U-bend and right leg. Only intensities sampled along this path are analysed, incorporating the physical condition that vapour plugs can exist only inside the tube."),
    ]
    add_section_heading(doc, "2.4", "Detailed Processing Procedure")
    for number, title, text in steps:
        add_section_heading(doc, number, title, 2)
        add_body(doc, text, first=True)
    add_figure(doc, ROOT / "artifacts" / "results" / "4a6d27d4db2e" / "stage_01_tube_roi.jpg", "Figure 2.1: Tube centreline and excluded clamp regions. The teal line represents the analysed tube path, while the red sections represent occluded regions excluded from measurement.")

    detailed = [
        ("2.4.3", "Identification of Clamps and Occluded Regions", "The clamps produce stationary high-intensity regions. A temporal-median signal is calculated and smoothed along each straight tube leg. Prominent peaks are detected, and approximately 22 centreline pixels on either side of every clamp are marked invalid. No phase boundary is estimated inside a fully hidden region."),
        ("2.4.4", "Frame Pre-processing", "Every frame is converted to grayscale and filtered using a five-pixel median kernel. The filter suppresses camera noise while preserving phase boundaries. Grayscale intensity is then sampled at every point on the calibrated tube centreline."),
        ("2.4.5", "Construction of the Time-Tube Map", "The sampled intensities are assembled into a two-dimensional matrix. Each row represents a video frame, and each column represents a position along the tube. Moving vapour plugs form coherent or sloping structures, whereas brief reflections generally form isolated regions."),
    ]
    for number, title, text in detailed:
        add_section_heading(doc, number, title, 2)
        add_body(doc, text, first=True)
    add_figure(doc, FIGURES / "figure_2_2_time_tube_map.png", "Figure 2.2: Robust time-tube intensity-change map. The horizontal axis represents position along the tube, the vertical axis represents elapsed time, and the colour scale represents normalized change from the temporal baseline.")

    add_section_heading(doc, "2.4.6", "Temporal Baseline and Robust Difference Score", 2)
    add_body(doc, "A 3 x 5 median filter is applied in the time and tube-position directions. At every tube position, the temporal median is used as the stationary baseline. The absolute difference from this baseline is normalized using the median absolute deviation. The robust score is calculated as Z(t,s) = |I(t,s) - B(s)| / [1.4826 MAD(s) + 3], where t is time and s is tube position. Gaussian smoothing is subsequently applied to reduce isolated fluctuations.", first=True)
    add_section_heading(doc, "2.4.7", "Video-Level Threshold Selection", 2)
    add_body(doc, "A separate threshold in every frame caused large count and boundary fluctuations. A single threshold is therefore selected for the complete video. Candidate values from 0.65 to 1.15 are evaluated. The objective penalizes a median count outside the physically expected range, an excessive upper-tail count and sudden changes between neighbouring frames. The expected range guides sensitivity but does not force a fixed number of detections.", first=True)
    add_section_heading(doc, "2.4.8", "Spatiotemporal Persistence Filtering", 2)
    add_body(doc, "Binary closing joins short gaps within the same moving region, and binary opening removes isolated flashes. Connected components are then evaluated in the combined time-position domain. A component is retained only when it contains at least 35 matrix pixels, lasts for at least five video frames and spans at least four tube positions.", first=True)
    add_figure(doc, FIGURES / "figure_2_3_persistence_mask.png", "Figure 2.3: Persistent vapour-plug mask. Blue regions are retained multi-frame candidates, light regions are valid tube positions without a detected vapour plug, and grey bands are ignored clamp or occluded positions.")

    remaining = [
        ("2.4.9", "Extraction of Individual Vapour Plugs", "Continuous active segments are extracted along the persistent mask in each frame. Every segment is treated as one vapour-plug candidate. Compact and elongated regions are both vapour plugs. Liquid slug is defined as the valid tube region outside all vapour-plug masks, while the exterior and fully hidden sections are ignored."),
        ("2.4.10", "Calculation of Plug Size and Shape", "A detected region is approximated as a tube-confined capsule. Length is measured along the curved centreline. Projected area, equivalent diameter, aspect ratio and circularity are calculated from the measured length and tube diameter. Aspect ratio close to 1 indicates a compact region, while a higher value indicates elongation. Circularity close to 1 indicates a compact region. In the baseline, an aspect ratio of at least 2.4 is assigned the elongated morphology attribute."),
        ("2.4.11", "Tracking Between Frames", "The centre of every plug is expressed as a cumulative distance along the tube. The Hungarian global-assignment algorithm associates current detections with existing tracks. An association is accepted within 75 pixels, and a track may remain unmatched for up to six frames so that brief gaps do not immediately create a new identity."),
        ("2.4.12", "Velocity and Direction Reversal", "Path speed is calculated from the change in cumulative tube position divided by elapsed time. Signed vertical velocity is calculated from the change in image y-coordinate. Positive vertical velocity represents upward motion, negative velocity represents downward motion, and a change of sign represents a direction reversal. Measurements remain in pixels and pixels per second until a millimetre-per-pixel scale is supplied."),
        ("2.4.13", "Phase Occupancy", "Vapour occupancy is calculated as the fraction of the valid visible tube path occupied by accepted vapour-plug regions. Liquid-slug occupancy is one minus the vapour occupancy. This quantity describes the visible path distribution and should not be interpreted as volumetric void fraction without additional optical and geometric calibration."),
        ("2.4.14", "Temporal Smoothing", "A 0.5 s median filter is applied to graph series to suppress single-frame measurement noise. At 30 frames/s, a 15-frame window is used. Raw unsmoothed measurements remain available in CSV and JSON outputs."),
    ]
    for number, title, text in remaining:
        add_section_heading(doc, number, title, 2)
        add_body(doc, text, first=True)

    add_section_heading(doc, "2.4.15", "Representative Annotation Frames", 2)
    add_body(doc, "Accepted regions are mapped onto selected original frames. Compact vapour plugs are shown in green or teal, while elongated vapour plugs are shown in orange. Each annotation includes a track identity, morphology label and confidence value. The main dashboard continues to display the unmodified source video; five annotated stills at approximately 10%, 30%, 50%, 70% and 90% of the duration are shown below it.", first=True)
    add_figure(doc, ROOT / "artifacts" / "results" / "4a6d27d4db2e" / "annotation_frame_000201.jpg", "Figure 2.4: Representative annotated frame showing compact and elongated vapour plugs, track identities and confidence values.")

    add_section_heading(doc, "2.5", "Interpretation of Dashboard Graphs")
    add_section_heading(doc, "2.5.1", "Motion and Velocity", 2)
    add_body(doc, "Elapsed time in seconds is shown on the horizontal axis. Velocity in pixels per second, or millimetres per second after calibration, is shown on the vertical axis. The teal line represents path-speed magnitude. The amber line represents signed vertical velocity; values above zero are upward and values below zero are downward. Repeated zero crossings indicate oscillatory motion.", first=True)
    add_section_heading(doc, "2.5.2", "Shape Evolution", 2)
    add_body(doc, "The teal line represents mean aspect ratio, while the amber line represents mean circularity. An increase in aspect ratio accompanied by a reduction in circularity indicates plug elongation. Abrupt changes may indicate deformation, coalescence, breakup or a segmentation uncertainty and should be checked against representative frames.", first=True)
    add_section_heading(doc, "2.5.3", "Phase Occupancy", 2)
    add_body(doc, "Teal represents mean vapour-plug occupancy and amber represents mean liquid-slug occupancy. Comparisons should be performed only between videos using the same camera view, tube path and calibration.", first=True)

    add_section_heading(doc, "2.6", "Output Files")
    add_bullets(doc, [
        "analysis.json containing the summary, frame series and individual detections.",
        "metrics.csv containing one row for every analysed video frame.",
        "Five representative annotated JPEG images.",
        "Processing figures showing tube localization, the time-tube signal and persistence filtering.",
        "An internal annotated MP4 file and a dashboard containing time-series graphs.",
    ])

    add_section_heading(doc, "2.7", "Preparation of Training Data")
    add_body(doc, "The baseline can generate initial pseudo-labels, but these outputs must not be accepted directly as ground truth. Representative frames should be sampled across experiments, heat inputs, filling ratios, inclinations, plug sizes and difficult reflections. SAM 2 or the present detector may generate initial masks, after which every instance must be corrected by a trained annotator.", first=True)
    add_body(doc, "Complete videos must be allocated to training, validation or testing. Adjacent frames from one experiment must not be randomly divided between sets because this would cause temporal leakage. A 70:15:15 split by complete experiment is proposed. Approximately 200-300 corrected masks may support a pilot study, while 800-1,500 representative frames are recommended for the first useful model and more than 3,000 diverse frames are preferred for a stronger dataset.")

    add_section_heading(doc, "2.8", "Proposed Deep-Learning Stage")
    add_body(doc, "YOLO11-seg will be fine-tuned using pretrained weights after the labelled dataset is available. Instance segmentation is required because precise boundaries are needed for physical measurements. SAM 2 will be used as an annotation accelerator rather than as the sole final detector. Mask R-CNN or Mask2Former may be compared if boundary accuracy is insufficient, and tracking may subsequently be improved using ByteTrack, BoT-SORT or a mask-aware tracker.", first=True)

    add_section_heading(doc, "2.9", "Validation Requirements")
    add_body(doc, "The present outputs constitute a preliminary quantitative baseline. Scientific correctness can be claimed only after comparison with expert-corrected masks. The final evaluation should include mask IoU and Dice score, boundary F1 score, object precision and recall, missed-plug rate, false detections per frame, count error, length and diameter error, velocity error, IDF1 and track continuity. Separate results should be reported for small plugs, elongated plugs, the U-bend, reflections and occlusions.", first=True)

    doc.add_page_break()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    r = p.add_run("References")
    r.font.name = "Book Antiqua"
    r.font.size = Pt(18)
    r.font.bold = True
    references = [
        "[1] A. Kumar, Research by Anand Kumar, unpublished project report.",
        "[2] A. K. Shukla, E. D. Patel and S. Kumar, Study of an asymmetric dual loop pulsating heat pipe: Visualization and parametric analysis, Applied Thermal Engineering, 245 (2024) 122842.",
        "[3] A. K. Shukla and S. Kumar, Influence of initial pressure on the flow dynamics and thermal behavior of a single loop pulsating heat pipe, International Journal of Thermal Sciences, 211 (2025) 109720.",
        "[4] A. K. Shukla and S. Kumar, A novel method for introducing asymmetry in pulsating heat pipes to enhance performance, International Journal of Heat and Mass Transfer, 238 (2025) 126436.",
    ]
    for ref in references:
        p = doc.add_paragraph(ref)
        p.paragraph_format.left_indent = Inches(0.25)
        p.paragraph_format.first_line_indent = Inches(-0.25)
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY

    settings = doc.settings._element
    update = settings.find(qn("w:updateFields"))
    if update is None:
        update = OxmlElement("w:updateFields")
        settings.append(update)
    update.set(qn("w:val"), "true")

    doc.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build())
