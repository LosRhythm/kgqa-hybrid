# -*- coding: utf-8 -*-
"""Build the course paper from the official template."""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_ALIGN_VERTICAL
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
TEMPLATE = os.environ.get("PAPER_TEMPLATE", os.path.join(HERE, "template.docx"))
OUT = os.environ.get(
    "PAPER_OUT",
    os.path.join(os.path.dirname(ROOT), "202425220316_骆韵森_语义引导与检索增强的知识图谱多跳问答系统.docx"),
)
FIG = os.path.join(HERE, "figures")

W_CN = RGBColor(0, 0, 0)
GRAY = RGBColor(0x55, 0x55, 0x55)
BLUE = RGBColor(0, 0, 0xFF)


def set_east_asia(rpr, cn):
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.insert(0, rfonts)
    rfonts.set(qn("w:eastAsia"), cn)


def add_run(p, text, cn="宋体", size=10.5, bold=False, italic=False,
            color=None, ascii_font="Times New Roman", underline=None):
    run = p.add_run(text)
    run.font.name = ascii_font
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    if color is not None:
        run.font.color.rgb = color
    if underline is not None:
        run.font.underline = underline
    set_east_asia(run._element.get_or_add_rPr(), cn)
    return run


def add_style(doc, name, cn, size, bold=False, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              first=None, left=None, hanging=None, line=1.5, before=0, after=3,
              keep_next=False, ascii_font="Times New Roman", color=W_CN):
    st = doc.styles.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
    st.base_style = doc.styles["Normal"]
    st.font.name = ascii_font
    st.font.size = Pt(size)
    st.font.bold = bold
    st.font.color.rgb = color
    set_east_asia(st.element.get_or_add_rPr(), cn)
    pf = st.paragraph_format
    pf.alignment = align
    if first is not None:
        pf.first_line_indent = Pt(first)
    if left is not None:
        pf.left_indent = Pt(left)
    if hanging is not None:
        pf.left_indent = Pt(hanging)
        pf.first_line_indent = Pt(-hanging)
    pf.line_spacing = line
    pf.space_before = Pt(before)
    pf.space_after = Pt(after)
    pf.keep_with_next = keep_next
    return st


def shade(cell, fill):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = tcPr.find(qn("w:shd"))
    if shd is None:
        shd = OxmlElement("w:shd")
        tcPr.append(shd)
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:color"), "auto")
    shd.set(qn("w:fill"), fill)


def set_cell(cell, text, bold=False, size=9, align=WD_ALIGN_PARAGRAPH.CENTER,
             shade_fill=None, cn="宋体"):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    p.paragraph_format.space_before = Pt(1)
    p.paragraph_format.space_after = Pt(1)
    p.paragraph_format.line_spacing = 1.0
    for r in list(p.runs):
        p._p.remove(r._element)
    add_run(p, str(text), cn=cn, size=size, bold=bold)
    if shade_fill:
        shade(cell, shade_fill)


