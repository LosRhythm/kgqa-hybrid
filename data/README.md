# 数据说明

本目录包含 MetaQA 2-hop 的 vanilla 文本数据与知识图谱：

- `kb.txt`：MetaQA 知识图谱，43,234 个实体、134,741 条三元组；
- `qa_train_2hop.txt` / `qa_dev_2hop.txt` / `qa_test_2hop.txt`：2-hop 训练/验证/测试问答对；
- `labels_2hop.json`：模板级关系意图标签（由 `scripts/prepare_labels.py` 远程监督生成）。

数据来源：MetaQA（Zhang et al., AAAI 2018），采用 CC 许可。

- https://github.com/yuyuz/MetaQA
- https://huggingface.co/datasets/camazlucas/MetaQA

如果只想保留轻量仓库，可以删除本目录下的大文件，并运行：

```bash
python scripts/download_data.py
python scripts/prepare_labels.py --data-dir data --out data/labels_2hop.json
```
