# 断裂构造对热液成矿流体汇聚与脉动排泄的控制：二维 Darcy 流的参数敏感性实验

> 说明：本文所有小数都是槽位，绑定 `manifest.json` 中来自 `results/` 的一条记录；模型参数在 `results/params.json`，结果表在 `results/table_*.csv`，文末给出复现命令。

## 摘要

热液成矿的一个基本问题是构造如何组织流体的供给、输运与排泄。断裂阀（fault-valve）模型把断裂描述为周期性开启的通道，但渗透率反差、断裂几何与断层阀循环各自控制什么、量级多大，仍缺少在同一模型框架内的定量比较。本文建立单相、等温、不可压缩的二维 Darcy 流模型：在 {{params.W_km:.0f}} km × {{params.D_km:.0f}} km 的地壳剖面上，以渗透率反差、断裂倾角、断裂宽度、盲断层与扩容透镜体为自变量做稳态实验（27 次求解），并以断裂带渗透率的「封闭—开启」切换构造 {{params.s3_cycles:.0f}} 个旋回的断层阀循环（7 个参数方案）。

三个结果。第一，稳态下断裂露头排泄份额 $F$ 主要由渗透率反差决定，且在 logit–log 坐标下近似线性：倾角 {{params.dip_deg:.0f}}° 时 $F$ 从 $R={{params.R_s1_min:.0f}}$ 的 {{table_s1.r10_dip60.F_surf:.3f}} 升到 $R={{params.R_s1_max:.0f}}$ 的 {{table_s1.r10000_dip60.F_surf:.3f}}，logit($F$) 随 $\log_{10}R$ 的斜率为每数量级 {{stats.s1_logit_slope_dip60.estimate:.2f}}；倾角从 {{params.dip_min:.0f}}° 变到 {{params.dip_max:.0f}}° 的作用最多相当于把 $R$ 提高一倍。第二，几何决定排泄的集中程度：$R=100$ 的贯通断裂把一半以上的流量从占宽度约四十分之一的露头排出（$F={{table_s2.through_w300.F_surf:.3f}}$，峰值通量 {{table_s2.through_w300.q_peak_mmyr:.1f}} mm/yr），尖端埋深 {{params.tip_shallow_m:.0f}} m 的盲断层把峰值通量压到 {{table_s2.blind_tip2000.q_peak_mmyr:.2f}} mm/yr、半排泄宽度由 {{table_s2.through_w300.W50_km:.1f}} km 展宽到 {{table_s2.blind_tip2000.W50_km:.1f}} km，扩容透镜体使中深度流量份额由 {{table_s2.through_w300.F_mid:.3f}} 升到 {{table_s2.dilational_lens.F_mid:.3f}}。第三，断层阀循环把连续补给变成脉冲排泄：基准方案旋回周期 {{table_s3.base.period_mean_yr:.0f}} yr、开启时长 {{table_s3.base.open_dur_mean_yr:.0f}} yr、单次排泄量 {{table_s3.base.event_vol_mean_m3_per_m:.0f}} m³/m、脉冲份额 {{table_s3.base.pulse_share_mean:.2f}}；周期与储水系数 $S_s$ 近线性正相关（对数斜率 {{stats.s3_period_vs_ss.estimate:.2f}}），而开启期反差 $R_{open}$ 存在临界值（约 {{stats.s3_rcrit_open.estimate:.0f}}），低于它断层开启后不再闭合，循环消失。

模型不含温度、盐度、化学反应与应力耦合，结论应读作机制层面的一阶敏感性排序，而不是对某一具体矿床的定量拟合。

**关键词**：构造控矿；断层阀；流体聚焦；断裂带渗透率；Darcy 流数值模拟；造山型金矿

## 1 引言

构造作用与成矿的关系，是矿床学与构造地质学交叉的核心问题：构造不仅关系到成矿物质与流体的来源，也通过断裂、裂隙与褶皱等构造型式决定了流体运移的通道与驱动力，并通过断裂的开启—封闭、扩容空间的形成与压力骤变决定了流体的聚集与矿质的沉淀。从造山型金矿、密西西比谷型（MVT）铅锌矿到斑岩铜矿，不同矿床类型的研究都表明：离开构造对流体系统的组织，单纯的「源岩富集」很难解释矿体为什么出现在某个具体位置。

在众多构造控矿机制中，断裂阀（fault-valve）模型是影响最广的一个（Sibson et al., 1988; Sibson, 1992; Cox, 1995; Cox, 2005）。该模型指出：在挤压或走滑应力状态下，断裂带在封闭期作为低渗透屏障，使深部流体超压不断积累；当流体压力接近静岩压力时断裂发生破裂，渗透率骤增，流体沿断裂快速向上排泄并伴随压力骤降，随后断裂重新封闭，进入下一个循环。天然断裂带中脉体的反复张开—充填结构、流体包裹体记录的巨大压力波动，以及同震减压引发的闪蒸（Weatherley & Henley, 2013），都被看作这一机制的产物；断裂带核部与损伤带的渗透结构（Caine et al., 1996）、余震区的局部流体流动（Micklethwaite & Cox, 2004）以及主干断裂网络的输导作用（Sibson, 2019）进一步丰富了这一图景。在我国，胶东金矿集区焦家断裂的构造—成矿年代学研究（Deng et al., 2015）与华北克拉通成矿作用的整体认识（Zhai & Santosh, 2013）也把断裂构造的活动与再活化放在关键位置。类似的构造驱动流体系统还见于沉积盆地的卤水成矿（Garven & Freeze, 1984; Bethke, 1986）、区域变质流体系统（Oliver, 1996; Yardley & Cleverley, 2015）以及斑岩岩浆—热液系统（Tosdal & Richards, 2001; Sillitoe, 2010; Richards, 2011）；增生造山带金矿的统一模型（Groves et al., 1998; Goldfarb et al., 2001; Hronsky et al., 2012）与构造控矿的数值模拟（Codeço et al., 2022）也强调构造对流体通道的组织。

这些工作给出了清晰的定性图景，但仍有三个具体问题缺少在同一模型框架内的定量比较。其一，断裂要成为流体输导的主通道，其渗透率相对围岩需要高出多少？倾角与渗透率反差相比，哪个对汇聚的控制更强？其二，断裂的几何——宽度、是否盲断层、是否存在扩容的阶区或透镜体——如何改变流体在地表的排泄是「点状集中」还是「弥散」？其三，断层阀循环的周期、单次开启时长与单次排泄量由哪些参数控制，量级如何？

本文针对上述三个问题，建立一个尽可能简单、完全可复现的二维 Darcy 流数值模型：不含温度、盐度、化学反应与应力耦合，只保留「渗透率结构 + 流体守恒 + 断层阀式渗透率切换」这三件事。这样做的目的不是拟合某个具体矿床，而是给出一阶控制的敏感性排序，并让每一条定量结论都能追溯到可重算的结果表（见文末「复现」）。我们想检验的预期是：（P1）断裂露头排泄份额随渗透率反差单调上升，并在 logit–log 坐标下近似线性；（P2）倾角的作用弱于渗透率反差；（P3）盲断层使地表排泄由集中变为弥散，扩容透镜体在其所在深度集中更多流量；（P4）断层阀循环的周期随储水系数增大、随底部补给增大而缩短。

## 2 地质概念模型与已有认识

### 2.1 断裂带的渗透结构

断裂带通常由低渗透的核部与高渗透的损伤带组成（Caine et al., 1996），其整体可以是导水通道，也可以是阻水屏障，取决于核部与损伤带的性质对比及断裂活动阶段。上地壳渗透率并非固定常数：地热与变质资料反演给出的渗透率随深度与构造活动变化可达数个数量级（Manning & Ingebritsen, 1999; Ingebritsen & Manning, 2010）。在成矿尺度上，区域变质过程中流体沿断裂与剪切带的构造控流已被系统分类（Oliver, 1996），变质流体作为成矿物质载体的作用亦有专门评述（Yardley & Cleverley, 2015）。这些认识意味着，把断裂简化为「高渗透通道」并不足够：更关键的是它与围岩的渗透率反差，以及这种反差在断裂活动旋回中的变化。

### 2.2 断层阀、地震泵与脉动排泄

