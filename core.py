#!/usr/bin/env python3
"""
Core functions for the fsQCA Logical Remainder Transparency Tool.

This module contains truth-table parsing, Boolean minimization, direction
checking, logical-remainder admission/exclusion classification, and Excel report generation.
It is designed to be imported by the Streamlit app and should not require
command-line arguments.
"""

from __future__ import annotations

import itertools
import math
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, FrozenSet, Iterable, List, Optional, Sequence, Set, Tuple

import pandas as pd

Bit = int
Minterm = Tuple[int, ...]
Term = Tuple[Optional[int], ...]  # None means don't-care
Cover = Tuple[Term, ...]


# ---------------------------------------------------------------------------
# Basic formatting utilities
# ---------------------------------------------------------------------------

def bitstr(x: Minterm) -> str:
    return "".join(str(v) for v in x)


def parse_bitstr(s: str) -> Minterm:
    return tuple(int(ch) for ch in s.strip())


def term_key(t: Term) -> Tuple[int, str]:
    # Sort by number of literals and then lexical string for stable output.
    lit = sum(v is not None for v in t)
    s = "".join("-" if v is None else str(v) for v in t)
    return (lit, s)


def term_to_pattern(t: Term) -> str:
    return "".join("-" if v is None else str(v) for v in t)


def pattern_to_term(p: str) -> Term:
    return tuple(None if ch in "-*." else int(ch) for ch in p.strip())


def term_to_expr(t: Term, conditions: Sequence[str]) -> str:
    parts: List[str] = []
    for name, v in zip(conditions, t):
        if v is None:
            continue
        # fsQCA style: uppercase for presence, lowercase for absence.
        parts.append(str(name).upper() if v == 1 else str(name).lower())
    return "".join(parts) if parts else "1"


def cover_to_expr(cover: Iterable[Term], conditions: Sequence[str]) -> str:
    terms = sorted(set(cover), key=term_key)
    return " + ".join(term_to_expr(t, conditions) for t in terms) if terms else "∅"


def minterm_to_config(x: Minterm, conditions: Sequence[str]) -> str:
    return "".join(str(name).upper() if v == 1 else str(name).lower()
                   for name, v in zip(conditions, x))


# ---------------------------------------------------------------------------
# Truth-table input and column inference
# ---------------------------------------------------------------------------

@dataclass
class TruthTableData:
    df: pd.DataFrame
    condition_cols: List[str]
    outcome_col: Optional[str]
    number_col: Optional[str]
    raw_col: Optional[str]
    pri_col: Optional[str]
    P: Set[Minterm]
    N: Set[Minterm]
    R: Set[Minterm]
    universe: Set[Minterm]


def _norm_col(c: str) -> str:
    return str(c).strip().lower().replace("_", " ")


def infer_columns(df: pd.DataFrame,
                  outcome: Optional[str] = None,
                  number: Optional[str] = None) -> Tuple[List[str], Optional[str], Optional[str], Optional[str], Optional[str]]:
    """Infer condition, outcome, number, raw-consistency and PRI columns.

    Standard fsQCA exports often look like:
    A,B,C,...,number,Y,raw consist.,PRI consist.,SYM consist

    If no `number` column exists, the last binary column is treated as the
    outcome and preceding binary columns as conditions.
    """
    cols = list(df.columns)
    lower_map = {_norm_col(c): c for c in cols}

    number_col = number if number is not None else None
    if number_col is None:
        for c in cols:
            nc = _norm_col(c)
            if nc in {"number", "n", "cases", "freq", "frequency"}:
                number_col = c
                break

    raw_col = None
    pri_col = None
    for c in cols:
        nc = _norm_col(c)
        if "raw" in nc and "consist" in nc:
            raw_col = c
        if "pri" in nc and "consist" in nc:
            pri_col = c

    outcome_col = outcome
    if outcome_col is None:
        if number_col is not None:
            after_number = cols[cols.index(number_col) + 1:]
            excluded = {raw_col, pri_col}
            for c in after_number:
                nc = _norm_col(c)
                if c in excluded or "sym" in nc or "consist" in nc or "incl" in nc or "cov" in nc:
                    continue
                # Prefer a binary outcome-like column.
                vals = set(pd.to_numeric(df[c], errors="coerce").dropna().astype(int).unique())
                if vals.issubset({0, 1}):
                    outcome_col = c
                    break
        else:
            # Fallback: last binary column is outcome, previous binary columns are conditions.
            binary_cols = []
            for c in cols:
                vals = pd.to_numeric(df[c], errors="coerce")
                if vals.notna().all():
                    uniq = set(vals.astype(int).unique())
                    if uniq.issubset({0, 1}):
                        binary_cols.append(c)
            if binary_cols:
                outcome_col = binary_cols[-1]

    if number_col is not None:
        condition_cols = cols[:cols.index(number_col)]
    elif outcome_col is not None:
        condition_cols = cols[:cols.index(outcome_col)]
    else:
        # Last resort: use all binary columns as conditions.
        condition_cols = []
        for c in cols:
            vals = pd.to_numeric(df[c], errors="coerce")
            if vals.notna().all():
                uniq = set(vals.astype(int).unique())
                if uniq.issubset({0, 1}):
                    condition_cols.append(c)

    if not condition_cols:
        raise ValueError("Could not infer condition columns. Please provide a standard fsQCA truth table.")

    return condition_cols, outcome_col, number_col, raw_col, pri_col


