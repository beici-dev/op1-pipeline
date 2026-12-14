# RESOURCE_PLANNING（实际账）

| 项 | 计划 | 实际 |
|---|---|---|
| 机器 | 单机 CPU，Windows 10，Python 3.11.9 | 同 |
| 依赖 | numpy / pandas / scikit-learn / scipy | numpy 2.4.6、pandas 3.1.2、scikit-learn 1.9.1、scipy（随 sklearn 安装） |
| 并行 | `joblib` 6 进程 | 同 |
| 任务数 | 800 个（S1 320、S2 320、S3 80、S4 80） | 800 |
| 模型拟合总次数 | 估计 25 万量级 | 293080（见 `results/run_meta.json`） |
| 墙钟 | 预算 30 分钟 | 1091 秒 |
| 外部数据 | 无 | 无（全部由固定种子生成） |
| 网络 | 仅用于核对文献书目 | 5 篇官网页面核对 |

## 可复现命令

```
py -3.11 code/cv_bias_study.py --jobs 6    # 产出 results/raw.csv, summary.csv, run_meta.json
py -3.11 code/analyze.py                    # 产出 results/stats.csv, table_*.csv
claimforge scan . --key config              # 产出 manifest.json
claimforge build .                          # 闸门
```

种子固定、无随机性外泄：`make_classification` 与 `null_data` 由 `random_state=seed` / `default_rng(seed)` 决定；
CV 折由 `random_state = seed`、`seed*1000 + r`、`seed + 7`、`seed + 3` 决定。任何一行结果都能由三行命令重算。