断层阀模型的核心是断裂带渗透率的周期性切换（Sibson et al., 1988; Sibson, 1992）。断裂带在震间期被热液矿物沉淀或断层泥所封闭，流体在下盘或断裂带深部积累超压；当超压达到使断裂重新破裂的阈值时，断裂带渗透率骤增——在地震破裂或余震区，渗透率的增强可以持续一段时间（Micklethwaite & Cox, 2004）——流体向浅部快速排泄；排泄完成后断裂再封闭（Cox, 1995, 2005）。这一循环把深部相对连续的流体供给转化为周期性的浅部脉冲，并在破裂瞬间造成大幅度的压力骤降；Weatherley 与 Henley（2013）用数值实验说明，这种同震减压足以引起流体闪蒸，从而使金在短时间、有限空间内大量沉淀。Sibson（2019）进一步提出「主干断裂」概念，强调区域性高渗透断裂网络在矿化系统中的输导作用。

### 2.3 其他构造驱动的成矿流体系统

断层阀并不是构造控矿的唯一模式，但它所刻画的「构造控制渗透率、渗透率控制流动、流动控制成矿位置」的逻辑具有普遍性。在沉积盆地中，地形或构造压实驱动的区域地下水流把盆地卤水运移到抬升边缘形成 MVT 矿床，是经典的数值模型研究对象（Garven & Freeze, 1984; Bethke, 1986）。在斑岩系统中，岩浆房出溶的流体沿岩体顶部与围岩中的构造薄弱带集中，构造活动（如伸展或走滑）决定了矿体与蚀变带的几何（Tosdal & Richards, 2001; Sillitoe, 2010），岩浆本身的水含量则是物质基础（Richards, 2011）。在造山型金矿中，增生造山带的长期构造演化与断裂网络共同决定了成矿流体的规模与位置（Groves et al., 1998; Goldfarb et al., 2001; Hronsky et al., 2012）。近年来，针对岩浆—热液系统中构造控矿的数值模拟开始把断裂几何与流体流动放在同一模型中求解（Codeço et al., 2022），与本文的思路相近，但耦合程度更高。

### 2.4 本文的切入点

上述研究大多以概念模型、天然实例解剖或高维耦合数值模型为主。本文不重复这些工作，而是把问题缩小到最小可计算的核心：在一个均质围岩剖面上放置一条（或一条带扩容透镜体的）断裂带，用单相 Darcy 流计算流场的再分配，并对渗透率反差、倾角、几何与断层阀切换做系统的参数扫描。它的价值在于给出一阶排序和量级，为后续耦合温度与化学的模型提供参照。

## 3 模型与方法

### 3.1 控制方程与假设

以静水压力为参照，把总流体压力写成 $p=\rho_w g\,(z_s-z)+p'$，其中 $z$ 向下为正、$z_s$ 为地表高程，$p'$ 为超压。单相、不可压缩、等温流体的 Darcy 通量为 $\mathbf{q}=-(k/\mu)\nabla p'$，其中 $k$ 为渗透率，$\mu$ 为流体黏度。稳态流满足 $\nabla\cdot(k\nabla p')=0$；瞬态流满足 $S_s\,\partial p'/\partial t=\nabla\cdot(k/\mu\,\nabla p')$，$S_s$ 为储水系数。模型作如下简化：流体为单一水相，黏度取常数（约 200 ℃ 盐水，$\mu=2\times10^{-4}$ Pa·s）；不考虑温度场、盐度效应、矿物反应与沉淀；不考虑变形与应力的显式耦合，断裂带渗透率的「封闭—开启」切换以给定的阈值规则表示。问题为二维剖面问题，沿走向不变。

### 3.2 几何、边界与参数

模型域宽 {{params.W_km:.0f}} km、深 {{params.D_km:.0f}} km，均匀网格 {{params.h_m:.0f}} m（{{params.nx:.0f}}×{{params.nz:.0f}} 个单元）。断裂带是过模型中心、倾角 $\theta$、垂直宽度 $w$ 的平面带，带内渗透率 $k_f=R\,k_{bg}$（$R$ 为渗透率反差，$k_{bg}$ 为围岩渗透率）；「盲断层」指断裂带只存在于深度 $z\ge\text{tip}$ 以下的部分；「扩容透镜体」是以模型中心为中心、水平半轴 $a$、垂向半轴 $b$、渗透率同为 $R\,k_{bg}$ 的椭圆体。边界条件：顶界 $p'=0$（自由排泄面）；两侧无流；底界在稳态实验中取固定超压 $\Delta P={{params.dP_mpa:.0f}}$ MPa，在瞬态实验中取固定向上的补给通量 $q_0$。

瞬态实验的切换规则如下：封闭期断裂带渗透率 $k_f=R_{seal}\,k_{bg}$（$R_{seal}={{params.R_seal:.2f}}$），开启期 $k_f=R_{open}\,k_{bg}$（基准 $R_{open}={{params.R_open:.0f}}$）。当断裂带最深处 {{params.monitor_depth_m:.0f}} m 范围内的平均超压达到破裂阈值 $p_{fail}={{params.p_fail_mpa:.0f}}$ MPa 时，断层开启；当该平均超压回落到闭合阈值 $p_{close}={{params.p_close_mpa:.0f}}$ MPa 时，断层重新封闭。初始超压取线性剖面（底界等于 $p_{fail}$，顶界为零），相当于从一个已经充注的储库开始积分。

表 1：模型参数与扫描范围

| 参数 | 符号 | 基准取值 | 扫描范围 |
|---|---|---|---|
| 模型宽度 | $W$ | {{params.W_km:.0f}} km | — |
| 模型深度 | $D$ | {{params.D_km:.0f}} km | — |
| 网格间距 | $h$ | {{params.h_m:.0f}} m | 100 / 50 / 25 m |
| 流体黏度 | $\mu$ | $2\times10^{-4}$ Pa·s | — |
| 围岩渗透率 | $k_{bg}$ | $10^{-18}$ m² | — |
| 底界超压（稳态） | $\Delta P$ | {{params.dP_mpa:.0f}} MPa | — |
| 底界补给通量（瞬态） | $q_0$ | {{params.q0_mmyr:.1f}} mm/yr | {{params.q0_low_mmyr:.2f}} / {{params.q0_mmyr:.1f}} / {{params.q0_high_mmyr:.1f}} mm/yr |
| 储水系数（瞬态） | $S_s$ | $10^{-10}$ Pa⁻¹ | $3\times10^{-11}$ / $10^{-10}$ / $3\times10^{-10}$ Pa⁻¹ |
| 断裂带宽度 | $w$ | {{params.fault_width_m:.0f}} m | 100 / 300 / 1000 m |
| 断裂倾角 | $\theta$ | {{params.dip_deg:.0f}}° | 30°–90° |
| 渗透率反差（稳态） | $R$ | 100 | 10–10000 |
| 封闭期反差 | $R_{seal}$ | {{params.R_seal:.2f}} | — |
| 开启期反差 | $R_{open}$ | {{params.R_open:.0f}} | 100 / 1000 / 10000 |
| 破裂阈值 | $p_{fail}$ | {{params.p_fail_mpa:.0f}} MPa | — |
| 闭合阈值 | $p_{close}$ | {{params.p_close_mpa:.0f}} MPa | — |
| 扩容透镜体半轴 | $a\times b$ | {{params.lens_a_m:.0f}} m × {{params.lens_b_m:.0f}} m | — |
| 盲断层尖端埋深 | tip | — | 2000 / 4000 m |

![图 1 二维 Darcy 流模型与三种断裂几何示意：(a) 贯通断裂；(b) 盲断层；(c) 贯通断裂叠加扩容透镜体。顶界为零超压排泄面，两侧无流，底界为固定超压或补给通量。](figures/fig1_model.png)

### 3.3 观测指标

稳态实验报告以下指标：（i）$F$，断裂露头（顶界上渗透率高于围岩的单元）排泄量占总排泄量的份额；（ii）$F_{base}$，底界补给中进入断裂带的份额；（iii）$F_{mid}$，中深度（$z=D/2$）处断裂带或透镜体内通过的垂向流量份额；（iv）$q_{avg}$ 与 $q_{peak}$，分别为断面平均与地表最大垂向 Darcy 通量（mm/yr）；（v）$W_{50}$，包含 50% 地表排泄量的最小地表宽度（km），用来度量排泄的集中程度；（vi）$E_{mid}=F_{mid}/\phi$，其中 $\phi$ 为该深度断裂带或透镜体的水平宽度占模型宽度的比例，即单位宽度上的流量富集倍数。

