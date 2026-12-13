# fsQCA 逻辑余项敏感性分析

[English](README.en.md)

本项目配套论文 *Logical Remainder Sensitivity in fsQCA Intermediate Solutions*。固定真值表和方向性预期后，不同的最小覆盖可能对同一个逻辑余项作出不同判断。

两个软件版本都能逐行比较这些结果，帮助研究者找出需要进一步核查的反事实假设。例如，学校案例中有 22 个方向上可达的余项，其中 7 个的纳入状态会随覆盖选择改变。

| 想做什么 | 使用哪个版本 | 可以导出什么 |
| --- | --- | --- |
| 重现论文的表格、模拟和校验 | [论文复现](#paper) · replication/ | 逐行计数、汇总表和验证日志 |
| 快速找出哪些余项不稳定 | [简易版](#simple) · 浏览器打开 HTML | CSV、JSON |
| 追踪具体覆盖、路径和排除原因 | [完整版](#full) · Python 界面 | 敏感性 CSV、完整审查 Excel |

**第一次使用**　只想分析自己的真值表，下载 [index.html](index.html) 即可。需要查看每条推导路径或导出 Excel 时，下载整个仓库并运行完整版。要核对论文表 3 的数据，请直接打开 [分组统计表](replication/counting/recorded/groups.csv)，筛选以 `main_Q` 开头的五行。三种算法的计时来自研究脚本，两个软件界面均不提供计时方法切换。

<a id="simple"></a>
## QCA 检查软件一 · 简易版（免安装）

1. 下载 [index.html](index.html)，双击用浏览器打开。计算在本机完成。
2. 首次使用可直接选择 **School transformation**，保留结果列 `Y` 和方向 `111111-`。使用自己的数据时，点击 **Import CSV** 导入真值表。
3. 点击 **Run analysis**，在结果表中选择 **Admission changes**，查看纳入状态发生变化的余项。
4. 点击 **Export CSV** 或 **Save JSON** 保存全部结果。筛选只改变屏幕显示。

学校示例应得到 15 条覆盖记录、105 对记录，平均每对约有 3.03 个余项的纳入判断不同。网页最多接受 9 个条件、14 个正组态和 512 个最小复杂覆盖，搜索超过资源上限时会停止。

### 所选解的反事实依赖性（正文公式 9）

**Selected solution** 可切换复杂覆盖和简约覆盖。两侧默认优先显示文字数最少的覆盖，统计仍保留全部最小项数覆盖对。模式串按条件列排列，`-` 表示该项不限制此条件。简约覆盖超过 512 个时，用 `+` 连接候选 PI 模式串，程序会验证覆盖是否完整且项数最少。

`L_sel` 表示其余记录平均遗漏多少个所选解纳入的余项。对每个已纳入行，用总记录数 K 减去纳入次数 E，合计后除以 K−1。只有一条记录时显示 `NA`。指标具有方向性，低值不能作为优选解的依据。

学校示例默认选中 `D + BC + Ag` 对应的简约覆盖。其余 14 条记录合计遗漏 49 次，**L_sel = 3.50**。选择 **Selected admissions** 按 **Omitted by** 从高到低查看，`1101011` 和 `1101111` 各被遗漏 12 次。总体平均距离 3.03 则比较全部 105 对记录。

CSV 包含 `selected_admission`、`omitted_by`、`alternatives`、`omissions`、`L_sel` 和两侧覆盖。未纳入行的遗漏次数留空。JSON 的 `selected` 包含所选覆盖及每个已纳入行的遗漏次数。切换后重新导出可保存新的结果。

<a id="full"></a>
## QCA 检查软件二 · 完整版（Python + Streamlit）

在 **余项敏感性 → 所选解审查** 切换两侧覆盖，筛选 **所选解纳入** 查看遗漏次数。简约覆盖超过 512 个时，使用多选框指定各项。**完整路径审查** 第 6 步显示当前记录的 `L_sel`。新导出的 Excel 在 `Intermediate_All` 表中列出每条记录的 `alternatives`、`omissions` 和 `L_sel`。历史复现工作簿保持原样。

下载整个项目，在含有 `app.py` 的目录打开终端。建议使用 Python 3.11，首次运行先安装依赖。

```bash
python -m pip install -r requirements.txt
```

以后在同一环境中运行以下命令即可打开界面。

```bash
python -m streamlit run app.py
```

在侧栏选择分析模式。

- **余项敏感性**　选择示例或上传真值表，设置各条件的方向，点击“计算敏感性”。可切换查看纳入变化、可达、不可达和全部余项，并导出 CSV。
- **完整路径审查**　上传真值表，检查结果列、频数门槛和方向，运行审查。逐步查看覆盖及其对应的中间解路径，最后下载 Excel 报告。复现示例时沿用已赋值的结果列，频数门槛设为 1。

## 准备真值表

两个版本都使用已完成结果赋值的 UTF-8 CSV 真值表。请先完成校准和真值表构建，勿上传逐个案例的隶属度数据。每个观测组态占一行，条件和结果取 0 或 1。按顺序放置条件列、可选的频数列 `number`、结果列。未列出的组态和频数为零的组态按余项处理。可直接下载下表中的文件试用。

| 示例真值表 | 结果列 | 网页方向 | 完整路径审查方向 |
| --- | --- | --- | --- |
| [学校数字化转型](true_table/case1_true_table.csv) | Y | `111111-` | 前六项选 `+`，末项选 `blank` |
| [Lipset](true_table/case2_true_table.csv) | SURV | `11111` | 五项均选 `+` |
| [Krook](replication/inputs/published/Krook.csv) | Y | `11111` | 五项均选 `+` |
| [非洲疫情治理](replication/inputs/published/Africa.csv) | Y | `11110` | 前四项选 `+`，PR 选 `-` |
| [运动员倦怠](replication/inputs/published/Burnout.csv) | Y | `1111` | 四项均选 `+` |

**注意两个界面中减号的含义。** 方向按条件列顺序设置。网页的 `1`、`0`、`-` 分别代表允许上升、允许下降、保持固定。完整路径审查对应 `+`、`-`、`blank`。Python 敏感性模式按箭头和 fixed 选择。

## 如何读结果

每条记录对应一个最小复杂覆盖和一个最小简约覆盖的组合。对方向上可达的余项，三个计数之和等于记录总数。

| 字段 | 含义 |
| --- | --- |
| E | 该余项被纳入中间解的记录数 |
| A | 位于所选简约覆盖的边界内，仍被排除的记录数 |
| B | 位于边界外而被排除的记录数 |
| SE | 两条不同记录对是否纳入意见不一致的比例 |
| S3 | 两条不同记录在 E、A、B 三种状态上不一致的比例 |

例如，学校案例的 `1011011` 有 9 次纳入、4 次边界内排除、2 次边界外排除。105 对记录中，54 对的纳入判断不同，另有 8 对的排除原因不同。因此 SE 为 54/105，S3 为 62/105。

**如何判断哪些行需要回查**　若 `0 < E < K`（K 为记录总数），建议对照一条纳入记录和一条排除记录，检查选择依据。若 `SE = 0` 且 `S3 > 0`，所有记录都排除了该余项，但排除原因不同。分歧比例反映覆盖选择对判断的影响，不能解释为结论出错的概率。

`NA` 表示指标不适用。不可达余项不参与分歧计算。Lipset 示例只有一条记录，无法形成记录对。用电子表格打开 CSV 时，请将组态编码列按文本导入以保留前导零。

论文补充材料 S6.2 中的 QCA_Sensitivity.html 即本目录的 index.html。简易版仅需下载生成好的 HTML，web/interface.html 是构建模板。

## 项目文件

| 文件 | 用途 |
| --- | --- |
| [index.html](index.html) | 独立网页，包含示例和计算程序 |
| [web/](web/) | 简易版源码。engine.js 负责计数，review.js 负责选择覆盖和计算 L_sel，interface.html 是界面模板。仅开发时在根目录运行 `python web/build.py` 重新生成 index.html，再用 `node web/test.js` 核对五个示例的 151 行结果。 |
| [true_table/](true_table/) | 两份可直接导入的真值表 |
| [app.py](app.py) · [run_app.py](run_app.py) | 完整版主入口，后者供 PyCharm 等 IDE 直接运行 |
| [requirements.txt](requirements.txt) | Python 依赖清单 |
| [core.py](core.py) | 读取真值表、布尔化简、覆盖枚举与中间解推导 |
| [sensitivity.py](sensitivity.py) · [vector_dp.py](vector_dp.py) | 敏感性界面、指标汇总与向量动态规划计数 |
| [visualization.py](visualization.py) | 完整审查中的图形展示 |
| [test_cases.py](test_cases.py) · [test_interface.py](test_interface.py) | 分别核对案例计算结果和界面筛选行为 |
| [replication/](replication/) | 论文实验脚本、输入数据、历史工作簿及参考输出 |

<a id="paper"></a>
## 论文复现

以下各组命令均从仓库根目录开始，请分别在新终端运行。推荐 Python 3.11，保留断言检查。若只查看论文结果，打开下表中的文件即可。

| 目标 | 从这里查看 |
| --- | --- |
| 正文表 3 与补充材料 S5 | [groups.csv](replication/counting/recorded/groups.csv) 中的 `main_Q1`、`main_Q2`、`main_Q10`、`main_Q100`、`main_Q1000`。依次读取 `enum2`、`vector2`、`dual2` 三列，单位为毫秒。 |
| 五项研究与学校案例（S3） | [summary.csv](replication/output/published/summary.csv) 汇总五项研究。[school_functions.csv](replication/output/published/school_functions.csv) 列出 15 条记录与 6 个函数的对应关系。[school_equal_functions.csv](replication/output/published/school_equal_functions.csv) 对照同一函数下的排除原因。 |
| 逐表计数与核验 | [results.csv](replication/counting/recorded/results.csv) 保存 821 张表的结果。[verified.csv](replication/counting/recorded/verified.csv) 逐表记录 172,735 组验证。 |
| 原模拟设计（S2.1–S2.2） | [exploration/summary.csv](replication/exploration/summary.csv) 汇总同覆盖数与方向限制实验。 |

### 1. 核对计数和性能表（S2.3、S4、S5）

仅需 Python 标准库。前两条脚本重建候选池、核对归档计时并重新计算 821 张表的双侧计数。最后一条另行运行小规模独立枚举验证，耗时较长。

```bash
cd replication/counting
python -B design.py
python -B review.py --all
python -B verify.py
```

重新计时请看 [counting/README.md](replication/counting/README.md)。`engine.py` 实现枚举、双向向量 DP 和双侧 DP。归档结果保留在 `recorded/`。TO 表示超时，补跑仅用于核验，未替代三次计时的中位数。

### 2. 复核案例、历史记录和文字数筛选（S1、S3）

```bash
python -m pip install numpy "pandas>=2,<3" "openpyxl>=3.1"
cd replication
python -B audit.py
python -B published.py
```

`audit.py` 核查局部规则、构造例和历史工作簿。`published.py` 读取 [inputs/](replication/inputs/) 中的真值表，生成 [output/published/](replication/output/published/) 下的结果，包括 `school_tiebreak.csv`。公开复现从真值表开始，不含逐校数据。只有持有已校准数据时才需要按 S3.1 另行使用 `school_check.py`。

### 3. 重建原模拟（S2.1–S2.2）

使用与步骤 2 相同的 Python 依赖，在新终端从仓库根目录运行。

```bash
cd replication/exploration
python -B run.py
python -B stats.py
python -B witness.py
```

**软件自检**　在根目录安装完整版依赖后，运行 `python -B test_cases.py` 和 `python -B test_interface.py`。前者对照参考计数，后者测试界面筛选。

本项目基于 [fsQCA Intermediate Solution Audit](https://github.com/AbelMiao666/fsqca-intermediate-solution-audit) 扩展。
