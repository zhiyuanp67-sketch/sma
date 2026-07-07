from docx import Document
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


OUT = r"C:\Users\21132\Documents\AGENTS。md\docs\MSR5000磁栅尺采购汇报.docx"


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


def set_table_borders(table, color="BFC7D1", size="6"):
    tbl_pr = table._tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        tag = OxmlElement(f"w:{edge}")
        tag.set(qn("w:val"), "single")
        tag.set(qn("w:sz"), size)
        tag.set(qn("w:space"), "0")
        tag.set(qn("w:color"), color)
        borders.append(tag)


def set_col_widths(table, widths):
    for row in table.rows:
        for idx, width in enumerate(widths):
            row.cells[idx].width = Inches(width)


def set_doc_styles(doc):
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Microsoft YaHei"
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    normal.font.size = Pt(11)
    normal.paragraph_format.space_after = Pt(6)
    normal.paragraph_format.line_spacing = 1.10

    for name, size, color, before, after in [
        ("Heading 1", 16, "2E74B5", 16, 8),
        ("Heading 2", 13, "2E74B5", 12, 6),
        ("Heading 3", 12, "1F4D78", 8, 4),
    ]:
        style = styles[name]
        style.font.name = "Microsoft YaHei"
        style._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
        style.font.size = Pt(size)
        style.font.color.rgb = RGBColor.from_string(color)
        style.font.bold = True
        style.paragraph_format.space_before = Pt(before)
        style.paragraph_format.space_after = Pt(after)


def add_title(doc):
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(4)
    run = p.add_run("MSR5000 磁栅尺采购与接入方案汇报")
    run.font.name = "Microsoft YaHei"
    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    run.font.size = Pt(20)
    run.font.bold = True
    run.font.color.rgb = RGBColor(11, 37, 69)

    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(14)
    r = p.add_run("用于拮抗式 SMA 实验平台的位移真值采集")
    r.font.name = "Microsoft YaHei"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(11)
    r.font.color.rgb = RGBColor(85, 85, 85)


def add_meta_table(doc):
    table = doc.add_table(rows=4, cols=2)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    set_col_widths(table, [1.45, 4.85])
    rows = [
        ("汇报对象", "导师/课题组"),
        ("实验平台", "拮抗式 SMA 丝驱动直线运动平台"),
        ("拟采购器件", "MSR5000 读数头 + MS50 磁条，约 420 元"),
        ("采购目的", "获取滑块位移真值，用于实验标定、控制评估和后续 PINN 自感知建模"),
    ]
    for row, (k, v) in zip(table.rows, rows):
        row.cells[0].text = k
        row.cells[1].text = v
        set_cell_shading(row.cells[0], "F2F4F7")
        for c in row.cells:
            c.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(c)
            for p in c.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.name = "Microsoft YaHei"
                    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
                    run.font.size = Pt(10.5)


def add_bullets(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Bullet")
        p.paragraph_format.space_after = Pt(4)
        p.add_run(item)


def add_numbered(doc, items):
    for item in items:
        p = doc.add_paragraph(style="List Number")
        p.paragraph_format.space_after = Pt(4)
        p.add_run(item)


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table)
    set_col_widths(table, widths)
    hdr = table.rows[0].cells
    for cell, text in zip(hdr, headers):
        cell.text = text
        set_cell_shading(cell, "E8EEF5")
        set_cell_margins(cell)
    for row in rows:
        cells = table.add_row().cells
        for cell, text in zip(cells, row):
            cell.text = text
            set_cell_margins(cell)
    for row in table.rows:
        for cell in row.cells:
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            for p in cell.paragraphs:
                p.paragraph_format.space_after = Pt(2)
                for run in p.runs:
                    run.font.name = "Microsoft YaHei"
                    run._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
                    run.font.size = Pt(9.8)
    return table


def add_callout(doc, text):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    set_table_borders(table, "D5A400", "8")
    cell = table.cell(0, 0)
    set_cell_shading(cell, "FFF7D6")
    set_cell_margins(cell, top=120, bottom=120, start=160, end=160)
    p = cell.paragraphs[0]
    p.paragraph_format.space_after = Pt(0)
    r = p.add_run(text)
    r.font.name = "Microsoft YaHei"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(10.5)
    r.font.bold = True
    r.font.color.rgb = RGBColor(89, 66, 0)


