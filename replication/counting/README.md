# Reproducing cover counts and timing summaries

Run these commands in this directory under CPython 3.11 with assertions enabled. The scripts use the standard library only.

    python -B design.py
    python -B review.py --all
    python -B verify.py

design.py uses design.csv and cases.json to regenerate pool.jsonl (1,061 candidate inputs including the five applications). The school data consist only of positive and negative configurations. review.py checks the regenerated pool and the stored timings, then recomputes every two-sided profile with --all. verify.py independently enumerates global cover pairs on small tables without partitioning. Its default output check_0.csv should match recorded/verified.csv. Run the full command without index arguments for a single file.

## Timing on a new machine

In a fresh copy with no trial_*.csv files, after the commands above, run

    python -B run.py 0 821
    python -B summary.py

The first command prepares the charts, applies a common partition, and times all three procedures in a shuffled order in each of three rounds. A 2 s soft limit per counting call censors the corresponding method if reached. The second command reads complete nonoverlapping trial and raw files and writes results.csv, groups.csv, verified.csv and runs.jsonl in this directory. Use recorded/ for the article values. Wall time depends on the computer. The original batch boundaries were 0, 100, 180, 260, 340, 420, 500, 580, 660, 740, 820, 821. Use the same boundaries for the same warmup frequency. The engine uses integer masks, optimal skip/take paths, packed omission counts, and sparse histogram products.

## Mapping files to the article

* Main Table 3 uses main_Q rows of recorded/groups.csv. The digits after Q give the lower endpoint. Columns enum2, vector2 and dual2 give medians of per-instance medians in ms. S5.4 uses quartiles 1 and 3. Columns with total include chart preparation. TO is a censored timing.
* S2.3 uses mainI through mainIV. Exclusion only is changed3 minus changed. Stable is count minus changed3. The fraction is an equal-table average over reachable remainders.
* The original 300 benchmark tables are grouped by Q, the sum of products of local family sizes. L sums their minima. K is the global product m times n. For connected tables Q equals K. The full candidate pool includes nonselected draws.
* stressC, stressS and stressB respectively generate complex, parsimonious and simultaneous ties. The key is the number of repeated regions. Additional single runs are stored in extra_*.txt and stressB_*_enum.json in seconds. They are excluded from the formal timing medians. No direct enumeration is claimed for the two largest stressB inputs.
* Each line in recorded/runs.jsonl contains family, key, run orders, input preparation times, method times, reachable rows and their triples of counts. Missing time vectors denote censoring. Each line in pool.jsonl includes family, key, input, tie type, eligibility and pairs of local cover counts. A row integer is read as a binary string padded to q bits. See S4 for proofs and S5 for design.
