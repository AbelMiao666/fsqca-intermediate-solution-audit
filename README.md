# fsQCA Intermediate-Solution Logical Remainder Transparency Report V1.2.0

中文说明见下方。

## 1. Purpose

This project provides a **post-processing transparency report generator with a supporting implementation** for fsQCA intermediate solutions. It is designed to complement, not replace, standard fsQCA software.

The implementation starts from a standard fsQCA truth-table CSV and reports how logical remainders are admitted or excluded in intermediate-solution generation. It focuses on:

- positive rows \(P\), observed negative rows \(N\), and logical remainders \(R\);
- directional expectations and possible \(P \rightarrow N\) directional conflicts;
- prime implicant chart structure;
- tied prime implicants, optimal complex-cover alternatives, optimal parsimonious-cover alternatives, and the resulting **cover-pair records** \((C_i,S_j)\);
- the parsimonious boundary \(B_j=R\cap\Gamma(S_j)\) of each parsimonious-cover alternative;
- the standard complex--parsimonious term-pair procedure in intermediate-solution generation;
- admitted logical remainders \(E_{ij}\);
- \(G^A_{ij}\) and \(G^B_{ij}\) as reporting categories for excluded remainders;
- path-stability and minterm-stability summaries;
- publication-oriented figure export in PDF and PNG formats.

The implementation does **not** perform fuzzy-set calibration, truth-table construction from raw case data, threshold selection, necessary-condition analysis, or substantive selection of the preferred fsQCA solution.

## 2. Key terminology

| Term | Meaning |
|---|---|
| Positive rows \(P\) | Truth-table rows classified as outcome-present rows. |
| Observed negative rows \(N\) | Observed rows classified as outcome-absent rows. |
| Logical remainders \(R\) | Unobserved or non-selected configurations in the Boolean space. |
| Directional expectations | Researcher-specified directions used for easy-counterfactual reasoning. |
| Prime implicant chart | A coverage matrix between prime implicants and target positive rows. |
| Complex-cover alternatives \(C_i\) | Optimal complex-solution covers. They cover the positive rows without using logical remainders as don't-cares. |
| Parsimonious-cover alternatives \(S_j\) | Optimal parsimonious covers formed by tied prime implicants while allowing logical remainders as don't-cares. |
| Cover-pair records \((C_i,S_j)\) | The pair-level records used by the audit. Each pair may induce a different admitted-remainder set \(E_{ij}\). |
| Parsimonious boundary \(B_j\) | The logical-remainder boundary associated with \(S_j\), defined as \(B_j=R\cap\Gamma(S_j)\). |
| Admitted logical remainders \(E_{ij}\) | Remainders admitted by the standard complex--parsimonious term-pair procedure for cover pair \((C_i,S_j)\). |
| \(G^A_{ij}\) | Directionally reachable remainders inside \(B_j\) but not admitted in \(E_{ij}\). |
| \(G^B_{ij}\) | Directionally reachable remainders outside \(B_j\). |

Important: **cover-pair alternatives are not called equivalent solutions**. They are alternatives in the prime-implicant-chart sense. Their admitted-remainder sets \(E_{ij}\) and excluded-remainder categories may differ.

## 3. Installation

Python 3.10 or newer is recommended.

```bash
pip install -r requirements.txt
```

For PDF, SVG, and PNG figure export, the project uses Kaleido. If figure export fails, install or update Kaleido:

```bash
pip install -U kaleido
```

The `requirements.txt` file should include:

```text
pandas>=2.0
openpyxl>=3.1
networkx>=3.0
plotly>=5.0
streamlit>=1.30
kaleido>=0.2.1
```

## 4. Running the app

### Option A: terminal

```bash
streamlit run app.py
```

### Option B: PyCharm / IDE

Run:

```text
run_app.py
```

The app will open in your browser.

## 5. Input format

Upload a standard fsQCA truth-table CSV. The default column detection follows common fsQCA output:

