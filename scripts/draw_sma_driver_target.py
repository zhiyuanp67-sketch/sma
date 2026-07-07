from pathlib import Path
from PIL import Image, ImageDraw, ImageFont


OUT = Path(r"C:\Users\21132\Documents\AGENTS。md\docs\sma_dual_driver_target.png")


def get_font(size):
    for p in [r"C:\Windows\Fonts\msyh.ttc", r"C:\Windows\Fonts\simhei.ttf", r"C:\Windows\Fonts\arial.ttf"]:
        try:
            return ImageFont.truetype(p, size)
        except Exception:
            pass
    return ImageFont.load_default()


W, H = 1800, 1120
img = Image.new("RGB", (W, H), "white")
d = ImageDraw.Draw(img)

f_title = get_font(42)
f_h = get_font(30)
f = get_font(24)
f_s = get_font(20)

BLACK = (20, 20, 20)
GRAY = (105, 105, 105)
BLUE = (0, 72, 170)
RED = (185, 35, 35)
GREEN = (20, 125, 55)


def wire(points, width=5):
    for (x1, y1), (x2, y2) in zip(points, points[1:]):
        if x1 != x2 and y1 != y2:
            raise ValueError(f"wire must be orthogonal: {(x1, y1)} -> {(x2, y2)}")
        d.line((x1, y1, x2, y2), fill=GREEN, width=width)


def dot(x, y):
    d.ellipse((x - 7, y - 7, x + 7, y + 7), fill=GREEN)


def text(x, y, s, font=None, fill=BLACK):
    d.text((x, y), s, font=font or f_s, fill=fill)


def ground(x, y):
    wire([(x, y), (x, y + 20)], 4)
    d.line((x - 28, y + 20, x + 28, y + 20), fill=BLACK, width=3)
    d.line((x - 19, y + 32, x + 19, y + 32), fill=BLACK, width=3)
    d.line((x - 10, y + 44, x + 10, y + 44), fill=BLACK, width=3)


def resistor_h(x, y, name, value):
    # x,y are center
    d.rectangle((x - 55, y - 18, x + 55, y + 18), outline=RED, width=4)
    text(x - 58, y - 62, name, f_s, BLUE)
    text(x - 42, y + 25, value, f_s, BLUE)
    return (x - 55, y), (x + 55, y)


def resistor_v(x, y, name, value):
    # x,y are center
    d.rectangle((x - 18, y - 55, x + 18, y + 55), outline=RED, width=4)
    text(x + 28, y - 45, name, f_s, BLUE)
    text(x + 28, y - 12, value, f_s, BLUE)
    return (x, y - 55), (x, y + 55)


def connector(x, y, name):
    # x,y upper-left
    d.rectangle((x, y, x + 110, y + 145), outline=RED, width=4)
    text(x + 125, y + 20, name, f_s, BLUE)
    text(x + 18, y + 25, "1", f_s)
    text(x + 18, y + 90, "2", f_s)
    pin1 = (x, y + 40)
    pin2 = (x, y + 105)
    wire([(pin1[0] - 95, pin1[1]), pin1])
    wire([(pin2[0] - 95, pin2[1]), pin2])
    text(pin1[0] - 155, pin1[1] - 27, "VCC2", f_s, BLUE)
    dot(pin1[0] - 95, pin1[1])
    return pin1, pin2


def nmos(x, y, name):
    # Simplified rectangular MOS symbol. x,y center.
    d.rectangle((x - 55, y - 75, x + 55, y + 75), outline=RED, width=4)
    text(x - 62, y - 122, name, f_s, BLUE)
    text(x - 54, y - 96, "AO3400A", f_s, BLUE)
    text(x + 68, y - 52, "D", f_s)
    text(x + 68, y + 35, "S", f_s)
    text(x - 115, y - 12, "G", f_s)
    drain = (x, y - 115)
    source = (x, y + 115)
    gate = (x - 130, y)
    wire([drain, (x, y - 75)])
    wire([(x, y + 75), source])
    wire([gate, (x - 55, y)])
    return drain, source, gate


def channel(y0, name, pwm, qname, jname, rgate, rpull, curr, sense):
    text(90, y0 - 70, name, f_h, BLACK)

    # Connector on left, MOS in middle, sense resistor on right.
    _, j_pin2 = connector(240, y0, jname)
    drain, source, gate = nmos(650, y0 + 105, qname)

    # J pin2 to MOS drain, all orthogonal.
    wire([j_pin2, (j_pin2[0] - 45, j_pin2[1]), (j_pin2[0] - 45, drain[1]), drain])
    text(390, y0 + 8, f"{jname} 2脚 -> {qname} D", f_s, BLUE)

    # MOS source to current node and sense resistor.
    curr_x = 945
    wire([source, (source[0], y0 + 290), (curr_x, y0 + 290)])
    dot(curr_x, y0 + 290)
    text(curr_x + 20, y0 + 260, curr, f_s, BLUE)

    top, bottom = resistor_v(curr_x + 145, y0 + 370, sense, "0.1Ω / 1W")
    wire([(curr_x, y0 + 290), (curr_x + 145, y0 + 290), top])
    ground(bottom[0], bottom[1])
    text(curr_x + 230, y0 + 315, f"{curr} 接 AD8226 +IN", f_s, GRAY)

    # Gate series resistor and pull-down.
    left_gate = (gate[0] - 280, gate[1])
    r1, r2 = resistor_h(gate[0] - 165, gate[1], rgate, "100Ω")
    wire([left_gate, r1])
    wire([r2, gate])
    text(left_gate[0] - 5, left_gate[1] - 30, pwm, f_s, BLUE)

    dot(gate[0] - 45, gate[1])
    top_pd, bottom_pd = resistor_v(gate[0] - 45, gate[1] + 130, rpull, "100kΩ")
    wire([(gate[0] - 45, gate[1]), top_pd])
    ground(bottom_pd[0], bottom_pd[1])


text(360, 28, "左右 SMA 独立 PWM 驱动目标原理图", f_title, BLACK)
text(115, 90, "按这个图把原来的 J_SMA_L -> CURR1、J_SMA_R -> CURR2 两根线切开，中间插入 Q3/Q4。所有连线都是水平/垂直直线。", f, GRAY)

channel(
    y0=210,
    name="左路 SMA_L",
    pwm="SMA_L_PWM",
    qname="Q3",
    jname="J_SMA_L",
    rgate="R2",
    rpull="R10",
    curr="CURR1",
    sense="R_SENSE_L",
)

channel(
    y0=620,
    name="右路 SMA_R",
    pwm="SMA_R_PWM",
    qname="Q4",
    jname="J_SMA_R",
    rgate="R8",
    rpull="R11",
    curr="CURR2",
    sense="R_SENSE_R",
)

d.rectangle((90, 1000, 1710, 1085), outline=BLACK, width=3)
text(115, 1018, "只改这两条主线：", f_h, BLACK)
text(390, 1020, "J_SMA_L 2脚 -> Q3 D -> Q3 S -> CURR1 -> R_SENSE_L -> GND", f_s, BLACK)
text(390, 1052, "J_SMA_R 2脚 -> Q4 D -> Q4 S -> CURR2 -> R_SENSE_R -> GND", f_s, BLACK)

OUT.parent.mkdir(parents=True, exist_ok=True)
img.save(OUT)
print(OUT)
