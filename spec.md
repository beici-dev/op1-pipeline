# 把超参数选择留在循环外的代价：交叉验证乐观偏差随搜索空间与样本规模的增长

> 每个定量结论都绑定到 `manifest.json` 中的一条记录（槽位）。正文不出现无出处的测量值。

## 摘要

在分类器的开发流程里，用同一套 $k$ 折交叉验证既挑选超参数、又把其中最好的那个分数当作泛化性能，
是最常见的写法，也是已知会高估性能的写法。已有工作证明了这种高估存在，并给出嵌套交叉验证这一补救，
但很少把高估写成搜索空间与样本规模的函数。本文在固定算法（标准化 + L2 逻辑回归）上，
把网格大小 $G\in\{1,5,20,100\}$ 与样本量 $n\in\{100,300,1000,3000\}$ 都当作自变量，
对四种估计协议（平铺交叉验证、嵌套交叉验证、重复交叉验证、留出法）各跑 20 个种子，
并以 20000 个独立样本上的准确率作为真值，测量估计减去真值的偏差。

三个发现。第一，平铺交叉验证的偏差随网格单调上升：$n=100$ 时从 $G=1$ 的 {{stats.s1_flat_g1.mean_diff:.3f}}
升到 $G=100$ 的 {{stats.s1_flat_g100.mean_diff:.3f}}，每翻一倍网格平均增加 {{stats.s1_slope_flat_cv.mean_diff:.3f}}
（95% 置信区间 {{stats.s1_slope_flat_cv.ci95_lo:.3f}} 到 {{stats.s1_slope_flat_cv.ci95_hi:.3f}}）。
第二，嵌套交叉验证在同一条件下把偏差压到 {{stats.s1_nested_g100.mean_diff:.3f}}
（区间 {{stats.s1_nested_g100.ci95_lo:.3f}} 到 {{stats.s1_nested_g100.ci95_hi:.3f}}，覆盖零），
与平铺的配对差为 {{stats.s1_g100_flat_minus_nested.mean_diff:.3f}}
（{{stats.s1_g100_flat_minus_nested.ci95_lo:.3f}} 到 {{stats.s1_g100_flat_minus_nested.ci95_hi:.3f}}，
$p={{stats.s1_g100_flat_minus_nested.p:.1e}}$），代价是拟合次数从 {{table_grid.flat_cv_g100_n100_k5.mean_fits:.0f}} 涨到
{{table_grid.nested_cv_g100_n100_k5.mean_fits:.0f}}，而种子间标准差几乎不变。
第三，在两类的分布完全相同的零信号数据上，平铺交叉验证仍报出 {{table_null.flat_cv_g50_n100_k5.mean_estimate:.3f}} 的准确率，
而真值是 {{table_null.flat_cv_g50_n100_k5.mean_truth:.3f}}，20 个种子里有 {{table_null.flat_cv_g50_n100_k5.frac_gt_05:.2f}} 的偏差超过 0.05。

结论只有一条，但可以直接执行：报交叉验证分数时，必须同时报网格大小、协议与调参是否在循环内；
只写「5 折交叉验证准确率」的表格，读者无法判断那个数字是不是一个被挑过的最大值。

## 1 引言

超参数调优把模型选择变成了一次搜索，而交叉验证分数既是搜索的目标函数，又被当成搜索结果的性能报告。
这两件事共用同一批数据，就产生了偏差：被挑中的那个分数不只是「这个模型有多好」的估计，
还是「在所有候选中运气最好的那个」的估计。

这不算新问题。Varma 与 Simon 在小样本微阵列数据上已经把它写清楚：把调参放在交叉验证循环之外时，
「最优参数下的交叉验证误差」会显著低于独立测试误差；在其零信号模拟里，
最优分类器的交叉验证误差均值明显低于 50% 的真值，而嵌套交叉验证近似无偏。
Cawley 与 Talbot 进一步指出，偏差来自选择准则本身的方差，而非仅仅来自准则的期望。

那么为什么还要再写一遍？因为已有结论以「有偏/无偏」的二值形式出现，而实践中需要的是一个可比较的量：
如果我的网格是 20 个点、样本是 100 条，偏差大概几个百分点？如果我把网格扩到 100 个点，会不会更糟？
如果把 5 折重复 10 次，偏差会不会消失？这些问题在文献里没有以曲线形式给出，而它们决定了
「报分数时该写什么」和「调参预算该给多少」。

