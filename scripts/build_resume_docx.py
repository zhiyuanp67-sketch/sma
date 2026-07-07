from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Pt, RGBColor


OUT = Path(__file__).resolve().parents[1] / "docs" / "彭智远_控制与人工智能方向_中文简历.docx"


def set_east_asia_font(run, font_name="Microsoft YaHei"):
    run.font.name = font_name
    run._element.rPr.rFonts.set(qn("w:eastAsia"), font_name)


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for m, v in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        node = tc_mar.find(qn(f"w:{m}"))
        if node is None:
            node = OxmlElement(f"w:{m}")
            tc_mar.append(node)
        node.set(qn("w:w"), str(v))
        node.set(qn("w:type"), "dxa")


def set_table_geometry(table, widths):
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    tbl_pr = table._tbl.tblPr
    tbl_w = tbl_pr.find(qn("w:tblW"))
    if tbl_w is None:
        tbl_w = OxmlElement("w:tblW")
        tbl_pr.insert(0, tbl_w)
    tbl_w.set(qn("w:w"), str(sum(widths)))
    tbl_w.set(qn("w:type"), "dxa")
    tbl_ind = OxmlElement("w:tblInd")
    tbl_ind.set(qn("w:w"), "120")
    tbl_ind.set(qn("w:type"), "dxa")
    tbl_pr.append(tbl_ind)

    grid = table._tbl.tblGrid
    for child in list(grid):
        grid.remove(child)
    for width in widths:
        col = OxmlElement("w:gridCol")
        col.set(qn("w:w"), str(width))
        grid.append(col)

    for row in table.rows:
        for idx, cell in enumerate(row.cells):
            cell.width = Pt(widths[idx] / 20)
            tc_pr = cell._tc.get_or_add_tcPr()
            tc_w = tc_pr.tcW
            tc_w.set(qn("w:w"), str(widths[idx]))
            tc_w.set(qn("w:type"), "dxa")
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cell)


def add_run(paragraph, text, bold=False, size=None, color=None):
    run = paragraph.add_run(text)
    set_east_asia_font(run)
    run.bold = bold
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = RGBColor.from_string(color)
    return run


def add_section_heading(doc, text):
    p = doc.add_paragraph(style="Heading 1")
    add_run(p, text, bold=True, size=13, color="1F4D78")
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    p.paragraph_format.left_indent = Cm(0.55)
    p.paragraph_format.first_line_indent = Cm(-0.25)
    p.paragraph_format.space_after = Pt(2)
    p.paragraph_format.line_spacing = 1.08
    add_run(p, text, size=9.6)
    return p


def add_project(doc, title, meta, bullets):
    p = doc.add_paragraph()
    p.paragraph_format.space_before = Pt(2)
    p.paragraph_format.space_after = Pt(1)
    add_run(p, title, bold=True, size=10.5, color="0B2545")
    add_run(p, f"    {meta}", size=9.2, color="555555")
    for bullet in bullets:
        add_bullet(doc, bullet)


doc = Document()
section = doc.sections[0]
section.page_width = Cm(21.0)
section.page_height = Cm(29.7)
section.top_margin = Cm(1.25)
section.bottom_margin = Cm(1.05)
section.left_margin = Cm(1.55)
section.right_margin = Cm(1.55)
section.header_distance = Cm(1.0)
section.footer_distance = Cm(1.0)

styles = doc.styles
normal = styles["Normal"]
normal.font.name = "Microsoft YaHei"
normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
normal.font.size = Pt(9.8)
normal.paragraph_format.space_after = Pt(4)
normal.paragraph_format.line_spacing = 1.08

for style_name in ("Heading 1", "Heading 2", "List Bullet"):
    style = styles[style_name]
    style.font.name = "Microsoft YaHei"
    style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")

h1 = styles["Heading 1"]
h1.font.size = Pt(13)
h1.font.bold = True
h1.font.color.rgb = RGBColor.from_string("1F4D78")
h1.paragraph_format.space_before = Pt(8)
h1.paragraph_format.space_after = Pt(3)
h1.paragraph_format.keep_with_next = True

lb = styles["List Bullet"]
lb.font.size = Pt(9.6)
lb.paragraph_format.space_after = Pt(2)
lb.paragraph_format.line_spacing = 1.08

title = doc.add_paragraph()
title.alignment = WD_ALIGN_PARAGRAPH.CENTER
title.paragraph_format.space_after = Pt(2)
add_run(title, "彭智远", bold=True, size=20, color="0B2545")

contact = doc.add_paragraph()
contact.alignment = WD_ALIGN_PARAGRAPH.CENTER
contact.paragraph_format.space_after = Pt(5)
add_run(contact, "手机：13804537102  |  邮箱：13804537102@163.com  |  家乡：黑龙江省哈尔滨市  |  求职方向：控制算法 / 机器人 / 人工智能", size=8.5, color="555555")

