# Logical remainder sensitivity in fsQCA

[中文](README.md)

With a fixed truth table and directional expectations, several minimum covers can yield different intermediate solutions. Use this tool to identify the remainders whose admission changes and trace the paths behind those decisions.

[Browser tool](#browser) · [Full audit](#full) · [Paper replication](#paper)

Use the standalone HTML file for a quick check. Download the repository to trace individual paths in Streamlit. For the published timing results, use the [five main_Q rows](replication/counting/recorded/groups.csv). The three benchmark methods run in the replication scripts, separately from the interfaces.

<a id="browser"></a>
## 1. Quick analysis in a browser

Download [index.html](index.html) and open it locally. No installation is required. Choose School transformation, keep Y and 111111-, and click **Run analysis**. Select **Admission changes** to see seven sensitive rows. CSV and JSON exports retain all rows. To analyze your own data, use **Import CSV**.

### Selected-solution review (Equation 9)

Under **Selected solution**, choose a complex and a parsimonious cover. The initial pair uses the fewest literals in each minimum family. All original minimum pairs remain in the reference set. Patterns follow column order with a hyphen for free coordinates. Above 512 parsimonious covers, enter candidate PI patterns separated by `+`. The tool checks coverage and minimum size.

`L_sel` is the mean number of selected admissions missing from an alternative record. Sum K minus E over admitted rows and divide by K−1. A single record gives `NA`. This directional measure helps prioritize review. A low score alone does not justify selecting a solution.

In the school example the initial parsimonious cover is `D + BC + Ag`. The 14 alternatives omit 49 admissions in total, giving **L_sel = 3.50**. Choose **Selected admissions** to sort by **Omitted by**. Rows `1101011` and `1101111` each have 12 omissions. The overall mean distance (3.03) compares all 105 pairs.

CSV includes `selected_admission`, `omitted_by` (blank outside the selected set), `alternatives`, `omissions`, `L_sel` and both covers. The JSON `selected` object includes the admitted rows and their omission counts. Export again after changing the selection.

<a id="full"></a>
## 2. Full analysis with Python

In **Remainder sensitivity → Selected solution**, pick the two covers and filter by **Selected admissions**. Above 512 parsimonious covers, select terms manually. Step 6 of **Full path audit** displays the score for the chosen record. New Excel reports include `alternatives`, `omissions` and `L_sel` for every record in `Intermediate_All`. Archived workbooks are unchanged.

Download the project and open a terminal in the directory containing app.py. Install dependencies once using Python 3.11, then start Streamlit.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Choose **Remainder sensitivity** to select a sample or upload a table, set directions and calculate row profiles. Choose **Full path audit** to upload a table, inspect individual covers and paths, and export an Excel workbook. For the examples use the assigned outcome and frequency cutoff 1.

## Truth tables

Start with a classified truth table. Use one row per observed configuration, unique condition names, binary conditions, an optional integer number column, then the binary outcome. Standard raw, PRI and SYM consistency fields may follow the outcome. Omitted configurations and zero frequencies denote remainders. The analysis uses the assigned outcome and counts each observed configuration once. Import bit strings as text to preserve leading zeros.

| Input | Outcome | Directions | Records | Reachable | Admission changes | Mean distance |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| case1_true_table.csv | Y | 111111- | 15 | 22 | 7 | 318/105 |
| case2_true_table.csv | SURV | 11111 | 1 | 1 | 0 | NA |

Three further tables are in [inputs/published](replication/inputs/published/). Choose Y and use 11111 for Krook, 11110 for Africa (PR decreases) and 1111 for Burnout.

Directions follow condition order. In the browser 1 permits an increase, 0 a decrease and - fixes the coordinate. The original full audit uses +, - and blank respectively. The school study began with 58 schools. All 58 contributed to consistency. The 39 schools with a crossover on at least one condition could not be assigned to a unique row. The other 19 occupied 12 configurations. Replication begins with the screened table.

E counts admissions, A exclusions within the boundary and B exclusions outside it. For K records and T = K(K-1)/2, SE = E(A+B)/T and S3 = SE + AB/T. Unreachable rows and single records have undefined pairwise scores. The browser accepts at most nine conditions, 14 positive rows and 512 minimum complex covers. Resource limits may stop a search earlier.

If 0 < E < K, compare a record admitting the row with one excluding it. If SE is zero and S3 is positive, the records agree on exclusion but differ on its basis. These scores measure disagreement across choices, not the probability of error.

The standalone page called QCA_Sensitivity.html in Supplement S6.2 is distributed here as index.html.

## Project files

| File | Purpose |
| --- | --- |
| index.html | Standalone browser application |
| web/ | engine.js counts records, review.js handles cover selection and L_sel, and interface.html provides the interface. From the root, python web/build.py regenerates index.html and node web/test.js checks 151 rows. |
| true_table/ | Two importable CSV examples |
| app.py, run_app.py | Streamlit entry point and IDE launcher |
| requirements.txt | Python dependencies |
| core.py | Truth tables, Boolean minimization and path enumeration |
| sensitivity.py, vector_dp.py | Sensitivity interface, profile statistics and exact counting |
| visualization.py | Audit figures |
| test_cases.py, test_interface.py | Numerical comparisons and Streamlit interface tests |
| replication/ | Experiment scripts, inputs, historical workbooks and reference results |


<a id="paper"></a>
## Paper replication

Run each block in a fresh terminal from the repository root. Use Python 3.11 with assertions enabled. To inspect the results directly, follow these links.

| Question | Archived results |
| --- | --- |
| Which values reproduce Table 3? | [groups.csv](replication/counting/recorded/groups.csv), rows main_Q1, main_Q2, main_Q10, main_Q100 and main_Q1000. Columns enum2, vector2 and dual2 are median counting times in milliseconds. |
| What changed across covers in the five applications? | [Study summary](replication/output/published/summary.csv), [school functions](replication/output/published/school_functions.csv) and [exclusions under identical functions](replication/output/published/school_equal_functions.csv). |
| How were the counts checked? | [821 benchmark tables](replication/counting/recorded/results.csv) and [172,735 table-direction checks](replication/counting/recorded/verified.csv). |
| Where is the earlier simulation? | [Summary for S2.1 and S2.2](replication/exploration/summary.csv). |

### 1. Counting and performance (S2.3, S4 and S5)

Standard library only. The first two scripts rebuild the candidate pool, check archived timings and recompute the two-sided counts for 821 tables. The final script runs a separate, longer enumeration check.

    cd replication/counting
    python -B design.py
    python -B review.py --all
    python -B verify.py

For fresh timings see [counting/README.md](replication/counting/README.md). The three algorithms are in engine.py. TO denotes a censored time. Extended single checks do not enter the reported three-run medians.

### 2. Applications and worked examples (S1 and S3)

    python -m pip install numpy "pandas>=2,<3" "openpyxl>=3.1"
    cd replication
    python -B audit.py
    python -B published.py

The first script checks the literal rules, examples and historical workbooks. The second writes the study profiles and literal-count comparison to [output/published/](replication/output/published/). Public replication starts with the truth tables. The optional school_check.py requires separately held calibrated data as described in S3.1.

### 3. Original simulations (S2.1 and S2.2)

Use the dependencies in step 2 and a new terminal at the repository root.

    cd replication/exploration
    python -B run.py
    python -B stats.py
    python -B witness.py

- **Software checks.** Install the full dependencies and run `python -B test_cases.py` and `python -B test_interface.py` from the project root.

Based on [fsQCA Intermediate Solution Audit](https://github.com/AbelMiao666/fsqca-intermediate-solution-audit).
