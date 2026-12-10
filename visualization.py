"""Visualization helpers for the fsQCA logical-remainder transparency app.

This version adds publication-oriented Plotly styling and export helpers:
- all text is rendered in pure black;
- font sizes are enlarged for paper figures;
- figures can be exported as PDF/SVG/PNG via Kaleido.
"""
from __future__ import annotations

from collections import defaultdict
from pathlib import Path
from typing import Dict, Iterable, List, Literal, Optional, Sequence, Set, Tuple

import networkx as nx
import pandas as pd
import plotly.graph_objects as go

from core import (
    Minterm,
    bitstr,
    minterm_to_config,
    reachable,
    term_to_expr,
    gamma,
    up_closure,
)

STATUS_COLOR = {
    "P": "#2ca02c",
    "N": "#d62728",
    "admitted": "#1f77b4",
    "used": "#1f77b4",  # backward compatibility
    "GA": "#ff7f0e",
    "GB": "#9467bd",
    "reachable_other": "#8c564b",
    "R": "#c7c7c7",
    "not_reachable": "#e0e0e0",
}

PAPER_FONT_FAMILY = "Times New Roman, Arial, sans-serif"
PAPER_TEXT_COLOR = "black"
PAPER_GRID_COLOR = "rgba(0,0,0,0.12)"


def apply_paper_style(
    fig: go.Figure,
    base_font_size: int = 18,
    title_size: int | None = None,
    height: int | None = None,
    width: int | None = None,
    show_grid: bool = True,
) -> go.Figure:
    """Apply a journal-paper style to a Plotly figure.

    The style intentionally changes only presentation, not data. It sets all
    figure text to pure black, increases font sizes, uses a white background,
    and makes axes/legends suitable for export to PDF.
    """
    title_size = title_size or base_font_size + 4

    fig.update_layout(
        font=dict(
            family=PAPER_FONT_FAMILY,
            size=base_font_size,
            color=PAPER_TEXT_COLOR,
        ),
        title=dict(
            font=dict(
                family=PAPER_FONT_FAMILY,
                size=title_size,
                color=PAPER_TEXT_COLOR,
            )
        ),
        legend=dict(
            font=dict(
                family=PAPER_FONT_FAMILY,
                size=base_font_size,
                color=PAPER_TEXT_COLOR,
            ),
            title=dict(
                font=dict(
                    family=PAPER_FONT_FAMILY,
                    size=base_font_size,
                    color=PAPER_TEXT_COLOR,
                )
            ),
        ),
        paper_bgcolor="white",
        plot_bgcolor="white",
    )

    if height is not None:
        fig.update_layout(height=height)
    if width is not None:
        fig.update_layout(width=width)

    axis_common = dict(
        title_font=dict(
            family=PAPER_FONT_FAMILY,
            size=base_font_size,
            color=PAPER_TEXT_COLOR,
        ),
        tickfont=dict(
            family=PAPER_FONT_FAMILY,
            size=max(base_font_size - 2, 10),
            color=PAPER_TEXT_COLOR,
        ),
        linecolor="black",
        tickcolor="black",
        gridcolor=PAPER_GRID_COLOR if show_grid else "rgba(0,0,0,0)",
        zerolinecolor="black",
    )
    fig.update_xaxes(**axis_common)
    fig.update_yaxes(**axis_common)

    # Ensure trace-level text labels are also black and large.
    fig.update_traces(
        textfont=dict(
            family=PAPER_FONT_FAMILY,
            size=max(base_font_size - 2, 10),
            color=PAPER_TEXT_COLOR,
        ),
        selector=dict(type="scatter"),
    )

    # Heatmap colorbar fonts are not inherited reliably from layout.
    for trace in fig.data:
        if isinstance(trace, go.Heatmap):
            trace.colorbar = trace.colorbar or go.heatmap.ColorBar()
            trace.colorbar.tickfont = dict(
                family=PAPER_FONT_FAMILY,
                size=max(base_font_size - 2, 10),
                color=PAPER_TEXT_COLOR,
            )
            trace.colorbar.title = trace.colorbar.title or go.heatmap.colorbar.Title()
            trace.colorbar.title.font = dict(
                family=PAPER_FONT_FAMILY,
                size=base_font_size,
                color=PAPER_TEXT_COLOR,
            )

    return fig


