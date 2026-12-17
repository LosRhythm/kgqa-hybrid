# -*- coding: utf-8 -*-
"""Draw the system architecture and the learning-curve figure."""
import os
from PIL import Image, ImageDraw, ImageFont

HERE = os.path.dirname(os.path.abspath(__file__))
FIG = os.path.join(HERE, "figures")
os.makedirs(FIG, exist_ok=True)

FONT = r"C:\Windows\Fonts\msyh.ttc"
FONT_BOLD = r"C:\Windows\Fonts\msyhbd.ttc"


def f(size, bold=False):
    return ImageFont.truetype(FONT_BOLD if bold else FONT, size)


def center_text(draw, box, text, font, fill="#1f3328", line_gap=6):
    x0, y0, x1, y1 = box
    lines = text.split("\n")
    heights = []
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        heights.append(bbox[3] - bbox[1])
    total = sum(heights) + line_gap * (len(lines) - 1)
    y = y0 + (y1 - y0 - total) / 2
    for line, h in zip(lines, heights):
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        draw.text((x0 + (x1 - x0 - w) / 2, y - bbox[1]), line, font=font, fill=fill)
        y += h + line_gap


def arrow(draw, p1, p2, color="#4b6b5a", width=4, head=14):
    import math

    x1, y1 = p1
    x2, y2 = p2
    draw.line([p1, p2], fill=color, width=width)
    angle = math.atan2(y2 - y1, x2 - x1)
    for da in (2.55, -2.55):
        xa = x2 + head * math.cos(angle + da)
        ya = y2 + head * math.sin(angle + da)
        draw.line([(x2, y2), (xa, ya)], fill=color, width=width)


