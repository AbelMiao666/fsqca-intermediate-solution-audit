# fsQCA 逻辑余项敏感性分析

[English](README.en.md)

给定同一张真值表和同一组方向性预期，可能有多组覆盖都达到最少项数。选择不同的覆盖，哪些逻辑余项仍会进入中间解？哪些会随选择改变？

本软件逐行比较这些结果，帮助研究者找出需要进一步核查的反事实假设。例如，学校案例中有 22 个方向上可达的余项，其中 7 个的纳入状态会随覆盖选择改变。

| 想做什么 | 使用哪个版本 | 可以导出什么 |
| --- | --- | --- |
| 重现论文的表格、模拟和校验 | [论文复现](#paper) · replication/ | 逐行计数、汇总表和验证日志 |
| 快速找出哪些余项不稳定 | [简易版](#simple) · 浏览器打开 HTML | CSV、JSON |
| 追踪具体覆盖、路径和排除原因 | [完整版](#full) · Python 界面 | 敏感性 CSV、完整审查 Excel |

<a id="simple"></a>
## QCA 检查软件一 · 简易版（免安装）

1. 下载 [index.html](index.html)，双击用浏览器打开。计算在本机完成。
2. 首次使用可直接选择 **School transformation**，保留结果列 `Y` 和方向 `111111-`。使用自己的数据时，点击 **Import CSV** 导入真值表。
3. 点击 **Run analysis**，在结果表中选择 **Admission changes**，查看纳入状态发生变化的余项。
4. 点击 **Export CSV** 或 **Save JSON** 保存全部结果。筛选只改变屏幕显示。

学校示例应得到 15 条覆盖记录、105 对记录，平均每对约有 3.03 个余项的纳入判断不同。网页最多接受 9 个条件、14 个正组态和 512 个最小复杂覆盖，搜索超过资源上限时会停止。

<a id="full"></a>
## QCA 检查软件二 · 完整版（Python + Streamlit）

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

两个版本都使用已完成结果赋值的 UTF-8 CSV 真值表。每个观测组态占一行，条件和结果取 0 或 1。按顺序放置条件列、可选的频数列 `number`、结果列。未列出的组态和频数为零的组态按余项处理。可直接下载下表中的文件试用。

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

`NA` 表示指标不适用。不可达余项不参与分歧计算。Lipset 示例只有一条记录，无法形成记录对。用电子表格打开 CSV 时，请将组态编码列按文本导入以保留前导零。

论文补充材料 S4 中的 QCA_Sensitivity.html 即本目录的 index.html。简易版仅需下载生成好的 HTML，web/interface.html 是构建模板。

## 项目文件

| 文件 | 用途 |
| --- | --- |
| [index.html](index.html) | 独立网页，包含示例和计算程序 |
| [web/](web/) | 简易版源码。engine.js 负责计算，interface.html 是界面模板。仅开发时在根目录运行 `python web/build.py` 重新生成 index.html，再用 `node web/test.js` 核对五个示例的 151 行结果。 |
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

仅复现论文时，无需启动网页或 Streamlit。在项目根目录使用 Python 3.11，建议在副本中运行。保留 Python 的断言检查。下列命令会重建部分输出文件。

```bash
python -m pip install numpy "pandas>=2,<3" "openpyxl>=3.1"
cd replication
python -B audit.py
python -B published.py
python -B verify.py
python -B summary.py
python -B recheck.py
cd exploration
python -B run.py
python -B stats.py
python -B witness.py
```

| 对应内容 | 脚本及结果 |
|---|---|
| 两个基础案例、构造例及附录 | `audit.py` 对照历史 Excel 和逐行决策。用 `output/case1_covers.csv` 和 `case2_covers.csv` 查看余项边界，历史工作簿的跨度还包含正向组态。 |
| 第 6–7 节及 S6 | `published.py` 用直接枚举核对向量 DP，读取 `inputs/` 与 [三张新增真值表和来源](replication/inputs/published/)，输出至 [output/published/](replication/output/published/)。 |
| 正确性 | `verify.py` 核对 6,905 张小型表和大整数计数。 |
| 计算性能及 S3 | `summary.py` 汇总已存耗时，`recheck.py` 重算 300 张图的结果和状态数。仅在副本中运行 `performance.py` 重新计时，会覆盖 `performance.csv` 和 `environment.txt`。设计参数见 `inputs/design.csv`。 |
| S5 | [exploration/](replication/exploration/) 中 `run.py` 生成 profiles.csv 和 compatible.csv，`stats.py` 汇总至 summary.csv，`witness.py` 核验构造例，对照 witnesses.txt。 |
| 辅助模块 | 复现目录内的 core.py、vector_dp.py、bench.py、check.py 提供冻结的审查、计数、基准和小表测试函数。只按上表运行入口，保留各目录内的同名模块。 |

**结果核对**　summary.csv 给出五项研究汇总，五个同名案例 CSV 给出逐行结果。学校案例有 15 组覆盖、6 个布尔函数。school_functions.csv 给出对应关系，school_equal_functions.csv 比较同函数记录的排除原因，school_tiebreak.csv 给出文字数筛选前后的判断。audit.txt 和 verify.txt 为参考日志。

**可选的 S1.1 校验**　公开复现从真值表开始。持有校准后学校数据时，可在 replication 目录运行 `python school_check.py "数据路径.csv" gb18030`。首列为学校编号，其余字段见 S1.1，可按实际编码改用 utf-8-sig。项目不分发逐校原始记录。

**软件自检**　在根目录安装完整版依赖后，运行 `python -B test_cases.py` 和 `python -B test_interface.py`。前者对照参考计数，后者测试界面筛选。

本项目基于 [fsQCA Intermediate Solution Audit](https://github.com/AbelMiao666/fsqca-intermediate-solution-audit) 扩展。