def figure_to_image_bytes(
    fig: go.Figure,
    fmt: Literal["pdf", "svg", "png"] = "pdf",
    width: int = 1400,
    height: int = 900,
    scale: int = 2,
) -> bytes:
    """Return exported figure bytes for Streamlit download buttons.

    Requires the `kaleido` package:
        pip install -U kaleido
    """
    return fig.to_image(format=fmt, width=width, height=height, scale=scale)


def write_figure_image(
    fig: go.Figure,
    path: str | Path,
    width: int = 1400,
    height: int = 900,
    scale: int = 2,
) -> None:
    """Write a Plotly figure to PDF/SVG/PNG based on the file suffix.

    Example:
        write_figure_image(fig, "figure4_path_stability.pdf")
    """
    path = Path(path)
    fmt = path.suffix.lower().lstrip(".")
    if fmt not in {"pdf", "svg", "png"}:
        raise ValueError("Output path must end with .pdf, .svg, or .png")
    fig.write_image(str(path), format=fmt, width=width, height=height, scale=scale)


def directional_hasse_graph(universe: Iterable[Minterm], directions: Sequence[Optional[int]]) -> nx.DiGraph:
    """Build the directed Hasse graph induced by directional expectations."""
    U = sorted(set(universe), key=bitstr)
    m = len(directions)
    G = nx.DiGraph()
    for x in U:
        G.add_node(x)
    for x in U:
        for j in range(m):
            dj = directions[j]
            if dj is None or x[j] == dj:
                continue
            y = list(x)
            y[j] = dj
            y = tuple(y)
            if y in G:
                G.add_edge(x, y, condition_index=j)
    return G


def layered_positions(nodes: Iterable[Minterm]) -> Dict[Minterm, Tuple[float, float]]:
    """Layer nodes by number of 1s and spread them horizontally."""
    layers: Dict[int, List[Minterm]] = defaultdict(list)
    for n in sorted(nodes, key=bitstr):
        layers[sum(n)].append(n)
    pos: Dict[Minterm, Tuple[float, float]] = {}
    max_width = max((len(v) for v in layers.values()), default=1)
    for layer, ns in layers.items():
        count = len(ns)
        for i, n in enumerate(ns):
            x = (i - (count - 1) / 2.0) * (max_width / max(count, 1))
            pos[n] = (x, layer)
    return pos


def status_for_node(
    x: Minterm,
    P: Set[Minterm],
    N: Set[Minterm],
    used: Set[Minterm],
    GA: Set[Minterm],
    GB: Set[Minterm],
    reachable_other: Set[Minterm] | None = None,
) -> str:
    if x in P:
        return "P"
    if x in N:
        return "N"
    if x in used:
        return "admitted"
    if x in GA:
        return "GA"
    if x in GB:
        return "GB"
    if reachable_other is not None and x in reachable_other:
        return "reachable_other"
    return "R"