def dashed_arrow(draw, p1, p2, color="#9a6b2f", width=4, head=14, dash=14):
    import math

    x1, y1 = p1
    x2, y2 = p2
    dist = math.hypot(x2 - x1, y2 - y1)
    n = max(1, int(dist // (dash * 2)))
    for i in range(n):
        t0 = i * 2 * dash / dist
        t1 = min(1.0, (i * 2 + 1) * dash / dist)
        draw.line(
            [(x1 + (x2 - x1) * t0, y1 + (y2 - y1) * t0), (x1 + (x2 - x1) * t1, y1 + (y2 - y1) * t1)],
            fill=color,
            width=width,
        )
    arrow(draw, (x1 + (x2 - x1) * 0.94, y1 + (y2 - y1) * 0.94), p2, color=color, width=width, head=head)


def box(draw, xy, title, subtitle, fill, border, title_color="#163326"):
    draw.rounded_rectangle(xy, radius=18, fill=fill, outline=border, width=3)
    x0, y0, x1, y1 = xy
    center_text(draw, (x0 + 10, y0 + 14, x1 - 10, y0 + 78), title, f(25, True), title_color)
    center_text(draw, (x0 + 12, y0 + 76, x1 - 12, y1 - 14), subtitle, f(17), "#4c6255", line_gap=3)


def architecture():
    W, H = 1680, 900
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)

    # Section backgrounds
    d.rounded_rectangle((40, 60, W - 40, 390), radius=24, fill="#f4faf6", outline="#d9e9df", width=2)
    d.rounded_rectangle((40, 500, W - 40, 910), radius=24, fill="#f5f9fc", outline="#d9e5ef", width=2)
    center_text(d, (55, 70, 300, 112), "离线训练阶段", f(24, True), "#0d6b46")
    center_text(d, (55, 510, 300, 552), "在线推理阶段", f(24, True), "#0f5f73")

    # Offline boxes
    y0, y1 = 135, 335
    boxes = [
        (75, "MetaQA 2-hop", "知识图谱 + 问答对\n210 个问句模板", "#ffffff", "#b9d9c7"),
        (345, "模板意图推断", "枚举 2 跳路径\n以答案集 F1 选关系序列", "#ffffff", "#b9d9c7"),
        (615, "语义意图编码器", "词/字符 n-gram\n朴素贝叶斯", "#ffffff", "#b9d9c7"),
        (885, "对比检索增强", "模板 TF-IDF 检索\n正例 vs 困难负例", "#ffffff", "#b9d9c7"),
        (1155, "遗传校准", "500 条小样本\n搜索融合权重", "#fffdf7", "#e4c98e"),
        (1425, "模型与索引", "意图概率 · 检索库\n融合权重", "#eef8f2", "#8dc0a4"),
    ]
    for x, title, sub, fill, border in boxes:
        box(d, (x, y0, x + 220, y1), title, sub, fill, border)
    for x in (295, 565, 835, 1105, 1375):
        arrow(d, (x + 2, (y0 + y1) // 2), (x + 48, (y0 + y1) // 2))

    # Online boxes
    y2, y3 = 575, 775
    online = [
        (75, "自然语言问题", "主题实体\n关系语义", "#ffffff", "#b9d2e3"),
        (345, "实体链接", "方括号标注\n最长实体匹配", "#ffffff", "#b9d2e3"),
        (615, "意图分布融合", "语义编码 + 检索\n+ 类别先验", "#ffffff", "#b9d2e3"),
        (885, "启发式路径搜索", "A* 风格最佳优先\n意图前缀约束", "#ffffff", "#b9d2e3"),
        (1155, "答案与证据", "候选答案\n显式路径链", "#ffffff", "#b9d2e3"),
        (1425, "Web 前端", "输入与展示\n置信度提示", "#eef6fb", "#9dc4dc"),
    ]
    for x, title, sub, fill, border in online:
        box(d, (x, y2, x + 220, y3), title, sub, fill, border)
    for x in (295, 565, 835, 1105, 1375):
        arrow(d, (x + 2, (y2 + y3) // 2), (x + 48, (y2 + y3) // 2))

    # Knowledge graph capsule feeding the search box from below.
    d.rounded_rectangle((760, 815, 1220, 875), radius=18, fill="#eaf3fb", outline="#9dc4dc", width=3)
    center_text(d, (770, 820, 1210, 870), "知识图谱：43,234 实体 · 134,741 三元组 · 9 关系", f(18), "#0f5f73")
    arrow(d, (990, 815), (990, 780), color="#5c86a2", width=4)
    # vertical link from offline model to online fusion
    dashed_arrow(d, (1300, 340), (815, 570), color="#b07920", width=4, head=16)
    center_text(d, (1210, 430, 1450, 465), "加载模型与索引", f(18, True), "#9a6b2f")
    img.save(os.path.join(FIG, "architecture.png"))
    print("saved architecture.png")


def line_chart():
    """Learning curve from final experiment means."""
    import math

    W, H = 1400, 860
    img = Image.new("RGB", (W, H), "#ffffff")
    d = ImageDraw.Draw(img)
    left, right, top, bottom = 150, 1280, 90, 690
    # axes
    d.line([(left, top), (left, bottom)], fill="#3e5146", width=3)
    d.line([(left, bottom), (right, bottom)], fill="#3e5146", width=3)
    ks = [5, 10, 20, 50, 100]
    # data from experiments (percent)
    nb = [82.06, 91.33, 95.21, 98.41, 98.99]
    ret = [65.58, 86.68, 94.74, 99.49, 100.00]
    full = [83.92, 94.04, 97.85, 99.89, 100.00]
    # y range 60-100
    def ypos(v):
        return bottom - (v - 60) / 40 * (bottom - top)

    def xpos(k):
        # log scale from 5 to 100
        lo, hi = math.log(5), math.log(100)
        return left + (math.log(k) - lo) / (hi - lo) * (right - left)

    # grid and y ticks
    for v in [60, 70, 80, 90, 100]:
        y = ypos(v)
        d.line([(left, y), (right, y)], fill="#e8eee9", width=2)
        center_text(d, (35, y - 22, 130, y + 18), f"{v}%", f(20), "#54665b")
    for k in ks:
        x = xpos(k)
        d.line([(x, bottom), (x, bottom + 8)], fill="#3e5146", width=2)
        center_text(d, (x - 50, bottom + 18, x + 50, bottom + 58), str(k), f(20), "#3e5146")
    center_text(d, (550, bottom + 62, 850, bottom + 104), "每个意图的训练样本数 K", f(23, True), "#263c30")
    # y label vertical not easy; put at top-left
    center_text(d, (left - 105, 30, left + 250, 75), "测试集意图准确率（%）", f(23, True), "#263c30")

    def polyline(values, color, width=5):
        pts = [(xpos(k), ypos(v)) for k, v in zip(ks, values)]
        d.line(pts, fill=color, width=width, joint="curve")
        for p in pts:
            d.ellipse((p[0] - 8, p[1] - 8, p[0] + 8, p[1] + 8), fill=color, outline="#ffffff", width=2)

    polyline(nb, "#6b7c91", width=4)
    polyline(ret, "#c0842f", width=4)
    polyline(full, "#0d6b46", width=6)
    # legend
    lx, ly = 760, 430
    items = [("仅语义编码器（NB）", "#6b7c91"), ("仅对比检索", "#c0842f"), ("语义 + 检索 + GA 校准", "#0d6b46")]
    for i, (label, color) in enumerate(items):
        y = ly + i * 46
        d.line([(lx, y + 15), (lx + 55, y + 15)], fill=color, width=5)
        d.ellipse((lx + 21, y + 9, lx + 33, y + 21), fill=color)
        center_text(d, (lx + 75, y - 8, lx + 460, y + 40), label, f(20), "#2b3f33")
    # annotations at selected points
    for k, v, txt in [(20, full[2], "97.85%"), (50, full[3], "99.89%"), (5, full[0], "83.92%")]:
        x, y = xpos(k), ypos(v)
        center_text(d, (x - 60, y - 48, x + 60, y - 14), txt, f(18, True), "#0d6b46")
    img.save(os.path.join(FIG, "learning_curve.png"))
    print("saved learning_curve.png")


if __name__ == "__main__":
    architecture()
    line_chart()