瞬态实验对每个旋回报告：旋回周期 $T$（相邻两次开启时刻之差）、开启时长 $T_{open}$、单次排泄量 $V_{event}$（开启期间通过断裂露头的地表排泄体积，按每米走向计，单位 m³/m）、开启期间的地表峰值通量 $q_{peak}^{ev}$，以及脉冲份额 $\varphi=V_{event}/(q_0 W T)$，即旋回内总补给中以脉冲形式排出的比例。为避开起振阶段与缓慢漂移，表 4 的统计量取每个方案第 {{params.s3_summary_from:.0f}}–{{params.s3_cycles:.0f}} 个旋回。

### 3.4 实验矩阵

稳态实验分两组。S1 考察渗透率反差与倾角：$R\in\{10,100,1000,10000\}$、$\theta\in\{30^\circ,45^\circ,60^\circ,75^\circ,90^\circ\}$，共 20 次求解。S2 考察断裂几何，固定 $R=100$、$\theta=60^\circ$：均质围岩参照（$R=1$，无断裂效应）、断裂宽度 100/300/1000 m、盲断层尖端埋深 2000/4000 m、以及贯通断裂叠加扩容透镜体，共 7 次求解。瞬态实验（S3）以基准方案为中心做单因素扫描：$S_s$ 取 $3\times10^{-11}$、$10^{-10}$、$3\times10^{-10}$ Pa⁻¹；$R_{open}$ 取 100、1000、10000；$q_0$ 取 {{params.q0_low_mmyr:.2f}}、{{params.q0_mmyr:.1f}}、{{params.q0_high_mmyr:.1f}} mm/yr；连同基准共 7 个方案，每个方案积分 {{params.s3_cycles:.0f}} 个旋回。另以 $R=100$、$\theta=60^\circ$ 的贯通断裂做 $h=100/50/25$ m 的网格收敛检查（3 次求解）。

### 3.5 数值方法与验证

控制方程用单元中心有限体积法离散，单元界面渗透率取两侧单元的调和平均，顶、底界的 Dirichlet 条件按半单元距离处理；稳态与瞬态均对稀疏线性系统做直接求解（SciPy）。时间推进采用隐式 Euler，封闭期时间步 {{params.dt_seal_yr:.0f}} yr，开启期时间步 {{params.dt_open_yr:.2f}} yr（并按 $R_{open}$ 反比调整，以保持各方案开启期的步数可比）；开启与闭合的判据在时间步层面检查，事件时刻的分辨率因此等于相应的时间步长。稳态解的质量守恒相对误差不超过 {{stats.s1_mass_balance.estimate:.1e}}；在全部 S1 计算中，由顶界与底界分别积分得到断裂份额之差 $|F_{surf}-F_{base}|$ 最大为 {{stats.s1_conservation.estimate:.1e}}。作为解析核对，若把断裂与围岩近似为两条并联的垂直通道，可得 $F\approx q/(1+q)$，其中 $q=R\,(w/W)\sin\theta$；S1 的 20 个数值解与该解析估计的平均绝对差为 {{stats.s1_parallel_channel.estimate:.3f}}（最大 {{stats.s1_parallel_channel_max.estimate:.3f}}），说明数值解与一维通道模型在量级和趋势上一致，差异来自流向断裂的侧向汇聚与网格离散。

## 4 结果

### 4.1 渗透率反差与断裂倾角（S1）

表 2：稳态 S1——不同渗透率反差 $R$ 与断裂倾角 $\theta$ 下的断裂露头排泄份额 $F$（$w=300$ m，每格为一次稳态求解）

| $R$ \ $\theta$ | 30° | 45° | 60° | 75° | 90° |
|---|---|---|---|---|---|
| 10 | {{table_s1.r10_dip30.F_surf:.3f}} | {{table_s1.r10_dip45.F_surf:.3f}} | {{table_s1.r10_dip60.F_surf:.3f}} | {{table_s1.r10_dip75.F_surf:.3f}} | {{table_s1.r10_dip90.F_surf:.3f}} |
| 100 | {{table_s1.r100_dip30.F_surf:.3f}} | {{table_s1.r100_dip45.F_surf:.3f}} | {{table_s1.r100_dip60.F_surf:.3f}} | {{table_s1.r100_dip75.F_surf:.3f}} | {{table_s1.r100_dip90.F_surf:.3f}} |
| 1000 | {{table_s1.r1000_dip30.F_surf:.3f}} | {{table_s1.r1000_dip45.F_surf:.3f}} | {{table_s1.r1000_dip60.F_surf:.3f}} | {{table_s1.r1000_dip75.F_surf:.3f}} | {{table_s1.r1000_dip90.F_surf:.3f}} |
| 10000 | {{table_s1.r10000_dip30.F_surf:.3f}} | {{table_s1.r10000_dip45.F_surf:.3f}} | {{table_s1.r10000_dip60.F_surf:.3f}} | {{table_s1.r10000_dip75.F_surf:.3f}} | {{table_s1.r10000_dip90.F_surf:.3f}} |

固定 $\theta=60^\circ$ 时，$F$ 随 $R$ 单调上升：$R=10$ 为 {{table_s1.r10_dip60.F_surf:.3f}}，$R=100$ 为 {{table_s1.r100_dip60.F_surf:.3f}}，$R=1000$ 为 {{table_s1.r1000_dip60.F_surf:.3f}}，$R=10000$ 为 {{table_s1.r10000_dip60.F_surf:.3f}}。与此同时，断面平均通量 $q_{avg}$ 从 $R=10$ 的 {{table_s1.r10_dip60.q_avg_mmyr:.2f}} mm/yr 升到 $R=10000$ 的 {{table_s1.r10000_dip60.q_avg_mmyr:.1f}} mm/yr，地表峰值通量 $q_{peak}$ 从 {{table_s1.r10_dip60.q_peak_mmyr:.2f}} mm/yr 升到 {{table_s1.r10000_dip60.q_peak_mmyr:.0f}} mm/yr；作为参照，均质围岩（$R=1$）的 $q_{avg}$ 只有 {{table_s2.homogeneous.q_avg_mmyr:.3f}} mm/yr（表 3 第一行）。也就是说，当 $R$ 达到 100 时，水平宽度只约占模型宽度四十分之一的断裂露头已经排出了一半以上的流体；$R$ 再增大两个数量级，$F$ 才从 {{table_s1.r100_dip60.F_surf:.2f}} 缓慢逼近 1。

把 $F$ 写成 logit 坐标 $\ln[F/(1-F)]$ 对 $\log_{10} R$ 回归，$\theta=60^\circ$ 的四个点落在一条直线上：斜率为每数量级 {{stats.s1_logit_slope_dip60.estimate:.2f}}（95% 置信区间 {{stats.s1_logit_slope_dip60.ci95_lo:.2f}}–{{stats.s1_logit_slope_dip60.ci95_hi:.2f}}，$R^2={{stats.s1_logit_slope_dip60.r2:.3f}}$）。这与并联通道估计给出的每数量级 $\ln 10$ 相符：该估计把断裂与围岩当作两条并联的垂直通道，得到 $F\approx q/(1+q)$、$q=R\,(w/W)\sin\theta$；S1 全部 20 个数值解与它的平均绝对差为 {{stats.s1_parallel_channel.estimate:.3f}}，最大 {{stats.s1_parallel_channel_max.estimate:.3f}}。这说明一个只含几何与反差的并联通道公式已经抓住 $F$ 的一阶变化，二维数值解多出的部分来自流向断裂的侧向汇聚。

倾角的作用是次要的。同一 $R$ 下把 $\theta$ 从 30° 增到 90°，$F$ 的比值在 $R=10$、100、1000、10000 时分别为 {{stats.s1_dip_ratio_r10.estimate:.2f}}、{{stats.s1_dip_ratio_r100.estimate:.2f}}、{{stats.s1_dip_ratio_r1000.estimate:.2f}}、{{stats.s1_dip_ratio_r10000.estimate:.2f}}：倾角只在低反差时明显，高反差时 $F$ 已接近 1，倾角效应随之饱和。在并联通道估计里 $\theta$ 只以 $\sin\theta$ 出现，30° 到 90° 的 $\sin\theta$ 之比为 2，最多相当于把 $R$ 提高一倍——这给出了倾角效应的上限。对「断裂能否成为主通道」这个问题而言，$R$ 是主控参数，$\theta$ 只是通过 $\sin\theta$ 对有效反差的修正。

![图 2 稳态渗透率反差与倾角实验：(a) 不同断裂倾角下地表排泄份额 F 随渗透率反差 R 的变化；(b) 倾角为 60° 时 ln[F/(1−F)] 对 log10 R 的线性关系与拟合曲线。](figures/fig2_s1.png)

