# fsQCA Intermediate-Solution Logical Remainder Audit Tool

中文说明见下方。

## 1. Purpose

This project is a **post-processing transparency tool** for fsQCA intermediate solutions. It is designed to complement, not replace, standard fsQCA software.

The tool starts from a standard fsQCA truth-table CSV and audits how logical remainders are used or excluded in intermediate-solution generation. It focuses on:

- positive rows \(P\), negative rows \(N\), and logical remainders \(R\);
- directional expectations and possible \(P \rightarrow N\) directional conflicts;
- prime implicant chart structure;
- tied prime implicants and the resulting **tied PI-cover alternatives**;
- the parsimonious boundary \(B_S=\Gamma(S)\) of each tied PI-cover;
- standard term-to-term anchoring in intermediate-solution generation;
- used logical remainders;
- \(G_A\) and \(G_B\) as remainder-exclusion audit regions;
- optional Hasse-diagram visualizations.

The tool does **not** perform fuzzy-set calibration, truth-table construction from raw case data, threshold selection, necessary-condition analysis, or substantive selection of the best fsQCA solution.

## 2. Key terminology

| Term | Meaning |
|---|---|
| Positive rows \(P\) | Truth-table rows classified as outcome-present rows. |
| Negative rows \(N\) | Observed rows classified as outcome-absent rows. |
| Logical remainders \(R\) | Unobserved or non-selected configurations in the Boolean space. |
| Directional expectations | Researcher-specified directions used for easy-counterfactual reasoning. |
| Prime implicant chart | A coverage matrix between prime implicants and target positive rows. |
| Tied PI-cover alternatives | Alternative prime-implicant covers formed by tied prime implicants. They cover the target positive rows but need not be logically equivalent over the full Boolean space. |
| Parsimonious boundary \(B_S\) | The full Boolean region covered by a tied PI-cover \(S\), i.e. \(B_S=\Gamma(S)\). |
| Used logical remainders | Remainders used by standard term-to-term anchoring in intermediate-solution generation. |
| \(G_A\) | Directionally reachable remainders inside \(B_S\) but not used by standard term-to-term anchoring. |
| \(G_B\) | Directionally reachable remainders outside \(B_S\). |

Important: **tied PI-cover alternatives are not called equivalent solutions**. They are alternatives in the prime-implicant-chart sense. Their full Boolean spans \(B_S\) may differ.

## 3. Installation

Python 3.10 or newer is recommended.