def graph_figure(
    G: nx.DiGraph,
    conditions: Sequence[str],
    P: Set[Minterm],
    N: Set[Minterm],
    used: Set[Minterm] | None = None,
    GA: Set[Minterm] | None = None,
    GB: Set[Minterm] | None = None,
    reachable_other: Set[Minterm] | None = None,
    title: str = "Directional Hasse graph",
    paper_style: bool = True,
    base_font_size: int = 18,
) -> go.Figure:
    used = set() if used is None else used
    GA = set() if GA is None else GA
    GB = set() if GB is None else GB
    pos = layered_positions(G.nodes)

    edge_x: List[float] = []
    edge_y: List[float] = []
    for a, b in G.edges:
        x0, y0 = pos[a]
        x1, y1 = pos[b]
        edge_x += [x0, x1, None]
        edge_y += [y0, y1, None]

    edge_trace = go.Scatter(
        x=edge_x,
        y=edge_y,
        mode="lines",
        line=dict(width=0.9, color="#9e9e9e"),
        hoverinfo="none",
        showlegend=False,
    )

    groups: Dict[str, List[Minterm]] = defaultdict(list)
    for x in G.nodes:
        st = status_for_node(x, P, N, used, GA, GB, reachable_other)
        groups[st].append(x)

    traces = [edge_trace]
    label_map = {
        "P": "P positive rows",
        "N": "N negative rows",
        "admitted": "admitted remainders",
        "used": "admitted remainders",
        "GA": "GA",
        "GB": "GB",
        "reachable_other": "reachable other",
        "R": "other remainders",
    }
    for st in ["P", "N", "used", "GA", "GB", "reachable_other", "R"]:
        nodes = groups.get(st, [])
        if not nodes:
            continue
        traces.append(go.Scatter(
            x=[pos[n][0] for n in nodes],
            y=[pos[n][1] for n in nodes],
            mode="markers+text" if len(nodes) <= 25 else "markers",
            text=[bitstr(n) for n in nodes],
            textposition="top center",
            textfont=dict(
                family=PAPER_FONT_FAMILY,
                size=max(base_font_size - 2, 10),
                color=PAPER_TEXT_COLOR,
            ),
            marker=dict(
                size=13,
                color=STATUS_COLOR.get(st, "#999999"),
                line=dict(width=0.8, color="black"),
            ),
            name=label_map.get(st, st),
            customdata=[minterm_to_config(n, conditions) for n in nodes],
            hovertemplate="%{text}<br>%{customdata}<extra></extra>",
        ))

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=title,
        plot_bgcolor="white",
        paper_bgcolor="white",
        height=650,
        margin=dict(l=20, r=20, t=70, b=70),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(
            showgrid=False,
            zeroline=False,
            showticklabels=False,
            title="number of present conditions",
        ),
        legend=dict(orientation="h", y=-0.10),
    )
    if paper_style:
        fig = apply_paper_style(fig, base_font_size=base_font_size, show_grid=False)
    return fig


def conflict_path_figure(
    universe: Iterable[Minterm],
    directions: Sequence[Optional[int]],
    p: Minterm,
    n: Minterm,
    conditions: Sequence[str],
) -> go.Figure:
    G = directional_hasse_graph(universe, directions)
    try:
        path = nx.shortest_path(G, p, n)
    except nx.NetworkXNoPath:
        path = [p, n]
    sub_nodes = set(path)
    sub_edges = list(zip(path[:-1], path[1:]))
    SG = nx.DiGraph()
    SG.add_nodes_from(sub_nodes)
    SG.add_edges_from(sub_edges)
    return graph_figure(
        SG,
        conditions,
        {p},
        {n},
        title=f"Directional conflict path: {minterm_to_config(p, conditions)} → {minterm_to_config(n, conditions)}",
    )


def term_pair_subgraph(
    universe: Iterable[Minterm],
    directions: Sequence[Optional[int]],
    term_c,
    term_s,
    conditions: Sequence[str],
    P: Set[Minterm],
    N: Set[Minterm],
    used: Set[Minterm],
    GA: Set[Minterm],
    GB: Set[Minterm],
) -> go.Figure:
    U = set(universe)
    nodes = gamma(term_s, U)
    base_graph = directional_hasse_graph(nodes, directions)
    anchor = gamma(term_c, U)
    # Treat anchor positives as P for the local graph display.
    return graph_figure(
        base_graph,
        conditions,
        P | anchor,
        N,
        used & nodes,
        GA & nodes,
        GB & nodes,
        title=f"Term-pair local graph: {term_to_expr(term_c, conditions)} within {term_to_expr(term_s, conditions)}",
    )