### 4.2 断裂几何（S2）

表 3：稳态 S2——断裂几何对排泄格局的影响（$R=100$、$\theta=60^\circ$；第一行为均质参照 $R=1$）

| 方案 | 宽度 (m) | $F_{surf}$ | $F_{mid}$ | $q_{peak}$ (mm/yr) | $q_{avg}$ (mm/yr) | $W_{50}$ (km) |
|---|---|---|---|---|---|---|
| 均质参照 | 300 | {{table_s2.homogeneous.F_surf:.3f}} | {{table_s2.homogeneous.F_mid:.3f}} | {{table_s2.homogeneous.q_peak_mmyr:.2f}} | {{table_s2.homogeneous.q_avg_mmyr:.2f}} | {{table_s2.homogeneous.W50_km:.1f}} |
| 贯通 $w=100$ m | 100 | {{table_s2.through_w100.F_surf:.3f}} | {{table_s2.through_w100.F_mid:.3f}} | {{table_s2.through_w100.q_peak_mmyr:.2f}} | {{table_s2.through_w100.q_avg_mmyr:.2f}} | {{table_s2.through_w100.W50_km:.1f}} |
| 贯通 $w=300$ m | 300 | {{table_s2.through_w300.F_surf:.3f}} | {{table_s2.through_w300.F_mid:.3f}} | {{table_s2.through_w300.q_peak_mmyr:.1f}} | {{table_s2.through_w300.q_avg_mmyr:.2f}} | {{table_s2.through_w300.W50_km:.1f}} |
| 贯通 $w=1000$ m | 1000 | {{table_s2.through_w1000.F_surf:.3f}} | {{table_s2.through_w1000.F_mid:.3f}} | {{table_s2.through_w1000.q_peak_mmyr:.1f}} | {{table_s2.through_w1000.q_avg_mmyr:.2f}} | {{table_s2.through_w1000.W50_km:.1f}} |
| 盲断层，尖端 2000 m | 300 | — | {{table_s2.blind_tip2000.F_mid:.3f}} | {{table_s2.blind_tip2000.q_peak_mmyr:.2f}} | {{table_s2.blind_tip2000.q_avg_mmyr:.2f}} | {{table_s2.blind_tip2000.W50_km:.1f}} |
| 盲断层，尖端 4000 m | 300 | — | {{table_s2.blind_tip4000.F_mid:.3f}} | {{table_s2.blind_tip4000.q_peak_mmyr:.2f}} | {{table_s2.blind_tip4000.q_avg_mmyr:.2f}} | {{table_s2.blind_tip4000.W50_km:.1f}} |
| 扩容透镜体 | 300 | {{table_s2.dilational_lens.F_surf:.3f}} | {{table_s2.dilational_lens.F_mid:.3f}} | {{table_s2.dilational_lens.q_peak_mmyr:.1f}} | {{table_s2.dilational_lens.q_avg_mmyr:.2f}} | {{table_s2.dilational_lens.W50_km:.1f}} |

均质参照下地表排泄是均匀的：$q_{avg}=q_{peak}={{table_s2.homogeneous.q_avg_mmyr:.2f}}$ mm/yr，半排泄宽度 $W_{50}={{table_s2.homogeneous.W50_km:.1f}}$ km，恰为模型宽度的一半；$F$ 等于露头所占的面积份额 {{table_s2.homogeneous.F_surf:.3f}}。保持中心位置不变，把断裂宽度从 100 m 增到 300 m 再增到 1000 m，$F$ 从 {{table_s2.through_w100.F_surf:.3f}} 升到 {{table_s2.through_w300.F_surf:.3f}} 再到 {{table_s2.through_w1000.F_surf:.3f}}（相对 300 m 分别为 {{stats.s2_width_gain_100_vs_300.estimate:.2f}} 与 {{stats.s2_width_gain_1000_vs_300.estimate:.2f}} 倍），$q_{peak}$ 从 {{table_s2.through_w100.q_peak_mmyr:.2f}} mm/yr 升到 {{table_s2.through_w1000.q_peak_mmyr:.1f}} mm/yr，$W_{50}$ 从 {{table_s2.through_w100.W50_km:.1f}} km 收缩到 {{table_s2.through_w300.W50_km:.1f}} km。100 m 宽的细断裂虽然反差同样是 100 倍，却只带走 {{table_s2.through_w100.F_surf:.3f}} 的流量，地表排泄格局与均质情形（$W_{50}={{table_s2.homogeneous.W50_km:.1f}}$ km）几乎一样：单靠「反差大」不够，断裂还必须有足够的横向宽度，即足够大的有效导水系数，才能成为主通道。

盲断层把集中排泄彻底打散。尖端埋深 {{params.tip_shallow_m:.0f}} m 时，断裂带在 2 km 以下仍然吸收底界补给（$F_{base}={{table_s2.blind_tip2000.F_base:.3f}}$），但在中深度只通过 {{table_s2.blind_tip2000.F_mid:.3f}} 的垂向流量（同深度贯通断裂为 {{table_s2.through_w300.F_mid:.3f}}）；流体在尖端以上被迫穿过围岩，地表峰值通量降到 {{table_s2.blind_tip2000.q_peak_mmyr:.2f}} mm/yr，仅为贯通断裂（{{table_s2.through_w300.q_peak_mmyr:.1f}} mm/yr）的 {{stats.s2_blind_peak_ratio_2000.estimate:.3f}}，$W_{50}$ 展宽到 {{table_s2.blind_tip2000.W50_km:.1f}} km。尖端埋深 {{params.tip_deep_m:.0f}} m 时，$F_{mid}$ 进一步降到 {{table_s2.blind_tip4000.F_mid:.3f}}，$q_{peak}$ 为 {{table_s2.blind_tip4000.q_peak_mmyr:.2f}} mm/yr，$W_{50}$ 为 {{table_s2.blind_tip4000.W50_km:.1f}} km。

在贯通断裂中部叠加一个半轴 {{params.lens_a_m:.0f}} m × {{params.lens_b_m:.0f}} m 的扩容透镜体后，中深度的流量份额 $F_{mid}$ 从 {{table_s2.through_w300.F_mid:.3f}} 升到 {{table_s2.dilational_lens.F_mid:.3f}}（{{stats.s2_lens_mid_gain.estimate:.2f}} 倍），该深度上透镜体单位水平宽度的流量富集倍数 $E_{mid}$ 为 {{table_s2.dilational_lens.E_mid:.2f}}；地表一侧，$F$ 从 {{table_s2.through_w300.F_surf:.3f}} 微增到 {{table_s2.dilational_lens.F_surf:.3f}}，$q_{peak}$ 从 {{table_s2.through_w300.q_peak_mmyr:.1f}} 升到 {{table_s2.dilational_lens.q_peak_mmyr:.1f}} mm/yr，断面平均通量 $q_{avg}$ 从 {{table_s2.through_w300.q_avg_mmyr:.2f}} 升到 {{table_s2.dilational_lens.q_avg_mmyr:.2f}} mm/yr。扩容透镜体的水平尺度约为断裂带宽度的 10 倍，通过的流量份额只增加 {{stats.s2_lens_mid_gain.estimate:.2f}} 倍：它把横向上原本在围岩中流动的流体「吸」进扩容空间，但摊薄了单位宽度的通量，对地表排泄位置几乎没有改变。

![图 3 断裂几何实验：(a) 各方案的地表排泄份额 F 与中深度份额 F_mid；(b) 地表峰值通量 q_peak（对数坐标）。盲断层只在中深度有定义。](figures/fig3_s2.png)

### 4.3 断层阀循环（S3）

表 4：瞬态 S3——断层阀旋回的统计量（第 {{params.s3_summary_from:.0f}}–{{params.s3_cycles:.0f}} 个旋回，共 8 个旋回；$T$ 一行括号内为旋回间标准差）