def row_to_minterm(row: pd.Series, condition_cols: Sequence[str]) -> Minterm:
    return tuple(int(row[c]) for c in condition_cols)


def load_truth_table(path: str | Path,
                     outcome: Optional[str] = None,
                     number: Optional[str] = None,
                     frequency_cutoff: float = 1.0,
                     consistency_cutoff: Optional[float] = None,
                     pri_cutoff: Optional[float] = None,
                     use_outcome_column: bool = True) -> TruthTableData:
    df = pd.read_csv(path)
    condition_cols, outcome_col, number_col, raw_col, pri_col = infer_columns(df, outcome=outcome, number=number)

    # Basic type cleanup.
    for c in condition_cols:
        df[c] = pd.to_numeric(df[c], errors="raise").astype(int)
    if number_col is not None:
        df[number_col] = pd.to_numeric(df[number_col], errors="coerce").fillna(0)
    if outcome_col is not None:
        df[outcome_col] = pd.to_numeric(df[outcome_col], errors="coerce").fillna(0).astype(int)
    if raw_col is not None:
        df[raw_col] = pd.to_numeric(df[raw_col], errors="coerce")
    if pri_col is not None:
        df[pri_col] = pd.to_numeric(df[pri_col], errors="coerce")

    m = len(condition_cols)
    universe: Set[Minterm] = set(itertools.product([0, 1], repeat=m))

    observed_rows: Set[Minterm] = set()
    P: Set[Minterm] = set()
    N: Set[Minterm] = set()

    for _, row in df.iterrows():
        x = row_to_minterm(row, condition_cols)
        freq = float(row[number_col]) if number_col is not None else 1.0
        observed = freq >= frequency_cutoff
        if not observed:
            continue
        observed_rows.add(x)

        if use_outcome_column and outcome_col is not None:
            y = int(row[outcome_col])
            if y == 1:
                P.add(x)
            else:
                N.add(x)
        else:
            raw_ok = True if consistency_cutoff is None or raw_col is None else float(row[raw_col]) >= consistency_cutoff
            pri_ok = True if pri_cutoff is None or pri_col is None else float(row[pri_col]) >= pri_cutoff
            if raw_ok and pri_ok:
                P.add(x)
            else:
                N.add(x)

    R = universe - P - N
    return TruthTableData(df=df, condition_cols=condition_cols, outcome_col=outcome_col,
                          number_col=number_col, raw_col=raw_col, pri_col=pri_col,
                          P=P, N=N, R=R, universe=universe)


# ---------------------------------------------------------------------------
# Boolean minimization utilities
# ---------------------------------------------------------------------------

def term_covers_minterm(t: Term, x: Minterm) -> bool:
    return all(tv is None or tv == xv for tv, xv in zip(t, x))


def gamma(t: Term, universe: Iterable[Minterm]) -> Set[Minterm]:
    return {x for x in universe if term_covers_minterm(t, x)}


def gamma_cover(cover: Iterable[Term], universe: Iterable[Minterm]) -> Set[Minterm]:
    out: Set[Minterm] = set()
    for t in cover:
        out |= gamma(t, universe)
    return out


def combine_terms(a: Term, b: Term) -> Optional[Term]:
    """Combine two terms if they differ in exactly one specified bit and have the same don't-care positions."""
    diff = 0
    out: List[Optional[int]] = []
    for av, bv in zip(a, b):
        if av is None or bv is None:
            if av is None and bv is None:
                out.append(None)
            else:
                return None
        elif av == bv:
            out.append(av)
        else:
            diff += 1
            out.append(None)
            if diff > 1:
                return None
    return tuple(out) if diff == 1 else None


def prime_implicants(on_set: Set[Minterm], dc_set: Set[Minterm], universe: Set[Minterm]) -> Set[Term]:
    """Return prime implicants for ON-set with DC-set using Quine-McCluskey."""
    allowed = set(on_set) | set(dc_set)
    current: Set[Term] = {tuple(x) for x in allowed}
    primes: Set[Term] = set()

    while current:
        used: Set[Term] = set()
        next_terms: Set[Term] = set()
        current_list = sorted(current, key=term_key)
        for i in range(len(current_list)):
            for j in range(i + 1, len(current_list)):
                comb = combine_terms(current_list[i], current_list[j])
                if comb is None:
                    continue
                # Safety check: the combined implicant must not cover negative rows.
                if gamma(comb, universe).issubset(allowed):
                    used.add(current_list[i])
                    used.add(current_list[j])
                    next_terms.add(comb)
        for t in current:
            if t not in used and (gamma(t, universe) & on_set):
                primes.add(t)
        if next_terms == current:
            break
        current = next_terms

    # Remove duplicate/non-prime terms that are strictly subsumed by a larger valid implicant in primes.
    # A term is non-prime if there is another term with a strict superset coverage.
    prime_list = list(primes)
    final: Set[Term] = set(prime_list)
    cov_cache = {t: gamma(t, universe) for t in prime_list}
    for t in prime_list:
        for u in prime_list:
            if t == u:
                continue
            if cov_cache[t] < cov_cache[u]:
                final.discard(t)
                break
    return final


