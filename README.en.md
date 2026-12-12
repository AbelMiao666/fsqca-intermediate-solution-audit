# Logical remainder sensitivity in fsQCA

[中文](README.md)

With a fixed truth table and directional expectations, several minimum covers can yield different intermediate solutions. Use this tool to identify the remainders whose admission changes and trace the paths behind those decisions.

[Browser tool](#browser) · [Full audit](#full) · [Paper replication](#paper)

<a id="browser"></a>
## 1. Quick analysis in a browser

Download [index.html](index.html) and open it locally. No installation is required. Choose School transformation, keep Y and 111111-, and click **Run analysis**. Select **Admission changes** to see seven sensitive rows. CSV and JSON exports retain all rows. To analyze your own data, use **Import CSV**.

<a id="full"></a>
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

Three further tables are in [inputs/published](replication/inputs/published/). Choose Y and use 11111 for Krook, 11110 for Africa (PR decreases) and 1111 for Burnout.

Directions follow condition order. In the browser 1 permits an increase, 0 a decrease and - fixes the coordinate. The original full audit uses +, - and blank respectively. The school study began with 58 schools. Screening retained 12 configurations with a combined frequency of 19. Replication begins with the screened table.

E counts admissions, A exclusions within the boundary and B exclusions outside it. For K records and T = K(K-1)/2, SE = E(A+B)/T and S3 = SE + AB/T. Unreachable rows and single records have undefined pairwise scores. The browser accepts at most nine conditions, 14 positive rows and 512 minimum complex covers. Resource limits may stop a search earlier.

The standalone page called QCA_Sensitivity.html in Supplement S4 is distributed here as index.html.

## Project files

| File | Purpose |
| --- | --- |
| index.html | Standalone browser application |
| web/ | engine.js and interface.html are the browser sources. From the root, python web/build.py regenerates index.html and node web/test.js checks 151 rows. |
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

Use Python 3.11 in a working copy. The scripts regenerate outputs. No Streamlit session is required. From the root run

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

- **Audit.** audit.py compares two cases with the historical workbooks and checks the constructed examples. Historical spans include positives. Use output/case1_covers.csv and case2_covers.csv for remainder boundaries. audit.txt and verify.txt are reference logs.
- **Sections 6–7 and S6.** published.py compares enumeration and vector counts. In output/published/, summary.csv and five profiles report the results. school_functions.csv maps 15 records to six Boolean functions. school_equal_functions.csv compares exclusions within each function. school_tiebreak.csv reports literal-count selection.
- **Checks and S3.** verify.py checks 6,905 tables and large counts. summary.py reads stored timings. recheck.py verifies 300 charts. In a separate copy, performance.py uses inputs/design.csv and overwrites output/performance.csv and environment.txt. Keep core.py, vector_dp.py, bench.py and check.py in place as local helper modules.
- **S5.** In [exploration](replication/exploration/), run.py generates profiles.csv and compatible.csv, stats.py produces summary.csv and witness.py checks the examples in witnesses.txt.
- **Optional S1.1.** Individual school data are excluded. With the calibrated file described in S1.1, run `python school_check.py path/to/file.csv gb18030` from replication. Change the encoding if needed.
- **Software checks.** Install the full dependencies and run `python -B test_cases.py` and `python -B test_interface.py` from the project root.

Based on [fsQCA Intermediate Solution Audit](https://github.com/AbelMiao666/fsqca-intermediate-solution-audit).