def remainder_status_heatmap(
    status_df: pd.DataFrame,
    title: str = "Remainder status across cover-pair records",
    language: str = "en",
    paper_style: bool = True,
    base_font_size: int = 18,
) -> go.Figure:
    """Create a heatmap of logical-remainder status profiles.

    The heatmap now uses the paper's cover-pair notation.  Each column is a
    record with an explicit ``(C_i,S_j)`` label, and the hover text reports the
    corresponding complex and parsimonious expressions.  Status labels are
    rendered as admitted, G^A_ij, and G^B_ij rather than the older used/GA/GB
    labels.
    """
    if status_df.empty:
        return go.Figure()

    df = status_df.copy()
    required = {"record_id", "remainder_config", "status"}
    if not required <= set(df.columns):
        return go.Figure()

    # Normalize older reports if needed.
    df["status"] = df["status"].replace({"used": "admitted"})

    pivot = df.pivot_table(
        index="remainder_config",
        columns="record_id",
        values="status",
        aggfunc="first",
    )

    audit_statuses = {"admitted", "GA", "GB"}
    keep_rows = pivot.apply(lambda row: any(str(v) in audit_statuses for v in row), axis=1)
    pivot = pivot.loc[keep_rows]
    if pivot.empty:
        return go.Figure()

    # Metadata for x-axis labels and hover text.
    meta_cols = [c for c in ["record_id", "complex_id", "parsimonious_id", "cover_pair", "complex_expr", "parsimonious_expr"] if c in df.columns]
    meta = df[meta_cols].drop_duplicates("record_id").set_index("record_id") if meta_cols else pd.DataFrame()

    record_ids = list(pivot.columns)
    x_ticktext = []
    x_custom_labels = []
    for rid in record_ids:
        if not meta.empty and rid in meta.index:
            row = meta.loc[rid]
            ci = row.get("complex_id", "?")
            sj = row.get("parsimonious_id", "?")
            label = f"{rid}<br>(C{ci}, S{sj})"
            long_label = f"record {rid}; C{ci}, S{sj}"
        else:
            label = str(rid)
            long_label = f"record {rid}"
        x_ticktext.append(label)
        x_custom_labels.append(long_label)

    code = {"GB": 0, "GA": 1, "admitted": 2, "used": 2}
    z = pivot.apply(lambda col: col.map(lambda v: code.get(str(v), None))).values

    # Cell-level hover strings explicitly identify the ij status.
    hover_rows = []
    for rem, row in pivot.iterrows():
        hrow = []
        for rid, status in row.items():
            status_str = str(status)
            if not meta.empty and rid in meta.index:
                mrow = meta.loc[rid]
                ci = mrow.get("complex_id", "?")
                sj = mrow.get("parsimonious_id", "?")
                cexpr = mrow.get("complex_expr", "")
                sexpr = mrow.get("parsimonious_expr", "")
                if status_str == "admitted" or status_str == "used":
                    disp = f"Admitted in E_{{{ci}{sj}}}"
                elif status_str == "GA":
                    disp = f"G^A_{{{ci}{sj}}}"
                elif status_str == "GB":
                    disp = f"G^B_{{{ci}{sj}}}"
                else:
                    disp = status_str
                hrow.append(
                    f"remainder={rem}<br>record={rid} (C{ci}, S{sj})"
                    f"<br>status={disp}<br>C_i={cexpr}<br>S_j={sexpr}"
                )
            else:
                hrow.append(f"remainder={rem}<br>record={rid}<br>status={status_str}")
        hover_rows.append(hrow)

    fig = go.Figure(data=go.Heatmap(
        z=z,
        x=record_ids,
        y=list(pivot.index),
        zmin=0,
        zmax=2,
        colorscale=[
            [0.0, "#9467bd"], [0.333333, "#9467bd"],      # G^B_ij: purple
            [0.333334, "#ff7f0e"], [0.666666, "#ff7f0e"],  # G^A_ij: orange
            [0.666667, "#1f77b4"], [1.0, "#1f77b4"],      # admitted: blue
        ],
        colorbar=dict(
            title="Status",
            tickmode="array",
            tickvals=[0, 1, 2],
            ticktext=["G^B_ij", "G^A_ij", "Admitted"],
            tickfont=dict(
                family=PAPER_FONT_FAMILY,
                size=max(base_font_size - 2, 10),
                color=PAPER_TEXT_COLOR,
            ),
        ),
        text=hover_rows,
        hovertemplate="%{text}<extra></extra>",
        xgap=1,
        ygap=1,
    ))

    fig.update_layout(
        title=title,
        height=max(500, min(1400, 30 * len(pivot.index) + 160)),
        margin=dict(l=150, r=130, t=90, b=105),
    )
    fig.update_xaxes(
        title_text="Cover-pair record ID",
        tickmode="array",
        tickvals=record_ids,
        ticktext=x_ticktext,
    )
    fig.update_yaxes(title_text="Directionally reachable logical remainder")

    if paper_style:
        fig = apply_paper_style(fig, base_font_size=base_font_size, show_grid=False)
        for trace in fig.data:
            if isinstance(trace, go.Heatmap):
                trace.colorbar.tickfont = dict(
                    family=PAPER_FONT_FAMILY,
                    size=max(base_font_size - 2, 10),
                    color=PAPER_TEXT_COLOR,
                )
    return fig