def enumerate_irredundant_covers(pis: Set[Term], on_set: Set[Minterm], universe: Set[Minterm],
                                 max_covers: int = 100000) -> List[Cover]:
    """Enumerate all irredundant covers of ON-set by prime implicants.

    A cover is irredundant if every term covers at least one ON-minterm not
    covered by the other terms in the same cover.
    """
    if not on_set:
        return [tuple()]

    pi_list = sorted(pis, key=term_key)
    pi_cov = [gamma(t, universe) & on_set for t in pi_list]
    # Remove PIs that cover no ON minterm.
    pairs = [(t, c) for t, c in zip(pi_list, pi_cov) if c]
    pi_list = [p[0] for p in pairs]
    pi_cov = [p[1] for p in pairs]

    coverers: Dict[Minterm, List[int]] = {x: [] for x in on_set}
    for i, cov in enumerate(pi_cov):
        for x in cov:
            coverers[x].append(i)
    for x, inds in coverers.items():
        if not inds:
            raise ValueError(f"ON minterm {bitstr(x)} is not covered by any prime implicant.")

    results: Set[FrozenSet[int]] = set()
    visited: Set[FrozenSet[int]] = set()

    def is_irredundant(sel: FrozenSet[int]) -> bool:
        for i in sel:
            union_without: Set[Minterm] = set()
            for j in sel:
                if j != i:
                    union_without |= pi_cov[j]
            if union_without >= on_set:
                return False
        return True

    def rec(selected: FrozenSet[int], covered: FrozenSet[Minterm]) -> None:
        if len(results) >= max_covers:
            raise RuntimeError("Cover search limit reached. No partial results reported.")
        if selected in visited:
            return
        visited.add(selected)

        if set(covered) >= on_set:
            if is_irredundant(selected):
                results.add(selected)
            return

        uncovered = list(on_set - set(covered))
        # Choose the hardest uncovered minterm first.
        x = min(uncovered, key=lambda z: len(coverers[z]))
        for i in coverers[x]:
            new_selected = frozenset(set(selected) | {i})
            new_covered = frozenset(set(covered) | pi_cov[i])
            rec(new_selected, new_covered)

    rec(frozenset(), frozenset())

    covers: List[Cover] = []
    for sel in results:
        terms = tuple(sorted((pi_list[i] for i in sel), key=term_key))
        covers.append(terms)
    covers = sorted(covers, key=lambda cov: (len(cov), sum(sum(v is not None for v in t) for t in cov), cover_to_expr(cov, [f"X{i}" for i in range(len(next(iter(on_set))))])))
    return covers


def minimize_all(on_set: Set[Minterm], dc_set: Set[Minterm], universe: Set[Minterm],
                 max_covers: int = 100000) -> List[Cover]:
    pis = prime_implicants(on_set, dc_set, universe)
    return enumerate_irredundant_covers(pis, on_set, universe, max_covers=max_covers)


def minimize_tied_covers(on_set: Set[Minterm], dc_set: Set[Minterm], universe: Set[Minterm],
                         max_covers: int = 100000) -> List[Cover]:
    """Enumerate fsQCA/QM tied covers for the same prime-implicant chart.

    This function is the main generator used by the visual tool.  It starts
    from the same Boolean-minimization problem as standard fsQCA: `on_set` is
    the positive truth-table rows to be covered and `dc_set` is the set of
    logical remainders allowed as don't-cares.  It then enumerates all
    irredundant prime-implicant-chart covers and keeps the covers tied under
    the tied prime-implicant chart criterion used here: the
    minimum number of terms required after essential reductions. Total literal
    count is not used to collapse ties because fsQCA may still present those
    prime implicants as tied choices.

    Important: tied parsimonious-cover alternatives are interchangeable only in the
    PI-chart sense: they cover the target positive rows under the same
    minimization problem. They are not necessarily logically equivalent over
    the full 2^k Boolean space. Therefore their full coverage region
    B_j=Gamma(S_j) may differ, which is precisely what the audit reports.
    """
    covers = minimize_all(on_set, dc_set, universe, max_covers=max_covers)
    if not covers:
        return []
    def n_terms(c: Cover) -> int:
        return len(c)
    def n_literals(c: Cover) -> int:
        return sum(sum(v is not None for v in t) for t in c)
    min_terms = min(n_terms(c) for c in covers)
    covers = [c for c in covers if n_terms(c) == min_terms]
    # Do not filter by total literal count. The fsQCA prime-implicant chart can
    # present several tied PI choices after essential reductions even when the
    # resulting expressions differ in literal count. Filtering by literals would
    # incorrectly collapse the tied set to a single expression in such cases.
    # All retained covers must cover exactly the same ON rows in the PI chart.
    covers = [c for c in covers if on_set <= (gamma_cover(c, universe) & (set(on_set) | set(dc_set)))]
    return sorted(covers, key=lambda c: (len(c), sum(sum(v is not None for v in t) for t in c),
                                        ";".join(term_to_pattern(t) for t in c)))