```text
condition columns ... | number | outcome | raw consistency | PRI consistency | ...
```

The implementation infers:

- condition columns: columns before `number`;
- outcome column: first binary column after `number`;
- number/frequency column: `number`, `freq`, `frequency`, etc.;
- raw consistency and PRI consistency columns when available.

If there is no `number` column, the implementation treats the last binary column as the outcome and preceding binary columns as conditions.

## 6. Step-by-step workflow

The app presents the process as a seven-step workflow. Only Steps 2, 5, and 6 are treated as formal audit steps with rule-based diagnostic labels and recommendations; the other steps provide data confirmation, source visualization, or explanatory context.

1. **Data import**: identify \(P\), \(N\), and \(R\).
2. **Audit 1: Directional conflict**: inspect whether any positive row can directionally reach an observed negative row.
3. **PI chart source**: display both the complex-minimization PI chart (ON=P, DC=∅) and the parsimonious-minimization PI chart (ON=P, DC=R), together with the resulting complex-cover and parsimonious-cover alternatives.
4. **Boundary view**: visualize \(B_j=R\cap\Gamma(S_j)\) across parsimonious-cover alternatives as explanatory evidence.
5. **Audit 2: Intermediate-expression stability**: check whether cover-pair records induce different intermediate expressions and identify stable core paths and cover-sensitive paths.
6. **Audit 3: Logical-remainder status**: check whether remainders switch between admitted, \(G^A_{ij}\), \(G^B_{ij}\), and outside-audit states across cover-pair records.
7. **Audit summary**: aggregate the three audit results and export an Excel report.

The diagnostic labels are structural, rule-based transparency indicators, not statistical significance tests and not solution-quality scores.

The top-right language switch changes interface text between Chinese and English without requiring the user to upload the file again.

## 7. Figure export

Most Plotly figures in the app use a publication-oriented style:

- pure black text;
- enlarged font size;
- white background;
- PDF and PNG download buttons.

PDF export is recommended for journal manuscripts. PNG export is useful for quick preview or slides.

## 8. Output

The Excel report includes sheets such as:

- `Summary`
- `Truth_Table`
- `Complex_PI_Chart`
- `Parsimonious_PI_Chart`
- `Complex_Covers`
- `Parsimonious_Covers`
- `Intermediate_All`
- `Unique_Intermediates`
- `Direction_Check`
- `Remainder_Status`
- `Stability_Summary`
- `Expression_Frequency`
- `Path_Stability`
- `Minterm_Stability`
- `Minterm_Stability_Summary`
- `Notes`

## 9. 中文说明

## 9.1 项目定位

本项目提供一个 **fsQCA 中间解逻辑余项透明报告生成器及其支持性实现**。它是 fsQCA 标准软件的后处理补充，而不是替代软件。

该实现从 fsQCA 标准真值表 CSV 出发，报告中间解生成过程中逻辑余项如何被采纳或排除。它主要关注：

- 正向行 \(P\)、观察到的负向行 \(N\) 与逻辑余项 \(R\)；
- 方向预期与可能的 \(P \rightarrow N\) 方向冲突；
- prime implicant chart / PI 图；
- tied prime implicants、complex-cover alternatives、parsimonious-cover alternatives 及其形成的 **cover-pair records** \((C_i,S_j)\)；
- 每个 parsimonious-cover alternative 的边界 \(B_j=R\cap\Gamma(S_j)\)；
- 中间解生成中的标准 complex--parsimonious 项对程序；
- 被采纳的逻辑余项 \(E_{ij}\)；
- 作为被排除余项报告类别的 \(G^A_{ij}\) 与 \(G^B_{ij}\)；
- 路径稳定性与最小项稳定性摘要；
- 面向论文写作的 PDF / PNG 图形导出。

本实现不执行模糊集校准，不从原始案例数据构造真值表，不负责阈值选择，不进行必要条件分析，也不替研究者选择实质上偏好的 fsQCA 解。