| 方案 | $S_s$ (Pa⁻¹) | $R_{open}$ | $q_0$ (mm/yr) | $T$ (yr) | $T_{open}$ (yr) | $V_{event}$ (m³/m) | $q_{peak}^{ev}$ (mm/yr) | $\varphi$ |
|---|---|---|---|---|---|---|---|---|
| 基准 | 10⁻¹⁰ | 1000 | {{table_s3.base.q0_mmyr:.1f}} | {{table_s3.base.period_mean_yr:.0f}} ({{table_s3.base.period_sd_yr:.1f}}) | {{table_s3.base.open_dur_mean_yr:.1f}} | {{table_s3.base.event_vol_mean_m3_per_m:.0f}} | {{table_s3.base.peak_flux_mean_mmyr:.0f}} | {{table_s3.base.pulse_share_mean:.2f}} |
| $S_s$ 低 | 3×10⁻¹¹ | 1000 | {{table_s3.ss_low.q0_mmyr:.1f}} | {{table_s3.ss_low.period_mean_yr:.0f}} ({{table_s3.ss_low.period_sd_yr:.1f}}) | {{table_s3.ss_low.open_dur_mean_yr:.1f}} | {{table_s3.ss_low.event_vol_mean_m3_per_m:.0f}} | {{table_s3.ss_low.peak_flux_mean_mmyr:.0f}} | {{table_s3.ss_low.pulse_share_mean:.2f}} |
| $S_s$ 高 | 3×10⁻¹⁰ | 1000 | {{table_s3.ss_high.q0_mmyr:.1f}} | {{table_s3.ss_high.period_mean_yr:.0f}} ({{table_s3.ss_high.period_sd_yr:.1f}}) | {{table_s3.ss_high.open_dur_mean_yr:.0f}} | {{table_s3.ss_high.event_vol_mean_m3_per_m:.0f}} | {{table_s3.ss_high.peak_flux_mean_mmyr:.0f}} | {{table_s3.ss_high.pulse_share_mean:.2f}} |
| $R_{open}$ 高 | 10⁻¹⁰ | 10000 | {{table_s3.ropen_high.q0_mmyr:.1f}} | {{table_s3.ropen_high.period_mean_yr:.0f}} ({{table_s3.ropen_high.period_sd_yr:.1f}}) | {{table_s3.ropen_high.open_dur_mean_yr:.1f}} | {{table_s3.ropen_high.event_vol_mean_m3_per_m:.0f}} | {{table_s3.ropen_high.peak_flux_mean_mmyr:.0f}} | {{table_s3.ropen_high.pulse_share_mean:.2f}} |
| $q_0$ 低 | 10⁻¹⁰ | 1000 | {{table_s3.q0_low.q0_mmyr:.2f}} | {{table_s3.q0_low.period_mean_yr:.0f}} ({{table_s3.q0_low.period_sd_yr:.1f}}) | {{table_s3.q0_low.open_dur_mean_yr:.1f}} | {{table_s3.q0_low.event_vol_mean_m3_per_m:.0f}} | {{table_s3.q0_low.peak_flux_mean_mmyr:.0f}} | {{table_s3.q0_low.pulse_share_mean:.2f}} |
| $q_0$ 高 | 10⁻¹⁰ | 1000 | {{table_s3.q0_high.q0_mmyr:.1f}} | {{table_s3.q0_high.period_mean_yr:.0f}} ({{table_s3.q0_high.period_sd_yr:.1f}}) | {{table_s3.q0_high.open_dur_mean_yr:.0f}} | {{table_s3.q0_high.event_vol_mean_m3_per_m:.0f}} | {{table_s3.q0_high.peak_flux_mean_mmyr:.0f}} | {{table_s3.q0_high.pulse_share_mean:.2f}} |

基准方案中，断裂带在封闭期把底界以 $q_0={{params.q0_mmyr:.1f}}$ mm/yr 供入的流体挡在深部，最深处 {{params.monitor_depth_m:.0f}} m 范围内断裂带的平均超压由闭合阈值 $p_{close}={{params.p_close_mpa:.0f}}$ MPa 缓慢升到 $p_{fail}={{params.p_fail_mpa:.0f}}$ MPa；达到阈值后断层开启，流体沿断裂泄向地表，平均超压在 {{table_s3.base.open_dur_mean_yr:.1f}} yr 内回落到 $p_{close}$，断层重新封闭。极限环的统计量为：旋回周期 $T={{table_s3.base.period_mean_yr:.0f}}$ yr（旋回间标准差 {{table_s3.base.period_sd_yr:.1f}} yr），开启时长 $T_{open}={{table_s3.base.open_dur_mean_yr:.1f}}$ yr，只占周期的 {{stats.s3_base_open_frac.estimate:.3f}}；单次排泄量 $V_{event}={{table_s3.base.event_vol_mean_m3_per_m:.0f}}$ m³/m（旋回间标准差 {{table_s3.base.event_vol_sd_m3_per_m:.0f}} m³/m）；开启期间地表峰值通量 $q_{peak}^{ev}={{table_s3.base.peak_flux_mean_mmyr:.0f}}$ mm/yr。也就是说，这个最低限度的「封闭—开启」切换模型把连续的深部补给改造成了脉冲：每个旋回中底界总补给的 {{table_s3.base.pulse_share_mean:.2f}} 集中在占周期不足十分之一的开启窗口内排出，峰值通量比补给通量高出两个数量级以上。

$S_s$ 的作用是「定周期、不定形状」。把 $S_s$ 降为三分之一或升为三倍，周期、开启时长与单次排泄量几乎同比例变化：周期从 {{table_s3.ss_low.period_mean_yr:.0f}} yr 到 {{table_s3.base.period_mean_yr:.0f}} yr 再到 {{table_s3.ss_high.period_mean_yr:.0f}} yr，log–log 斜率为 {{stats.s3_period_vs_ss.estimate:.2f}}（95% 置信区间 {{stats.s3_period_vs_ss.ci95_lo:.2f}}–{{stats.s3_period_vs_ss.ci95_hi:.2f}}，$R^2={{stats.s3_period_vs_ss.r2:.3f}}$）；单次排泄量的斜率同为 {{stats.s3_vol_vs_ss.estimate:.2f}}；脉冲份额几乎不变（三个方案分别为 {{table_s3.ss_low.pulse_share_mean:.3f}}、{{table_s3.base.pulse_share_mean:.3f}}、{{table_s3.ss_high.pulse_share_mean:.3f}}）。这符合「周期由储存与补给的比值决定」的图像：断层阀相当于一个容量随 $S_s$ 增大的储库，容量越大，充注到 $p_{fail}$ 所需的时间越长。

底部补给 $q_0$ 的影响则不是简单幂律。$q_0={{table_s3.q0_low.q0_mmyr:.2f}}$ mm/yr 时，周期拉长到 {{table_s3.q0_low.period_mean_yr:.0f}} yr，是基准的 {{stats.s3_q0_low_over_base_period.estimate:.1f}} 倍，而单次排泄量与开启时长几乎不变（分别为基准的 {{stats.s3_q0_low_over_base_event_vol.estimate:.2f}} 倍与 {{stats.s3_q0_low_over_base_open_dur.estimate:.2f}} 倍）；$q_0={{table_s3.q0_high.q0_mmyr:.1f}}$ mm/yr 时，周期缩短为 {{table_s3.q0_high.period_mean_yr:.0f}} yr（基准的 {{stats.s3_q0_high_over_base_period.estimate:.2f}} 倍），单次排泄量反而增到 {{table_s3.q0_high.event_vol_mean_m3_per_m:.0f}} m³/m，脉冲份额升到 {{table_s3.q0_high.pulse_share_mean:.2f}}。原因在于：$q_0$ 降到 {{table_s3.q0_low.q0_mmyr:.2f}} mm/yr 后，封闭断裂带在底界定流量条件下的稳态超压已接近 $p_{fail}$，系统逼近「达不到破裂阈值」的临界状态，压力只能非常缓慢地爬升，周期因而急剧拉长，脉冲份额降到 {{table_s3.q0_low.pulse_share_mean:.2f}}；$q_0$ 升高则使充注加快，单次事件排出的补给份额上升。

开启期反差 $R_{open}$ 控制的是「打开后泄得多快」。把 $R_{open}$ 从基准的 {{table_s3.base.R_open:.0f}} 提到 {{table_s3.ropen_high.R_open:.0f}}，开启时长从 {{table_s3.base.open_dur_mean_yr:.1f}} yr 缩短到 {{table_s3.ropen_high.open_dur_mean_yr:.2f}} yr（基准的 {{stats.s3_ropen_high_over_base_open_dur.estimate:.3f}} 倍），峰值通量从 {{table_s3.base.peak_flux_mean_mmyr:.0f}} mm/yr 升到 {{table_s3.ropen_high.peak_flux_mean_mmyr:.0f}} mm/yr（{{stats.s3_ropen_high_over_base_peak_flux.estimate:.1f}} 倍），单次排泄量降到 {{table_s3.ropen_high.event_vol_mean_m3_per_m:.0f}} m³/m（{{stats.s3_ropen_high_over_base_event_vol.estimate:.2f}} 倍），周期也缩短到 {{table_s3.ropen_high.period_mean_yr:.0f}} yr（{{stats.s3_ropen_high_over_base_period.estimate:.2f}} 倍），脉冲份额由 {{table_s3.base.pulse_share_mean:.2f}} 降到 {{table_s3.ropen_high.pulse_share_mean:.2f}}。

