# 研究流水线（流程在内，闸门在外）

九个阶段组、二十五个阶段，形状取自 AutoPaperBot（MIT），闸门由 claimforge 提供。

| 组 | 阶段 | 是否过闸 |
|---|---|---|
| A | 研究定义 | TOPIC_INIT、PROBLEM_DECOMPOSE |
| B | 文献发现 | SEARCH_STRATEGY、LITERATURE_COLLECT、LITERATURE_SCREEN、KNOWLEDGE_EXTRACT |
| C | 知识综合 | SYNTHESIS、HYPOTHESIS_GEN、THEORETICAL_BOUNDS |
| D | 实验设计 | EXPERIMENT_DESIGN、CODE_GENERATION、RESOURCE_PLANNING |
| E | 实验执行 | EXPERIMENT_RUN、ITERATIVE_REFINE |
| F | 分析与决策 | RESULT_ANALYSIS、RESEARCH_DECISION |
| G | 论文撰写 | PAPER_OUTLINE（过闸）、PAPER_DRAFT（过闸）、PEER_REVIEW（过闸）、PAPER_REVISION（过闸） |
| H | 稿件 | QUALITY_GATE（过闸）、KNOWLEDGE_ARCHIVE（过闸）、EXPORT_PUBLISH（过闸）、CITATION_VERIFY（过闸） |
| I | 审核迭代 | THIRD_PARTY_REVIEW（过闸）、REBUTTAL（过闸） |

**过闸**：PAPER_OUTLINE 之后的阶段，必须先用 `claimforge forge check .` 得到 PASS 或 WARN，
才能 `claimforge forge stage . <阶段名>`。REJECT 时脚本拒绝推进——数字没有出处，阶段就没有完成。

## 目录

- `results/` 实验结果（`claimforge scan results -o manifest.json` 的来源）
- `paper/` 稿件（`main.tex` 或 `spec.md`，由 `check` 定位）
- `plans/` 每个阶段的计划与决定
- `docs/` 文献与构想
- `pipeline/verdict.json` 最近一次闸门结果

## 命令

    claimforge forge check .
    claimforge forge stage . TOPIC_INIT
    claimforge forge status .

## CITATION_VERIFY

    python3 pipeline/verify_citations.py --fulltext

输入 `citations.json`，输出 `docs/citation_verify.json` 与 `docs/citation_verify.auto.md`；
退出码 0 = PASS/WARN、1 = REJECT、2 = 用法/输入错误，`--strict` 时 WARN 也返回 1。
