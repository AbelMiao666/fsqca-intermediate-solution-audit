"""Visualization helpers for the fsQCA logical-remainder transparency app."""
from __future__ import annotations

from collections import defaultdict
from typing import Dict, Iterable, List, Optional, Sequence, Set, Tuple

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
    "used": "#1f77b4",
    "GA": "#ff7f0e",
    "GB": "#9467bd",
    "reachable_other": "#8c564b",
    "R": "#c7c7c7",
    "not_reachable": "#e0e0e0",
}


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


def status_for_node(x: Minterm,
                    P: Set[Minterm],
                    N: Set[Minterm],
                    used: Set[Minterm],
                    GA: Set[Minterm],
                    GB: Set[Minterm],
                    reachable_other: Set[Minterm] | None = None) -> str:
    if x in P:
        return "P"
    if x in N:
        return "N"
    if x in used:
        return "used"
    if x in GA:
        return "GA"
    if x in GB:
        return "GB"
    if reachable_other is not None and x in reachable_other:
        return "reachable_other"
    return "R"


def graph_figure(G: nx.DiGraph,
                 conditions: Sequence[str],
                 P: Set[Minterm],
                 N: Set[Minterm],
                 used: Set[Minterm] | None = None,
                 GA: Set[Minterm] | None = None,
                 GB: Set[Minterm] | None = None,
                 reachable_other: Set[Minterm] | None = None,
                 title: str = "Directional Hasse graph") -> go.Figure:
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
        line=dict(width=0.7, color="#bdbdbd"),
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
        "used": "used remainders",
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
            marker=dict(size=11, color=STATUS_COLOR.get(st, "#999999"), line=dict(width=0.8, color="white")),
            name=label_map.get(st, st),
            customdata=[minterm_to_config(n, conditions) for n in nodes],
            hovertemplate="%{text}<br>%{customdata}<extra></extra>",
        ))

    fig = go.Figure(data=traces)
    fig.update_layout(
        title=title,
        plot_bgcolor="white",
        height=650,
        margin=dict(l=10, r=10, t=50, b=10),
        xaxis=dict(showgrid=False, zeroline=False, showticklabels=False),
        yaxis=dict(showgrid=False, zeroline=False, showticklabels=False, title="number of present conditions"),
        legend=dict(orientation="h", y=-0.08),
    )
    return fig


def conflict_path_figure(universe: Iterable[Minterm], directions: Sequence[Optional[int]],
                         p: Minterm, n: Minterm, conditions: Sequence[str]) -> go.Figure:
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
    return graph_figure(SG, conditions, {p}, {n}, title=f"Directional conflict path: {minterm_to_config(p, conditions)} → {minterm_to_config(n, conditions)}")


def term_pair_subgraph(universe: Iterable[Minterm], directions: Sequence[Optional[int]],
                       term_c, term_s, conditions: Sequence[str],
                       P: Set[Minterm], N: Set[Minterm],
                       used: Set[Minterm], GA: Set[Minterm], GB: Set[Minterm]) -> go.Figure:
    U = set(universe)
    nodes = gamma(term_s, U)
    base_graph = directional_hasse_graph(nodes, directions)
    anchor = gamma(term_c, U)
    # Treat anchor positives as P for the local graph display.
    return graph_figure(base_graph, conditions, P | anchor, N, used & nodes, GA & nodes, GB & nodes,
                        title=f"Term-pair local graph: {term_to_expr(term_c, conditions)} within {term_to_expr(term_s, conditions)}")


def remainder_status_heatmap(status_df: pd.DataFrame, title: str = "Remainder status across covers", language: str = "en") -> go.Figure:
    """Create a heatmap where rows are logical remainders and columns are audit records."""
    if status_df.empty:
        return go.Figure()
    order = {"not_reachable": 0, "reachable_other": 1, "GB": 2, "GA": 3, "used": 4}
    pivot = status_df.pivot_table(index="remainder_config", columns="record_id", values="status", aggfunc="first")
    z = pivot.apply(lambda col: col.map(lambda v: order.get(str(v), 0))).values
    hover = pivot.astype(str).values
    zh_ticks = ["不可达", "方向可达但未分类", "GB", "GA", "已使用"]
    en_ticks = ["not reachable", "reachable other", "GB", "GA", "used"]
    fig = go.Figure(data=go.Heatmap(
        z=z,
        x=list(pivot.columns),
        y=list(pivot.index),
        colorscale=[
            [0.0, "#eeeeee"], [0.2, "#eeeeee"],
            [0.2, "#8c564b"], [0.4, "#8c564b"],
            [0.4, "#9467bd"], [0.6, "#9467bd"],
            [0.6, "#ff7f0e"], [0.8, "#ff7f0e"],
            [0.8, "#1f77b4"], [1.0, "#1f77b4"],
        ],
        colorbar=dict(
            tickmode="array",
            tickvals=[0, 1, 2, 3, 4],
            ticktext=zh_ticks if language == "zh" else en_ticks,
        ),
        text=hover,
        hovertemplate="remainder=%{y}<br>record=%{x}<br>status=%{text}<extra></extra>",
    ))
    fig.update_layout(title=title, height=max(450, min(1200, 22 * len(pivot.index))))
    return fig
