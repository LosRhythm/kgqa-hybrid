# KGQA-Hybrid：语义引导与检索增强的知识图谱多跳问答系统

《人工智能》课程期末论文项目。系统面向 MetaQA 2-hop 知识图谱多跳问答，融合了：

- 词级 + 字符 n-gram 的朴素贝叶斯意图编码器；
- 模板级 TF-IDF 对比检索（困难负例）；
- 遗传算法小样本融合校准；
- 以意图前缀后验为启发式的 A* 风格最佳优先路径搜索；
- 显式证据链、候选意图与置信度展示。

仓库地址：https://github.com/LosRhythm/kgqa-hybrid

## 结果概览

MetaQA 2-hop 测试集 14,872 条问题。K 表示每个意图的训练样本数；表中为意图准确率（%，3 个训练种子的均值）：

| K | 5 | 10 | 20 | 50 | 100 | 全量 |
|---|---:|---:|---:|---:|---:|---:|
| 仅语义编码器 | 82.06 | 91.33 | 95.21 | 98.41 | 98.99 | 99.34 |
| 仅对比检索 | 65.58 | 86.68 | 94.74 | 99.49 | 100.00 | 100.00 |
| 本文方法（GA 校准） | 83.92 | 94.04 | 97.85 | 99.89 | 100.00 | 100.00 |

K=10 时答案 Hits@1 为 95.16%，答案集 F1 为 95.14%。

## 快速开始

环境：Python 3.10+，仅依赖 NumPy。

```bash
pip install -r requirements.txt

# 如 data/ 下没有数据，可先下载 MetaQA 2-hop（本仓库已附带 2-hop 数据与知识图谱）
python scripts/download_data.py

# 1) 模板级关系意图远程监督
python scripts/prepare_labels.py --data-dir data --out data/labels_2hop.json

# 2) 训练全量模型并在测试集上评估
python scripts/train.py \
  --data-dir data \
  --labels data/labels_2hop.json \
  --out artifacts/model_full.json \
  --k 0 --eval-test

# 3) 启动 Web 演示，浏览器打开 http://127.0.0.1:8000
python server/app.py --port 8000
```

也可以直接使用仓库中已训练好的 `artifacts/model_full.json` 启动服务。

## 低资源实验与答案级评测

```bash
# 完整 K-shot 实验（3 个训练种子 × 3 个 GA 种子）
python scripts/run_experiments.py \
  --data-dir data \
  --labels data/labels_2hop.json \
  --out artifacts/experiment_results.json

# 训练 K=10 / K=20 模型
python scripts/train.py --data-dir data --labels data/labels_2hop.json \
  --out artifacts/model_k10_s1.json --k 10 --seed 1 --eval-test
python scripts/train.py --data-dir data --labels data/labels_2hop.json \
  --out artifacts/model_k20_s1.json --k 20 --seed 1 --eval-test

# 答案级评测（Hits@1、F1、搜索预算、置信度）
python scripts/evaluate_answers.py --data-dir data --labels data/labels_2hop.json \
  --model artifacts/model_k10_s1.json --out artifacts/eval_answers_k10.json
```

## 目录结构

```text
kgqa_hybrid/
├─ data/                    MetaQA 2-hop 数据与模板意图标签
├─ kgqa/                    特征、数据加载、NB、检索、GA、路径搜索、流水线
├─ scripts/                 数据下载、标签生成、训练、实验、评测
├─ server/                  标准库 HTTP 服务
├─ web/                     HTML/CSS/JS 前端
├─ artifacts/               训练好的模型、实验结果、评测结果
├─ paper/                   论文构建脚本与论文图片
├─ docs/                    演示视频脚本
└─ README.md
```

## 论文与演示

- 课程论文：`paper/202425220316_骆韵森_语义引导与检索增强的知识图谱多跳问答系统.docx`（同目录下另有 PDF 版本）。
- 演示视频：`docs/demo.mp4`（49 秒，≤1 分钟；录制脚本见 `docs/demo_script.md`）。
- 论文封面与正文中的 GitHub 链接已填写为本仓库地址。

论文使用课程提供的模板生成；修改 `paper/build_paper.py` 中的封面字段或正文后，可重新生成：

```bash
python paper/build_paper.py
```

## 数据来源

MetaQA 数据集（Zhang et al., AAAI 2018）采用 CC 许可。2-hop vanilla 文本数据和知识图谱来自：

- https://github.com/yuyuz/MetaQA
- https://huggingface.co/datasets/camazlucas/MetaQA