def main():
    doc = Document(TEMPLATE)
    paras = doc.paragraphs

    # ---------------- cover ----------------
    # Title paragraph
    p3 = paras[3]
    for r in list(p3.runs):
        p3._p.remove(r._element)
    add_run(p3, "语义引导与检索增强的知识图谱多跳问答系统", cn="黑体", size=20, bold=True, color=BLUE)

    # Remove the "（模版格式）" line.
    p4 = paras[4]
    p4._element.getparent().remove(p4._element)

    def rebuild_field(p, label, value="", label_size=15, value_size=15,
                      trailing=18, label_cn="宋体"):
        for r in list(p.runs):
            p._p.remove(r._element)
        add_run(p, label, cn=label_cn, size=label_size, bold=True)
        if value:
            add_run(p, value, cn="宋体", size=value_size, bold=True, underline=True)
        if trailing:
            add_run(p, " " * trailing, cn="宋体", size=value_size, bold=True, underline=True)

    rebuild_field(paras[8], "学    院：", "数学与信息学院（软件学院）", trailing=8)
    rebuild_field(paras[9], "专    业：", "软件工程（2024级）", trailing=22)
    rebuild_field(paras[10], "姓    名：", "骆韵森", trailing=18)
    rebuild_field(paras[11], "学    号：", "202425220316", trailing=16)

    # 指导教师 line: keep "职称" un-underlined.
    p12 = paras[12]
    for r in list(p12.runs):
        p12._p.remove(r._element)
    add_run(p12, "指导教师：", cn="宋体", size=15, bold=True)
    add_run(p12, "王美华", cn="宋体", size=15, bold=True, underline=True)
    add_run(p12, "    职称    ", cn="宋体", size=15, bold=True)
    add_run(p12, "副教授", cn="宋体", size=15, bold=True, underline=True)

    rebuild_field(paras[13], "GitHub网址：", "https://github.com/LosRhythm/kgqa-hybrid",
                  value_size=11, trailing=0)
    rebuild_field(paras[14], "拟投期刊：", "无", value_size=15, trailing=34)
    rebuild_field(paras[15], "提交日期：", "2026年12月17日", value_size=15, trailing=0)

    # Delete the old body (from the "注意" paragraph onward).
    for p in paras[17:]:
        p._element.getparent().remove(p._element)
    doc.add_page_break()

    # ---------------- styles ----------------
    add_style(doc, "Paper Title", "黑体", 18, bold=True, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.2, before=0, after=6)
    add_style(doc, "Paper Author", "宋体", 10.5, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.2, before=0, after=2)
    add_style(doc, "Paper Affiliation", "宋体", 9, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.2, before=0, after=10, color=GRAY)
    add_style(doc, "Paper H1", "黑体", 14, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              line=1.2, before=16, after=8, keep_next=True)
    add_style(doc, "Paper H2", "黑体", 11.5, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              line=1.2, before=10, after=4, keep_next=True)
    add_style(doc, "Paper Body", "宋体", 10.5, first=21, line=1.5, before=0, after=3)
    add_style(doc, "Paper Body No Indent", "宋体", 10.5, line=1.5, before=0, after=3)
    add_style(doc, "Paper List", "宋体", 10.5, align=WD_ALIGN_PARAGRAPH.JUSTIFY,
              left=21, line=1.5, before=0, after=3)
    add_style(doc, "Paper Abstract Label", "宋体", 10.5, bold=True,
              align=WD_ALIGN_PARAGRAPH.LEFT, line=1.3, before=10, after=2)
    add_style(doc, "Paper Abstract", "宋体", 9.5, first=19, line=1.3, before=0, after=2)
    add_style(doc, "Paper Keywords", "宋体", 9.5, align=WD_ALIGN_PARAGRAPH.LEFT,
              line=1.3, before=4, after=4)
    add_style(doc, "Paper Caption", "宋体", 9, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.2, before=4, after=10)
    add_style(doc, "Paper Formula", "宋体", 10.5, align=WD_ALIGN_PARAGRAPH.CENTER,
              line=1.2, before=4, after=4, ascii_font="Cambria Math")
    add_style(doc, "Paper Code", "宋体", 9, align=WD_ALIGN_PARAGRAPH.LEFT,
              left=21, line=1.15, before=0, after=1, ascii_font="Consolas")
    add_style(doc, "Paper Ref", "宋体", 9, hanging=21, line=1.2, before=0, after=2)
    add_style(doc, "Paper Note", "宋体", 9, align=WD_ALIGN_PARAGRAPH.LEFT,
              line=1.2, before=2, after=2, color=GRAY)
    add_style(doc, "Paper Algo Title", "宋体", 9, bold=True, align=WD_ALIGN_PARAGRAPH.LEFT,
              line=1.2, before=6, after=2)

    def P(text, style="Paper Body"):
        return doc.add_paragraph(text, style=style)

    def Pseg(segments, style="Paper Body"):
        p = doc.add_paragraph(style=style)
        for text, bold in segments:
            add_run(p, text, bold=bold)
        return p

    def H1(text):
        return doc.add_paragraph(text, style="Paper H1")

    def H2(text):
        return doc.add_paragraph(text, style="Paper H2")

    def CAP(text, keep_next=False):
        p = doc.add_paragraph(text, style="Paper Caption")
        p.paragraph_format.keep_with_next = keep_next
        return p

    def FIGURE(filename, width_cm, caption):
        doc.add_picture(os.path.join(FIG, filename), width=Cm(width_cm))
        p = doc.paragraphs[-1]
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_before = Pt(6)
        p.paragraph_format.space_after = Pt(2)
        p.paragraph_format.keep_with_next = True
        CAP(caption)
        return p

    def set_table_borders(table):
        tblPr = table._tbl.tblPr
        borders = OxmlElement("w:tblBorders")
        for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
            el = OxmlElement("w:" + edge)
            el.set(qn("w:val"), "single")
            el.set(qn("w:sz"), "4")
            el.set(qn("w:space"), "0")
            el.set(qn("w:color"), "808080")
            borders.append(el)
        tblPr.append(borders)

    def TABLE(headers, rows, widths, caption, font_size=9, first_col_left=False):
        CAP(caption, keep_next=True)
        table = doc.add_table(rows=1, cols=len(headers))
        set_table_borders(table)
        table.alignment = WD_TABLE_ALIGNMENT.CENTER
        table.autofit = False
        header_cells = table.rows[0].cells
        for i, h in enumerate(headers):
            set_cell(header_cells[i], h, bold=True, size=font_size, shade_fill="E8F3EC")
        for row in rows:
            cells = table.add_row().cells
            for i, val in enumerate(row):
                align = WD_ALIGN_PARAGRAPH.LEFT if (first_col_left and i == 0) else WD_ALIGN_PARAGRAPH.CENTER
                set_cell(cells[i], val, size=font_size, align=align)
        for row in table.rows:
            for cell, w in zip(row.cells, widths):
                cell.width = Cm(w)
        # prevent rows from splitting across pages
        for row in table.rows:
            trPr = row._tr.get_or_add_trPr()
            cant = OxmlElement("w:cantSplit")
            trPr.append(cant)
        for row in table.rows[:-1]:
            for cell in row.cells:
                for para in cell.paragraphs:
                    para.paragraph_format.keep_with_next = True
        return table

    # ---------------- body ----------------
    doc.add_paragraph("语义引导与检索增强的知识图谱多跳问答系统", style="Paper Title")
    doc.add_paragraph("骆韵森", style="Paper Author")
    doc.add_paragraph("（华南农业大学 数学与信息学院（软件学院），广东 广州 510642）", style="Paper Affiliation")

    doc.add_paragraph("摘　要", style="Paper Abstract Label")
    P("知识图谱多跳问答要求系统在稀疏监督下识别问题意图，并在图谱中定位可解释的推理路径。现有端到端方法通常难以同时保证路径可解释性与低资源场景下的鲁棒性；当问句模板覆盖不足时，单一语义分类器容易把问题路由到错误的关系序列，产生“有路径依据但答非所问”的错误。本文设计并实现了一个融合语义意图识别、对比检索增强、遗传校准和启发式路径搜索的知识图谱多跳问答系统。系统首先以词级与字符级 n-gram 特征的朴素贝叶斯分类器估计关系意图分布，并以模板级 TF-IDF 检索和困难负例对比构造检索证据；随后用遗传算法在 500 条小样本校准集上搜索融合权重，将两路证据与类别先验融合；最后以意图后验为启发式，在知识图谱上执行最佳优先路径搜索，返回带显式证据链的答案及置信度。在 MetaQA 2-hop 的 14 872 条测试问题上，全量训练时意图准确率达到 100%；在每意图仅 5、10、20 条训练样本时，意图准确率分别为 83.92%、94.04% 和 97.85%，较仅使用语义分类器分别提升 1.86、2.71 和 2.64 个百分点；每意图 10 条样本时答案集 F1 为 95.14%。消融实验表明，对比检索与遗传校准在不同样本规模下具有互补作用；校准集达到 100 条后性能趋于稳定。系统采用 Python 标准库实现离线推理后端与 Web 前端，所有答案均可回溯到知识图谱路径，为低资源条件下的可解释问答提供了一种轻量方案。", style="Paper Abstract")
    P("关键词：知识图谱问答；多跳推理；检索增强；对比学习；遗传算法；启发式搜索", style="Paper Keywords")

    # ---------------- Section 1 ----------------
    H1("一、背景与目标")
    H2("1.1 研究背景")
    P("知识图谱以三元组形式描述实体及实体之间的关系，是语义搜索、智能问答和决策分析的重要基础设施[13]。基于知识图谱的问答（Knowledge Base Question Answering，KBQA）要求系统根据自然语言问题，在知识图谱中定位答案实体并给出可验证的推理依据。与单跳查询不同，多跳问题需要在多个关系上组合推理。例如“某导演执导的电影由谁编剧”这一问题，需要先沿 directed_by 的反向关系从导演到达电影，再沿 written_by 关系到达编剧。此类问题不仅考验语义理解，也考验符号搜索。")
    P("多跳 KGQA 面临三个相互关联的困难。其一是意图歧义：英语问句中 director、writer、actor、genre、language 等角色词经常共现，同一问句可能被映射到不同的关系序列；其二是监督稀疏：真实场景中难以获得大量逐条标注的关系路径，低资源条件下每个问句类型可能只有几条样本，语义分类器容易过拟合；其三是证据透明：端到端的表示学习或生成式方法虽然能够取得较高准确率，但中间推理过程不可见，难以判断答案是否真的由图谱路径支撑[4-5]。在生成式问答中，检索增强生成（Retrieval-Augmented Generation，RAG）通过引入外部证据缓解幻觉[7]，但如何把检索证据、语义分类和符号路径搜索结合起来，在低资源条件下仍然是一个值得研究的问题[8,14]。")
    P("MetaQA 是一个面向电影领域的多跳 KGQA 基准[1]。其二跳数据集包含 21 种问句类型、210 个模板，知识图谱包含 43 234 个实体、134 741 条三元组和 9 种关系。该数据集规模适中、答案可由 2 跳路径精确导出，且天然适合构造低资源学习曲线，因此本文将其作为实验平台。我们的目标是：在仅有少量标注样本的条件下，利用语义意图分类、对比检索和小样本校准获得可靠的关系意图分布，再通过启发式路径搜索返回带证据链的答案，最终实现一个可在 CPU 上离线运行的问答系统。")

    H2("1.2 相关工作")
    P("知识图谱问答的方法大致可以分为语义解析、表示学习和图神经网络/检索增强三类。语义解析方法将自然语言问题转换为逻辑形式或查询图，代表性工作包括 WebQSP[16] 和 ComplexWebQuestions[15]；这类方法可解释性强，但对问句改写和模板变化较敏感。表示学习方法将实体和关系映射到低维向量空间，例如 TransE[17] 及基于知识图谱嵌入的 EmbedKGQA[5]；它们能够较好地处理多跳关系，但推理路径通常需要额外的约束才能显式给出。图神经网络与迭代检索方法（如 GRAFT-Net[4]、PullNet[3]）把文本证据和图谱结构结合起来，在半开放领域问答中表现突出。此外，中间监督和神经状态机方法[6]通过引入推理路径监督提升了多跳问答的可解释性。综述文献[2]对这些方法进行了系统梳理。")
    P("检索增强与幻觉抑制是近年的研究热点。Lewis 等[7]提出的 RAG 将检索器与生成器联合训练，显著提升了知识密集型任务的性能；但检索结果中的噪声也可能误导生成器，产生与证据不一致的答案[8]。大语言模型与知识图谱结合的方法（如 Think-on-Graph[14]）尝试用图谱路径约束模型的推理过程，在开放域问答中展现出潜力。然而，这些方法通常依赖较强的语义编码器或大规模模型，在课程项目的 CPU 环境中不易复现。本文采用轻量的朴素贝叶斯分类器[11]、TF-IDF 检索[12]和困难负例对比[10]，在模板级别建模语义与检索证据，目的是在有限算力下获得可解释、可复现的基线。")
    P("小样本校准和遗传算法也是本文的重要组成。遗传算法[9]通过选择、交叉和变异在离散或非光滑目标上搜索参数，适合优化由 argmax 决策产生的非连续目标。对比学习[10]通过拉近正例、推远负例来改善表示质量；本文将其思想用于模板检索的困难负例加权。与需要大规模预训练的神经方法相比，本文方法参数少、训练快、可解释性强，更适合低资源、可复现的课程研究场景。")

    H2("1.3 研究目标与贡献")
    P("针对上述问题，本文设计并实现了一个语义引导与检索增强的知识图谱多跳问答系统。主要工作包括：（1）提出一种语义意图分类、模板级对比检索和小样本遗传校准相结合的意图分布估计方法，在每意图仅 5～20 条样本时明显优于单一分类器；（2）设计一种以意图前缀后验为启发式的最佳优先路径搜索算法，保证每个答案都能回溯到显式的图谱路径，并给出 Top-k 候选意图与置信度；（3）实现完整的离线训练与在线推理系统，包括模型训练脚本、知识图谱索引、Python 后端、Web 前端和评测脚本；（4）在 MetaQA 2-hop 的 14 872 条测试问题上进行系统实验，分析低资源学习曲线、消融、校准样本量、搜索预算和置信度阈值的影响。")
    P("需要说明的是，本文的重点不是提出新的神经网络结构，而是面向课程项目的低资源、可解释和可复现需求，给出一个工程上可落地的混合方案；因此，方法中的语义编码器、检索器和搜索算法都保持轻量，便于在 CPU 上运行和修改。")

    # ---------------- Section 2 ----------------
    H1("二、相关技术与工具准备")
    H2("2.1 编程语言与环境")
    P("本文系统使用 Python 3.12.14 和 NumPy 2.3.5 实现。实验环境为 Windows 11，Intel Core Ultra 7 270K Plus（24 核）处理器、32 GB 内存，无 GPU。后端 HTTP 服务基于 Python 标准库的 ThreadingHTTPServer，前端使用原生 HTML/CSS/JavaScript，不依赖 Flask、PyTorch 或外部 API。这样做的考虑是：课程项目需要便于安装、运行和演示，且模型规模较小，CPU 足以完成训练和推理。")
    P("系统的主要依赖只有 NumPy；知识图谱以文本文件加载到内存，模型以 JSON 格式保存，便于检查和复现。全量训练、校准和测试评估在 CPU 上均可在秒级到十秒级完成。")

    H2("2.2 知识图谱与数据集")
    P("MetaQA 的电影知识图谱包含 43 234 个实体、134 741 条三元组和 9 种关系，关系包括 directed_by、written_by、starred_actors、has_genre、in_language、release_year、has_tags、has_imdb_rating 和 has_imdb_votes。2-hop 问句分为 21 种关系意图，每种意图对应 10 个问句模板，共 210 个模板；每个模板以不同的电影实体实例化出大量问题。训练集、验证集和测试集分别包含 118 980、14 872 和 14 872 条问答对，统计如表 1 所示。")
    TABLE(
        ["项目", "数值"],
        [
            ["实体数", "43 234"],
            ["三元组数", "134 741"],
            ["关系类型数", "9"],
            ["问句意图数", "21"],
            ["问句模板数", "210"],
            ["训练 / 验证 / 测试问题数", "118 980 / 14 872 / 14 872"],
        ],
        [6.0, 7.0],
        "表 1  MetaQA 2-hop 数据集统计",
        first_col_left=True,
    )
    P("本文只使用 2-hop 的 vanilla 文本数据；1-hop 和 3-hop 数据以及 NTM 改写版本留作后续工作。问题中的主题实体在原始数据中以方括号标出，例如 [Yuriy Norshteyn]，评测时我们直接使用该标注做实体链接，以隔离语义意图识别和路径搜索的影响；在线界面同时支持不标注实体的输入，此时使用最长实体名匹配。")
    P("原始问答对只提供问题与答案，没有显式的关系意图标签。本文采用远程监督方式从训练数据中恢复模板级意图，具体过程在 3.1 节说明。需要指出，这种监督依赖训练集的答案和知识图谱，属于弱监督假设，其局限性在 5.2 节讨论。")

    H2("2.3 核心算法组件")
    P("本文用到五个核心组件。（1）语义意图编码器：以词级和字符级 n-gram 为特征的朴素贝叶斯分类器[11]，输出 21 个意图的后验概率；（2）对比检索器：将训练问句按模板去重后建立 TF-IDF 索引[12]，对每个候选意图计算正例相似度与困难负例相似度的差值；（3）融合与校准：将对数概率按权重相加并用 softmax 归一化，权重由遗传算法[9]在 500 条验证样本上搜索；（4）路径搜索：以意图前缀后验为优先级，在知识图谱上执行最佳优先搜索；（5）证据生成：为每个候选答案保留一条完整的实体—关系—实体路径，并在最终答案中附带置信度。")
    P("在实现中，语义编码器使用拉普拉斯平滑（α=1.0）；检索器使用余弦相似度，取每个意图最相似模板的相似度作为正例分数、取其他意图中最相似模板的相似度作为困难负例分数（λ=0.5，τ=10.0）；融合权重在 [0,2] 范围内搜索；路径搜索的候选意图数默认为 3，最大扩展节点数为 2000。")

    H2("2.4 系统架构与工具")
    P("系统分为离线训练和在线推理两个阶段，总体架构如图 1 所示。离线阶段从 MetaQA 知识图谱和问答对出发，完成模板意图推断、语义编码器训练、模板检索索引构建和遗传校准，最终得到模型与索引文件（约 690 KB）以及知识图谱文件（约 5.1 MB）。在线阶段接收用户问题，先做实体链接，再计算语义与检索两路意图分布并融合，随后在知识图谱上执行路径搜索，最后返回答案、证据链、候选意图和置信度。")
    FIGURE("architecture.png", 14.4, "图 1  系统总体架构")
    P("后端使用标准库 ThreadingHTTPServer 提供三个接口：GET /api/health 用于健康检查，GET /api/stats 返回图谱与模型统计，POST /api/query 接收问题并返回 JSON 结果。模型加载时建立实体到三元组的邻接表，查询时不再访问磁盘。前端为单页应用，包含示例问题、问题输入框、答案卡片、证据链、候选意图和置信度条。所有页面资源均为本地文件，适合离线演示。")
    P("仓库目录结构如下：data/ 存放下载与预处理后的数据；kgqa/ 包含特征、数据加载、意图模型、检索器、搜索与流水线；scripts/ 包含数据下载、标签生成、训练、实验和评测脚本；server/ 为 HTTP 服务；web/ 为前端；paper/ 为论文与作图脚本。运行方式如下：")
    for line in [
        "python scripts/download_data.py",
        "python scripts/prepare_labels.py",
        "python scripts/train.py --k 0 --eval-test",
        "python server/app.py --port 8000",
    ]:
        doc.add_paragraph(line, style="Paper Code")
    P("第一条命令从镜像下载 MetaQA 的 2-hop 数据和知识图谱，第二条命令生成模板意图标签，第三条命令训练模型并在测试集上评估，第四条命令启动本地问答服务。")

    H2("2.5 评价指标")
    P("本文从意图识别和答案质量两个层面评价系统。设测试集包含 N 个问题，第 i 个问题的真实意图为 c_i*，模型预测为 ĉ_i，则意图准确率为 Acc=(1/N)Σ1[ĉ_i=c_i*]。答案层面报告 Hits@1、答案集 F1 和 Exact Match：Hits@1 表示返回的第一个答案实体是否在标准答案集合中；答案集 F1 定义为 2|P∩G|/(|P|+|G|)，其中 P 为预测答案集合，G 为标准答案集合；Exact Match 表示 P=G 的比例。")
    P("对于低资源实验，K 表示每个意图从训练集中抽取的样本数，使用 3 个随机种子重复，报告均值与标准差；每个训练模型使用 3 个遗传算法随机种子重复校准。对于路径搜索，报告不同搜索意图数 k 下的意图召回率、答案召回率、候选答案数、平均扩展节点数和答案集 F1。对于置信度，报告阈值 θ 下的覆盖率（置信度不低于 θ 的问题比例）和回答准确率。")

    # ---------------- Section 3 ----------------
    H1("三、算法设计与实现")
    H2("3.1 任务定义与远程监督")
    P("给定知识图谱 G=(E,R,T) 和自然语言问题 q，假设主题实体为 e_q。一个 h 跳关系意图定义为 c=((r_1,d_1),…,(r_h,d_h))，其中 r_i∈R，d_i∈{+1,-1} 表示沿关系正向或反向遍历。从 e_q 出发按 c 依次遍历，到达的实体集合记为 A(c,e_q)。对于“同导演”“同演员”“同编剧”等自反性问句，标准答案不包含主题实体本身，因此在计算 A(c,e_q) 时剔除 e_q。")
    P("本文采用模板级远程监督获得意图标签：对于每个问句模板，随机采样 20 个训练问题，枚举主题实体的 2 跳路径，对每个关系序列计算其到达答案集合与标准答案的 F1，取平均 F1 最高的序列作为该模板的意图。MetaQA 的 2-hop 训练集共有 210 个模板，该过程恢复出 21 个意图，每个意图对应 10 个模板。例如模板“which person wrote the films directed by [X]”被标注为 (directed_by,-1) → (written_by,+1)。")
    P("这一标注方式的优点是无需人工逐条标注，且与图谱推理过程一致；缺点是假设同一模板的所有问题共享同一意图，且测试集模板在训练集中出现过。本文在 5.2 节将这一假设列为局限。")

    H2("3.2 语义意图编码")
    P("语义编码器采用多项朴素贝叶斯模型[11]。对问题 q，先去除方括号中的主题实体并替换为占位符，然后提取词级和字符级特征。词级特征包括英文单词的一元和二元组；字符级特征对每个单词加上边界符后抽取 3～5 元字符 n-gram。字符特征的作用是让 director、directed、directors 等形态变体共享统计量，从而在训练样本很少时提高泛化能力。设 F(q) 为特征集合，n_f(q) 为特征 f 的出现次数，则意图 c 的后验为：")
    doc.add_paragraph("P_NB(c | q) ∝ P(c) · ∏_{f∈F(q)} P(f | c)^{n_f(q)}　　(1)", style="Paper Formula")
    P("其中 P(c) 为类别先验，P(f|c) 用拉普拉斯平滑估计。该模型参数少、训练快，输出 21 维概率分布，适合作为后续融合的语义分支。")
    P("在实现中，词级特征包含一元词和相邻二元词组；字符级特征对每个词加上边界符后取 3、4、5 元字符 n-gram。训练时按意图平衡采样，使每个意图在 K-shot 设定下拥有相同的样本数。该编码器不依赖预训练词向量，也不使用 GPU，便于在普通笔记本上运行。")

    H2("3.3 对比检索增强")
    P("检索分支在模板级别建模问题与历史问句的相似性。训练时先按模板去重，得到唯一模板集合及对应意图标签；查询时用 TF-IDF 余弦相似度[12]计算问题与每个训练模板的相似度。对于候选意图 c，定义正例分数 s_c^+ 为该意图模板中与查询最相似的模板相似度，困难负例分数 s_c^- 为其他意图模板中的最高相似度。对比得分为 s_c^+ - λ·s_c^-，再经温度 τ 的 softmax 得到检索分布：")
    doc.add_paragraph("P_ret(c | q) = softmax( τ · ( s_c^+(q) - λ · s_c^-(q) ) )　　(2)", style="Paper Formula")
    P("其中 λ=0.5，τ=10.0。与直接使用全体负例平均相比，取最相似的错误意图作为困难负例更能突出容易混淆的关系（如 directed_by 与 written_by）。该检索器不训练神经参数，完全基于词面匹配，因此在模板覆盖充足时非常有效；当训练样本极少、模板覆盖不足时，检索证据会变弱，需要与语义分支融合。")
    P("在实现上，相似度为余弦相似度，特征为词级一元/二元组；对每个意图只取最相似的一个模板，若该意图在训练子集中没有模板，则将 s_c^+ 设为负无穷。该方法受到监督对比学习[10]的启发，但把对比信号放在检索排序而非神经网络表示上，以降低计算成本。")

    H2("3.4 基于遗传算法的小样本校准")
    P("语义分支和检索分支的输出需要融合。设 P_prior(c) 为训练集中的类别先验，融合权重为 w=(w1,w2,w3)，则最终意图分布为：")
    doc.add_paragraph("P(c | q) = softmax( w1·log P_NB(c | q) + w2·log P_ret(c | q) + w3·log P_prior(c) )　　(3)", style="Paper Formula")
    P("权重不能简单取固定值：当 K 很小时，检索分支噪声较大，应降低 w2；当 K 增大、模板覆盖充分时，检索分支更可靠。为此，本文从验证集中随机抽取 500 条问题作为校准集 D_cal，以校准集意图准确率为适应度，用遗传算法搜索 w。搜索空间为 [0,2]^3，种群规模 24，迭代 30 代，保留 4 个精英个体，采用锦标赛选择、BLX-α 交叉和高斯变异（变异概率 0.5，标准差 0.15）。算法 1 给出了伪代码。")
    for line in [
        "算法 1  小样本融合校准",
        "输入：语义概率 P_NB、检索概率 P_ret、先验 P_prior、校准集 D_cal、代数 G",
        "输出：融合权重 w*",
        "1: 初始化种群 W（24 个 [0,2]^3 内的随机向量，并加入 4 个固定候选）",
        "2: for t = 1 to G do",
        "3:     对每个 w ∈ W 计算 D_cal 上的意图准确率",
        "4:     保留适应度最高的 4 个个体",
        "5:     锦标赛选择父代，BLX-α 交叉生成子代，以概率 0.5 做高斯变异",
        "6:     用子代替换其余个体",
        "7: end for",
        "8: return 适应度最高的 w*",
    ]:
        doc.add_paragraph(line, style="Paper Code")
    P("与网格搜索相比，遗传算法的优势不在于维度很高，而在于目标函数由 argmax 决策构成、不可导，且实现简单、易于加入新的融合项；在 3 维空间中它与网格搜索效果相当，但可以自然地扩展到更多特征。需要说明的是，遗传算法以准确率为适应度，并不直接优化概率校准质量；这会导致 K 较大时置信度偏乐观，本文在 5.2 节讨论这一点。")

    H2("3.5 启发式路径搜索")
    P("得到意图分布后，系统需要在知识图谱上找到对应的路径和答案。直接枚举所有 2 跳路径虽然可行，但在高度数实体（如类型节点）上会产生大量无关路径，且无法利用意图概率进行剪枝。本文采用 A* 风格的最佳优先搜索，以意图前缀的后验作为启发式。对于意图前缀 p，定义其概率为所有以 p 为前缀的意图后验之和：")
    doc.add_paragraph("P(p | q) = Σ_{c: p ⊑ c} P(c | q)　　(4)", style="Paper Formula")
    P("搜索状态为 (当前实体 e, 意图前缀 p, 路径 π)，优先级为 -log P(p|q)（等价于按 P(p|q) 从大到小扩展）。初始状态为 (e_q, ∅, ∅)。每次扩展时，从当前实体出发遍历邻接边 (r,d,e')，若 p 加上 (r,d) 仍是某个候选意图的前缀，则生成新状态；当深度达到意图长度时，若当前实体不是主题实体，则将其作为候选答案，得分取该完整意图的后验。算法 2 给出了在候选意图集合 C_k 上的搜索过程。")
    for line in [
        "算法 2  语义引导的最佳优先路径搜索",
        "输入：主题实体 e_q、意图分布 P、候选意图集合 C_k、预算 B",
        "输出：候选答案及证据路径",
        "1: 计算每个候选意图前缀的概率 P(p|q)",
        "2: 将 (e_q, ∅, ∅) 压入优先队列",
        "3: while 队列非空且扩展次数 < B do",
        "4:     弹出优先级最高的状态 (e, p, π)",
        "5:     if |p| = 意图长度 then",
        "6:         若 e ≠ e_q，记录答案 e、得分 P(p|q) 和路径 π",
        "7:     else",
        "8:         对 e 的每条邻接边 (r,d,e')，若 p+(r,d) 是候选意图前缀，则压入新状态",
        "9:     end if",
        "10: end while",
        "11: 按得分排序，返回候选答案及路径",
    ]:
        doc.add_paragraph(line, style="Paper Code")
    P("最终答案取后验最高意图所对应的答案集合；如果该意图没有产生任何答案，则顺延到下一个意图。Top-k 候选答案和候选意图保留在界面中供复核。搜索的扩展节点数由预算 B 控制；在 2-hop 图上，当 k=1、3、5 时，测试集平均扩展节点数分别约为 9.98、17.88 和 21.22（K=10 模型），远小于全量枚举。")
    P("该搜索的启发式并非严格可采纳的 A* 下界，因此本文更准确地将其称为“A* 风格的最佳优先搜索”。它的主要作用是利用意图概率对路径扩展排序，并在返回答案时保留完整证据链。")

    H2("3.6 答案聚合与置信度控制")
    P("搜索完成后，系统按意图分组聚合答案。若同一实体可由多个意图到达，取最高后验；主题实体在自反问句中被剔除。系统输出包括：主答案（最高后验意图对应的答案集合）、候选答案、候选意图及其概率、每个答案的证据路径、主题实体、推理耗时和置信度。置信度取最高意图后验 P(c*|q)。当置信度低于阈值 θ 时，界面显示“建议人工复核”的提示；该阈值可以通过启动参数配置，默认 0.5。")
    P("这种设计有两个作用：一是保证所有答案都有图谱路径支撑，避免生成式模型常见的“捏造实体”问题；二是把不确定性显式暴露给用户。需要指出，错误意图仍可能产生一条合法但与问题不匹配的路径，本文将其称为“语义错配”，并在 4.7 节分析。")
    P("以问题“which person wrote the films directed by [Yuriy Norshteyn]”为例，系统识别主题实体 Yuriy Norshteyn，意图分布中 (directed_by,-1)→(written_by,+1) 的概率为 95.2%，搜索得到路径 Yuriy Norshteyn ←directed_by— Hedgehog in the Fog —written_by→ Sergei Kozlov，最终答案 Sergei Kozlov，置信度 95.2%。整个过程不到 1 ms（离线批量推理）。")

    H2("3.7 系统实现")
    P("后端使用 Python 标准库实现，核心类是 HybridQA：初始化时加载知识图谱邻接表、朴素贝叶斯模型、对比检索器和融合权重；查询时依次执行实体链接、两路意图概率计算、融合、最佳优先搜索和结果组装。接口返回的 JSON 包含 ok、question、entity、answer、answers、confidence、alternatives、latency_ms 等字段，其中 answers 的每一项都带有 intent 和 path，path 是 head/relation/direction/tail 的列表。前端根据这些字段渲染答案卡片、证据链和候选意图条。")
    P("图 2 展示了系统界面。用户可以在左侧点击示例问题，也可以直接输入自然语言问题；系统用 [实体名] 标出主题实体时优先使用标注，否则在知识图谱中匹配最长实体名。结果区显示主答案、推理意图、置信度、证据链、其他候选答案和 Top-3 候选意图。界面采用本地静态资源，后端启动命令为 python server/app.py，默认地址为 http://127.0.0.1:8000。")
    FIGURE("ui_crop.png", 14.4, "图 2  知识图谱多跳问答系统界面")
    P("系统还包含完整的训练与评测脚本：prepare_labels.py 负责模板意图推断，train.py 负责训练语义模型、构建检索索引并执行遗传校准，run_experiments.py 负责低资源重复实验，evaluate_answers.py 负责答案级评测、搜索预算和置信度分析。所有随机过程使用固定种子，模型和实验配置保存在 artifacts/ 目录下。图 2 的界面截图来自本机无头浏览器渲染，示例问题使用的就是 3.6 节的问句；截图中显示的耗时为毫秒级，与 4.8 节的统计一致（不同运行会有小幅波动）。")

    # ---------------- Section 4 ----------------
    H1("四、测试结果与分析")
    H2("4.1 实验设置")
    P("实验使用 MetaQA 2-hop 数据，训练集 118 980 条、验证集 14 872 条、测试集 14 872 条。低资源实验按每个意图抽取 K 条训练样本，K∈{5,10,20,50,100}，并保留全量训练集（K=全量）作为上界；每个 K 使用 3 个随机种子（1、2、3）。校准集从验证集中随机抽取 500 条（随机种子 42），遗传算法在每个训练模型上使用 3 个随机种子（1、2、3）重复，报告均值与标准差。")
    P("超参数设置为：语义编码器使用字符 n-gram 特征和拉普拉斯平滑 α=1.0；检索器使用词级 TF-IDF、余弦相似度、λ=0.5、τ=10.0、每个意图取最相似 1 个模板；融合权重搜索范围 [0,2]；遗传算法种群 24、迭代 30 代、精英 4 个、交叉使用 BLX-α、变异概率 0.5、变异标准差 0.15；路径搜索默认取 Top-3 意图、最大扩展节点 2000。所有实验在 2.1 节所述的 CPU 环境中完成。")
    P("评价指标包括意图准确率、答案 Hits@1、答案集 F1、Exact Match，以及搜索预算和置信度分析。除特别说明外，表中数值单位为百分比，Full 方法的结果为 3 个训练种子各自对 3 个遗传算法种子取平均后再计算均值与标准差。")

    H2("4.2 主要结果")
    P("表 2 和图 3 给出了不同训练样本规模下的意图准确率。可以看到，随着 K 增大，所有方法都单调提升，并在 K=100 或全量时接近饱和。仅使用语义编码器时，K=5、10、20 的准确率分别为 82.06%、91.33% 和 95.21%；加入对比检索和遗传校准后，分别提升到 83.92%、94.04% 和 97.85%，提升幅度分别为 1.86、2.71 和 2.64 个百分点。K=50 时本文方法达到 99.89%，K=100 和全量时达到 100%。")
    TABLE(
        ["K（训练样本数）", "仅语义编码器", "仅对比检索", "固定权重融合", "本文方法"],
        [
            ["5（105）", "82.06±3.17", "65.58±1.77", "83.31±2.30", "83.92±2.50"],
            ["10（210）", "91.33±1.22", "86.68±0.58", "93.69±0.86", "94.04±0.94"],
            ["20（420）", "95.21±2.41", "94.74±2.16", "96.90±1.90", "97.85±1.18"],
            ["50（1 050）", "98.41±0.25", "99.49±0.72", "98.78±0.02", "99.89±0.16"],
            ["100（2 100）", "98.99±0.25", "100.00±0.00", "99.34±0.00", "100.00±0.00"],
            ["全量（118 980）", "99.34±0.00", "100.00±0.00", "99.34±0.00", "100.00±0.00"],
        ],
        [2.4, 2.9, 2.9, 2.9, 3.4],
        "表 2  不同训练样本规模下的意图准确率（%，均值±标准差）",
        font_size=8.5,
    )
    FIGURE("learning_curve.png", 12.8, "图 3  不同训练样本规模下的意图准确率学习曲线")
    P("仅使用对比检索时，K=5 的准确率只有 65.58%，明显低于语义编码器；这是因为 K=5 时训练子集仅覆盖 81～86 个模板，检索器对未见模板的泛化能力不足。随着 K 增大、模板覆盖变全，检索器迅速变强，K=50 时达到 99.49%，K=100 时达到 100%。这说明语义特征和模板检索具有互补性：语义编码器依靠词形特征泛化，检索器依靠模板匹配提供高精度证据；融合模型在两类证据之间取得平衡。")
    P("从标准差看，K=5 时语义编码器的标准差为 3.17 个百分点，本文方法为 2.50 个百分点；K=10 时分别为 1.22 和 0.94 个百分点。融合校准在提升均值的同时也降低了不同采样种子之间的波动，说明小样本校准对训练数据的随机性有一定鲁棒性。")
    P("在答案层面，K=10 模型的意图准确率为 94.75%，答案 Hits@1 为 95.16%，答案集 F1 为 95.14%，Exact Match 为 95.02%；K=20 模型分别为 97.74%、97.92%、97.91% 和 97.85%。答案指标略高于意图准确率，原因是不同关系意图可能到达部分相同的答案（例如导演与编剧为同一人时，错误的意图仍可能给出正确答案）。这也说明仅看意图准确率会低估系统在答案层面的表现。")

    H2("4.3 消融实验")
    P("表 3 比较了词级语义编码器、字符 n-gram 语义编码器、加入固定权重对比检索、以及加入遗传校准后的结果。字符 n-gram 在 K=5 和 K=10 时分别带来 11.63 和 6.60 个百分点的提升；在 K=20 时词级编码器为 96.09%，字符编码器为 95.21%，两者差异在随机波动范围内。这说明字符特征在极低资源下能有效缓解词形稀疏问题，但当样本充足时词级特征已能覆盖主要模板，字符特征的收益变小。")
    TABLE(
        ["方法", "K=5", "K=10", "K=20"],
        [
            ["词级编码器", "70.43", "84.73", "96.09"],
            ["字符 n-gram 编码器", "82.06", "91.33", "95.21"],
            ["＋固定权重检索", "83.31", "93.69", "96.90"],
            ["＋遗传校准", "83.92", "94.04", "97.85"],
        ],
        [5.6, 2.8, 2.8, 2.8],
        "表 3  语义特征、检索与校准的消融结果（意图准确率/%）",
        first_col_left=True,
    )
    P("在语义编码器基础上加入固定权重的对比检索后，K=5、10、20 分别提升 1.25、2.36 和 1.69 个百分点；进一步用遗传算法校准融合权重后，又分别提升 0.61、0.35 和 0.95 个百分点。固定权重在 K=5 时低于自适应校准，但在 K=5 时仍高于单一语义编码器；这说明检索证据的可靠性随 K 变化，固定权重无法同时适配所有资源水平。遗传校准能够根据校准集选择一个折中的权重组合，从而在低资源下优先利用语义特征，在中等资源下引入更多检索证据。")
    P("需要注意的是，检索器在 K=5 时单独使用时只有 65.58%，但在融合中仍然带来小幅提升；这是因为它的错误与语义编码器的错误并不完全相关。融合的目标不是让每个分支单独很强，而是利用分支间的互补性。")

    H2("4.4 校准样本量分析")
    P("为了考察“小样本”到底需要多少样本，我们在 K=20、训练种子 1 的模型上改变校准集大小，结果如表 4 所示。校准集只有 50 条时，遗传算法尚未找到优于单一语义编码器的权重，测试准确率为 95.00%；校准集增加到 100 条时，准确率提高到 97.74%；继续增加到 200、500 和 1000 条，准确率保持不变。这说明对于 21 类意图、3 个融合权重的搜索问题，100 条校准样本已经能够提供稳定的选择信号；更大的校准集不会带来额外收益。")
    TABLE(
        ["校准样本数", "测试意图准确率/%"],
        [
            ["50", "95.00"],
            ["100", "97.74"],
            ["200", "97.74"],
            ["500", "97.74"],
            ["1 000", "97.74"],
        ],
        [6.0, 7.0],
        "表 4  校准样本量对测试准确率的影响（K=20，训练种子 1）",
        first_col_left=True,
    )
    P("这一结果也说明，本文方法对标注预算的要求较低：在仅有 100 条验证样本的情况下即可完成权重校准，适合标注资源有限的场景。需要指出，该校准集是从验证集中随机抽取的，若校准集与测试集分布有较大差异，权重可能不稳定；后续可以考虑主动选择校准样本或使用交叉验证。")

    H2("4.5 路径搜索预算与置信度分析")
    P("表 5 给出了 K=10 模型在不同搜索意图数 k 下的表现。k=1 时，意图召回率、答案召回率分别为 94.75% 和 95.17%，候选答案平均 6.04 个，平均扩展节点 9.98 个，答案集 F1 为 95.14%；k=3 时，意图召回率提高到 97.37%，答案召回率提高到 97.74%，但候选答案增加到 10.95 个，答案集 F1 下降到 84.57%；k=5 时，意图召回率和答案召回率都达到 100%，候选答案增加到 13.68 个，F1 进一步下降到 67.04%。")
    TABLE(
        ["搜索意图数 k", "意图召回率/%", "答案召回率/%", "候选答案数", "平均扩展节点", "答案集 F1/%"],
        [
            ["1", "94.75", "95.17", "6.04", "9.98", "95.14"],
            ["3", "97.37", "97.74", "10.95", "17.88", "84.57"],
            ["5", "100.00", "100.00", "13.68", "21.22", "67.04"],
        ],
        [2.2, 2.4, 2.4, 2.3, 2.6, 2.4],
        "表 5  搜索意图数对召回率、候选规模和答案集 F1 的影响（K=10 模型）",
        font_size=8.5,
    )
    P("这一结果说明，扩大搜索预算可以显著提高召回率，但会引入更多无关候选，导致精确率下降。因此，系统采用“Top-1 意图作为最终答案、Top-k 作为候选证据”的策略：当用户需要更全面的候选时，可以查看 Top-3 或 Top-5 意图；当用户需要确定答案时，使用最高后验意图。K=20 模型上的趋势一致：k=1、3、5 的意图召回率分别为 97.74%、99.46% 和 99.74%。")
    P("置信度分析使用 K=10 模型。阈值 θ=0.5 时，覆盖率 98.55%，回答准确率 94.67%；θ=0.8 时，覆盖率 93.22%，准确率 96.47%；θ=0.9 时，覆盖率 91.08%，准确率 98.09%；θ=0.95 时，覆盖率 88.93%，准确率 98.33%。提高阈值可以用覆盖率为代价换取更高的准确率，系统可根据应用场景设置。K=20 模型的置信度集中于高值，阈值对覆盖率影响较小，说明此时模型已经接近饱和；这也提示仅用准确率作为遗传算法的适应度会带来置信度偏乐观的问题。")
    P("从“抑制幻觉”的角度看，本系统不会生成图谱中不存在的实体，所有答案都带有显式路径；因此传统意义上的实体捏造被消除了。但错误意图仍可能产生一条真实的、与问题不匹配的路径，这类“语义错配”需要通过意图识别、检索增强和置信度提示来缓解。本文的结果表明，对比检索和遗传校准能降低这类错误的比例；要彻底解决，还需要更强的语义理解。")

    H2("4.6 案例分析")
    P("图 2 展示了问题“which person wrote the films directed by [Yuriy Norshteyn]”的系统输出。系统首先识别主题实体 Yuriy Norshteyn，语义分支和检索分支融合后，意图 (directed_by,-1)→(written_by,+1) 的后验为 95.2%；搜索从 Yuriy Norshteyn 出发，沿 directed_by 的反向边到达电影 Hedgehog in the Fog，再沿 written_by 的正向边到达编剧 Sergei Kozlov，最终返回答案 Sergei Kozlov，并给出完整路径。这个例子说明，系统不仅能给出答案，还能给出“导演—电影—编剧”的证据链。")
    P("另一个例子是“who appeared in the same movie with [Angie Everhart]”。系统识别意图 (starred_actors,-1)→(starred_actors,+1)，置信度为 100%，返回 Dennis Miller 和 Erika Eleniak 两个答案，并剔除主题实体 Angie Everhart 本身。该例说明系统能够处理多答案问句和自反关系，且不会把主题实体误当作答案。")
    P("对于“which movies have the same director of [Just Cause]”，系统返回 The Mambo Kings、A Fine Madness、Akeelah and the Bee 等答案（这里只列出前几个），路径先沿 directed_by 正向到达导演 Arne Glimcher，再沿反向到达该导演执导的其他电影。这类问题的答案集合较大，正好体现了 Top-k 候选和答案集 F1 的必要性。")

    H2("4.7 错误分析")
    P("表 5 的搜索预算分析已经说明，系统的主要错误来自意图识别。K=10 模型上的典型错误包括以下几类。第一类是角色词混淆：例如问题“the films acted by [Stefano Dionisi] were written by who”的真实意图是 (starred_actors,-1)→(written_by,+1)，模型却预测为 (directed_by,-1)→(written_by,+1)，真实概率只有 0.48%，预测概率为 63.34%，导致预测答案为空。类似地，问题“what types are the films starred by [Ricardo Montalban]”被误判为 (written_by,-1)→(has_genre,+1)，真实意图的概率只有 0.22%，预测概率为 87.75%。")
    P("第二类是方向混淆：问题“which films share the screenwriter with [King Arthur]”需要先沿 written_by 正向到达编剧，再沿反向到达其他电影；模型预测为反向再正向，真实意图概率为 15.70%，预测概率为 74.65%，预测答案为空。第三类是模板覆盖不足：K=10 时训练子集只包含 137～145 个模板（总共 210 个），部分测试模板在训练集中没有完全相同的模板，语义编码器只能依靠词形特征泛化，遇到“acted by”与“directed by”同时出现时容易混淆。")
    P("针对这些问题，可以从三个方面改进：一是在语义编码器中加入关系词词典和词序特征，显式区分“导演/编剧/主演”等角色；二是使用更强的语义编码器（例如句子向量或大语言模型）替换或增强朴素贝叶斯分支；三是在检索端引入模板改写和同义词扩展，提高未见模板的召回。本文受课程项目算力限制，未采用大规模预训练模型，但这些方向是后续工作的重点。")

    H2("4.8 效率与可复现性")
    P("在 2.1 节的 CPU 环境中，系统加载知识图谱和模型约需 0.15 s；对测试集的批量离线推理平均约 0.23 ms/问（包含实体链接、两路概率计算、融合和 Top-3 搜索），95% 分位约 0.32 ms/问；通过本地 HTTP 接口的单次请求平均约 13 ms（含连接建立）。模型文件约 690 KB，知识图谱约 5.1 MB，全量训练、校准和评测均可在秒级到十秒级完成。")
    P("所有随机过程使用固定种子；仓库中提供了数据下载、标签生成、训练、实验和评测脚本，以及论文图表的生成脚本。由于不依赖 GPU 和外部 API，实验结果容易复现。")

    # ---------------- Section 5 ----------------
    H1("五、问题与改进思路")
    H2("5.1 实践中遇到的核心问题及解决")
    P("（1）缺少关系意图标签。原始 MetaQA 只提供问答对，没有关系路径。我们采用模板级远程监督：枚举 2 跳路径，用答案集 F1 选择关系序列。该过程恢复出 21 个意图，为后续分类提供了监督信号。")
    P("（2）极低资源下检索证据稀疏。K=5 时训练子集只覆盖 81～86 个模板，检索器单独使用时准确率只有 65.58%。解决思路是：在语义编码器中加入字符 n-gram 以共享词形统计；在融合时用遗传算法自动降低检索权重；在 K=20 时检索器覆盖约 179～191 个模板，融合效果显著提升。")
    P("（3）自反问句的答案包含主题实体。MetaQA 的“同导演”“同演员”等问题不把主题实体本身作为答案，但直接遍历会回到主题实体。我们在答案集合中剔除主题实体，并在搜索和评测中保持一致。")
    P("（4）自然语言输入中的实体歧义。评测时使用方括号标注；在线界面支持最长实体名匹配，并提示用户可用 [实体名] 消除歧义。对于包含短实体名或常见词的问题，最长匹配可能出错，后续可引入实体链接模型。")
    P("（5）校准集过拟合风险。遗传算法在 500 条校准集上搜索 3 个权重，可能对校准集过拟合。我们通过 3 个训练种子、3 个遗传算法种子重复实验，并在 4.4 节分析校准样本量，发现 100 条后已稳定。")
    P("（6）高度数节点导致路径爆炸。知识图谱中类型节点（如 Drama、Comedy）的度数很大，直接枚举 2 跳路径会产生大量路径。我们使用意图前缀约束和最佳优先搜索，并用最大扩展节点数控制预算。")

    H2("5.2 存在的不足与局限性")
    P("本文的方法和实验存在以下局限。第一，依赖模板假设：远程监督假设同一模板共享同一意图，且测试模板在训练集中出现过；MetaQA 的测试集与训练集共享 210 个模板，因此全量设定下的 100% 准确率不能直接推广到开放域或未见模板。第二，数据和关系范围有限：只使用 MetaQA 2-hop，涉及 6 类关系、21 个意图；3-hop、WebQSP[16]、ComplexWebQuestions[15] 等更具挑战性的数据集尚未评测。第三，语义编码器较简单：朴素贝叶斯和词面检索难以处理复杂改写和隐含关系，对比检索仍是词面级的，不是神经语义级的。第四，实体链接未单独评测：评测使用方括号标注，在线界面的最长匹配策略只在示例上做了定性检查。第五，置信度校准不够充分：遗传算法以准确率为适应度，K=20 时置信度集中在高值，阈值拒答的收益有限；后续可以引入温度缩放、保形预测或贝叶斯校准。第六，缺乏人工评估和真实用户研究，系统界面和演示视频只覆盖了少量示例。")
    P("此外，本文没有使用大语言模型进行语义引导。课程主线 A 建议的“大模型语义引导”是一个有价值的增强方向；本文的有意选择是在无 GPU、无外部 API 的课程环境中使用轻量语义编码器，先验证检索增强、遗传校准和路径搜索的组合效果。后续可以在语义编码器位置接入句子向量或大模型打分器，同时保留同样的路径搜索和校准框架。")

    H2("5.3 后续工作")
    P("后续工作可以从四个方向展开：（1）扩展到 3-hop 和更多数据集，测试方法在更长路径、更多关系类型上的泛化能力；（2）引入神经语义编码器或大语言模型，把本文的意图分布估计替换为更强的语义打分，同时保留显式路径搜索[14]；（3）研究更可靠的置信度校准与拒答机制，例如温度缩放、保形预测和基于证据一致性的置信度；（4）开展人工评估，比较系统答案与人工答案的一致性，并收集真实用户对证据链可解释性的反馈。")
    P("在工程上，可以进一步优化实体链接、增加缓存和批量接口、支持多语言问题，并把演示视频和交互式案例整理到项目主页。")

    # ---------------- Section 6 ----------------
    H1("六、结论")
    P("本文面向知识图谱多跳问答中的低资源、可解释和可复现问题，设计并实现了语义引导与检索增强的问答系统。系统以模板级远程监督获得关系意图标签，用词级/字符级朴素贝叶斯估计语义意图，用模板级 TF-IDF 检索和困难负例对比补充检索证据，再通过遗传算法在 500 条小样本校准集上融合两路证据，最后以意图前缀后验为启发式在知识图谱上执行路径搜索，返回带显式证据链的答案。")
    P("在 MetaQA 2-hop 的 14 872 条测试问题上，全量训练时意图准确率达到 100%；在每意图仅 5、10、20 条训练样本时，意图准确率分别为 83.92%、94.04% 和 97.85%，比单一语义编码器分别提升 1.86、2.71 和 2.64 个百分点。K=10 时答案 Hits@1 为 95.16%，答案集 F1 为 95.14%；搜索预算实验表明，扩大候选意图数可以提高召回率但降低精确率；置信度阈值可以在覆盖率和准确率之间进行权衡。")
    P("实验表明，在模板化、低资源的场景中，轻量语义编码器与模板检索具有互补性，小样本遗传校准能以较低成本融合两类证据，启发式路径搜索能保证答案的可解释性。本文方法的局限主要在于对模板假设的依赖和评测范围的限制；后续将扩展推理跳数、引入更强语义编码器，并研究更可靠的置信度校准。")

    # ---------------- References ----------------
    doc.add_paragraph("参 考 文 献", style="Paper H1")
    refs = [
        "[1] ZHANG Y, DAI H, KOZAREVA Z, et al. Variational reasoning for question answering with knowledge graph[C]//Proceedings of the AAAI Conference on Artificial Intelligence. 2018, 32(1): 6069-6076.",
        "[2] LAN Y, HE G, JIANG J, et al. A survey on complex knowledge base question answering: methods, challenges and solutions[C]//Proceedings of the 30th International Joint Conference on Artificial Intelligence. 2021: 4488-4496.",
        "[3] SUN H, BEDRAX-WEISS T, COHEN W W. PullNet: open domain question answering with iterative retrieval on knowledge bases and text[C]//Proceedings of the 2019 Conference on Empirical Methods in Natural Language Processing and the 9th International Joint Conference on Natural Language Processing. 2019: 2380-2390.",
        "[4] SUN H, DHINGRA B, ZAHEER M, et al. Open domain question answering using early fusion of knowledge bases and text[C]//Proceedings of the 2018 Conference on Empirical Methods in Natural Language Processing. 2018: 4231-4242.",
        "[5] SAXENA A, TRIPATHI A, TALUKDAR P. Improving multi-hop question answering over knowledge graphs using knowledge base embeddings[C]//Proceedings of the 58th Annual Meeting of the Association for Computational Linguistics. 2020: 4498-4507.",
        "[6] HE G, LAN Y, JIANG J, et al. Improving multi-hop knowledge base question answering by learning intermediate supervision signals[C]//Proceedings of the 14th ACM International Conference on Web Search and Data Mining. 2021: 553-561.",
        "[7] LEWIS P, PEREZ E, PIKTUS A, et al. Retrieval-augmented generation for knowledge-intensive NLP tasks[C]//Advances in Neural Information Processing Systems. 2020, 33: 9459-9474.",
        "[8] JI Z, LEE N, FRIESKE R, et al. Survey of hallucination in natural language generation[J]. ACM Computing Surveys, 2023, 55(12): 1-38.",
        "[9] HOLLAND J H. Adaptation in natural and artificial systems[M]. Ann Arbor: University of Michigan Press, 1975.",
        "[10] KHOSLA P, TETERWAK P, WANG C, et al. Supervised contrastive learning[C]//Advances in Neural Information Processing Systems. 2020, 33: 18661-18673.",
        "[11] MCCALLUM A, NIGAM K. A comparison of event models for naive Bayes text classification[C]//AAAI-98 Workshop on Learning for Text Categorization. 1998: 41-48.",
        "[12] SALTON G, BUCKLEY C. Term-weighting approaches in automatic text retrieval[J]. Information Processing & Management, 1988, 24(5): 513-523.",
        "[13] HOGAN A, BLOMQVIST E, COCHEZ M, et al. Knowledge graphs[J]. ACM Computing Surveys, 2022, 54(4): 1-37.",
        "[14] SUN J, XU C, TANG L, et al. Think-on-Graph: deep and responsible reasoning of large language model on knowledge graph[C]//Proceedings of the Twelfth International Conference on Learning Representations. 2024.",
        "[15] TALMOR A, BERANT J. The web as a knowledge-base for answering complex questions[C]//Proceedings of the 2018 Conference of the North American Chapter of the Association for Computational Linguistics: Human Language Technologies. 2018: 641-651.",
        "[16] YIH W, RICHARDSON M, MEEK C, et al. The value of semantic parse labeling for knowledge base question answering[C]//Proceedings of the 54th Annual Meeting of the Association for Computational Linguistics. 2016: 201-206.",
        "[17] BORDES A, USUNIER N, GARCIA-DURAN A, et al. Translating embeddings for modeling multi-relational data[C]//Advances in Neural Information Processing Systems. 2013: 2787-2795.",
    ]
    for ref in refs:
        doc.add_paragraph(ref, style="Paper Ref")

    doc.add_paragraph("项目源代码：https://github.com/LosRhythm/kgqa-hybrid", style="Paper Note")
    doc.add_paragraph("演示视频：docs/demo.mp4（49 秒，≤1 分钟，仓库内提供）。", style="Paper Note")
    doc.add_paragraph("数据来源：MetaQA（CC 许可）[1]。", style="Paper Note")

    doc.save(OUT)
    print("saved", OUT)


if __name__ == "__main__":
    main()