三点贡献都围绕同一个量：偏差如何随 $G$ 与 $n$ 变化。

1. **把偏差写成曲线，而不是结论**。在固定算法族上，给出偏差随 $\log G$ 的斜率（每翻一倍网格的增量）及其置信区间，
   以及偏差随 $n$ 的衰减，两个轴都用真实测量的数字画出。
2. **把「重复」这个常见补救测成反例**。重复 $k$ 次把估计的抖动压下去，但没有把偏差压下去；
   在本文设定下，$k=10$ 的偏差与 $k=1$ 在统计上不可区分。
3. **给出一个极端但真实的失效演示**：在两类同分布的数据上，平铺交叉验证可以把随机猜测报成明显优于猜测，
   并给出该现象出现的频率。

## 2 相关工作

**参数选择偏差与嵌套交叉验证。** Varma 与 Simon 构造了两类同分布的「零信号」微阵列数据，
用交叉验证挑参数后，被挑中的分类器的交叉验证误差均值明显低于真值（其报告的真值为机会水平），
超过五分之一的模拟里偏差大于二十个百分点；他们给出的补救是把调参整体放进外层循环，即嵌套交叉验证。
本文沿用这个定义，但把「40 样本 / 6000 特征」这一极端设定换成可控的 $(n,d)$ 网格，以便测出偏差的形状。

**选择准则的方差。** Cawley 与 Talbot 把估计误差分解为偏差与方差，指出低方差与无偏同等重要，
因为准则的抖动会让最小化准则的过程本身过拟合。本文的重复协议正是这一论断的操作化：
如果方差是偏差的驱动因素，增加重复应当降低偏差；本文的数据显示并非如此（见 5.6 节）。

**搜索预算作为独立变量。** Bergstra 与 Bengio 比较随机搜索与网格搜索，
说明在给定预算下扩大搜索空间能提高找到好配置的概率。本文从评估侧提出对称的问题：
扩大搜索空间同时扩大的是「被挑中的最大值」的乐观程度，两者必须一起报告。

**比较方法与报告规范。** Demšar 指出多数据集比较多分类器时需要非参数检验与效应量，而非只列均值。
本文因此对每个协议报告配对差、置信区间与 $t$ 统计量，而不只是平均准确率。

## 3 设定

### 3.1 符号

训练集 $D=\{(x_i,y_i)\}_{i=1}^{n}$，$y_i\in\{0,1\}$。算法族为
$\mathcal{A}_\lambda$：先做标准化，再做 L2 正则逻辑回归，正则强度由 $\lambda=1/C$ 控制。
网格 $\Lambda_G=\{\lambda_1,\dots,\lambda_G\}$ 在 $C\in[10^{-4},10^{4}]$ 上按对数等距取点，
$G=1$ 时固定 $C=1$，即不调参。

### 3.2 四种协议

- **平铺交叉验证（`flat_cv`）**：在同一个 5 折划分上，对每个 $C$ 计算平均准确率，
  取最高的那个分数作为性能估计。选择与报分共用同一批折。
- **嵌套交叉验证（`nested_cv`）**：外层 5 折用于报分，每折内部再用 3 折选出 $C$，
  外层留出折只用于打分，从不参与选择。
- **重复交叉验证（`repeated_cv`）**：重复 5 次 5 折；每次重复内部各自选出最优 $C$ 并记下该最优分数，
  最后把 5 个最优分数取平均。它和平铺一样把选择留在循环外，只是把估计做了平均。
- **留出法（`holdout`）**：70/30 分层切分，$C$ 在 70% 上用 5 折选出，在 30% 上打分。

### 3.3 偏差的定义

对每份训练集 $D$，真值定义为算法本身的表现：先用 5 折在 $D$ 上选出 $\hat C$，再在 $D$ 上重训，
在 20000 个来自同一分布的独立样本上测准确率，记作 $R^\ast$。
协议 $\pi$ 的估计记作 $\hat R_\pi$，**偏差** $b_\pi=\hat R_\pi-R^\ast$，正值表示乐观。
跨种子比较协议时按种子配对，因为四个协议共享同一份数据。

## 4 实验设计

![研究设计示意图](figures/method.png)

研究设计：搜索空间、样本量与四种估计协议。

