# 1 分钟演示视频脚本

1. **0:00–0:10 开场**  
   展示项目标题与目录，说明系统是“语义意图 + 对比检索 + 遗传校准 + 路径搜索”的 MetaQA 2-hop 知识图谱问答系统。

2. **0:10–0:20 启动服务**  
   终端执行：
   ```bash
   python server/app.py --port 8000
   ```
   浏览器打开 `http://127.0.0.1:8000`，展示系统界面。

3. **0:20–0:40 示例问答**  
   点击示例问题 `which person wrote the films directed by [Yuriy Norshteyn]`。  
   说明：系统识别出导演—电影—编剧的 2 跳意图，置信度约 95%，答案 Sergei Kozlov，并展示证据链。

4. **0:40–0:52 多答案 / 自反问题**  
   输入 `who appeared in the same movie with [Angie Everhart]`。  
   说明：系统返回两个演员，剔除主题实体本身，展示多答案处理。

5. **0:52–1:00 收尾**  
   切到终端或目录，展示 `evaluate_answers.py` 的结果摘要，强调：
   - 低资源 K=10 意图准确率 94.04%；
   - K=20 达到 97.85%；
   - 所有答案都有图谱路径证据；
   - 代码、数据、评测脚本均在 GitHub 仓库。

成片见同目录 `demo.mp4`（49 秒）。演示视频中可展示仓库地址 https://github.com/LosRhythm/kgqa-hybrid。
