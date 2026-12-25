# OP1 — 26 阶段多模型研究流水线

一个把“选题 → 文献 → 假设 → 实验 → 写作 → 审稿 → 修订”落成可执行状态机的研究流水线。
阶段机与数字出处闸门来自 [claimforge](https://github.com/beici-dev/claimforge)；模型路由在同一把
key 上按阶段分配 6 个模型（通义 / DeepSeek / Kimi / GLM）；稿件里的每个小数都必须由槽位从
`manifest.json` 渲染，审计不过就不出稿。

![图 1. OP1 流水线与两篇审计示例论文概览](docs/overview.png)

*图 1. OP1 的 26 阶段状态机、6 模型路由与数字出处闸门，以及两篇经 claimforge 审计的示例论文。所有图件由 `tectonics/code/figures.py` 等脚本从结果表重绘；数字审计 131/131 与 262/262 全部可追溯。*

## 示例论文

**《把超参数选择留在循环外的代价：交叉验证乐观偏差随搜索空间与样本规模的增长》**

- 成稿：`build/paper.md`、`build/paper.docx`、`build/paper.pdf`
- 闸门：`build/paper.audit.json` → `PASS`，131 个数字全部溯源、0 个未解释
- 实验：`results/run_meta.json` 记录 800 个任务、293,080 次模型拟合、1,091 秒
- 三个发现：
  1. 平铺交叉验证的偏差随搜索空间单调上升：`n=100` 时从 `G=1` 的 −0.009 升到 `G=100` 的 0.039，网格每翻一倍平均增加 0.007（95% CI 0.002–0.012）。
  2. 嵌套交叉验证把同样条件下的偏差压到 0.004（区间 −0.024–0.032，覆盖零）。
  3. 零信号数据上平铺交叉验证仍报出高于真值的准确率；偏差是搜索出来的，不是泛化能力。

论文正文在 `spec.md`，结果在 `results/*.csv`，阶段计划在 `plans/`，中间文档在 `docs/`。

### 第二篇论文工程：`tectonics/`

**《断裂构造对热液成矿流体汇聚与脉动排泄的控制：二维 Darcy 流的参数敏感性实验》**

- 成稿：`tectonics/build/paper.docx`、`tectonics/build/paper.pdf`（16 页，5 表 5 图）
- 闸门：`tectonics/build/paper.audit.json` → `PASS`，262 个数字全部溯源
- 边界：单相、等温、不可压缩二维 Darcy 流；不含温度—化学—应力耦合与真实矿区观测（已在摘要、方法、局限与 README 写明）
- 图像：`tectonics/code/figures.py` 生成 5 张 SciencePlots 图；`claimforge build` 用 pandoc 渲染真实表格、公式与图片

## 目录

| 路径 | 内容 |
|---|---|
| `spec.md` | 稿件源（槽位写法，正文不写裸测量值） |
| `manifest.json` | 槽位到结果记录的绑定（`claimforge scan results` 生成） |
| `allowlist.txt` | 允许的推导/外部数字与理由 |
| `results/` | 结果表与运行元数据；`_llm_log.jsonl` 为模型调用日志（本地生成，不随仓库发布） |
| `code/` | 实验脚本：`cv_bias_study.py`（主实验）、`analyze.py`、`probe_design.py` |
| `plans/` | 各阶段计划与决定 |
| `docs/` | 文献、综合、同行评审、第三方评审、修订等中间文档 |
| `pipeline/` | `llm.mjs` 路由器、`smoke.mjs` 路由自检、`doctor.mjs`、`verify_citations.py`、`state.json`、`verdict.json` |
| `config/models.json` | 26 个阶段到 6 个模型的路由与价格表（不要改路由表来隐藏错误） |
| `citations.json` | `CITATION_VERIFY` 的输入清单：每条给出 DOI 或出版社页面 URL 与待核对字段 |
| `build/` | 渲染后的稿件、审计 JSON 与 PDF |
| `tests/` | 回归测试（路由表、审计、结果形状、凭据边界、文献核对） |

## 快速开始

环境：Node ≥ 22；Python ≥ 3.10（`requirements.txt`）；`claimforge` CLI（`pip install claimforge` 或从源码安装 1.3.0）。

```bash
# 1) 路由自检，不花 token
node pipeline/smoke.mjs --dry

# 2) 让模型真正调用一次每个路由模型（约 ¥0.05，需要 .env）
cp .env.example .env        # 填入 DASHSCOPE_API_KEY；.env 永远不要提交
node pipeline/smoke.mjs

# 3) 重新生成结果（主实验约 18 分钟；--smoke 为小规模自检）
python code/cv_bias_study.py --smoke
python code/cv_bias_study.py --jobs 4

# 4) 重新绑定与出稿
claimforge scan results -o manifest.json
claimforge build spec.md -m manifest.json --allowlist allowlist.txt -o build
```

`pipeline/doctor.mjs` 检查目录、阶段状态与配置；`pipeline/state.json` 记录 26 个阶段的完成状态，
`pipeline/verdict.json` 是最近一次闸门结果。`pipeline/llm.mjs` 的路由表之外，`pipeline/verify_citations.py`
负责 `CITATION_VERIFY` 阶段，详见下一节。

## CITATION_VERIFY 自动核对

```bash
# 核对 citations.json：有 DOI 走 Crossref，有页面 URL 抓 citation_* meta 标签
python3 pipeline/verify_citations.py --fulltext \
    --out docs/citation_verify.json --markdown docs/citation_verify.auto.md
```

- 输出 `docs/citation_verify.json`（protocol `op1/citation-verify/0.1`，逐条字段对比与来源）和可选 Markdown 表。
- `--fulltext`：对带 `must_contain` 的条目下载全文（页面 meta 的 `citation_pdf_url`，或 `--scihub-cmd` 指定的外部 scihub-cli），用 `pdftotext` 抽取文本后检查关键词；4 个 JMLR 条目在仓库运行中实测 4/4 通过。
- 退出码：`0` = PASS 或 WARN，`1` = REJECT（元数据或全文任一处 mismatch），`2` = 用法/输入错误；`--strict` 时 WARN 也返回 1。
- 当前结果：7/7 元数据 verified（R1/R6/R7 via Crossref，R2–R5 via JMLR meta），全文 4/4 verified；R1/R6/R7 无 `pdf_url`，全文未自动获取。

## 模型路由

- 路由表：`config/models.json`，26 个阶段，6 个模型（`qwen4-max`、`qwen3.7-plus`、`qwen3.8-flash`、`deepseek-v4-pro-0813`、`deepseek-v4.1-flash-1017`、`kimi-k3.1-pro`）。
- 客户端：`pipeline/llm.mjs`，`chat({stage, messages, ...})`；每次调用把模型、token、费用、是否忙时写入 `results/_llm_log.jsonl`。
- Kimi k3 不接受 `temperature` 参数；客户端对 `kimi-*` 不发送该字段，其余模型保持默认 0.3。
- 忙时（工作日 9:00–12:00、14:00–18:00）DeepSeek 系列单价翻倍，价格表在 `config/models.json`。

## 设计约束

1. **未知阶段必须报错**，不做静默替换。
2. **正文里每个小数必须来自槽位**；手打的数字即使与某个结果数值相同也会被 `unbound_number` 拒绝。
3. **不把凭据写进代码、日志或仓库**；`.env` 已忽略，测试会检查忽略规则存在。
4. **模型输出不能替代证据**：`docs/` 里的评审是中间意见，论文中的数字只来自 `results/`。

## 状态与限制

- 已知限制：示例论文只在单一算法族（标准化 + L2 逻辑回归）上测量；模型路由与闸门是工程实现，不构成同行评审或独立复现。
- `docs/peer_review.md`、`docs/third_party_review.md` 是流水线内的模型评审意见，不是外部审稿。
- 发布：见 `CITATION.cff` 与 Zenodo 记录（当前版本 v0.1.3，DOI 10.5281/zenodo.25343773，concept DOI 10.5281/zenodo.25199110）。

## 许可

MIT。见 `LICENSE`。