### 4.1 数据

- 合成数据：`make_classification`，$n$ 个训练样本，$d$ 维特征，其中 4 维有信息量，其余为噪声，
  类别间距 1.0，5% 标签翻转；测试样本固定 20000 个，与训练集独立抽取。
- 零信号数据：$x\sim\mathcal{N}(0,I_d)$，标签与特征独立，因此真值准确率为 0.5（机会水平）。
  这一组用来回答「选择偏差能把无信号数据报成什么样」，是 Varma 与 Simon 零信号设计的可控版本。
- 每个配置 20 个种子。

### 4.2 四个子研究

| 子研究 | 自变量 | 固定 | 规模 |
|---|---|---|---|
| S1 网格 | $G\in\{1,5,20,100\}$ | $n=100$, $d=200$ | 4 协议 × 4 网格 × 20 种子 |
| S2 样本量 | $n\in\{100,300,1000,3000\}$ | $d=200$, $G=20$ | 4 协议 × 4 样本量 × 20 种子 |
| S3 零信号 | 协议 | $n=100$, $d=500$, $G=50$ | 4 协议 × 20 种子 |
| S4 重复次数 | $k\in\{1,2,5,10\}$ | $n=100$, $d=200$, $G=20$ | 20 种子 |

全部 800 个任务共产生 {{run_meta.total_model_fits:.0f}} 次模型拟合，墙钟 {{run_meta.wall_seconds:.0f}} 秒（6 进程，单机 CPU）。

### 4.3 统计

单协议偏差对零做单样本 $t$ 检验并报 95% 置信区间；协议之间按种子做配对 $t$ 检验；
偏差对 $\log_2 G$ 做最小二乘回归，报每个翻倍的斜率与区间。不做多重比较校正，
因此下文对 $p$ 值只作排序参考，主证据是配对差与区间。
「有实际意义」的偏差门槛在运行前定为 0.05（五个百分点），只用于报告超过门槛的种子比例，
不参与显著性判断。

### 4.4 关于设计迭代的说明

第一版设计取 $n=300,d=20$，烟测显示偏差落在噪声内，无法支撑结论。
在正式运行之前另做过一次定档探针（6 个种子，比较四组 $n/d$），据此把主实验定在 $n=100,d=200$，
并把 $n=1000,3000$ 留作「偏差应当消失」的对照。探针数字不进入本文的任何表格，
本文所有数字均来自 `results/` 下的一次正式运行。

## 5 结果

### 5.1 偏差随网格增长

$n=100,d=200$ 时，四个协议的平均偏差如下（每格为 20 个种子的均值）：

| $G$ | `flat_cv` | `nested_cv` | `holdout` | `repeated_cv` |
|---|---|---|---|---|
| 1 | {{table_grid.flat_cv_g1_n100_k5.mean_bias:.3f}} | {{table_grid.nested_cv_g1_n100_k5.mean_bias:.3f}} | {{table_grid.holdout_g1_n100_k5.mean_bias:.3f}} | {{table_grid.repeated_cv_g1_n100_k5.mean_bias:.3f}} |
| 5 | {{table_grid.flat_cv_g5_n100_k5.mean_bias:.3f}} | {{table_grid.nested_cv_g5_n100_k5.mean_bias:.3f}} | {{table_grid.holdout_g5_n100_k5.mean_bias:.3f}} | {{table_grid.repeated_cv_g5_n100_k5.mean_bias:.3f}} |
| 20 | {{table_grid.flat_cv_g20_n100_k5.mean_bias:.3f}} | {{table_grid.nested_cv_g20_n100_k5.mean_bias:.3f}} | {{table_grid.holdout_g20_n100_k5.mean_bias:.3f}} | {{table_grid.repeated_cv_g20_n100_k5.mean_bias:.3f}} |
| 100 | {{table_grid.flat_cv_g100_n100_k5.mean_bias:.3f}} | {{table_grid.nested_cv_g100_n100_k5.mean_bias:.3f}} | {{table_grid.holdout_g100_n100_k5.mean_bias:.3f}} | {{table_grid.repeated_cv_g100_n100_k5.mean_bias:.3f}} |

表 1：$n=100,d=200$，每格为 20 个种子的偏差均值。$G=1$ 时前两列是同一个程序（不调参），
因此数值相同；第四列在 $G=1$ 时仍与第一列略有差异，原因是重复协议换了折种子。