def build():
    doc = Document()
    set_doc_styles(doc)
    add_title(doc)
    add_meta_table(doc)

    doc.add_heading("一、我的选型结论", level=1)
    doc.add_paragraph(
        "我建议本阶段购买 MSR5000 磁栅尺作为位移采集传感器，用来给拮抗式 SMA 平台提供独立的位移真值。"
        "这不是最终论文里要依赖的唯一测量方式，而是先把实验数据采集闭环搭起来：有电流、电压、电阻和位移，后面才能训练和验证 PINN/自感知位移估计模型。"
    )
    add_callout(
        doc,
        "一句话理由：激光位移传感器虽然精度高，但价格大约一万多；MSR5000 约 420 元，分辨率达到微米级，已经足够支撑当前 SMA 位移实验和论文数据采集。"
    )

    doc.add_heading("二、为什么这个传感器适合我的平台", level=1)
    add_bullets(
        doc,
        [
            "我的平台是直线滑块结构，测量对象是一维位移，磁栅尺正好适合这种线性运动测量。",
            "磁条可以贴在中间运动滑块上，读数头固定在中央底座侧面，不会改变 SMA 丝的受力路径。",
            "MSR5000 支持 A/B/Z 编码输出，后续可以直接进入 ESP32/STM32 计数，数据能和电流、电压同步记录。",
            "相比激光传感器，它对滑块表面颜色、反光、倾斜角度不敏感，机械安装调好以后重复性更稳定。",
            "价格低，第一版实验可以快速落地；如果后续论文审稿或基金条件需要，再用高端激光传感器做补充对照。"
        ]
    )

    doc.add_heading("三、和激光位移传感器的对比", level=1)
    add_table(
        doc,
        ["项目", "MSR5000 磁栅尺", "高精度激光位移传感器"],
        [
            ("价格", "约 420 元，适合快速搭建实验系统", "一万多元，成本压力明显更大"),
            ("测量方式", "磁条随滑块运动，读数头固定，输出 A/B/Z 位移脉冲", "非接触光学测量，对准滑块表面"),
            ("对平台适配", "非常适合一维直线滑块", "也能用，但安装空间、反光面和角度更敏感"),
            ("精度需求", "2-5 μm 级别已满足 SMA 平台建模和标定", "精度更高，但当前阶段可能性能过剩"),
            ("环境影响", "主要注意间隙、平行度、强磁干扰", "容易受表面反光、颜色、倾斜、环境光影响"),
            ("论文作用", "足够作为位移真值，用于训练/验证模型", "适合后续做高精度对照或补充验证"),
        ],
        [1.25, 2.7, 2.55],
    )

    doc.add_heading("四、建议采购参数", level=1)
    add_table(
        doc,
        ["参数", "建议选择", "原因"],
        [
            ("型号", "MSR5000 读数头 + MS50 磁条", "读数头和磁条必须成套购买，避免只有读数头没有磁条"),
            ("供电", "5 V", "方便从控制板 5 V 电源供电"),
            ("输出", "TTL，A/B/Z 三相信号", "比 RS422 少一个接收芯片，第一版接 ESP32 更快"),
            ("分辨率", "优先 5 μm；如果价格差不多选 2 μm", "5 μm 已经够用，2 μm有更高裕量"),
            ("磁条长度", "100 mm 或 150 mm", "覆盖滑块行程并留出安装余量"),
            ("出线", "选择不干涉 SMA 丝和滑块运动的方向", "避免线缆拖拽影响位移和受力"),
        ],
        [1.35, 2.1, 3.05],
    )

    doc.add_heading("五、接入我的实验系统的方式", level=1)
    doc.add_paragraph("计划采用“磁栅尺 -> 单片机计数 -> USB/串口上传电脑”的方案。这样位移数据可以和 SMA 电流、电压、电阻数据在同一时间轴下保存。")
    add_table(
        doc,
        ["MSR5000 线缆", "连接到控制板", "说明"],
        [
            ("红线", "+5V", "传感器供电"),
            ("黑线", "GND", "与控制板共地"),
            ("绿线 A", "ESP32 GPIO32，前面加电平转换/分压", "A 相脉冲"),
            ("白线 B", "ESP32 GPIO33，前面加电平转换/分压", "B 相脉冲，用于判断方向"),
            ("黄线 Z", "ESP32 GPIO34，前面加电平转换/分压", "零位/参考脉冲，可选接入"),
            ("屏蔽线", "GND 或外壳地", "降低电磁干扰"),
        ],
        [1.45, 2.25, 2.8],
    )
    doc.add_paragraph(
        "注意：ESP32 的 IO 是 3.3 V，若 MSR5000 选择 5 V TTL 输出，A/B/Z 不能直接接 ESP32。"
        "第一版可以每路用 10 kΩ + 20 kΩ 分压，把 5 V 信号降到约 3.3 V；如果后面采样频率和抗干扰要求更高，再换成专门的电平转换芯片。"
    )

    doc.add_heading("六、安装方案", level=1)
    add_numbered(
        doc,
        [
            "磁条贴在中间运动滑块侧面，保证磁条方向与滑块运动方向平行。",
            "读数头固定在中央底座侧面，读数头不随滑块运动。",
            "读数头与磁条之间保持厂家推荐间隙，优先控制在 0.5-1.0 mm 左右。",
            "读数头支架单独设计，尽量用腰孔或微调槽，方便调节平行度和间隙。",
            "传感器线缆远离 SMA 加热线和 PWM 大电流回路，必要时用屏蔽线并单点接地。",
        ]
    )

    doc.add_heading("七、可能风险和处理办法", level=1)
    add_table(
        doc,
        ["风险", "影响", "处理办法"],
        [
            ("读数头和磁条间隙不稳定", "位移脉冲丢失或噪声增大", "设计可调支架，装配时用塞尺或薄片控制间隙"),
            ("A/B/Z 电平不匹配", "可能损坏 ESP32 或读数异常", "确认 TTL 输出电压，进入 MCU 前加分压或电平转换"),
            ("SMA 加热电流干扰编码信号", "位移数据出现跳变", "传感器线远离功率线，A/B/Z 加上屏蔽和地线规划"),
            ("磁条长度不够", "滑块接近端部时无法测量", "直接购买 100 mm 或 150 mm 磁条"),
            ("只买到读数头没有磁条", "无法使用", "下单前确认包含 MSR5000 读数头和 MS50 磁条"),
        ],
        [1.7, 2.0, 2.8],
    )

    doc.add_heading("八、采购前向商家确认的话术", level=1)
    doc.add_paragraph("我会向商家确认以下内容：")
    add_callout(
        doc,
        "这个 420 元是否包含 MSR5000 读数头和 MS50 磁条？我要 5 V 供电、TTL 输出、A/B/Z 三相信号，分辨率 5 μm 或 2 μm，可以接 ESP32 做位移采集吗？请提供线序说明。"
    )

    doc.add_heading("九、购买后的验证计划", level=1)
    add_numbered(
        doc,
        [
            "先不接 SMA 加热，只移动滑块，验证 A/B 相计数方向和位移换算是否正确。",
            "用游标卡尺或机械限位移动一个已知距离，检查磁栅尺读数误差。",
            "接入 SMA 加热但低功率运行，观察位移信号是否受 PWM 干扰。",
            "正式实验时同步记录 PWM、电流、电压、电阻和位移，形成第一批模型训练数据。",
        ]
    )

    doc.add_paragraph()
    p = doc.add_paragraph()
    p.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    r = p.add_run("汇报人：彭智远")
    r.font.name = "Microsoft YaHei"
    r._element.rPr.rFonts.set(qn("w:eastAsia"), "Microsoft YaHei")
    r.font.size = Pt(10.5)

    doc.core_properties.title = "MSR5000 磁栅尺采购与接入方案汇报"
    doc.core_properties.subject = "SMA实验平台位移传感器采购说明"
    doc.core_properties.author = "彭智远"
    doc.save(OUT)


if __name__ == "__main__":
    build()