反方向，$R_{open}={{open_regime.R_open:.0f}}$ 的方案根本没有形成旋回：阀门在第一次开启之后不再闭合，在 {{open_regime.steps:.0f}} 个时间步、约 {{open_regime.t_end_yr:.0f}} yr 的积分内完成的旋回数为 {{open_regime.cycles_completed:.0f}}。这一点可由「开启期持续导通」的稳态解看清：底界定流量 $q_0$ 时，全断裂导通的稳态流动超压在监测区分别为 {{table_flow.r100.p_flow_mpa:.2f}} MPa（$R=100$）、{{table_flow.r300.p_flow_mpa:.2f}} MPa（$R=300$）、{{table_flow.r1000.p_flow_mpa:.2f}} MPa（$R=1000$）和 {{table_flow.r10000.p_flow_mpa:.2f}} MPa（$R=10000$）。只要持续导通时的稳态超压高于闭合阈值 $p_{close}={{params.p_close_mpa:.0f}}$ MPa，断层开启后就无法回落到闭合阈值，阀式循环不复存在；在 $p_{flow}=p_{close}$ 处插值得到临界开启反差 $R_{open}$ 约为 {{stats.s3_rcrit_open.estimate:.0f}}。也就是说，「同一断层能否反复开启—闭合」本身取决于 $R_{open}$ 相对 $q_0$ 与 $p_{close}$ 是否足够大。

最后交代统计窗的收敛性。基准方案第 19 与第 26 旋回的周期相差 {{stats.s3_base_period_drift.estimate:.1%}}、单次排泄量相差 {{stats.s3_base_vol_drift.estimate:.1%}}：在统计窗内系统仍沿极限环方向缓慢漂移，表中标准差只反映旋回之间的离散，不代表对极限环的收敛误差；第 19–26 旋回的变化已经小于表内各方案之间的差异，因此不改变本节结论。

![图 4 断层阀循环：(a) 六种参数方案的旋回周期随旋回序号的变化（对数纵轴）；(b) 平均周期与平均峰值通量的关系。](figures/fig4_s3.png)

### 4.4 网格收敛检查

表 5：基准稳态方案（$R=100$、$\theta=60^\circ$）的网格收敛

| 网格 | 间距 $h$ (m) | 单元数（$n_x\times n_z$） | $F$ | $q_{peak}$ (mm/yr) | $q_{avg}$ (mm/yr) |
|---|---|---|---|---|---|
| h100 | 100 | {{table_grid.h100.nx:.0f}}×{{table_grid.h100.nz:.0f}} | {{table_grid.h100.F:.3f}} | {{table_grid.h100.q_peak_mmyr:.1f}} | {{table_grid.h100.q_avg_mmyr:.2f}} |
| h50 | 50 | {{table_grid.h50.nx:.0f}}×{{table_grid.h50.nz:.0f}} | {{table_grid.h50.F:.3f}} | {{table_grid.h50.q_peak_mmyr:.1f}} | {{table_grid.h50.q_avg_mmyr:.2f}} |
| h25 | 25 | {{table_grid.h25.nx:.0f}}×{{table_grid.h25.nz:.0f}} | {{table_grid.h25.F:.3f}} | {{table_grid.h25.q_peak_mmyr:.1f}} | {{table_grid.h25.q_avg_mmyr:.2f}} |

由 $h=100$ m 加密到 25 m，$F$ 由 {{table_grid.h100.F:.3f}} 升到 {{table_grid.h25.F:.3f}}（相对增加 {{stats.grid_rel_h25_vs_h100.estimate:.3f}}），其中由 50 m 到 25 m 只增加 {{stats.grid_rel_h25_vs_h50.estimate:.3f}}，已趋于收敛。$q_{peak}$ 对网格更敏感，由 {{table_grid.h100.q_peak_mmyr:.1f}} mm/yr 升到 {{table_grid.h25.q_peak_mmyr:.1f}} mm/yr（相对变化 {{stats.grid_peak_h25_vs_h100.estimate:.2f}}）：峰值出现在断裂露头的边缘单元，带有角点奇性，不是稳健量。因此本节以无量纲份额（$F$、$W_{50}$）和方案的排序为主要依据；绝对通量（$q_{peak}$、$q_{avg}$）只作量级参考，$F$ 的第三位小数不应作物理解读。加密网格不改变任何方案的排序。

![图 5 网格收敛检查：(a) 地表排泄份额 F 随网格间距 h 的变化；(b) 峰值通量 q_peak 随网格间距 h 的变化。](figures/fig5_grid.png)

## 5 讨论

### 5.1 一阶控制的排序

把三个子研究放在一起，可以对「什么控制构造流体系统」给出一阶排序。第一层级是渗透率反差 $R$ 与「断裂是否切穿到排泄面」：$R$ 跨四个数量级时，$F$ 从 {{table_s1.r10_dip60.F_surf:.3f}} 变到 {{table_s1.r10000_dip60.F_surf:.3f}}，并且存在一个过渡窗口——$R=10$ 时断裂只带走 {{table_s1.r10_dip60.F_surf:.3f}} 的流量，$R=1000$ 时已占到 {{table_s1.r1000_dip60.F_surf:.3f}}，$R=10000$ 时接近全部（{{table_s1.r10000_dip60.F_surf:.3f}}）；同样在 $R=100$ 下，把贯通断裂换成尖端埋深 2 km 的盲断层，地表峰值通量降到贯通情形的 {{stats.s2_blind_peak_ratio_2000.estimate:.3f}}，半排泄宽度由 {{table_s2.through_w300.W50_km:.1f}} km 展宽到 {{table_s2.blind_tip2000.W50_km:.1f}} km。第二层级是断裂的宽度与扩容结构：宽度从 100 m 到 1000 m 使 $F$ 相对 300 m 断裂变化 {{stats.s2_width_gain_100_vs_300.estimate:.2f}} 倍到 {{stats.s2_width_gain_1000_vs_300.estimate:.2f}} 倍，扩容透镜体使中深度流量份额提高 {{stats.s2_lens_mid_gain.estimate:.2f}} 倍。第三层级才是倾角：$\theta$ 由 30° 到 90° 的效应最多等价于把 $R$ 提高一倍（$R=100$ 时 $F$ 的比值为 {{stats.s1_dip_ratio_r100.estimate:.2f}}，$R=1000$ 时降到 {{stats.s1_dip_ratio_r1000.estimate:.2f}}）。

这一排序与并联通道估计的形式一致：对稳定流而言，真正进入方程的是乘积 $R\cdot(w/W)\cdot\sin\theta$ 与边界条件。因此在资料有限时，应优先约束断裂带与围岩的渗透率反差、断裂宽度以及断裂向上是否切穿到排泄面（即是否贯通到自由面或高渗透层），而不是断裂的倾角本身。

### 5.2 与断层阀模型的对应

瞬态实验给断层阀模型补上了两条定量认识。第一条是时间尺度：在基准参数（$S_s=10^{-10}$ Pa⁻¹、$q_0={{params.q0_mmyr:.1f}}$ mm/yr、$R_{open}={{params.R_open:.0f}}$）下，旋回周期为 {{table_s3.base.period_mean_yr:.0f}} yr，开启时长 {{table_s3.base.open_dur_mean_yr:.0f}} yr，开启期只占周期的 {{stats.s3_base_open_frac.estimate:.3f}}；周期的 log–log 斜率对 $S_s$ 为 {{stats.s3_period_vs_ss.estimate:.2f}}（95% 置信区间 {{stats.s3_period_vs_ss.ci95_lo:.2f}}–{{stats.s3_period_vs_ss.ci95_hi:.2f}}）。这正是断层阀作为「储库—通道」系统的本征性质：周期由储库容量（$S_s$ 与体积）除以补给通量决定，而单次事件的幅度由 $p_{fail}$ 与 $p_{close}$ 之间的压差以及开启期的导通能力决定。第二条是「阀能否工作」的条件：当开启期的导通能力不足以把超压泄到闭合阈值以下时，断层在第一次开启后保持导通（$R_{open}=100$ 的方案没有形成旋回，{{open_regime.steps:.0f}} 个时间步内完成旋回数为 {{open_regime.cycles_completed:.0f}}）；持续导通时的稳态流动超压必须低于 $p_{close}$，循环才能维持，这一条件在本文参数下对应 $R_{open}$ 约为 {{stats.s3_rcrit_open.estimate:.0f}}。