平铺协议在 $G=1$ 时偏差为 {{stats.s1_flat_g1.mean_diff:.3f}}，
置信区间 {{stats.s1_flat_g1.ci95_lo:.3f}} 到 {{stats.s1_flat_g1.ci95_hi:.3f}}，包含零；
不调参时没什么可挑，也就没什么可乐观。
$G=5$ 时偏差升到 {{stats.s1_flat_g5.mean_diff:.3f}}（区间 {{stats.s1_flat_g5.ci95_lo:.3f}} 到 {{stats.s1_flat_g5.ci95_hi:.3f}}），
仍然只是趋势；$G=20$ 时为 {{stats.s1_flat_g20.mean_diff:.3f}}（$p={{stats.s1_flat_g20.p:.3f}}$），
$G=100$ 时为 {{stats.s1_flat_g100.mean_diff:.3f}}（区间 {{stats.s1_flat_g100.ci95_lo:.3f}} 到 {{stats.s1_flat_g100.ci95_hi:.3f}}，
$p={{stats.s1_flat_g100.p:.3f}}$），越过噪声。
对 $\log_2 G$ 的斜率 {{stats.s1_slope_flat_cv.mean_diff:.3f}}（区间 {{stats.s1_slope_flat_cv.ci95_lo:.3f}} 到 {{stats.s1_slope_flat_cv.ci95_hi:.3f}}，
$p={{stats.s1_slope_flat_cv.p:.3f}}$）说明偏差随搜索空间近似线性增长，而不是突然出现。

由此可以读出三件事。

1. 偏差是连续量。「有没有偏差」这个问法没有意义，值得问的是「在这个 $G$、这个 $n$ 下偏差多大」。
2. 网格从 20 点扩到 100 点，平均偏差只从 {{stats.s1_flat_g20.mean_diff:.3f}} 挪到
   {{stats.s1_flat_g100.mean_diff:.3f}}，代价却是 5 倍的拟合次数；
   也就是说，扩大网格的代价主要在算力，在评估诚实度上只是缓慢恶化。
3. 种子间标准差在 $G=100$ 时为 {{stats.s1_flat_g100.sd_diff:.3f}}，与 $G=1$ 时的 {{stats.s1_flat_g1.sd_diff:.3f}} 相当：
   偏差随网格变大，而种子间标准差几乎不变：被抬高的是整个分布的位置，不是它的宽度。

### 5.2 嵌套交叉验证把偏差压回零

同一表格的后三行与第一行的对照是本文最稳的结果。嵌套协议在 $G=5,20,100$ 上的偏差分别为
{{stats.s1_nested_g5.mean_diff:.3f}}、{{stats.s1_nested_g20.mean_diff:.3f}}、{{stats.s1_nested_g100.mean_diff:.3f}}，
三个置信区间全部覆盖零（$p$ 分别为 {{stats.s1_nested_g5.p:.3f}}、{{stats.s1_nested_g20.p:.3f}}、{{stats.s1_nested_g100.p:.3f}}），
斜率 {{stats.s1_slope_nested_cv.mean_diff:.3f}} 也不显著（$p={{stats.s1_slope_nested_cv.p:.3f}}$）。

按种子配对，$G=100$ 时平铺比嵌套乐观 {{stats.s1_g100_flat_minus_nested.mean_diff:.3f}}
（{{stats.s1_g100_flat_minus_nested.ci95_lo:.3f}} 到 {{stats.s1_g100_flat_minus_nested.ci95_hi:.3f}}，
$t={{stats.s1_g100_flat_minus_nested.t:.2f}}$，$p={{stats.s1_g100_flat_minus_nested.p:.1e}}$）。
这个差值就是「把调参放在循环外」的价格标签。

但要看清这个价格的另一面：嵌套并没有让估计更稳定。$G=20$ 时嵌套的种子间标准差为
{{table_grid.nested_cv_g20_n100_k5.sd_bias:.3f}}，平铺为 {{table_grid.flat_cv_g20_n100_k5.sd_bias:.3f}}，
两者几乎相同。嵌套买到的是无偏性，不是精度。

### 5.3 成本