# ---------------------------------------------------------------------------
# Directional reachability and remainder classification
# ---------------------------------------------------------------------------

def parse_directions(s: Optional[str], m: int) -> List[Optional[int]]:
    if s is None or str(s).strip() == "":
        return [1] * m
    raw_parts = re.split(r"[,+;\s]+", s.strip())
    parts = [p for p in raw_parts if p != ""]
    if len(parts) != m:
        raise ValueError(f"Direction vector length {len(parts)} does not match number of conditions {m}.")
    out: List[Optional[int]] = []
    for p in parts:
        pp = p.strip().lower()
        if pp in {"1", "+", "pos", "positive"}:
            out.append(1)
        elif pp in {"0", "-", "neg", "negative"}:
            out.append(0)
        elif pp in {".", "*", "?", "na", "none", "null", "o", "circle", "circ", "dc", "dontcare", "don'tcare"}:
            out.append(None)
        else:
            raise ValueError(f"Cannot parse direction entry: {p}")
    return out


def direction_str(d: Sequence[Optional[int]]) -> str:
    return "".join("◦" if x is None else str(x) for x in d)


def reachable(x: Minterm, y: Minterm, d: Sequence[Optional[int]]) -> bool:
    """Return True if y can be reached from x under directional expectations d."""
    for xv, yv, dv in zip(x, y, d):
        if xv == yv:
            continue
        if dv is None:
            return False
        if yv != dv:
            return False
    return True


def up_closure(A: Iterable[Minterm], universe: Iterable[Minterm], d: Sequence[Optional[int]]) -> Set[Minterm]:
    Aset = set(A)
    return {y for y in universe if any(reachable(x, y, d) for x in Aset)}


def down_closure(A: Iterable[Minterm], universe: Iterable[Minterm], d: Sequence[Optional[int]]) -> Set[Minterm]:
    Aset = set(A)
    return {x for x in universe if any(reachable(x, y, d) for y in Aset)}


@dataclass
class PairResult:
    complex_id: int
    parsimonious_id: int
    intermediate_id: int
    complex_expr: str
    parsimonious_expr: str
    intermediate_expr: str
    intermediate_cover: Cover
    BS: Set[Minterm]
    UT: Set[Minterm]
    used_remainders: Set[Minterm]
    UMS: Set[Minterm]
    UMR: Set[Minterm]
    GA: Set[Minterm]
    GB: Set[Minterm]


def compute_E(C: Cover, S: Cover, P: Set[Minterm], R: Set[Minterm], universe: Set[Minterm], d: Sequence[Optional[int]]) -> Set[Minterm]:
    E: Set[Minterm] = set()
    cov_cache: Dict[Term, Set[Minterm]] = {}

    def cov(t: Term) -> Set[Minterm]:
        if t not in cov_cache:
            cov_cache[t] = gamma(t, universe)
        return cov_cache[t]

    for c in C:
        cov_c = cov(c)
        up_c = up_closure(cov_c, universe, d)
        for s in S:
            cov_s = cov(s)
            if cov_c <= cov_s:
                E |= (R & cov_s & up_c)
    return E


# Backward-compatible alias for older notebooks/scripts.
compute_ET = compute_E


def cover_sort_key(cover: Cover, conditions: Optional[Sequence[str]] = None) -> Tuple[int, int, str]:
    """Stable deterministic ordering for display and export."""
    n_terms = len(cover)
    n_literals = sum(sum(v is not None for v in t) for t in cover)
    if conditions is None:
        conditions = [f"X{i}" for i in range(len(cover[0]) if cover else 0)]
    expr = cover_to_expr(cover, conditions)
    return (n_terms, n_literals, expr)


def select_standard_cover(covers: List[Cover], conditions: Sequence[str]) -> Cover:
    """Select one deterministic cover from a list.

    This helper is retained for possible downstream reporting tasks. The main
    audit does not collapse tied cover alternatives into a single standard
    cover; it reports each parsimonious-cover alternative and its own boundary B_j.
    """
    if not covers:
        return tuple()
    return sorted(covers, key=lambda c: cover_sort_key(c, conditions))[0]


def equivalent_covers_for_region(region: Set[Minterm],
                                  universe: Set[Minterm],
                                  max_covers: int = 100000) -> List[Cover]:
    """Enumerate simplified expressions whose coverage is exactly `region`.

    This helper is used only to simplify a computed intermediate generation
    region P ∪ E_ij. Returned expressions are logically equivalent over the full
    Boolean space because they cover exactly the same P ∪ E_ij region. This is distinct
    from cover-pair alternatives, whose admitted-remainder sets E_ij may differ.
    """
    covers = minimize_all(region, set(), universe, max_covers=max_covers)
    exact = [c for c in covers if gamma_cover(c, universe) == set(region)]
    return exact


