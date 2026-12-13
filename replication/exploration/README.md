# Supplement S2.2

Use Python 3.11 with pandas, numpy and openpyxl. From this directory run:

    python -B run.py
    python -B stats.py
    python -B witness.py

Keep assertions enabled. The first command regenerates profiles.csv and compatible.csv from the seeds in run.py. The second regenerates summary.csv and prints the K=2 comparisons. The last checks the examples using the audit core. The two row-level CSV files are generated locally.

fixed=0 denotes increasing directions throughout. fixed=1 holds the final coordinate constant. Eligible tables have K>1 and D>0. In summary.csv, stable, more and split correspond to Identical, Extra and Both in S2.2. hidden counts tables containing a never-admitted row with both exclusion states. The random and compatible designs are the unrestricted and restricted samples, respectively. They have different sampling distributions.