summary = doc.add_paragraph()
summary.paragraph_format.space_after = Pt(6)
add_run(
    summary,
    "具备自动化与人工智能交叉背景，系统学习经典控制、现代控制、电机驱动、电力电子、机器学习与强化学习等课程；研究方向聚焦形状记忆合金驱动器建模、智能材料机器人与机电控制系统。熟悉控制系统建模分析、执行器机理建模、实验方案设计与算法验证，适合控制算法、机器人、智能装备、电机控制等方向岗位。",
    size=9.8,
)

add_section_heading(doc, "教育背景")
edu = doc.add_table(rows=1, cols=3)
edu.style = "Table Grid"
set_table_geometry(edu, [2600, 2600, 4160])
headers = ["时间", "学校与专业", "课程与方向"]
for idx, text in enumerate(headers):
    cell = edu.rows[0].cells[idx]
    set_cell_shading(cell, "F2F4F7")
    p = cell.paragraphs[0]
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(p, text, bold=True, size=9.2, color="1F4D78")

rows = [
    ["本科", "江南大学｜自动化", "自动控制原理、现代控制理论、电路、数字电子技术、模拟电子技术、电机与拖动、电力电子技术"],
    ["研究生", "南开大学｜人工智能", "机器学习、强化学习、自适应控制、矩阵论、线性系统理论"],
]
for row in rows:
    cells = edu.add_row().cells
    for idx, text in enumerate(row):
        p = cells[idx].paragraphs[0]
        p.paragraph_format.space_after = Pt(0)
        if idx == 0:
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        add_run(p, text, size=9.2)
        cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_margins(cells[idx], top=90, bottom=90)

add_section_heading(doc, "项目经历")
add_project(
    doc,
    "拮抗式形状记忆合金驱动器建模",
    "研究生项目｜智能材料驱动 / 建模与控制",
    [
        "围绕拮抗式 SMA 驱动器的非线性、迟滞与热-机耦合特性，开展执行器工作机理分析与模型构建。",
        "梳理驱动电流、温度变化、相变行为与输出位移/力之间的关系，为控制器设计和系统参数辨识提供模型基础。",
        "结合自适应控制、线性系统理论与矩阵分析方法，形成可用于仿真验证和实验对比的建模思路。",
    ],
)
add_project(
    doc,
    "形状记忆合金构造的六足爬行机器人",
    "研究生项目｜软体/仿生机器人 / 机构与控制",
    [
        "参与基于 SMA 驱动单元的六足爬行机器人构型设计，关注轻量化驱动、步态协调与运动可实现性。",
        "分析多足爬行中的驱动时序、步态切换和结构响应，支持机器人稳定爬行与运动性能优化。",
        "将机器学习/强化学习课程知识与机器人控制问题结合，探索面向步态策略优化和控制参数整定的技术路线。",
    ],
)
add_project(
    doc,
    "无刷直流电机软开关矢量控制",
    "本科毕业设计｜电机控制 / 电力电子",
    [
        "以无刷直流电机驱动系统为对象，完成软开关拓扑与矢量控制方案的设计分析。",
        "结合电机与拖动、电力电子、自动控制原理等课程基础，建立电机控制系统结构并分析关键控制环节。",
        "关注开关损耗、转矩控制、动态响应和系统稳定性，为电机驱动控制类岗位积累了完整课题经验。",
    ],
)

add_section_heading(doc, "专业能力")
for item in [
    "控制理论：掌握经典控制、现代控制、自适应控制和线性系统分析方法，理解系统稳定性、状态空间建模与反馈控制设计。",
    "电机与电力电子：理解电机驱动、电力电子变换、无刷直流电机控制和矢量控制基本原理。",
    "人工智能方法：具备机器学习、强化学习与矩阵计算基础，可将学习算法与控制/机器人问题结合。",
    "机器人与执行器：熟悉 SMA 智能材料驱动器建模、多足机器人机构与驱动时序分析。",
]:
    add_bullet(doc, item)

add_section_heading(doc, "可补充信息")
for item in [
    "编程与工具：填写 MATLAB / Simulink / Python / C / 论文绘图 / CAD 等实际掌握情况。",
    "成果与证明：填写论文、专利、竞赛、奖学金、实验平台、仿真结果或项目指标。",
    "英语与证书：填写 CET-4 / CET-6 / 其他证书。",
]:
    add_bullet(doc, item)

footer = section.footer.paragraphs[0]
footer.alignment = WD_ALIGN_PARAGRAPH.CENTER
add_run(footer, "控制算法 / 机器人 / 智能装备方向简历", size=8.2, color="777777")

OUT.parent.mkdir(parents=True, exist_ok=True)
doc.save(OUT)
print(OUT)