把这两点放回地质语境：断层阀的存在不仅要求断层在震间期「封得住」（$R_{seal}$ 足够小，使超压能升到 $p_{fail}$），还要求断层在破裂后「打得开」（$R_{open}$ 足够大，使超压能降到 $p_{close}$ 以下）。这与 Cox（2005）关于变形、流体压力与流体流动耦合的论述一致：断裂带渗透率的结构与演化方式，与流体压力本身一样，是决定成矿系统行为的状态量。$R_{open}$ 升高使脉冲份额从 {{table_s3.base.pulse_share_mean:.2f}} 降到 {{table_s3.ropen_high.pulse_share_mean:.2f}}；$q_0$ 升高使脉冲份额从 {{table_s3.base.pulse_share_mean:.2f}} 升到 {{table_s3.q0_high.pulse_share_mean:.2f}}，补给降到 {{table_s3.q0_low.q0_mmyr:.2f}} mm/yr 时周期拉长到基准的 {{stats.s3_q0_low_over_base_period.estimate:.1f}} 倍而脉冲份额降到 {{table_s3.q0_low.pulse_share_mean:.2f}}，逼近「阀完全停摆」的临界补给。压力骤降触发闪蒸、进而导致金属沉淀的机制（Weatherley & Henley, 2013）只在「脉冲式」一侧才具有足够强的瞬态减压幅度；一旦进入持续导通，流动接近稳态，减压幅度和频率都会明显下降。

### 5.3 对构造控矿认识的意义

把上述结果与课程中讨论的几类构造控矿系统相对照，可以得到三点认识。

其一，集中排泄需要「高反差 + 足够宽度 + 切穿到浅部」三个条件同时满足。本文中满足条件的贯通断裂把大部分流体从宽约四十分之一的露头排出（$F={{table_s2.through_w300.F_surf:.3f}}$，$W_{50}={{table_s2.through_w300.W50_km:.1f}}$ km），这与造山型金矿中矿体沿断裂带、尤其是断裂交汇部位和主干断裂（arterial faults；Sibson, 2019）集中的现象方向一致，也说明为什么胶东等矿集区的研究把区域性断裂的长期活动与再活化（Deng et al., 2015）放在关键位置：断裂是否切穿到有利层位，决定了深部流体是集中在露头附近的窄带，还是被迫在围岩中弥散。

其二，盲断层的意义是「深部收集、浅部弥散」。尖端埋深 2 km 的盲断层在底部吸收了 {{table_s2.blind_tip2000.F_base:.3f}} 的补给，地表峰值通量却只有贯通断裂的 {{stats.s2_blind_peak_ratio_2000.estimate:.3f}}，$W_{50}$ 为 {{table_s2.blind_tip2000.W50_km:.1f}} km；这意味着盲断层上方的流体压力梯度小、流速低，流体—围岩相互作用的时间更长，矿化更可能以浸染状、网脉状或面状蚀变的形式出现，而不是集中在窄的脉体内。与之对应，扩容透镜体（阶区）在一个较宽的水平范围内把中深度的流量份额从 {{table_s2.through_w300.F_mid:.3f}} 提高到 {{table_s2.dilational_lens.F_mid:.3f}}，单位宽度的流量富集倍数为 {{table_s2.dilational_lens.E_mid:.2f}}：扩容空间既是流量集中的位置，也是局部减压和沸腾的有利位置，这与断裂阶区、枢纽部位控矿的经验认识以及余震区局部流体流动（Micklethwaite & Cox, 2004）的观察相容。

其三，断层阀把「时间」引入了控矿变量。同一个断裂带，在封闭—开启循环下，浅部的排泄是「每 {{table_s3.base.period_mean_yr:.0f}} yr 一次、持续约 {{table_s3.base.open_dur_mean_yr:.0f}} yr」的脉冲，单次事件排出 {{table_s3.base.event_vol_mean_m3_per_m:.0f}} m³/m 的流体（按每米走向计）；这种周期性的张开—充填正是多期脉体、角砾岩带与流体包裹体压力急剧波动的成因背景（Sibson et al., 1988; Sibson, 1992; Cox, 1995）。相形之下，斑岩系统与盆地卤水系统中由岩浆或地形驱动的大尺度流动（Garven & Freeze, 1984; Bethke, 1986; Sillitoe, 2010; Richards, 2011）更接近本文稳态实验的「持续导通」一侧；而区域变质流体（Oliver, 1996; Yardley & Cleverley, 2015）与造山型金矿（Groves et al., 1998; Goldfarb et al., 2001; Hronsky et al., 2012）则更依赖断层阀式的脉动排泄。当然，本文模型不包含岩浆流体或变质脱水的生成过程，这些对比只是机制层面的对应。

### 5.4 局限

本文的结论应读作「机制上的一阶敏感性排序」，而不是对任何具体矿床的定量拟合，原因如下。第一，模型是单相、等温、不可压缩的 Darcy 流，黏度取常数，不含温度场、盐度效应、相变（沸腾、闪蒸）与矿物沉淀；因此它只能回答「流体往哪里流、流多少」，不能回答「矿物在哪里沉淀多少」。第二，断裂带渗透率的切换是外生给定的阈值规则，没有变形与应力耦合，也没有沉淀导致的自封闭反馈；$R_{seal}$、$R_{open}$、$p_{fail}$、$p_{close}$ 都被当作独立参数处理。第三，断裂带用单一的高渗透带（或椭圆透镜体）表示，没有区分核部、损伤带与围岩的过渡；$D=8$ km、$w=300$ m、$k_{bg}=10^{-18}$ m² 等取值来自文献对地壳渗透率的量级估计（Manning & Ingebritsen, 1999; Ingebritsen & Manning, 2010），而非某一矿区的实测。第四，模型是二维的，沿走向不变，因此不能反映断裂分段、交汇与侧向逃逸。第五，数值方面，网格由 100 m 加密到 25 m 时 $F$ 仍有 {{stats.grid_rel_h25_vs_h100.estimate:.3f}} 的相对变化，$q_{peak}$ 因角点奇性不收敛；瞬态循环在第 19–26 旋回仍有约百分之一的缓慢漂移（见 4.3 节）。这些不确定性不改变各方案的排序和量级，但决定了本文不宜对第三位小数作物理诠释。后续工作可以在此基础上加入温度—密度耦合、压力依赖的渗透率演化与沉淀反应，以及更真实的断裂带结构。

## 6 结论

本文用单相、等温、不可压缩的二维 Darcy 流模型，对断裂控矿流体的渗透率反差、倾角、几何与断层阀循环做了一组可复现的参数敏感性实验，得到四点结论。

1. 稳态下断裂露头的排泄份额 $F$ 主要由渗透率反差 $R$ 决定：在 $\theta=60^\circ$ 时 $F$ 由 $R=10$ 的 {{table_s1.r10_dip60.F_surf:.3f}} 升到 $R=10000$ 的 {{table_s1.r10000_dip60.F_surf:.3f}}，logit($F$) 对 $\log_{10}R$ 的斜率为每数量级 {{stats.s1_logit_slope_dip60.estimate:.2f}}（95% 置信区间 {{stats.s1_logit_slope_dip60.ci95_lo:.2f}}–{{stats.s1_logit_slope_dip60.ci95_hi:.2f}}），与并联通道估计 $F\approx q/(1+q)$、$q=R(w/W)\sin\theta$ 一致（平均绝对差 {{stats.s1_parallel_channel.estimate:.3f}}）。
2. 断裂倾角是次要参数：同一 $R$ 下 $\theta$ 由 30° 增到 90°，$F$ 的比值在 $R=100$ 与 $R=1000$ 时分别为 {{stats.s1_dip_ratio_r100.estimate:.2f}} 与 {{stats.s1_dip_ratio_r1000.estimate:.2f}}，最多相当于把 $R$ 提高一倍。
3. 排泄的集中程度由几何决定：$R=100$ 的贯通断裂（300 m 宽）使 $F={{table_s2.through_w300.F_surf:.3f}}$、$W_{50}={{table_s2.through_w300.W50_km:.1f}}$ km、$q_{peak}={{table_s2.through_w300.q_peak_mmyr:.1f}}$ mm/yr；尖端埋深 2 km 的盲断层把 $q_{peak}$ 降到 {{table_s2.blind_tip2000.q_peak_mmyr:.2f}} mm/yr、$W_{50}$ 展宽到 {{table_s2.blind_tip2000.W50_km:.1f}} km；扩容透镜体使中深度流量份额由 {{table_s2.through_w300.F_mid:.3f}} 增至 {{table_s2.dilational_lens.F_mid:.3f}}。
4. 断层阀把连续补给改造成脉冲排泄：基准方案下旋回周期 {{table_s3.base.period_mean_yr:.0f}} yr、开启时长 {{table_s3.base.open_dur_mean_yr:.0f}} yr、单次排泄量 {{table_s3.base.event_vol_mean_m3_per_m:.0f}} m³/m、脉冲份额 {{table_s3.base.pulse_share_mean:.2f}}；周期随 $S_s$ 近线性增长（斜率 {{stats.s3_period_vs_ss.estimate:.2f}}），对 $q_0$ 的响应敏感（$q_0$ 减半使周期增至 {{stats.s3_q0_low_over_base_period.estimate:.1f}} 倍），而 $R_{open}$ 决定开启期能否把超压泄到 $p_{close}$ 以下（临界值约 {{stats.s3_rcrit_open.estimate:.0f}}），否则断层转入持续导通而不形成旋回。