## 9.2 核心术语

| 术语 | 含义 |
|---|---|
| 正向行 \(P\) | 被判定为结果存在的真值表行。 |
| 观察到的负向行 \(N\) | 被观察到且被判定为结果不存在的真值表行。 |
| 逻辑余项 \(R\) | 布尔空间中未观察或未被纳入正/负向行的配置。 |
| 方向预期 | 研究者用于 easy counterfactual reasoning 的方向设定。 |
| PI 图 / prime implicant chart | prime implicants 与目标正向行之间的覆盖矩阵。 |
| complex-cover alternatives \(C_i\) | 不使用 logical remainders as don't-cares 的 optimal complex-solution covers。 |
| parsimonious-cover alternatives \(S_j\) | 允许 logical remainders as don't-cares 的 optimal parsimonious covers。 |
| cover-pair records \((C_i,S_j)\) | 审查中的双索引记录；每个 cover pair 可诱导一个 admitted-remainder set \(E_{ij}\)。 |
| parsimonious boundary \(B_j\) | 由 \(S_j\) 诱导的 logical-remainder boundary，即 \(B_j=R\cap\Gamma(S_j)\)。 |
| admitted logical remainders \(E_{ij}\) | cover pair \((C_i,S_j)\) 下被标准 complex--parsimonious term-pair procedure 采纳的逻辑余项。 |
| \(G^A_{ij}\) | 方向可达且位于 \(B_j\) 内、但未进入 \(E_{ij}\) 的逻辑余项。 |
| \(G^B_{ij}\) | 方向可达但位于 \(B_j\) 外的逻辑余项。 |

注意：**cover-pair alternatives 不是“等价解”**。它们是在 PI 图意义上的备选 cover，其 admitted-remainder set \(E_{ij}\) 和 excluded-remainder categories 可以不同。

## 9.3 使用方法

安装依赖：

```bash
pip install -r requirements.txt
```

运行软件：

```bash
streamlit run app.py
```

或在 PyCharm 中直接运行：

```text
run_app.py
```

## 9.4 审查流程

软件采用七步流程。其中，只有第 2、5、6 步作为正式审查步骤，并提供规则型诊断标签与处理建议；其他步骤主要用于数据确认、来源可视化和解释性展示。

1. **数据导入**：识别 \(P\)、\(N\)、\(R\)。
2. **审查一：方向冲突**：检查是否存在正向配置在当前方向预期下可达观察到的负向配置。
3. **PI 图来源**：分别展示 complex minimization 的 PI chart（ON=P, DC=∅）和 parsimonious minimization 的 PI chart（ON=P, DC=R），并展示对应的 complex-cover alternatives 与 parsimonious-cover alternatives。
4. **边界说明**：可视化不同 parsimonious-cover alternatives 的 \(B_j=R\cap\Gamma(S_j)\)，作为后续差异的解释性证据。
5. **审查二：中间解稳定性**：检查 cover-pair records 是否诱导出不同中间解表达式，并区分稳定核心路径和 cover-sensitive 路径。
6. **审查三：逻辑余项状态**：检查逻辑余项是否在不同 cover-pair records 下发生 admitted、\(G^A_{ij}\)、\(G^B_{ij}\) 或未进入审查区域之间的状态转换。
7. **审查汇总**：汇总三项审查结论，并导出 Excel 报告。

软件中的 Pass / Caution / Warning 是结构性透明审查提示，不是统计显著性检验，也不是解质量评分。

右上角语言切换仅改变界面文字，不会要求重新导入文件。

## 9.5 图形导出

多数 Plotly 图已应用论文输出样式：

- 纯黑文字；
- 更大的字号；
- 白色背景；
- PDF 和 PNG 下载按钮。

论文投稿建议优先使用 PDF 图。PNG 可用于快速预览或幻灯片。