$G=100$ 时，嵌套每次运行平均做 {{table_grid.nested_cv_g100_n100_k5.mean_fits:.0f}} 次拟合，
平铺做 {{table_grid.flat_cv_g100_n100_k5.mean_fits:.0f}} 次，因为内层 3 折被套进了外层 5 折。
20 个种子的墙钟合计分别为 {{table_grid.nested_cv_g100_n100_k5.seconds:.1f}} 秒与
{{table_grid.flat_cv_g100_n100_k5.seconds:.1f}} 秒。在小数据上这笔钱可以付；
在需要数小时训练一次的场景里，这正是很多人选择不付、然后继续报平铺分数的原因；
本文的作用只是把这个选择的价格与收益都写成数字。

### 5.4 偏差随样本量消失

固定 $G=20,d=200$，平铺协议的偏差随 $n$ 迅速衰减：
$n=100$ 时 {{table_n.flat_cv_g20_n100_k5.mean_bias:.3f}}（$p={{stats.s2_n100_flat_cv.p:.3f}}$），
$n=300$ 时 {{table_n.flat_cv_g20_n300_k5.mean_bias:.3f}}（$p={{stats.s2_n300_flat_cv.p:.3f}}$），
$n=1000$ 时 {{table_n.flat_cv_g20_n1000_k5.mean_bias:.3f}}（$p={{stats.s2_n1000_flat_cv.p:.3f}}$），
$n=3000$ 时 {{table_n.flat_cv_g20_n3000_k5.mean_bias:.3f}}。
机制很直白：交叉验证分数的噪声随 $n$ 缩小，取最大值的操作也就没那么多噪声可利用。
这解释了为什么该问题最初是在小样本的基因表达数据里被发现的，也提醒一点：
在中等规模数据上复现不出偏差，不等于偏差不存在，可能只是样本已经足够大。

留出法在同一张表里提供反例：$n=1000$ 时它的偏差是 {{table_n.holdout_g20_n1000_k5.mean_bias:.3f}}
（$p={{stats.s2_n1000_holdout.p:.3f}}$），方向为负，即低估。
它只用了 70% 的数据训练，剩下的 30% 又只够给出一个抖动很大的分数；这里没有选择偏差。
$n=100$ 时留出法的种子间标准差 {{table_grid.holdout_g20_n100_k5.sd_bias:.3f}}，
明显高于同条件下的平铺 {{table_grid.flat_cv_g20_n100_k5.sd_bias:.3f}} 与嵌套 {{table_grid.nested_cv_g20_n100_k5.sd_bias:.3f}}。
偏差与方差是两笔账，不能互相抵赖。

### 5.5 零信号数据上的失效演示

$n=100,d=500,G=50$，两类完全同分布，真值 {{table_null.flat_cv_g50_n100_k5.mean_truth:.3f}}。

| 协议 | 平均估计 | 平均偏差 | 偏差超过 0.05 的种子比例 |
|---|---|---|---|
| `flat_cv` | {{table_null.flat_cv_g50_n100_k5.mean_estimate:.3f}} | {{table_null.flat_cv_g50_n100_k5.mean_bias:.3f}} | {{table_null.flat_cv_g50_n100_k5.frac_gt_05:.2f}} |
| `repeated_cv` | {{table_null.repeated_cv_g50_n100_k5.mean_estimate:.3f}} | {{table_null.repeated_cv_g50_n100_k5.mean_bias:.3f}} | {{table_null.repeated_cv_g50_n100_k5.frac_gt_05:.2f}} |
| `nested_cv` | {{table_null.nested_cv_g50_n100_k5.mean_estimate:.3f}} | {{table_null.nested_cv_g50_n100_k5.mean_bias:.3f}} | {{table_null.nested_cv_g50_n100_k5.frac_gt_05:.2f}} |
| `holdout` | {{table_null.holdout_g50_n100_k5.mean_estimate:.3f}} | {{table_null.holdout_g50_n100_k5.mean_bias:.3f}} | {{table_null.holdout_g50_n100_k5.frac_gt_05:.2f}} |

表 2：$n=100,d=500,G=50$，两类同分布，每格为 20 个种子。第三列是偏差超过 0.05 的种子比例。