def analyze_all(data: TruthTableData,
                directions: Sequence[Optional[int]],
                max_covers: int = 100000) -> Tuple[List[Cover], List[Cover], List[PairResult], Set[Minterm]]:
    P, N, R, U = data.P, data.N, data.R, data.universe
    conditions = data.condition_cols

    # Complex expressions follow the standard complex minimization problem:
    # cover P without using logical remainders as don't-cares.  Multiple outputs
    # are kept only when they are tied in the prime-implicant chart.
    complex_covers = minimize_tied_covers(P, set(), U, max_covers=max_covers)

    # Parsimonious expressions follow the standard fsQCA parsimonious
    # minimization problem: cover P while allowing R as don't-care rows.  The
    # key correction is here: do NOT filter by exact full-space Gamma(S).
    # fsQCA's tied parsimonious covers are alternatives in the PI-chart
    # sense: each covers the target positive rows, but their full Boolean
    # span B_j=Gamma(S_j) may differ. The audit keeps this variation visible.
    pars_covers = minimize_tied_covers(P, R, U, max_covers=max_covers)

    pair_results: List[PairResult] = []
    inter_expr_to_id: Dict[str, int] = {}
    for ci, C in enumerate(complex_covers, start=1):
        C_expr = cover_to_expr(C, conditions)
        for si, S in enumerate(pars_covers, start=1):
            S_expr = cover_to_expr(S, conditions)
            BS = gamma_cover(S, U)
            Eij = compute_E(C, S, P, R, U, directions)
            UT = set(P) | Eij
            used_remainders = Eij
            UMS = set(P) | (R & BS & up_closure(P, U, directions))
            UMR = set(P) | (R & up_closure(P, U, directions))
            GA = UMS - UT
            GB = UMR - UMS
            # Intermediate expression: minimize U_T exactly. Multiple returned
            # expressions are equivalent because they cover the same U_T.
            inter_covers = equivalent_covers_for_region(UT, U, max_covers=max_covers)
            for I_cover in inter_covers:
                I_expr = cover_to_expr(I_cover, conditions)
                if I_expr not in inter_expr_to_id:
                    inter_expr_to_id[I_expr] = len(inter_expr_to_id) + 1
                pair_results.append(PairResult(
                    complex_id=ci,
                    parsimonious_id=si,
                    intermediate_id=inter_expr_to_id[I_expr],
                    complex_expr=C_expr,
                    parsimonious_expr=S_expr,
                    intermediate_expr=I_expr,
                    intermediate_cover=I_cover,
                    BS=BS,
                    UT=UT,
                    used_remainders=used_remainders,
                    UMS=UMS,
                    UMR=UMR,
                    GA=GA,
                    GB=GB,
                ))

    conflicts = data.P & down_closure(data.N, data.universe, directions)
    return complex_covers, pars_covers, pair_results, conflicts


# ---------------------------------------------------------------------------
# Reporting
# ---------------------------------------------------------------------------

def minterm_list_str(xs: Iterable[Minterm], conditions: Sequence[str], max_items: Optional[int] = None) -> str:
    rows = sorted(xs, key=bitstr)
    if max_items is not None and len(rows) > max_items:
        shown = rows[:max_items]
        return "; ".join(minterm_to_config(x, conditions) for x in shown) + f"; ... ({len(rows)} total)"
    return "; ".join(minterm_to_config(x, conditions) for x in rows)


def pi_chart_dataframe(data: TruthTableData,
                       on_set: Set[Minterm],
                       dc_set: Set[Minterm],
                       minimization: str) -> pd.DataFrame:
    """Return the prime-implicant chart used by one minimization problem.

    The complex chart uses ``on_set=P`` and ``dc_set=empty set``.  The
    parsimonious chart uses ``on_set=P`` and ``dc_set=R``.  The target columns
    are the positive rows to be covered.  This table makes the PI-chart source
    of both C_i and S_j alternatives explicit in the exported report.
    """
    conditions = data.condition_cols
    U = data.universe
    pis = sorted(prime_implicants(on_set, dc_set, U), key=term_key)
    target_rows = sorted(on_set, key=bitstr)
    rows = []
    for pi_id, pi in enumerate(pis, start=1):
        cov = gamma(pi, U)
        row = {
            "minimization": minimization,
            "pi_id": pi_id,
            "prime_implicant": term_to_expr(pi, conditions),
            "term_pattern": term_to_pattern(pi),
            "n_literals": sum(v is not None for v in pi),
            "full_coverage_size": len(cov),
            "target_positive_rows_covered": len(cov & set(on_set)),
            "logical_remainders_covered": len(cov & data.R),
            "observed_negative_rows_covered": len(cov & data.N),
        }
        for target in target_rows:
            col = minterm_to_config(target, conditions)
            row[col] = 1 if target in cov else 0
        rows.append(row)
    return pd.DataFrame(rows)