这些结果只是一阶的、机制层面的：它们指出应当优先约束哪些参数（渗透率反差、断裂宽度、是否切穿、开启期导通能力），以及这些参数如何组合决定流体是「集中或弥散」与「脉冲或持续」。把温度、化学沉淀与应力耦合加入同一模型，是下一步的工作。

## 复现

```
py -3.11 code/valve_study.py        # 全部实验：S1/S2/grid/flow 秒级，S3 约 12 分钟
py -3.11 code/analyze.py            # -> results/stats.csv（以及 open_regime.csv）
claimforge scan results --key config -o manifest.json
claimforge build spec.md -m manifest.json -o build
```

每个小数都可由 `results/` 下对应的 `config` 行回查：稳态量在 `table_s1.csv`、`table_s2.csv`、`table_grid.csv`、`table_flow.csv`，瞬态量在 `table_s3.csv` 与 `raw_s3.csv`，派生量（斜率、比值、守恒检查）在 `stats.csv`；全部阈值与扫描取值在 `params.json`。S3 共积分约 {{stats.s3_total_steps.estimate:.0f}} 个隐式时间步（含未完成旋回的 $R_{open}=100$ 方案），六个形成旋回的方案合计墙钟 {{stats.s3_wall_seconds_sum.estimate:.0f}} s。

## 参考文献

1. Bethke C.M. 1986. Hydrologic constraints on the genesis of the Upper Mississippi Valley mineral district from Illinois Basin brines. *Economic Geology*, 81: 233–249. doi:10.2113/gsecongeo.81.2.233
2. Caine J.S., Evans J.P., Forster C.B. 1996. Fault zone architecture and permeability structure. *Geology*, 24(11): 1025–1028. doi:10.1130/0091-7613(1996)024<1025:FZAAPS>2.3.CO;2
3. Codeço M.S., Weis P., Andersen C., et al. 2022. Numerical modeling of structurally controlled ore formation in magmatic-hydrothermal systems. *Geochemistry, Geophysics, Geosystems*, 23: e2021GC010302. doi:10.1029/2021GC010302
4. Cox S.F. 1995. Faulting processes at high fluid pressures: an example of fault valve behavior from the Wattle Gully Fault, Victoria, Australia. *Journal of Geophysical Research: Solid Earth*, 100: 12841–12859. doi:10.1029/95JB00915
5. Cox S.F. 2005. Coupling between deformation, fluid pressures, and fluid flow in ore-producing hydrothermal systems at depth in the crust. In: Hedenquist J.W., Thompson J.F.H., Goldfarb R.J., Richards J.P. (Eds.), *Economic Geology 100th Anniversary Volume*. Society of Economic Geologists, 39–75.
6. Deng J., Wang C., Bagas L., Carranza E.J.M., Lu Y. 2015. Cretaceous–Cenozoic tectonic history of the Jiaojia Fault and gold mineralization in the Jiaodong Peninsula, China: constraints from zircon U–Pb, illite K–Ar, and apatite fission track thermochronometry. *Mineralium Deposita*, 50: 987–1006. doi:10.1007/s00126-015-0584-1
7. Garven G., Freeze R.A. 1984. Theoretical analysis of the role of groundwater flow in the genesis of stratabound ore deposits. 1. Mathematical and numerical model. *American Journal of Science*, 284: 1085–1124. doi:10.2475/ajs.284.10.1085
8. Goldfarb R.J., Groves D.I., Gardoll S. 2001. Orogenic gold and geologic time: a global synthesis. *Ore Geology Reviews*, 18: 1–75. doi:10.1016/S0169-1368(01)00016-6
9. Groves D.I., Goldfarb R.J., Gebre-Mariam M., Hagemann S.G., Robert F. 1998. Orogenic gold deposits: a proposed classification in the context of their crustal distribution and relationship to other gold deposit types. *Ore Geology Reviews*, 13: 7–27. doi:10.1016/S0169-1368(97)00012-7
10. Hronsky J.M.A., Groves D.I., Loucks R.R., Begg G.C. 2012. A unified model for gold mineralisation in accretionary orogens and implications for regional-scale exploration targeting methods. *Mineralium Deposita*, 47(4): 339–358. doi:10.1007/s00126-012-0402-y
11. Ingebritsen S.E., Manning C.E. 2010. Permeability of the continental crust: dynamic variations inferred from seismicity and metamorphism. *Geofluids*, 10(1–2): 193–205. doi:10.1111/j.1468-8123.2010.00278.x
12. Manning C.E., Ingebritsen S.E. 1999. Permeability of the continental crust: implications of geothermal data and metamorphic systems. *Reviews of Geophysics*, 37: 127–150. doi:10.1029/1998RG900002
13. Micklethwaite S., Cox S.F. 2004. Fault-segment rupture, aftershock-zone fluid flow, and mineralization. *Geology*, 32(9): 813–816. doi:10.1130/G20559.1
14. Oliver N.H.S. 1996. Review and classification of structural controls on fluid flow during regional metamorphism. *Journal of Metamorphic Geology*, 14: 477–492. doi:10.1046/j.1525-1314.1996.00347.x
15. Phillips O.M. 1991. *Flow and Reactions in Permeable Rocks*. Cambridge: Cambridge University Press.
16. Richards J.P. 2011. High Sr/Y arc magmas and porphyry Cu ± Mo ± Au deposits: just add water. *Economic Geology*, 106: 1075–1081. doi:10.2113/econgeo.106.7.1075
17. Sibson R.H. 1992. Implications of fault-valve behaviour for rupture nucleation and recurrence. *Tectonophysics*, 211: 283–293. doi:10.1016/0040-1951(92)90065-E
18. Sibson R.H. 2019. Arterial faults and their role in mineralizing systems. *Geoscience Frontiers*, 10: 2093–2100. doi:10.1016/j.gsf.2019.01.007
19. Sibson R.H., Robert F., Poulsen K.H. 1988. High-angle reverse faults, fluid-pressure cycling, and mesothermal gold-quartz deposits. *Geology*, 16(6): 551–555. doi:10.1130/0091-7613(1988)016<0551:HARFFP>2.3.CO;2
20. Sillitoe R.H. 2010. Porphyry copper systems. *Economic Geology*, 105: 3–41. doi:10.2113/gsecongeo.105.1.3
21. Tosdal R.M., Richards J.P. 2001. Magmatic and structural controls on the development of porphyry Cu ± Mo ± Au deposits. *Reviews in Economic Geology*, 14: 157–181. doi:10.5382/rev.14.06
22. Weatherley D.K., Henley R.W. 2013. Flash vaporization during earthquakes evidenced by gold deposits. *Nature Geoscience*, 6(4): 294–298. doi:10.1038/ngeo1759
23. Yardley B.W.D., Cleverley J.S. 2015. The role of metamorphic fluids in the formation of ore deposits. *Geological Society, London, Special Publications*, 393: 117–134. doi:10.1144/SP393.5
24. Zhai M.G., Santosh M. 2013. Metallogeny of the North China Craton: link with secular changes in the evolving Earth. *Gondwana Research*, 24: 275–297. doi:10.1016/j.gr.2013.02.007