```bash
pip install -r requirements.txt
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

The tool infers:

- condition columns: columns before `number`;
- outcome column: first binary column after `number`;
- number/frequency column: `number`, `freq`, `frequency`, etc.;
- raw consistency and PRI consistency columns when available.

If there is no `number` column, the tool treats the last binary column as the outcome and preceding binary columns as conditions.

## 6. Step-by-step workflow

The app presents the process as a seven-step workflow. Only Steps 2, 5, and 6 are treated as formal audit steps with rule-based diagnostic labels and recommendations; the other steps provide data confirmation, source visualization, or explanatory context.

1. **Data import**: identify \(P\), \(N\), and \(R\).
2. **Audit 1: Directional conflict**: inspect whether any positive row can directionally reach an observed negative row.
3. **PI chart source**: display the prime implicant chart and tied PI-cover alternatives.
4. **Boundary view**: visualize \(B_S=\Gamma(S)\) across tied PI-covers as explanatory evidence.
5. **Audit 2: Intermediate-expression stability**: check whether tied PI-cover alternatives induce different intermediate expressions.
6. **Audit 3: Logical-remainder status**: check whether remainders switch between used, \(G_A\), \(G_B\), and outside-audit states across tied PI-covers.
7. **Audit summary**: aggregate the three audit results and export an Excel report.

The diagnostic labels are structural, rule-based transparency indicators, not statistical significance tests.

The top-right language switch changes interface text between Chinese and English without requiring the user to upload the file again.

## 7. Output

The Excel report includes sheets such as:

- `Summary`
- `Truth_Table`
- `Complex_Covers`
- `Parsimonious_Covers`
- `Intermediate_All`
- `Unique_Intermediates`
- `Direction_Check`
- `Remainder_Status`
- `Stability_Summary`
- `Expression_Frequency`
- `Notes`

## 8. 中文说明

## 8.1 工具定位

本项目是一个 **fsQCA 中间解逻辑余项透明审查工具**。它是 fsQCA 标准软件的后处理补充工具，而不是替代软件。

本工具从 fsQCA 标准真值表 CSV 出发，审查中间解生成过程中逻辑余项如何被使用或排除。它主要关注：

- 正向行 \(P\)、负向行 \(N\) 与逻辑余项 \(R\)；
- 方向预期与可能的 \(P \rightarrow N\) 方向冲突；
- prime implicant chart / PI 图；
- tied prime implicants 及其形成的 **备选 PI-cover**；
- 每个备选 PI-cover 的简约边界 \(B_S=\Gamma(S)\)；
- 中间解生成中的标准项对项锚定；
- 已使用逻辑余项；
- \(G_A\) 与 \(G_B\) 余项排除审查区域；
- 可选的哈斯图可视化。

本工具不执行模糊集校准，不从原始案例数据构造真值表，不负责阈值选择，不进行必要条件分析，也不替研究者选择“最佳”fsQCA 解。

## 8.2 核心术语

| 术语 | 含义 |
|---|---|
| 正向行 \(P\) | 被判定为结果存在的真值表行。 |
| 负向行 \(N\) | 被观察到且被判定为结果不存在的真值表行。 |
| 逻辑余项 \(R\) | 布尔空间中未观察或未被纳入正/负向行的配置。 |
| 方向预期 | 研究者用于 easy counterfactual reasoning 的方向设定。 |
| PI 图 / prime implicant chart | prime implicants 与目标正向行之间的覆盖矩阵。 |
| 备选 PI-cover | 由 tied prime implicants 形成的备选简约 cover。它们覆盖同一组目标正向行，但不必在完整布尔空间中逻辑等价。 |
| 简约边界 \(B_S\) | 备选 PI-cover \(S\) 在完整布尔空间中的覆盖区域，即 \(B_S=\Gamma(S)\)。 |
| 已使用逻辑余项 | 标准中间解项对项锚定过程中实际使用的逻辑余项。 |
| \(G_A\) | 方向可达且位于当前 \(B_S\) 内、但未被标准项对项锚定使用的逻辑余项。 |
| \(G_B\) | 方向可达但位于当前 \(B_S\) 外的逻辑余项。 |

注意：**备选 PI-cover 不是“等价解”**。它们是在 PI 图意义上的备选 cover，其完整布尔覆盖区域 \(B_S\) 可以不同。

## 8.3 使用方法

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

## 8.4 审查流程

软件采用七步流程。其中，只有第 2、5、6 步作为正式审查步骤，并提供规则型诊断标签与处理建议；其他步骤主要用于数据确认、来源可视化和解释性展示。

1. **数据导入**：识别 \(P\)、\(N\)、\(R\)。
2. **审查一：方向冲突**：检查是否存在正向配置在当前方向预期下可达观察到的负向配置。
3. **PI 图来源**：展示 PI 图与由 tied prime implicants 形成的备选 PI-cover。
4. **边界说明**：可视化不同备选 PI-cover 的 \(B_S=\Gamma(S)\)，作为后续差异的解释性证据。
5. **审查二：中间解稳定性**：检查备选 PI-cover 是否诱导出不同中间解表达式。
6. **审查三：逻辑余项状态**：检查逻辑余项是否在不同备选 PI-cover 下发生 used、\(G_A\)、\(G_B\) 或未进入审查区域之间的状态转换。
7. **审查汇总**：汇总三项审查结论，并导出 Excel 报告。

软件中的 Pass / Caution / Warning 是结构性透明审查提示，不是统计显著性检验。

右上角语言切换仅改变界面文字，不会要求重新导入文件。

## 9. Version update notes

This version adds two additional audit outputs:

- **Path stability in Audit 2**: each intermediate expression is decomposed into individual paths. The report distinguishes `stable_core_path` from `cover_sensitive_path`.
- **Minterm stability in Audit 3**: the report identifies minterms that stably enter the intermediate generation region \(U^T\) and minterms whose \(U^T\) membership changes across tied PI-cover alternatives. For interpretation, logical-remainder minterms are the main focus because positive rows are included in \(U^T\) by construction.

New Excel sheets include:

- `Path_Stability`
- `Minterm_Stability`
- `Minterm_Stability_Summary`

## 9. 中文更新说明

本版本新增两个审查输出：

- **审查二的路径稳定性**：将所有中间解表达式拆分为具体路径，区分 `stable_core_path` 与 `cover_sensitive_path`。
- **审查三的最小项稳定性**：识别稳定进入中间解生成区域 \(U^T\) 的最小项，以及其 \(U^T\) 成员关系随备选 PI-cover 改变的敏感最小项。解释时应重点关注逻辑余项最小项，因为正向行按定义稳定进入 \(U^T\)。

新增 Excel 工作表：

- `Path_Stability`
- `Minterm_Stability`
- `Minterm_Stability_Summary`
