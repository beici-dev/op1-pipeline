# 构造作用与成矿 · 课程论文工程（claimforge 项目）

**《断裂构造对热液成矿流体汇聚与脉动排泄的控制：二维 Darcy 流的参数敏感性实验》**

- 稿件：`spec.md`（每个小数都是槽位，绑定 `manifest.json`）
- 模型与代码：`code/valve_study.py`（实验）、`code/analyze.py`（派生统计）
- 结果：`results/table_s1.csv`（R×倾角）、`table_s2.csv`（几何）、`table_s3.csv` + `raw_s3.csv`（断层阀）、
  `table_grid.csv`（网格收敛）、`stats.csv`（斜率/比值/守恒检查）、`params.json`、`run_meta.json`
- 文献核对：`docs/literature.md`；设计备忘：`docs/design.md`
- 图像：`figures/fig1_model.png`（模型示意）、`fig2_s1.png`（S1）、`fig3_s2.png`（S2）、`fig4_s3.png`（S3）、`fig5_grid.png`（网格收敛）；由 `code/figures.py` 生成
- 构建：`build/paper.md`、`build/paper.docx`、`build/paper.pdf`、`build/paper.audit.json`

## 复现

```bash
py -3.11 code/valve_study.py            # 全部实验（S3 约 10 分钟）
py -3.11 code/analyze.py                # results/stats.csv
py -3.11 code/figures.py                # figures/*.png
# claimforge scan . --key config        # -> manifest.json
# claimforge build .                    # 需要 pandoc；闸门 -> build/
py -3.11 code/check_output.py           # 检查 docx 无乱码、表格与图齐全
```

`claimforge build` 使用 pandoc 把 Markdown 表格、公式与图片写入 docx，并为中文设置显式东亚字体；若使用了图片但没有 pandoc，构建会直接失败而不是静默丢图。构建后 `build/paper.docx` 应包含 5 张表、5 张图；`code/check_output.py` 会检查替换字符、残留 Markdown 标记以及图片/表格数量。

## 子研究

| 子研究 | 自变量 | 规模 | 主要指标 |
|---|---|---|---|
| S1 稳态 | R ∈ {10,10²,10³,10⁴} × dip ∈ {30°,45°,60°,75°,90°} | 20 次求解 | F、F_base、q_peak、q_avg、W50 |
| S2 稳态 | 均质、宽度 100/300/1000 m、盲断层 2/4 km、扩容透镜体 | 7 次求解 | 同上 + F_mid |
| S3 瞬态 | S_s、R_open、q0 各 3 水平（单因素） | 7 方案 × 26 旋回 | 周期、开启时长、单次排泄量、峰值通量、脉冲份额 |
| 网格 | h = 100/50/25 m | 3 次求解 | F 的网格收敛 |

## 边界

单相、不可压缩、等温 Darcy 流；不含温度、盐度、化学反应、应力耦合与二维以上几何。
结论是机制层面的一阶敏感性排序，不是对具体矿床的拟合。
