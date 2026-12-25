# CITATION_VERIFY

核对方式：逐条打开出版社/JMLR 页面或全文，记录能看到的元数据。核对日期：2026-12-14。

| 编号 | 条目 | 核对方式 | 结果 | 可信度 |
|---|---|---|---|---|
| 1 | Varma & Simon, BMC Bioinformatics 7:91, 2006, doi:10.1186/1471-2105-7-91 | PMC1397873 全文页 | 题名、期刊、年份、DOI、卷号均一致；摘要中的实验规模（40 样本 × 6000 特征）与结论可读到 | 高 |
| 2 | Cawley & Talbot, JMLR 11(70):2079–2107, 2010 | jmlr.org/papers/v11/cawley10a.html | 卷期页码与摘要一致 | 高 |
| 3 | Bergstra & Bengio, JMLR 13(10):281–305, 2012 | jmlr.org/papers/v13/bergstra12a.html | 卷期页码一致 | 高 |
| 4 | Demšar, JMLR 7(1):1–30, 2006 | jmlr.org/papers/v7/demsar06a.html | 卷期页码一致 | 高 |
| 5 | Pedregosa et al., JMLR 12(85):2825–2830, 2011 | jmlr.org/papers/v12/pedregosa11a.html | 卷期页码一致 | 高 |
| 6 | Efron & Tibshirani, JASA 92:548–560, 1997 | 经条目 1 的参考文献表 | 书目信息来自二次来源，未独立打开 JASA 页 | 中 |
| 7 | Molinaro, Simon & Pfeiffer, Bioinformatics 21:3301–3307, 2005 | 经条目 1 的参考文献表 | 同上 | 中 |

## 正文中未引用但曾检索到、最终弃用的条目

- 曾计划引用 Arlot & Celisse 的交叉验证综述。尝试打开 projecteuclid 页面无返回，
  arXiv 编号猜错（打开的是天体物理论文）。**未能核对，故不引用**。
- Kohavi 1995 的交叉验证比较：未能在本次会话中打开可核对页面，**不引用**。

## 结论

正文引用 7 条，其中 5 条经官网页面直接核对；2 条为二次来源核对，已在表中标注为「中」。
没有无法追溯的引用。若要投稿，建议补核条目 6、7 的原始页面。

## 自动复核（2026-12-25）

`python3 pipeline/verify_citations.py --fulltext` 对 `citations.json` 的 7 条重新核对，结论 PASS
（机器结果 `docs/citation_verify.json`，可读表 `docs/citation_verify.auto.md`）：

- R1、R6、R7：用 Crossref 记录核对题名、期刊、年份、卷、期、页码、作者与 DOI；R6/R7 由此前的二次来源升级为独立书目记录核对。
- R2–R5：抓取 JMLR 页面 `citation_*` meta 标签核对书目，并下载 `citation_pdf_url` 全文检查 `must_contain` 关键词（4/4 通过）。
- 正文数字未逐项自动核对；R1 的全文 PDF 未自动获取（Crossref 不提供 `pdf_url`，需要 `--scihub-cmd`）。