平铺协议的平均偏差是 {{stats.s3_null_flat_cv.mean_diff:.3f}}
（{{stats.s3_null_flat_cv.ci95_lo:.3f}} 到 {{stats.s3_null_flat_cv.ci95_hi:.3f}}，$p={{stats.s3_null_flat_cv.p:.1e}}$），
单次最大偏差 {{table_null.flat_cv_g50_n100_k5.max_bias:.3f}}。
也就是说，在一份完全没有信号的数据上，这个流程有相当高的概率报出一个看上去「学到了东西」的分数。
这正是文献里所谓「在零假设上做模型选择」的失效模式，本文给的是它在给定 $n,d,G$ 下的频率与幅度。

嵌套与留出法在这批种子上分别是 {{table_null.nested_cv_g50_n100_k5.mean_bias:.3f}}
（$p={{stats.s3_null_nested_cv.p:.3f}}$）与 {{table_null.holdout_g50_n100_k5.mean_bias:.3f}}
（$p={{stats.s3_null_holdout.p:.3f}}$）。两个 $p$ 值都停在 0.05 附近，
既不能说它们干净，也不能说它们有偏；诚实的写法是「在 20 个种子下未检出显著偏差」，
并承认样本量不足以区分「零」与「两个百分点」。

### 5.6 重复没有治好偏差

$n=100,d=200,G=20$，把重复次数 $k$ 从 1 加到 10：

| $k$ | 平均偏差 |
|---|---|
| 1 | {{table_repeats.repeated_cv_g20_n100_k1.mean_bias:.3f}} |
| 2 | {{table_repeats.repeated_cv_g20_n100_k2.mean_bias:.3f}} |
| 5 | {{table_repeats.repeated_cv_g20_n100_k5.mean_bias:.3f}} |
| 10 | {{table_repeats.repeated_cv_g20_n100_k10.mean_bias:.3f}} |

表 3：$n=100,d=200,G=20$，重复次数 $k$ 与偏差均值（20 个种子）。

配对差 $k=10$ 减 $k=1$ 为 {{stats.s4_k10_minus_k1.mean_diff:.3f}}
（{{stats.s4_k10_minus_k1.ci95_lo:.3f}} 到 {{stats.s4_k10_minus_k1.ci95_hi:.3f}}，$p={{stats.s4_k10_minus_k1.p:.3f}}$），
没有下降，方向上还略微上升。这个结果可以从机制上解释：重复降低的是估计围绕其自身期望的抖动，
而偏差来自「在同一批数据上挑最大值」这一动作；换折并不改变这一点。
更糟的是本文这种「每次重复取各自最优再平均」的写法，把多个极值一起平均了进来，
因此它比单次平铺更乐观（对照 {{stats.s1_g100_flat_minus_repeated.mean_diff:.3f}} 的配对差，
不过该差值的 $p={{stats.s1_g100_flat_minus_repeated.p:.3f}}$，只在趋势层面成立）。

实践含义：把 5 折换成 5×5 重复可以提高报告的稳定性，但**不能**提高报告的真实性。
如果唯一目的是得到一个可信的泛化估计，预算应该花在嵌套上，而不是花在重复上。

## 6 讨论

**为什么偏差的形状近似线性。** 在固定 $n$ 下，每个候选 $C$ 的交叉验证分数都有独立的噪声，
取最大值的期望随候选数对数的增长而增长，这与 Varma 与 Simon 给出的一维推导
（$K$ 个真实误差相同的候选，最小估计低于真值的概率为 $1-(1/2)^K$）方向一致。
本文的斜率 {{stats.s1_slope_flat_cv.mean_diff:.3f}} 是这一现象在本设定下的经验刻度，而不是通用常数。

**扩大网格会不会伤害最终模型的真实性能？** 本文的数据里，$G=100$ 的真值比 $G=1$ 低
{{stats.s1_truth_g100_minus_g1.mean_diff:.3f}}，区间 {{stats.s1_truth_g100_minus_g1.ci95_lo:.3f}} 到
{{stats.s1_truth_g100_minus_g1.ci95_hi:.3f}}，$p={{stats.s1_truth_g100_minus_g1.p:.3f}}$。
方向与「选择过拟合」的预期一致，但未达显著。本文不把它写成结论，只记为一个待检验的开放问题：
在更大的种子数下，这个差值是否稳定为负。

**报告规范的三条建议**都可以直接写进论文的表格脚注：

1. 报交叉验证分数时写明网格大小 $G$，哪怕只是一句「$C$ 在 40 个对数等距点上选取」。
2. 若调参在循环内（嵌套），写明内外折数；若在循环外，不要用「交叉验证准确率」这种留有余地的措辞，
   而应写成「用于选择的最优交叉验证分数」。