def selected_dependence(admitted, frequencies, k):
    """Conditional mean loss of admissions, excluding the selected record."""
    if k < 1:
        raise ValueError("No records")
    lost = {row: k - int(frequencies[row]) for row in admitted}
    total = sum(lost.values())
    return lost, total, total / (k - 1) if k > 1 else "NA"


def record_frequencies(records):
    from collections import Counter
    return Counter(row for record in records for row in record.used_remainders)


def make_report(data: TruthTableData,
                complex_covers: List[Cover],
                pars_covers: List[Cover],
                pair_results: List[PairResult],
                conflicts: Set[Minterm],
                directions: Sequence[Optional[int]],
                output_path: str | Path) -> None:
    conditions = data.condition_cols
    U = data.universe

    # Summary sheet.
    unique_intermediate_exprs = sorted(set(r.intermediate_expr for r in pair_results))
    summary_rows = [
        {"Item": "Conditions", "Value": ", ".join(conditions)},
        {"Item": "Outcome column", "Value": data.outcome_col or "(not inferred)"},
        {"Item": "Number column", "Value": data.number_col or "(not inferred)"},
        {"Item": "Direction vector", "Value": direction_str(directions)},
        {"Item": "|Omega|", "Value": len(U)},
        {"Item": "|P|", "Value": len(data.P)},
        {"Item": "|N|", "Value": len(data.N)},
        {"Item": "|R|", "Value": len(data.R)},
        {"Item": "# complex covers", "Value": len(complex_covers)},
        {"Item": "# parsimonious covers", "Value": len(pars_covers)},
        {"Item": "# cover-pair records", "Value": len(pair_results)},
        {"Item": "# unique intermediate expressions", "Value": len(unique_intermediate_exprs)},
        {"Item": "direction conflicts", "Value": len(conflicts)},
        {"Item": "conflicting positive rows", "Value": minterm_list_str(conflicts, conditions)},
    ]
    summary_df = pd.DataFrame(summary_rows)

    # Truth table sheet: include observed rows and their status.
    tt_rows = []
    observed = {row_to_minterm(row, conditions): row for _, row in data.df.iterrows()}
    for x in sorted(U, key=bitstr):
        status = "P" if x in data.P else "N" if x in data.N else "R"
        base = {"bitstr": bitstr(x), "config": minterm_to_config(x, conditions), "status": status}
        if x in observed:
            row = observed[x]
            if data.number_col is not None:
                base["number"] = row[data.number_col]
            if data.outcome_col is not None:
                base["outcome"] = row[data.outcome_col]
            if data.raw_col is not None:
                base["raw_consistency"] = row[data.raw_col]
            if data.pri_col is not None:
                base["PRI_consistency"] = row[data.pri_col]
        tt_rows.append(base)
    truth_df = pd.DataFrame(tt_rows)

    complex_pi_chart_df = pi_chart_dataframe(data, data.P, set(), "complex")
    parsimonious_pi_chart_df = pi_chart_dataframe(data, data.P, data.R, "parsimonious")

    complex_df = pd.DataFrame([
        {"complex_id": i, "expression": cover_to_expr(cov, conditions), "terms_patterns": "; ".join(term_to_pattern(t) for t in cov),
         "coverage_size": len(gamma_cover(cov, U)), "covers_P": data.P <= gamma_cover(cov, U)}
        for i, cov in enumerate(complex_covers, start=1)
    ])
    pars_df = pd.DataFrame([
        {"parsimonious_id": i, "expression": cover_to_expr(cov, conditions), "terms_patterns": "; ".join(term_to_pattern(t) for t in cov),
         "boundary_size_Bj": len(gamma_cover(cov, U) & data.R),
         "same_observed_positive_rows": (gamma_cover(cov, U) & data.P) == data.P,
         "covers_P": data.P <= gamma_cover(cov, U)}
        for i, cov in enumerate(pars_covers, start=1)
    ])

    frequencies = record_frequencies(pair_results)
    inter_rows = []
    for ridx, r in enumerate(pair_results, start=1):
        _, omissions, score = selected_dependence(r.used_remainders, frequencies, len(pair_results))
        inter_rows.append({
            "record_id": ridx,
            "complex_id": r.complex_id,
            "parsimonious_id": r.parsimonious_id,
            "intermediate_id": r.intermediate_id,
            "complex_expr": r.complex_expr,
            "parsimonious_expr": r.parsimonious_expr,
            "intermediate_expr": r.intermediate_expr,
            "cover_pair": f"(C{r.complex_id}, S{r.parsimonious_id})",
            "|B_j|": len(r.BS & data.R),
            "|P∪E_ij|": len(r.UT),
            "|E_ij|": len(r.used_remainders),
            "|G^A_ij|": len(r.GA),
            "|G^B_ij|": len(r.GB),
            "admitted_remainders_Eij": minterm_list_str(r.used_remainders, conditions),
            "alternatives": len(pair_results) - 1,
            "omissions": omissions,
            "L_sel": score,
            "G^A_ij": minterm_list_str(r.GA, conditions),
            "G^B_ij": minterm_list_str(r.GB, conditions),
        })
    inter_df = pd.DataFrame(inter_rows)

    # Unique intermediate expression summary.
    unique_rows = []
    for expr in unique_intermediate_exprs:
        recs = [r for r in pair_results if r.intermediate_expr == expr]
        unique_rows.append({
            "intermediate_expr": expr,
            "n_records": len(recs),
            "complex_ids": ", ".join(map(str, sorted(set(r.complex_id for r in recs)))),
            "parsimonious_ids": ", ".join(map(str, sorted(set(r.parsimonious_id for r in recs)))),
            "P_union_Eij_sizes": ", ".join(map(str, sorted(set(len(r.UT) for r in recs)))),
            "GAij_sizes": ", ".join(map(str, sorted(set(len(r.GA) for r in recs)))),
            "GBij_sizes": ", ".join(map(str, sorted(set(len(r.GB) for r in recs)))),
        })
    unique_inter_df = pd.DataFrame(unique_rows)

    # Path stability across all intermediate records. Each path is one term in
    # an intermediate expression. This gives a path-level audit, rather than
    # only expression-level frequency.
    path_to_records: Dict[Term, Set[int]] = {}
    path_to_expr: Dict[Term, str] = {}
    total_records = len(pair_results)
    for ridx, r in enumerate(pair_results, start=1):
        for t in r.intermediate_cover:
            path_to_records.setdefault(t, set()).add(ridx)
            path_to_expr[t] = term_to_expr(t, conditions)
    path_rows = []
    for t in sorted(path_to_records, key=term_key):
        recs = sorted(path_to_records[t])
        n_records = len(recs)
        if total_records > 0 and n_records == total_records:
            stability_class = "stable_core_path"
        else:
            stability_class = "cover_sensitive_path"
        path_rows.append({
            "path_expr": path_to_expr[t],
            "term_pattern": term_to_pattern(t),
            "n_records": n_records,
            "total_records": total_records,
            "stability_ratio": (n_records / total_records) if total_records else 0,
            "stability_class": stability_class,
            "record_ids": ", ".join(map(str, recs)),
            "parsimonious_ids": ", ".join(map(str, sorted(set(pair_results[i-1].parsimonious_id for i in recs)))) if recs else "",
        })
    path_stability_df = pd.DataFrame(path_rows)

    # Minterm stability across intermediate generation regions P ∪ E_ij.
    # P rows are always included by construction; sensitivity is most important
    # for logical remainders, because those are the counterfactual configurations.
    minterm_rows = []
    for x in sorted(U, key=bitstr):
        in_records = [idx for idx, r in enumerate(pair_results, start=1) if x in r.UT]
        n_in = len(in_records)
        if x in data.P:
            row_type = "P"
        elif x in data.N:
            row_type = "N"
        else:
            row_type = "R"
        if total_records == 0:
            stability_class = "not_evaluated"
        elif n_in == total_records:
            stability_class = "stable_in_UT"
        elif n_in == 0:
            stability_class = "stable_outside_UT"
        else:
            stability_class = "sensitive_UT_membership"
        minterm_rows.append({
            "bitstr": bitstr(x),
            "config": minterm_to_config(x, conditions),
            "row_type": row_type,
            "n_in_UT": n_in,
            "n_outside_UT": max(total_records - n_in, 0),
            "total_records": total_records,
            "stability_ratio": (n_in / total_records) if total_records else 0,
            "stability_class": stability_class,
            "record_ids_in_UT": ", ".join(map(str, in_records)),
        })
    minterm_stability_df = pd.DataFrame(minterm_rows)

    # Compact minterm audit summary for reporting.
    minterm_summary_rows = []
    if not minterm_stability_df.empty:
        for row_type in ["P", "N", "R", "All"]:
            sub = minterm_stability_df if row_type == "All" else minterm_stability_df[minterm_stability_df["row_type"] == row_type]
            minterm_summary_rows.append({
                "row_type": row_type,
                "n_minterms": int(len(sub)),
                "stable_in_UT": int((sub["stability_class"] == "stable_in_UT").sum()),
                "stable_outside_UT": int((sub["stability_class"] == "stable_outside_UT").sum()),
                "sensitive_UT_membership": int((sub["stability_class"] == "sensitive_UT_membership").sum()),
            })
    minterm_summary_df = pd.DataFrame(minterm_summary_rows)

    # Direction check details.
    dir_rows = []
    for p in sorted(data.P, key=bitstr):
        reachable_neg = [n for n in sorted(data.N, key=bitstr) if reachable(p, n, directions)]
        dir_rows.append({
            "positive_bitstr": bitstr(p),
            "positive_config": minterm_to_config(p, conditions),
            "conflict": bool(reachable_neg),
            "reachable_negative_rows": minterm_list_str(reachable_neg, conditions),
        })
    direction_df = pd.DataFrame(dir_rows)

    # Remainder status by record.
    status_rows = []
    for ridx, r in enumerate(pair_results, start=1):
        for x in sorted(data.R, key=bitstr):
            if x in r.used_remainders:
                status = "admitted"
            elif x in r.GA:
                status = "GA"
            elif x in r.GB:
                status = "GB"
            elif x in up_closure(data.P, U, directions):
                status = "reachable_other"
            else:
                status = "not_reachable"
            status_rows.append({
                "record_id": ridx,
                "complex_id": r.complex_id,
                "parsimonious_id": r.parsimonious_id,
                "intermediate_id": r.intermediate_id,
                "cover_pair": f"(C{r.complex_id}, S{r.parsimonious_id})",
                "complex_expr": r.complex_expr,
                "parsimonious_expr": r.parsimonious_expr,
                "remainder_bitstr": bitstr(x),
                "remainder_config": minterm_to_config(x, conditions),
                "status": status,
            })
    status_df = pd.DataFrame(status_rows)

    # Stability summary per remainder across all records.
    stability_rows = []
    for x in sorted(data.R, key=bitstr):
        statuses = []
        for r in pair_results:
            if x in r.used_remainders:
                statuses.append("admitted")
            elif x in r.GA:
                statuses.append("GA")
            elif x in r.GB:
                statuses.append("GB")
            elif x in up_closure(data.P, U, directions):
                statuses.append("reachable_other")
            else:
                statuses.append("not_reachable")
        n = len(statuses)
        counts = {k: statuses.count(k) for k in ["admitted", "GA", "GB", "reachable_other", "not_reachable"]}
        if counts["admitted"] == n:
            stable_class = "stable_admitted"
        elif counts["GA"] == n:
            stable_class = "stable_GA"
        elif counts["GB"] == n:
            stable_class = "stable_GB"
        elif len([k for k, v in counts.items() if v > 0]) == 1:
            stable_class = "stable_" + [k for k, v in counts.items() if v > 0][0]
        else:
            stable_class = "variable"
        stability_rows.append({
            "remainder_bitstr": bitstr(x),
            "remainder_config": minterm_to_config(x, conditions),
            "stable_class": stable_class,
            "n_records": n,
            **{f"n_{k}": v for k, v in counts.items()},
        })
    stability_df = pd.DataFrame(stability_rows)

    # Expression-level frequency is retained as a compact overview.
    expr_freq_df = pd.DataFrame([
        {"intermediate_expr": expr, "n_records": sum(1 for r in pair_results if r.intermediate_expr == expr)}
        for expr in unique_intermediate_exprs
    ])

    notes_df = pd.DataFrame([
        {"Note": "Covers", "Text": "The tool enumerates tied complex-cover and parsimonious-cover alternatives under the same Boolean minimization problems as fsQCA. Cover-pair records (C_i,S_j) may induce different admitted-remainder sets E_ij."},
        {"Note": "GA", "Text": "GA = UMS \\ UT: reachable remainders inside the selected parsimonious boundary but not used by standard term-level anchoring."},
        {"Note": "GB", "Text": "GB = UMR \\ UMS: reachable remainders outside the selected parsimonious boundary. It is a secondary boundary-sensitivity check."},
        {"Note": "Directions", "Text": "A direction entry of ◦ means that movement along that condition is not used to justify directional reachability."},
    ])

    output_path = Path(output_path)
    with pd.ExcelWriter(output_path, engine="openpyxl") as writer:
        summary_df.to_excel(writer, sheet_name="Summary", index=False)
        truth_df.to_excel(writer, sheet_name="Truth_Table", index=False)
        complex_pi_chart_df.to_excel(writer, sheet_name="Complex_PI_Chart", index=False)
        parsimonious_pi_chart_df.to_excel(writer, sheet_name="Parsimonious_PI_Chart", index=False)
        complex_df.to_excel(writer, sheet_name="Complex_Covers", index=False)
        pars_df.to_excel(writer, sheet_name="Parsimonious_Covers", index=False)
        inter_df.to_excel(writer, sheet_name="Intermediate_All", index=False)
        unique_inter_df.to_excel(writer, sheet_name="Unique_Intermediates", index=False)
        direction_df.to_excel(writer, sheet_name="Direction_Check", index=False)
        status_df.to_excel(writer, sheet_name="Remainder_Status", index=False)
        stability_df.to_excel(writer, sheet_name="Stability_Summary", index=False)
        expr_freq_df.to_excel(writer, sheet_name="Expression_Frequency", index=False)
        path_stability_df.to_excel(writer, sheet_name="Path_Stability", index=False)
        minterm_stability_df.to_excel(writer, sheet_name="Minterm_Stability", index=False)
        minterm_summary_df.to_excel(writer, sheet_name="Minterm_Stability_Summary", index=False)
        notes_df.to_excel(writer, sheet_name="Notes", index=False)

    # Light formatting.
    try:
        from openpyxl import load_workbook
        wb = load_workbook(output_path)
        for ws in wb.worksheets:
            ws.freeze_panes = "A2"
            for col in ws.columns:
                max_len = 0
                col_letter = col[0].column_letter
                for cell in col[:200]:
                    val = "" if cell.value is None else str(cell.value)
                    max_len = max(max_len, len(val))
                ws.column_dimensions[col_letter].width = min(max(max_len + 2, 10), 80)
        wb.save(output_path)
    except Exception:
        pass



