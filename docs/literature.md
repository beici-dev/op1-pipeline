# 文献发现与筛选

## 检索策略

- 检索源：JMLR / PMLR 官网、PMC、publisher 页面（逐篇打开核对题名、卷期、页码）。
- 关键词组合：`cross-validation bias`、`model selection overfitting`、`nested cross-validation`、`performance estimation`、`hyper-parameter search budget`。
- 纳入标准：给出可量化的估计偏差实验，或给出本文直接使用的协议定义。
- 排除标准：只说「CV 有偏」而不给测量方式的综述性博客、无法核对书目的预印本。

## 已核对书目（逐条打开来源页确认）

| 编号 | 文献 | 核对结果 |
|---|---|---|
| R1 | Varma S., Simon R. *Bias in error estimation when using cross-validation for model selection.* BMC Bioinformatics 7:91, 2006. doi:10.1186/1471-2105-7-91 | PMC1397873 全文，摘要数据集规模（40 样本 × 6000 特征）与均值偏差数字均在页内 |
| R2 | Cawley G.C., Talbot N.L.C. *On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation.* JMLR 11(70):2079−2107, 2010 | JMLR 论文页确认卷期页码与摘要 |
| R3 | Bergstra J., Bengio Y. *Random Search for Hyper-Parameter Optimization.* JMLR 13(10):281−305, 2012 | JMLR 论文页确认 |
| R4 | Demšar J. *Statistical Comparisons of Classifiers over Multiple Data Sets.* JMLR 7(1):1−30, 2006 | JMLR 论文页确认（本文用其多重数据集比较的谨慎原则） |
| R5 | Pedregosa F. et al. *Scikit-learn: Machine Learning in Python.* JMLR 12(85):2825−2830, 2011 | JMLR 论文页确认；本文全部实验由其实现 |
| R6 | Efron B., Tibshirani R.J. *Improvements on cross-validation: the .632+ bootstrap method.* JASA 92:548−560, 1997 | 经 R1 的参考文献表核对（未独立打开 JASA 页） |
| R7 | Molinaro A.M., Simon R., Pfeiffer R.M. *Prediction error estimation: a comparison of resampling methods.* Bioinformatics 21:3301−3307, 2005 | 经 R1 参考文献表核对（同上） |

## 知识抽取：每篇给出的一条可用的东西

- **R1**：把调参放在 CV 循环外时，「最优参数上的 CV 误差」不是独立测试误差的无偏估计；嵌套 CV 近似无偏。
  可复用的量化事实：null 数据上 CV 误差均值 37.8%（Shrunken Centroids）/ 41.7%（SVM），真值 50%；
  超过五分之一的模拟里偏差大于 20 个百分点。
  **本文与 R1 的区别**：R1 固定「40 样本 / 6000 特征」这一极端小样本场景；本文把 G 与 n 都变成自变量，测偏差的**形状**。
- **R2**：选择准则本身的方差会导致「模型选择上的过拟合」，其量级可与算法间差异相比。
  本文据此把 `repeated_cv`（降低估计方差）单列为一个协议——它是 R2 论断的可测量版本。
- **R3**：搜索空间越大，随机搜索相对网格搜索越占优；说明搜索预算本身是一个独立变量。
  本文的 G 维度提供「搜索预算 ↑ 同时选择偏差 ↑」的直接证据。
- **R4**：多数据集比较需要非参数检验与效应量，不能只报均值。本文因此对每个协议都报配对差、CI 与效应量，而非只列均值。
- **R5**：实现来源，锁定版本（scikit-learn 1.9.1，见 `results/run_meta.json`）。

## 初始检索到但未纳入

- 若干以「CV 有偏」为结论却没有可复现实验的会议短文：无数字可核对，不计入。
- 深度学习超参搜索的大规模经验报告：算力需求远超本机，且其结论不能直接迁移到本文的小样本设定。