3. 不要用重复次数替代嵌套；两者改善的是不同的东西。

## 7 效度威胁

- **单一算法族。** 只有 L2 逻辑回归这一条凸的、连续的路径。树深度、早停轮数这类离散且不连续的参数，
  其选择偏差结构可能不同，本文结论不覆盖。
- **合成数据为主。** 真值必须来自已知分布，因此三个主实验都用生成过程，只有零信号实验部分模仿了真实数据的维度。
  结论的正确表述是「对给定生成过程」，而不是「对任意真实数据」。
- **种子数 20。** 足以检出 {{stats.s1_g100_flat_minus_nested.mean_diff:.3f}} 量级的配对差，
  但不足以判定 {{table_null.nested_cv_g50_n100_k5.mean_bias:.3f}} 这样的偏差是否真为零。
- **真值与嵌套的训练规模不同。** 嵌套的每一折只用 4/5 的数据训练，真值却用全部 $D$ 训练，
  所以嵌套天然预期略偏悲观；本文在 $G=100$ 上测到的是 {{stats.s1_nested_g100.mean_diff:.3f}}（偏乐观），
  方向与预期相反但落在噪声内，不据此推论。
- **未做多重比较校正。** 共 {{run_meta.tasks:.0f}} 个任务、43 个推断量并列报告，
  单个 $p$ 值接近 0.05 的条目应视为提示而不是结论。
- **协议定义有自由度。** `repeated_cv` 取「每次重复最优再平均」，换成「先平均曲线再取最大」会得到不同的偏差；
  本文只测了前者，因为它更接近常见的实现。

## 8 结论

在固定算法、可控数据上，交叉验证的乐观偏差是搜索空间与样本量的连续函数：
$n=100$ 时每翻一倍网格平均增加 {{stats.s1_slope_flat_cv.mean_diff:.3f}}，
而样本从 100 涨到 1000 时它基本消失。
嵌套交叉验证把偏差压到统计零，代价是拟合次数从 {{table_grid.flat_cv_g100_n100_k5.mean_fits:.0f}} 涨到
{{table_grid.nested_cv_g100_n100_k5.mean_fits:.0f}}；重复交叉验证降低了抖动却没降低偏差，因此不能替代嵌套。

对写论文的人和读论文的人，这给出同一句话：在本文的设定范围内，交叉验证分数应写成「模型 + 搜索空间 + 评估协议」三者的联合属性，单报一个分数不够。

## 复现

```
py -3.11 code/cv_bias_study.py --jobs 6   # -> results/raw.csv, summary.csv, run_meta.json
py -3.11 code/analyze.py                  # -> results/stats.csv, table_{grid,n,null,repeats}.csv
claimforge scan . --key config            # -> manifest.json
claimforge build .                        # 闸门
```

运行环境、依赖版本、任务数与拟合总次数记录在 `results/run_meta.json`；
每个数字可由 `results/*.csv` 中对应的 `config` 行回查。种子固定，无外部数据依赖。

## 参考文献

1. Varma S., Simon R. Bias in error estimation when using cross-validation for model selection. *BMC Bioinformatics*, 7:91, 2006. doi:10.1186/1471-2105-7-91
2. Cawley G.C., Talbot N.L.C. On Over-fitting in Model Selection and Subsequent Selection Bias in Performance Evaluation. *Journal of Machine Learning Research*, 11(70):2079–2107, 2010.
3. Bergstra J., Bengio Y. Random Search for Hyper-Parameter Optimization. *Journal of Machine Learning Research*, 13(10):281–305, 2012.
4. Demšar J. Statistical Comparisons of Classifiers over Multiple Data Sets. *Journal of Machine Learning Research*, 7(1):1–30, 2006.
5. Pedregosa F. et al. Scikit-learn: Machine Learning in Python. *Journal of Machine Learning Research*, 12(85):2825–2830, 2011.
6. Efron B., Tibshirani R.J. Improvements on cross-validation: the .632+ bootstrap method. *Journal of the American Statistical Association*, 92:548–560, 1997.
7. Molinaro A.M., Simon R., Pfeiffer R.M. Prediction error estimation: a comparison of resampling methods. *Bioinformatics*, 21:3301–3307, 2005.
