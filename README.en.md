# Logical remainder sensitivity in fsQCA

[中文](README.md)

With a fixed truth table and directional expectations, several minimum covers can yield different intermediate solutions. Use this tool to identify the remainders whose admission changes and trace the paths behind those decisions.

## 1. Quick analysis in a browser

Download [index.html](index.html) and open it locally. No installation is required. Choose School transformation, keep Y and 111111-, and click **Run analysis**. Select **Admission changes** to see seven sensitive rows. CSV and JSON exports retain all rows. To analyze your own data, use **Import CSV**.

## 2. Full analysis with Python

Download the project and open a terminal in the directory containing app.py. Install dependencies once using Python 3.11, then start Streamlit.

    python -m pip install -r requirements.txt
    python -m streamlit run app.py

Choose **Remainder sensitivity** to select a sample or upload a table, set directions and calculate row profiles. Choose **Full path audit** to upload a table, inspect individual covers and paths, and export an Excel workbook. For the examples use the assigned outcome and frequency cutoff 1.

## Truth tables

Use one row per observed configuration, unique condition names, binary conditions, an optional integer number column, then the binary outcome. Standard raw, PRI and SYM consistency fields may follow the outcome. Omitted configurations and zero frequencies denote remainders. The analysis uses the assigned outcome and counts each observed configuration once. Import bit strings as text to preserve leading zeros.

| Input | Outcome | Directions | Records | Reachable | Admission changes | Mean distance |
| --- | --- | --- | ---: | ---: | ---: | ---: |
| case1_true_table.csv | Y | 111111- | 15 | 22 | 7 | 318/105 |
| case2_true_table.csv | SURV | 11111 | 1 | 1 | 0 | NA |

Directions follow condition order. In the browser 1 permits an increase, 0 a decrease and - fixes the coordinate. The original full audit uses +, - and blank respectively. The school study began with 58 schools. Screening retained 12 configurations with a combined frequency of 19. Replication begins with the screened table.

E counts admissions, A exclusions within the boundary and B exclusions outside it. For K records and T = K(K-1)/2, SE = E(A+B)/T and S3 = SE + AB/T. Unreachable rows and single records have undefined pairwise scores. The browser accepts at most nine conditions, 14 positive rows and 512 minimum complex covers. Resource limits may stop a search earlier.

## Project files

| File | Purpose |
| --- | --- |
| index.html | Standalone browser application |
| true_table/ | Two importable CSV examples |
| app.py, run_app.py | Streamlit entry point and IDE launcher |
| requirements.txt | Python dependencies |
| core.py | Truth tables, Boolean minimization and path enumeration |
| sensitivity.py, vector_dp.py | Sensitivity interface, profile statistics and exact counting |
| visualization.py | Audit figures |
| test_cases.py, test_interface.py | Numerical comparisons and Streamlit interface tests |
| replication/ | Experiment scripts, inputs, historical workbooks and reference results |

## Reproduction

With Streamlit installed, run python -B test_interface.py from the project root to test the filters.

For numerical replication alone install pandas, numpy and openpyxl. Run with assertions enabled.

    python -B test_cases.py
    cd replication
    python -B audit.py
    python -B verify.py
    python -B recheck.py
    python -B summary.py

The first command compares both truth tables with the original enumeration and reference profiles. The audit reconstructs the examples and regenerates CSVs. The verification suite checks small instances and large counts. The recheck compares the three counting methods on 300 charts. For fresh timings run python -B performance.py in a separate copy of replication/ because it replaces the timing files.

replication/ preserves the historical experiment code and audit workbooks. Historical workbook boundary columns include the positives. Use output/case1_covers.csv and output/case2_covers.csv for the remainder boundaries. The original software is available at https://github.com/AbelMiao666/fsqca-intermediate-solution-audit.

