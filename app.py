"""Streamlit workflow app for fsQCA logical-remainder transparency audit.

Run with:
    streamlit run app.py

Or run ``run_app.py`` directly in PyCharm.
"""
from __future__ import annotations

import tempfile
from io import BytesIO
from pathlib import Path
from typing import Dict, List, Optional, Sequence, Tuple

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import core
from core import (
    Cover,
    Minterm,
    analyze_all,
    bitstr,
    cover_to_expr,
    direction_str,
    gamma,
    gamma_cover,
    load_truth_table,
    make_report,
    minterm_to_config,
    prime_implicants,
    reachable,
    term_to_expr,
)
from visualization import (
    apply_paper_style,
    figure_to_image_bytes,
    conflict_path_figure,
    directional_hasse_graph,
    graph_figure,
    remainder_status_heatmap,
    term_pair_subgraph,
)

st.set_page_config(
    page_title="fsQCA Logical Remainder Audit",
    page_icon="🔎",
    layout="wide",
)

# ---------------------------------------------------------------------------
# Bilingual terminology
# ---------------------------------------------------------------------------

I18N: Dict[str, Dict[str, str]] = {
    "zh": {
        "language_label": "语言 / Language",
        "app_title": "fsQCA 中间解逻辑余项透明审查工具",
        "app_intro": "本工具是 fsQCA 标准软件的**后处理透明化审查工具**。它不替代 fsQCA 软件，不进行校准、真值表构造或解的规范性选择；它从标准真值表出发，展示中间解背后 tied prime implicants、parsimonious-cover alternatives、方向预期与逻辑余项采纳/排除过程。",
        "sidebar_input": "输入",
        "upload_csv": "上传 fsQCA 标准真值表 CSV",
        "sidebar_params": "真值表参数",
        "use_outcome": "使用真值表中的结果列（如可识别）",
        "frequency_cutoff": "frequency cutoff",
        "raw_cutoff": "raw consistency cutoff",
        "pri_cutoff": "PRI cutoff",
        "max_covers": "最大 PI-cover 枚举数量",
        "param_caption": "若真值表已经由 fsQCA 标准软件按 frequency、consistency 与 PRI 参数筛选，并包含 0/1 结果列，建议保持默认设置。",
        "upload_info": "请上传 fsQCA 标准真值表 CSV 开始审查。示例文件位于项目文件夹 `true_table/`。",
        "read_error": "无法读取真值表",
        "sidebar_directions": "方向预期",
        "direction_tip": "`+` 表示 0→1 方向；`-` 表示 1→0 方向；`blank` 表示该条件不用于方向可达推理。",
        "run_analysis": "运行透明审查",
        "set_run_info": "设置方向预期后点击 **运行透明审查**。切换语言不会清除已导入文件或审查结果。",
        "detected_columns": "已识别列",
        "previous": "上一步",
        "next": "下一步",
        "rerun_notice": "如修改真值表、阈值或方向预期，请重新点击“运行透明审查”。",
        "step1": "数据导入",
        "step2": "审查一：方向冲突",
        "step3": "PI chart source",
        "step4": "边界说明",
        "step5": "审查二：中间解",
        "step6": "审查三：余项状态",
        "step7": "审查汇总",
        "step1_title": "Step 1：数据导入与审查对象确认",
        "step1_why": "本步骤确认审查对象来自标准 fsQCA 真值表：正向行 P、负向行 N 与逻辑余项 R。该工具不从原始模糊集数据重新构造真值表。",
        "step2_title": "Step 2｜审查一：方向预期冲突",
        "step2_why": "方向预期决定哪些反事实移动可被视为 easy counterfactual。若正向行可在方向预期下到达已观察负向行，则应谨慎解释该方向设定。",
        "step3_title": "Step 3：Complex / parsimonious PI chart 来源",
        "step3_why": "本步骤分别展示 complex minimization 和 parsimonious minimization 的 PI chart。Complex cover alternatives 来自 ON=P, DC=∅；parsimonious-cover alternatives 来自 ON=P, DC=R。二者共同形成 cover-pair records (C_i,S_j)。",
        "step4_title": "Step 4：parsimonious boundary \\(B_j\\) 的可视化说明",
        "step4_why": "每个parsimonious-cover alternatives S 对应一个简约边界 B_j=Γ(S)。不同 B_j 可能打开不同逻辑余项区域，并影响中间解生成。",
        "step5_title": "Step 5｜审查二：中间解表达式稳定性",
        "step5_why": "本步骤展示标准项对项锚定如何使用逻辑余项，并比较不同parsimonious-cover alternatives 对中间解表达式与路径稳定性的影响。",
        "step6_title": "Step 6｜审查三：逻辑余项采纳与排除状态",
        "step6_why": "G^A_ij 表示方向可达且位于 B_j 内、但未被 cover pair (C_i,S_j) 采纳的逻辑余项；G^B_ij 表示方向可达但位于 B_j 之外的逻辑余项。",
        "step7_title": "Step 7：审查汇总与报告导出",
        "step7_why": "本步骤自动生成审查摘要，并导出包含全部表格的 Excel 报告。",
        "conditions": "条件变量",
        "outcome": "结果变量",
        "direction_vector": "方向向量",
        "truth_table_size": "布尔空间大小 |Ω|",
        "positive_rows": "正向行 |P|",
        "negative_rows": "负向行 |N|",
        "remainders": "逻辑余项 |R|",
        "direction_conflicts": "方向冲突",
        "complex_covers": "复杂 cover",
        "tied_pi_covers": "parsimonious-cover alternatives",
        "unique_intermediate": "不同中间解表达式",
        "pnr_distribution": "P / N / R 分布",
        "truth_table_classification": "真值表分类",
        "direction_matrix": "方向预期矩阵",
        "no_conflicts": "当前方向预期下，没有正向行能够到达已观察负向行。",
        "has_conflicts": "当前方向预期下，有 {n} 个正向行能够到达至少一个已观察负向行。",
        "conflict_path": "方向冲突路径",
        "conflict_pair": "冲突配置对",
        "pi_chart": "Prime implicant chart 热力图",
        "complex_pi_chart_tab": "Complex minimization",
        "parsimonious_pi_chart_tab": "Parsimonious minimization",
        "complex_pi_chart": "Complex-minimization PI chart (ON=P, DC=∅)",
        "parsimonious_pi_chart": "Parsimonious-minimization PI chart (ON=P, DC=R)",
        "pi_chart_caption": "行是 prime implicants，列是目标正向行；深色格表示该 prime implicant 覆盖该正向行。",
        "complex_pi_chart_caption": "Complex PI chart 使用 ON=P、DC=∅。因此 C_i 来自不使用 logical remainders as don’t-cares 的 complex minimization。",
        "parsimonious_pi_chart_caption": "Parsimonious PI chart 使用 ON=P、DC=R。S_j 来自允许 logical remainders as don’t-cares 的 parsimonious minimization。",
        "complex_cover_table": "Complex-cover alternatives 表",
        "parsimonious_cover_table": "Parsimonious-cover alternatives 表",
        "selected_complex_cover": "选择一个 complex-cover alternative 查看覆盖列",
        "selected_parsimonious_cover": "选择一个 parsimonious-cover alternative 查看覆盖列",
        "selected_complex_cover_terms": "当前 complex cover 中的 prime implicants",
        "selected_parsimonious_cover_terms": "当前 parsimonious cover 中的 prime implicants",
        "tied_cover_table": "parsimonious-cover alternatives 表",
        "selected_cover": "选择一个parsimonious-cover alternatives 查看覆盖列",
        "selected_cover_terms": "当前 parsimonious cover 中的 prime implicants",
        "boundary_size_chart": "B_j 大小比较",
        "boundary_overlap_chart": "B_j 重叠度热力图（Jaccard）",
        "boundary_table": "边界表",
        "path_stability": "中间解表达式稳定性",
        "unique_intermediate_records": "不同中间解表达式",
        "all_intermediate_records": "全部中间解记录",
        "term_pair_view": "项对项局部扩张图",
        "overall_hasse": "总体哈斯图",
        "hasse_disabled_7": "条件数超过 7 时禁用总体哈斯图，请使用局部图。",
        "hasse_disabled_10": "条件数超过 10 时禁用哈斯图可视化。",
        "no_records": "没有可用记录。",
        "intermediate_record": "中间解记录",
        "term_pair": "项对项",
        "no_eligible_pair": "该记录下没有满足 Γ(c)⊆Γ(s) 的 complex–parsimonious term pair。",
        "remainder_flow": "逻辑余项审查漏斗",
        "ga_gb_chart": "各 cover-pair record 下 G^A_ij / G^B_ij 数量",
        "status_heatmap": "逻辑余项状态热力图",
        "status_table": "余项状态表",
        "stability_summary": "余项稳定性汇总",
        "audit_summary": "自动审查摘要",
        "download_excel": "下载 Excel 审查报告",
        "excel_sheets": "Excel 工作表",
        "show_support_tables": "查看支撑表格",
        "path_stability_audit": "路径稳定性审查",
        "stable_paths": "稳定路径",
        "sensitive_paths": "敏感路径",
        "path_stability_table": "路径稳定性表",
        "minterm_stability_audit": "最小项稳定性审查",
        "stable_minterms": "稳定最小项",
        "sensitive_minterms": "敏感最小项",
        "minterm_stability_chart": "最小项稳定性分布",
        "minterm_stability_table": "最小项稳定性表",
        "stable_minterms_note": "P 行在 P∪E_ij 中稳定出现是定义保证的；更需要关注的是逻辑余项 R 是否稳定进入或敏感进入 E_ij。",
        "report_note": "报告说明",
    },
    "en": {
        "language_label": "Language / 语言",
        "app_title": "fsQCA Intermediate-Solution Logical Remainder Audit Tool",
        "app_intro": "This tool is a **post-processing transparency tool** for standard fsQCA software. It does not replace fsQCA software, perform calibration, construct truth tables from raw data, or select the substantively preferred solution. Starting from a standard truth table, it visualizes tied prime implicants, complex-cover and parsimonious-cover alternatives, cover-pair records \\((C_i,S_j)\\), directional expectations, and the admission/exclusion of logical remainders in intermediate-solution generation.",
        "sidebar_input": "Input",
        "upload_csv": "Upload standard fsQCA truth-table CSV",
        "sidebar_params": "Truth-table parameters",
        "use_outcome": "Use the outcome column when detected",
        "frequency_cutoff": "frequency cutoff",
        "raw_cutoff": "raw consistency cutoff",
        "pri_cutoff": "PRI cutoff",
        "max_covers": "maximum PI-cover alternatives",
        "param_caption": "If the truth table has already been produced by standard fsQCA software using frequency, consistency, and PRI settings and includes a 0/1 outcome column, keep the defaults.",
        "upload_info": "Upload a standard fsQCA truth-table CSV to start. A sample file is available in the project folder `true_table/`.",
        "read_error": "Could not read the truth table",
        "sidebar_directions": "Directional expectations",
        "direction_tip": "`+` means 0→1; `-` means 1→0; `blank` means that the condition is not used for directional reachability.",
        "run_analysis": "Run transparency audit",
        "set_run_info": "Set directional expectations and click **Run transparency audit**. Switching language will not clear the uploaded file or the audit result.",
        "detected_columns": "Detected columns",
        "previous": "Previous",
        "next": "Next",
        "rerun_notice": "If the truth table, thresholds, or directional expectations change, click “Run transparency audit” again.",
        "step1": "Data import",
        "step2": "Audit 1: Direction conflict",
        "step3": "PI chart source",
        "step4": "Boundary view",
        "step5": "Audit 2: Intermediate",
        "step6": "Audit 3: Remainder status",
        "step7": "Audit summary",
        "step1_title": "Step 1: Data import and audit-object confirmation",
        "step1_why": "This step verifies that the audit starts from a standard fsQCA truth table: positive rows P, negative rows N, and logical remainders R. The tool does not reconstruct the truth table from raw fuzzy-set scores.",
        "step2_title": "Step 2 | Audit 1: Directional-expectation conflict",
        "step2_why": "Directional expectations determine which counterfactual movements may be treated as easy counterfactuals. If a positive row can directionally reach an observed negative row, the direction setting requires caution.",
        "step3_title": "Step 3: Complex and parsimonious PI-chart sources",
        "step3_why": "This step shows the PI charts for both minimization problems. Complex-cover alternatives C_i come from ON=P, DC=∅; parsimonious-cover alternatives S_j come from ON=P, DC=R. Together, they define cover-pair records (C_i,S_j).",
        "step4_title": "Step 4: Visual explanation of parsimonious boundaries B_j",
        "step4_why": "Each cover-pair S defines a parsimonious boundary B_j=Γ(S). Different B_j regions may open different logical-remainder regions and affect intermediate-solution generation.",
        "step5_title": "Step 5 | Audit 2: Intermediate-expression stability",
        "step5_why": "This step shows how standard term-to-term anchoring uses logical remainders and compares how cover-pair alternatives affect intermediate expressions and path stability.",
        "step6_title": "Step 6 | Audit 3: Logical-remainder use and exclusion status",
        "step6_why": "G^A_ij contains directionally reachable remainders inside the current parsimonious boundary that are not used by standard term-to-term anchoring. G^B_ij contains directionally reachable remainders outside the current parsimonious boundary.",
        "step7_title": "Step 7: Audit summary and report export",
        "step7_why": "This step generates a readable audit summary and exports the full Excel report.",
        "conditions": "Condition variables",
        "outcome": "Outcome variable",
        "direction_vector": "Direction vector",
        "truth_table_size": "Boolean space |Ω|",
        "positive_rows": "Positive rows |P|",
        "negative_rows": "Negative rows |N|",
        "remainders": "Logical remainders |R|",
        "direction_conflicts": "Direction conflicts",
        "complex_covers": "Complex covers",
        "tied_pi_covers": "Cover-pair alternatives",
        "unique_intermediate": "Unique intermediate expressions",
        "pnr_distribution": "P / N / R distribution",
        "truth_table_classification": "Truth-table classification",
        "direction_matrix": "Directional-expectation matrix",
        "no_conflicts": "No positive row can reach an observed negative row under the current directional expectations.",
        "has_conflicts": "Under the current directional expectations, {n} positive row(s) can reach at least one observed negative row.",
        "conflict_path": "Direction-conflict path",
        "conflict_pair": "Conflict pair",
        "pi_chart": "Prime implicant chart heatmap",
        "complex_pi_chart_tab": "Complex minimization",
        "parsimonious_pi_chart_tab": "Parsimonious minimization",
        "complex_pi_chart": "Complex-minimization PI chart (ON=P, DC=∅)",
        "parsimonious_pi_chart": "Parsimonious-minimization PI chart (ON=P, DC=R)",
        "pi_chart_caption": "Rows are prime implicants and columns are target positive rows. A dark cell indicates coverage.",
        "complex_pi_chart_caption": "The complex PI chart uses ON=P and DC=∅. Thus C_i alternatives come from complex minimization without logical remainders as don’t-cares.",
        "parsimonious_pi_chart_caption": "The parsimonious PI chart uses ON=P and DC=R. Thus S_j alternatives come from parsimonious minimization with logical remainders as don’t-cares.",
        "complex_cover_table": "Complex-cover alternatives table",
        "parsimonious_cover_table": "Parsimonious-cover alternatives table",
        "selected_complex_cover": "Select a complex-cover alternative to inspect covered columns",
        "selected_parsimonious_cover": "Select a parsimonious-cover alternative to inspect covered columns",
        "selected_complex_cover_terms": "Prime implicants in the selected complex cover",
        "selected_parsimonious_cover_terms": "Prime implicants in the selected parsimonious cover",
        "tied_cover_table": "Cover-pair table",
        "selected_cover": "Select a cover-pair to inspect covered columns",
        "selected_cover_terms": "Prime implicants in the selected cover",
        "boundary_size_chart": "B_j size comparison",
        "boundary_overlap_chart": "B_j overlap heatmap (Jaccard)",
        "boundary_table": "Boundary table",
        "path_stability": "Intermediate-expression stability",
        "unique_intermediate_records": "Unique intermediate expressions",
        "all_intermediate_records": "All intermediate records",
        "term_pair_view": "Term-pair local expansion graph",
        "overall_hasse": "Overall Hasse diagram",
        "hasse_disabled_7": "The overall Hasse diagram is disabled for more than 7 conditions. Use local graphs instead.",
        "hasse_disabled_10": "Hasse-diagram visualization is disabled for more than 10 conditions.",
        "no_records": "No records available.",
        "intermediate_record": "Intermediate record",
        "term_pair": "Term pair",
        "no_eligible_pair": "No complex–parsimonious term pair satisfies Γ(c)⊆Γ(s) for this record.",
        "remainder_flow": "Logical-remainder audit funnel",
        "ga_gb_chart": "G^A_ij / G^B_ij size by record",
        "status_heatmap": "Logical remainder status heatmap",
        "status_table": "Remainder status table",
        "stability_summary": "Remainder stability summary",
        "audit_summary": "Automatic audit summary",
        "download_excel": "Download Excel audit report",
        "excel_sheets": "Excel sheets",
        "show_support_tables": "Show supporting tables",
        "path_stability_audit": "Path-stability audit",
        "stable_paths": "Stable paths",
        "sensitive_paths": "Cover-sensitive paths",
        "path_stability_table": "Path-stability table",
        "minterm_stability_audit": "Minterm-stability audit",
        "stable_minterms": "Stable minterms",
        "sensitive_minterms": "Sensitive minterms",
        "minterm_stability_chart": "Minterm-stability distribution",
        "minterm_stability_table": "Minterm-stability table",
        "stable_minterms_note": "P rows are stable in P∪E_ij by construction; the more important audit focus is whether logical remainders R enter E_ij stably or sensitively.",
        "report_note": "Report note",
    },
}

STEP_KEYS = ["step1", "step2", "step3", "step4", "step5", "step6", "step7"]

# Publication-oriented, explicit colors for exported figures.
# Do not rely on Plotly defaults because some export pipelines can render
# unspecified bars as black or make categories indistinguishable.
FIGURE_COLOR = {
    "primary_blue": "#1f77b4",
    "stable_core_path": "#1f77b4",
    "cover_sensitive_path": "#ff7f0e",
    "expression_frequency": "#2ca02c",
}


# ---------------------------------------------------------------------------
# Language, session state, and UI helpers
# ---------------------------------------------------------------------------


def _t(lang: str, key: str, **kwargs) -> str:
    text = I18N.get(lang, I18N["en"]).get(key, I18N["en"].get(key, key))
    return text.format(**kwargs) if kwargs else text


def get_language() -> str:
    left, right = st.columns([7.0, 1.35])
    with right:
        lang = st.selectbox(
            I18N[st.session_state.get("ui_language", "zh")]["language_label"],
            options=["zh", "en"],
            index=None,
            format_func=lambda x: "中文" if x == "zh" else "English",
            key="ui_language",
            label_visibility="collapsed",
        )
    return lang


def init_state() -> None:
    st.session_state.setdefault("workflow_step", 0)
    st.session_state.setdefault("ui_language", "en")


def render_stepper(lang: str) -> None:
    current = int(st.session_state.get("workflow_step", 0))
    audit_steps = {1, 4, 5}
    css = """
    <style>
    .stepper {display: flex; gap: 8px; align-items: stretch; margin: 12px 0 20px 0; flex-wrap: wrap;}
    .step {padding: 9px 12px; border-radius: 999px; border: 1px solid #d0d7de; background: #ffffff; font-size: 0.88rem; color: #57606a;}
    .step.done {background: #eef4ff; color: #0b5fff; border-color: #b6ccff;}
    .step.active {background: #0b5fff; color: white; border-color: #0b5fff; font-weight: 650;}
    .step.audit {border-color: #ffd8a8; background: #fff7ed; color: #9a3412;}
    .step.audit.done {background: #ffedd5; color: #9a3412; border-color: #fdba74;}
    .step.audit.active {background: #f97316; color: white; border-color: #f97316; font-weight: 700;}
    .audit-card {border: 1px solid #e6e8eb; border-radius: 14px; padding: 16px; background: #ffffff; margin: 12px 0 18px 0;}
    .audit-card h4 {margin-top: 0; margin-bottom: 8px;}
    .audit-pass {border-left: 6px solid #16a34a; background: #f0fdf4;}
    .audit-caution {border-left: 6px solid #f59e0b; background: #fffbeb;}
    .audit-warning {border-left: 6px solid #dc2626; background: #fef2f2;}
    .status-badge {display: inline-block; padding: 4px 10px; border-radius: 999px; color: white; font-weight: 700; font-size: 0.85rem;}
    .badge-pass {background: #16a34a;}
    .badge-caution {background: #f59e0b;}
    .badge-warning {background: #dc2626;}
    .audit-note {border-left: 4px solid #0b5fff; background: #f6f9ff; padding: 12px 14px; border-radius: 8px; margin-bottom: 12px;}
    </style>
    """
    pieces = []
    for i, key in enumerate(STEP_KEYS):
        classes = ["step"]
        if i in audit_steps:
            classes.append("audit")
        if i == current:
            classes.append("active")
        elif i < current:
            classes.append("done")
        pieces.append(f"<div class='{' '.join(classes)}'>{i+1}. {_t(lang, key)}</div>")
    st.markdown(css + "<div class='stepper'>" + "".join(pieces) + "</div>", unsafe_allow_html=True)

def navigation_buttons(lang: str) -> None:
    c1, c2, c3, c4, c5 = st.columns([1, 1, 5, 1.2, 1.2])
    with c4:
        if st.button(_t(lang, "previous"), disabled=st.session_state.workflow_step <= 0, use_container_width=True):
            st.session_state.workflow_step = max(0, st.session_state.workflow_step - 1)
            st.rerun()
    with c5:
        if st.button(_t(lang, "next"), disabled=st.session_state.workflow_step >= len(STEP_KEYS) - 1, type="primary", use_container_width=True):
            st.session_state.workflow_step = min(len(STEP_KEYS) - 1, st.session_state.workflow_step + 1)
            st.rerun()


def show_step_header(lang: str, title_key: str, why_key: str) -> None:
    st.subheader(_t(lang, title_key))
    st.markdown(f"<div class='audit-note'>{_t(lang, why_key)}</div>", unsafe_allow_html=True)


def display_dataframe(df: pd.DataFrame, height: int = 350) -> None:
    st.dataframe(df, use_container_width=True, height=height)


def _figure_for_export(fig: go.Figure) -> go.Figure:
    """Return a copy of a figure for file export.

    The Streamlit page can keep its on-screen title, but exported figures are
    intended for journal insertion where captions provide the title. Therefore
    the exported copy removes the Plotly title and reduces the top margin.

    Important: Plotly layout objects such as ``layout.margin`` are not plain
    dictionaries. Use ``to_plotly_json()`` before editing them; otherwise
    ``dict(export_fig.layout.margin)`` may raise errors such as
    ``dictionary update sequence element #0 has length ...`` during export.
    """
    export_fig = go.Figure(fig)
    export_fig.update_layout(title=None)

    if export_fig.layout.margin is not None:
        margin = export_fig.layout.margin.to_plotly_json()
    else:
        margin = {}
    margin = {k: v for k, v in margin.items() if v is not None}

    # Keep enough top space for horizontal legends.  The previous version
    # reduced the top margin to 30 px for exports, which made enlarged
    # legend text overlap with the plotting area or get clipped.
    legend_y = None
    try:
        legend_y = export_fig.layout.legend.y
    except Exception:
        legend_y = None
    if legend_y is not None and legend_y >= 1:
        margin["t"] = max(int(margin.get("t", 90) or 90), 110)
    else:
        margin["t"] = max(int(margin.get("t", 60) or 60), 60)
    margin.setdefault("l", 90)
    margin.setdefault("r", 60)
    margin.setdefault("b", 80)
    export_fig.update_layout(margin=margin)
    return export_fig


def _set_all_integer_ticks(fig: go.Figure, values, axis: str = "x") -> go.Figure:
    """Force Plotly to display every integer/category-like tick value."""
    ticks = []
    for v in list(values):
        try:
            iv = int(v)
            if float(v) == iv:
                ticks.append(iv)
            else:
                ticks.append(v)
        except Exception:
            ticks.append(v)
    ticks = list(dict.fromkeys(ticks))
    if not ticks:
        return fig
    ticktext = [str(v) for v in ticks]
    if axis == "x":
        fig.update_xaxes(tickmode="array", tickvals=ticks, ticktext=ticktext)
    else:
        fig.update_yaxes(tickmode="array", tickvals=ticks, ticktext=ticktext)
    return fig


def render_figure_downloads(
    fig: go.Figure,
    base_name: str,
    width: int = 1400,
    height: int = 900,
) -> None:
    """Lazily render PDF/PNG export controls for a Plotly figure.

    The previous implementation generated PDF and PNG bytes during page
    rendering. In Streamlit this happens on every rerun, so page switching
    becomes slow. This version generates the file only after the user clicks
    the corresponding button.
    """
    if fig is None or len(fig.data) == 0:
        return

    with st.expander("Export this figure / 导出当前图片", expanded=False):
        export_format = st.radio(
            "Format / 格式",
            options=["pdf", "png"],
            horizontal=True,
            key=f"{base_name}_export_format",
        )

        scale = 2 if export_format == "pdf" else 3
        mime = "application/pdf" if export_format == "pdf" else "image/png"
        file_name = f"{base_name}.{export_format}"
        state_key = f"{base_name}_{export_format}_bytes"

        if st.button(
            f"Generate {export_format.upper()} / 生成 {export_format.upper()}",
            key=f"{base_name}_generate_{export_format}",
        ):
            try:
                with st.spinner(f"Generating {export_format.upper()} file. Please wait... / 正在生成文件，请稍候..."):
                    export_fig = _figure_for_export(fig)
                    st.session_state[state_key] = figure_to_image_bytes(
                        export_fig,
                        fmt=export_format,
                        width=width,
                        height=height,
                        scale=scale,
                    )
            except Exception as exc:
                st.warning(
                    "Figure export failed. If Kaleido is not installed, install it with "
                    "`pip install -U kaleido`. If Kaleido is already installed, "
                    "check the figure object and export settings. "
                    f"Export error: {exc}"
                )
                return

        if state_key in st.session_state:
            st.download_button(
                label=f"Download {export_format.upper()} / 下载 {export_format.upper()}",
                data=st.session_state[state_key],
                file_name=file_name,
                mime=mime,
                key=f"{base_name}_download_{export_format}",
            )


# ---------------------------------------------------------------------------
# Rule-based audit diagnostics
# ---------------------------------------------------------------------------


def _status_label(lang: str, status: str) -> str:
    labels = {
        "zh": {"Pass": "通过", "Caution": "注意", "Warning": "警告"},
        "en": {"Pass": "Pass", "Caution": "Caution", "Warning": "Warning"},
    }
    return labels.get(lang, labels["en"]).get(status, status)


def _status_class(status: str) -> str:
    return {"Pass": "pass", "Caution": "caution", "Warning": "warning"}.get(status, "caution")


def render_audit_card(lang: str, diagnostic: Dict[str, str]) -> None:
    """Render a compact audit card with question, result, and suggestion.

    The labels are rule-based transparency indicators, not statistical tests.
    """
    status = diagnostic.get("status", "Caution")
    cls = _status_class(status)
    badge = _status_label(lang, status)
    if lang == "zh":
        html = f"""
        <div class="audit-card audit-{cls}">
            <h4>审查结果 <span class="status-badge badge-{cls}">{badge}</span></h4>
            <p><b>审查问题：</b>{diagnostic.get('question','')}</p>
            <p><b>结构性判断：</b>{diagnostic.get('finding','')}</p>
            <p><b>建议：</b>{diagnostic.get('suggestion','')}</p>
        </div>
        """
    else:
        html = f"""
        <div class="audit-card audit-{cls}">
            <h4>Audit result <span class="status-badge badge-{cls}">{badge}</span></h4>
            <p><b>Audit question:</b> {diagnostic.get('question','')}</p>
            <p><b>Structural finding:</b> {diagnostic.get('finding','')}</p>
            <p><b>Recommendation:</b> {diagnostic.get('suggestion','')}</p>
        </div>
        """
    st.markdown(html, unsafe_allow_html=True)


def diagnose_direction(lang: str, conflicts) -> Dict[str, str]:
    n = len(conflicts)
    if n == 0:
        if lang == "zh":
            return {
                "dimension": "方向预期冲突",
                "status": "Pass",
                "question": "当前方向预期是否允许正向配置到达观察到的负向配置？",
                "finding": "未检测到 P→N 方向可达冲突。",
                "suggestion": "可继续使用当前方向预期进行中间解透明审查，但仍需在论文中交代各条件方向预期的理论依据。",
            }
        return {
            "dimension": "Directional-expectation conflict",
            "status": "Pass",
            "question": "Do the directional expectations allow a positive row to reach an observed negative row?",
            "finding": "No P→N directional conflict was detected.",
            "suggestion": "Proceed with the current directional expectations, while still reporting the theoretical rationale for each specified direction.",
        }
    if lang == "zh":
        return {
            "dimension": "方向预期冲突",
            "status": "Warning",
            "question": "当前方向预期是否允许正向配置到达观察到的负向配置？",
            "finding": f"检测到 {n} 个正向配置在当前方向预期下可达至少一个观察到的负向配置。",
            "suggestion": "请逐条查看冲突路径，重新检查相关条件的方向预期；若某一条件的方向依据不足，建议将其设为空白方向，并在论文中说明处理理由。",
        }
    return {
        "dimension": "Directional-expectation conflict",
        "status": "Warning",
        "question": "Do the directional expectations allow a positive row to reach an observed negative row?",
        "finding": f"{n} positive row(s) can directionally reach at least one observed negative row.",
        "suggestion": "Inspect the conflict paths and reconsider the involved directional expectations. If the theoretical warrant for a condition is weak, set it to blank and report the rationale.",
    }


def diagnose_intermediate(lang: str, pars_covers, pair_results) -> Dict[str, str]:
    K = len(pars_covers)
    L = len(set(r.intermediate_expr for r in pair_results)) if pair_results else 0
    total_records = len(pair_results)
    path_records: Dict[Tuple[Optional[int], ...], set] = {}
    for idx, r in enumerate(pair_results, start=1):
        for t in getattr(r, "intermediate_cover", tuple()):
            path_records.setdefault(t, set()).add(idx)
    n_stable_paths = sum(1 for recs in path_records.values() if total_records and len(recs) == total_records)
    n_sensitive_paths = sum(1 for recs in path_records.values() if total_records and len(recs) < total_records)
    if K <= 1:
        status = "Pass"
    elif L <= 1:
        status = "Caution"
    else:
        status = "Warning"
    if lang == "zh":
        if status == "Pass":
            finding = f"仅识别到 {K} 个parsimonious-cover alternatives，因此未检测到由 cover-pair 选择引起的中间解敏感性。"
            suggestion = "可按常规方式报告中间解，同时说明本工具未发现 PI-cover 选择敏感性。"
        elif status == "Caution":
            finding = f"识别到 {K} 个parsimonious-cover alternatives，但它们诱导出的中间解表达式只有 {L} 种；路径层面识别到 {n_stable_paths} 条稳定路径和 {n_sensitive_paths} 条敏感路径。"
            suggestion = "建议报告存在 tied prime implicants，并说明不同parsimonious-cover alternatives 未改变最终中间解表达式；若存在敏感路径，也应在解释中说明其依赖具体 PI-cover。"
        else:
            finding = f"识别到 {K} 个parsimonious-cover alternatives，并诱导出 {L} 种不同中间解表达式；路径层面识别到 {n_stable_paths} 条稳定路径和 {n_sensitive_paths} 条敏感路径。"
            suggestion = "建议报告所采用的 PI-cover 及其选择依据；同时汇报稳定路径与 cover-sensitive 路径。稳定路径可作为较稳健的核心组成部分，敏感路径应谨慎解释。"
        return {
            "dimension": "中间解表达式与路径稳定性",
            "status": status,
            "question": "由 tied prime implicants 形成的parsimonious-cover alternatives 是否诱导出不同中间解表达式？哪些路径稳定出现，哪些路径依赖具体 cover？",
            "finding": finding,
            "suggestion": suggestion,
        }
    if status == "Pass":
        finding = f"Only {K} cover-pair alternative was identified; no intermediate-expression sensitivity induced by cover-pair selection was detected."
        suggestion = "Report the intermediate solution as usual and note that no PI-cover selection sensitivity was detected by the tool."
    elif status == "Caution":
        finding = f"{K} cover-pair alternatives were identified, but they induce only {L} unique intermediate expression; at the path level, {n_stable_paths} stable path(s) and {n_sensitive_paths} cover-sensitive path(s) were identified."
        suggestion = "Report the presence of tied prime implicants and state that cover-pair alternatives do not change the final intermediate expression. If cover-sensitive paths exist, clarify that they depend on the selected PI-cover."
    else:
        finding = f"{K} cover-pair alternatives were identified, inducing {L} unique intermediate expressions; at the path level, {n_stable_paths} stable path(s) and {n_sensitive_paths} cover-sensitive path(s) were identified."
        suggestion = "Report the selected PI-cover and its rationale, and report stable paths separately from cover-sensitive paths. Stable paths may be interpreted as more robust components; cover-sensitive paths require caution."
    return {
        "dimension": "Intermediate-expression and path stability",
        "status": status,
        "question": "Do cover-pair alternatives induce different intermediate expressions? Which paths are stable and which depend on the selected cover?",
        "finding": finding,
        "suggestion": suggestion,
    }

def diagnose_remainder_status(lang: str, frames: Dict[str, pd.DataFrame]) -> Dict[str, str]:
    stability_df = frames.get("Stability_Summary", pd.DataFrame()).copy()
    minterm_df = frames.get("Minterm_Stability", pd.DataFrame()).copy()
    if stability_df.empty:
        status = "Caution"
        if lang == "zh":
            return {
                "dimension": "逻辑余项状态与最小项稳定性",
                "status": status,
                "question": "逻辑余项状态与 P∪E_ij 最小项成员关系是否在不同parsimonious-cover alternatives 下保持稳定？",
                "finding": "未能读取逻辑余项稳定性表。",
                "suggestion": "请检查报告生成过程，并优先查看 Remainder_Status、Stability_Summary 与 Minterm_Stability 工作表。",
            }
        return {
            "dimension": "Logical-remainder status and minterm stability",
            "status": status,
            "question": "Are logical-remainder statuses and P∪E_ij minterm membership stable across cover-pair alternatives?",
            "finding": "The logical-remainder stability table could not be read.",
            "suggestion": "Check report generation and inspect the Remainder_Status, Stability_Summary, and Minterm_Stability sheets.",
        }
    variable_df = stability_df[stability_df.get("stable_class", "") == "variable"]
    n_variable = int(len(variable_df))
    admitted_toggle = pd.DataFrame()
    if not variable_df.empty and "n_admitted" in variable_df.columns:
        non_used_cols = [c for c in ["n_GA", "n_GB", "n_reachable_other", "n_not_reachable"] if c in variable_df.columns]
        admitted_toggle = variable_df[(variable_df["n_admitted"] > 0) & (variable_df[non_used_cols].sum(axis=1) > 0)] if non_used_cols else pd.DataFrame()
    n_admitted_toggle = int(len(admitted_toggle))

    sensitive_minterms = pd.DataFrame()
    sensitive_remainder_minterms = pd.DataFrame()
    stable_in_remainder_minterms = pd.DataFrame()
    if not minterm_df.empty and "stability_class" in minterm_df.columns:
        sensitive_minterms = minterm_df[minterm_df["stability_class"] == "sensitive_UT_membership"]
        if "row_type" in minterm_df.columns:
            sensitive_remainder_minterms = sensitive_minterms[sensitive_minterms["row_type"] == "R"]
            stable_in_remainder_minterms = minterm_df[(minterm_df["row_type"] == "R") & (minterm_df["stability_class"] == "stable_in_UT")]
    n_sensitive_minterms = int(len(sensitive_minterms))
    n_sensitive_remainders = int(len(sensitive_remainder_minterms))
    n_stable_remainders_in_ut = int(len(stable_in_remainder_minterms))

    if n_variable == 0 and n_sensitive_minterms == 0:
        status = "Pass"
    elif n_admitted_toggle > 0 or n_sensitive_remainders > 0:
        status = "Warning"
    else:
        status = "Caution"

    if lang == "zh":
        if status == "Pass":
            finding = "所有逻辑余项状态保持一致，且 P∪E_ij 的最小项成员关系未随parsimonious-cover alternatives 改变。"
            suggestion = "可说明逻辑余项使用/排除状态与中间解最小项成员关系均未受到 PI-cover 选择影响。"
        elif status == "Caution":
            finding = f"有 {n_variable} 个逻辑余项状态发生变化；另有 {n_sensitive_minterms} 个最小项的 P∪E_ij 成员关系发生变化，但未检测到逻辑余项 used 与非 used 状态之间的转换。"
            suggestion = "建议报告这些状态变化和敏感最小项，尤其说明 G^A_ij、G^B_ij 或未进入审查区域之间的差异。"
        else:
            finding = f"有 {n_variable} 个逻辑余项状态发生变化，其中 {n_admitted_toggle} 个余项在 used 与非 used 状态之间转换；同时识别到 {n_sensitive_remainders} 个敏感逻辑余项最小项，另有 {n_stable_remainders_in_ut} 个逻辑余项稳定进入 P∪E_ij。"
            suggestion = "建议重点报告 used/非 used 状态转换和敏感最小项，说明最终中间解公式隐藏了与 PI-cover 选择相关的逻辑余项使用差异。"
        return {
            "dimension": "逻辑余项状态与最小项稳定性",
            "status": status,
            "question": "逻辑余项在不同parsimonious-cover alternatives 下的 admitted / G^A_ij / G^B_ij / unused 状态是否稳定？P∪E_ij 中哪些最小项稳定，哪些最小项敏感？",
            "finding": finding,
            "suggestion": suggestion,
        }
    if status == "Pass":
        finding = "Logical-remainder status is stable, and P∪E_ij minterm membership does not change across cover-pair alternatives."
        suggestion = "State that logical-remainder admission/exclusion and intermediate-region minterm membership are not affected by cover-pair selection."
    elif status == "Caution":
        finding = f"{n_variable} logical remainder(s) change status; {n_sensitive_minterms} minterm(s) change P∪E_ij membership, but no admitted vs. non-admitted remainder transition was detected."
        suggestion = "Report these status changes and sensitive minterms, especially differences among G^A_ij, G^B_ij, and outside-audit states."
    else:
        finding = f"{n_variable} logical remainder(s) change status; {n_admitted_toggle} switch between used and non-used states. In addition, {n_sensitive_remainders} logical-remainder minterm(s) have sensitive P∪E_ij membership, while {n_stable_remainders_in_ut} logical-remainder minterm(s) stably enter E_ij."
        suggestion = "Report admitted/non-admitted status transitions and sensitive minterms explicitly, because the final intermediate expression hides PI-cover-dependent logical-remainder use."
    return {
        "dimension": "Logical-remainder status and minterm stability",
        "status": status,
        "question": "Are logical-remainder statuses stable across cover-pair alternatives? Which minterms are stable in P∪E_ij and which are sensitive?",
        "finding": finding,
        "suggestion": suggestion,
    }

def collect_audit_diagnostics(lang: str, pars_covers, pair_results, conflicts, frames: Dict[str, pd.DataFrame]) -> List[Dict[str, str]]:
    return [
        diagnose_direction(lang, conflicts),
        diagnose_intermediate(lang, pars_covers, pair_results),
        diagnose_remainder_status(lang, frames),
    ]


def diagnostics_table(lang: str, diagnostics: List[Dict[str, str]]) -> pd.DataFrame:
    if lang == "zh":
        return pd.DataFrame([
            {
                "审查维度": d.get("dimension", ""),
                "结果": _status_label(lang, d.get("status", "")),
                "结构性判断": d.get("finding", ""),
                "建议": d.get("suggestion", ""),
            }
            for d in diagnostics
        ])
    return pd.DataFrame([
        {
            "Audit dimension": d.get("dimension", ""),
            "Result": _status_label(lang, d.get("status", "")),
            "Structural finding": d.get("finding", ""),
            "Recommendation": d.get("suggestion", ""),
        }
        for d in diagnostics
    ])


# ---------------------------------------------------------------------------
# Computation and chart helpers
# ---------------------------------------------------------------------------


def run_analysis(uploaded_file, frequency_cutoff: float, raw_cutoff: float, pri_cutoff: float,
                 use_outcome: bool, directions: List[Optional[int]], max_covers: int):
    with tempfile.TemporaryDirectory() as td:
        temp_path = Path(td) / "table.csv"
        temp_path.write_bytes(uploaded_file.getvalue())
        data = load_truth_table(
            temp_path,
            frequency_cutoff=frequency_cutoff,
            consistency_cutoff=raw_cutoff,
            pri_cutoff=pri_cutoff,
            use_outcome_column=use_outcome,
        )
        if len(directions) != len(data.condition_cols):
            directions = [1] * len(data.condition_cols)
        complex_covers, pars_covers, pair_results, conflicts = analyze_all(data, directions, max_covers=max_covers)
        report_path = Path(td) / "logical_remainder_audit_report.xlsx"
        make_report(data, complex_covers, pars_covers, pair_results, conflicts, directions, report_path)
        report_bytes = report_path.read_bytes()
        xls = pd.ExcelFile(BytesIO(report_bytes))
        frames = {sheet: pd.read_excel(xls, sheet_name=sheet) for sheet in xls.sheet_names}
    return data, directions, complex_covers, pars_covers, pair_results, conflicts, report_bytes, frames


def pnr_chart(lang: str, data) -> go.Figure:
    """P/N/R donut chart with safe margins and explicit slice colors.

    The chart is displayed in a relatively narrow column on Step 1. Using
    inside labels and explicit colors prevents label clipping and avoids
    black-only PDF/PNG exports.
    """
    names = ["P", "N", "R"]
    values = [len(data.P), len(data.N), len(data.R)]
    colors = ["#2ca02c", "#d62728", "#1f77b4"]

    fig = go.Figure(
        data=[
            go.Pie(
                labels=names,
                values=values,
                hole=0.55,
                sort=False,
                marker=dict(
                    colors=colors,
                    line=dict(color="white", width=2),
                ),
                textinfo="label+value+percent",
                textposition="inside",
                insidetextfont=dict(size=16, color="white"),
                outsidetextfont=dict(size=16, color="black"),
                hovertemplate="%{label}<br>count=%{value}<br>%{percent}<extra></extra>",
            )
        ]
    )

    fig.update_layout(
        title=dict(
            text=_t(lang, "pnr_distribution"),
            x=0.5,
            xanchor="center",
            font=dict(size=22, color="black"),
        ),
        showlegend=True,
        legend=dict(
            orientation="v",
            x=1.02,
            y=0.5,
            font=dict(size=16, color="black"),
        ),
        height=430,
        margin=dict(l=30, r=90, t=80, b=30),
        paper_bgcolor="white",
        plot_bgcolor="white",
        font=dict(size=18, color="black"),
    )

    # Do not call apply_paper_style here, because a global trace text update
    # can override the white inside labels needed for small donut slices.
    return fig


def pi_chart_figure(lang: str, data, dc_set, title: str) -> go.Figure:
    """Prime-implicant chart for a specified minimization problem.

    ``dc_set`` determines the PI-chart source:
    - complex minimization: ON=P, DC=empty set;
    - parsimonious minimization: ON=P, DC=R.

    Both charts cover the same target positive rows P, but the available
    prime implicants may differ because the allowed don't-care rows differ.
    """
    pis = sorted(prime_implicants(data.P, set(dc_set), data.universe), key=core.term_key)
    positive_rows = sorted(data.P, key=bitstr)
    z = []
    text = []
    for pi in pis:
        cov = gamma(pi, data.universe)
        row = []
        txt = []
        for p in positive_rows:
            covered = p in cov
            row.append(1 if covered else 0)
            txt.append("covered" if covered else "")
        z.append(row)
        text.append(txt)
    x_labels = [minterm_to_config(p, data.condition_cols) for p in positive_rows]
    y_labels = [term_to_expr(pi, data.condition_cols) for pi in pis]

    fig = go.Figure(data=go.Heatmap(
        z=z,
        x=x_labels,
        y=y_labels,
        colorscale=[[0, "#f2f4f8"], [1, FIGURE_COLOR["primary_blue"]]],
        showscale=False,
        text=text,
        hovertemplate="PI=%{y}<br>positive row=%{x}<br>%{text}<extra></extra>",
        xgap=1,
        ygap=1,
    ))
    fig.update_layout(
        title=title,
        height=max(420, min(980, 34 * max(1, len(pis)) + 170)),
        xaxis_title="Positive truth-table rows P",
        yaxis_title="Prime implicant",
        margin=dict(l=180, r=40, t=80, b=140),
    )
    fig.update_xaxes(
        tickmode="array",
        tickvals=x_labels,
        ticktext=x_labels,
        tickangle=0,
        automargin=True,
    )
    fig.update_yaxes(automargin=True)
    return apply_paper_style(fig, base_font_size=24, title_size=28, show_grid=False)

def selected_cover_chart(lang: str, data, covers: Sequence[Cover], selected_idx: int) -> pd.DataFrame:
    """Return a small PI-by-positive-row coverage table for a selected cover."""
    if not covers:
        return pd.DataFrame()
    cover = covers[selected_idx]
    positive_rows = sorted(data.P, key=bitstr)
    rows = []
    for term in cover:
        cov = gamma(term, data.universe)
        row = {"prime_implicant": term_to_expr(term, data.condition_cols)}
        for p in positive_rows:
            row[minterm_to_config(p, data.condition_cols)] = "✓" if p in cov else ""
        rows.append(row)
    return pd.DataFrame(rows)

def boundary_overlap_figure(lang: str, data, pars_covers: Sequence[Cover]) -> go.Figure:
    labels = [f"S{i+1}" for i in range(len(pars_covers))]
    regions = [gamma_cover(cov, data.universe) & data.R for cov in pars_covers]
    z = []
    for a in regions:
        row = []
        for b in regions:
            denom = len(a | b)
            row.append(1.0 if denom == 0 else len(a & b) / denom)
        z.append(row)
    fig = go.Figure(data=go.Heatmap(
        z=z,
        x=labels,
        y=labels,
        colorscale="Blues",
        zmin=0,
        zmax=1,
        colorbar=dict(title="Jaccard"),
        hovertemplate="%{y} vs %{x}<br>Jaccard=%{z:.3f}<extra></extra>",
    ))
    fig.update_layout(title=_t(lang, "boundary_overlap_chart"), height=520)
    fig.update_xaxes(tickmode="array", tickvals=labels, ticktext=labels)
    fig.update_yaxes(tickmode="array", tickvals=labels, ticktext=labels)
    return apply_paper_style(fig, base_font_size=20, show_grid=False)


def boundary_size_figure(lang: str, frames: Dict[str, pd.DataFrame]) -> go.Figure:
    """Bar chart for |B_j| with explicit non-black colors and safe margins."""
    df = frames.get("Parsimonious_Covers", pd.DataFrame()).copy()
    if df.empty:
        return go.Figure()
    df = df.sort_values("parsimonious_id")
    x_vals = df["parsimonious_id"].astype(int).tolist()
    fig = go.Figure(
        data=[
            go.Bar(
                x=x_vals,
                y=df["boundary_size_Bj"] if "boundary_size_Bj" in df.columns else df["boundary_size_BS"],
                marker=dict(
                    color=FIGURE_COLOR["primary_blue"],
                    line=dict(color="black", width=0.6),
                ),
                hovertext=df.get("expression", pd.Series([""] * len(df))),
                hovertemplate="cover-pair ID=%{x}<br>|B_j|=%{y}<br>%{hovertext}<extra></extra>",
                showlegend=False,
            )
        ]
    )
    fig.update_layout(
        title=_t(lang, "boundary_size_chart"),
        height=max(560, min(900, 34 * len(df) + 260)),
        xaxis_title="parsimonious-cover record ID",
        yaxis_title="|B_j|",
        bargap=0.24,
        margin=dict(l=120, r=70, t=110, b=125),
    )
    _set_all_integer_ticks(fig, x_vals, axis="x")
    fig.update_xaxes(automargin=True, tickfont=dict(size=24, color="black"), title_font=dict(size=26, color="black"))
    fig.update_yaxes(automargin=True, tickfont=dict(size=24, color="black"), title_font=dict(size=26, color="black"))
    fig = apply_paper_style(fig, base_font_size=26, title_size=28)
    return fig


def path_stability_figure(lang: str, frames: Dict[str, pd.DataFrame]) -> go.Figure:
    """Path-stability chart with explicit category colors and no label clipping.

    The earlier px.bar version depended on Plotly's default palette and could
    export the bars as visually black or crop long path labels. This manual
    implementation fixes colors, category order, margins, and axis ticks.
    """
    df = frames.get("Path_Stability", pd.DataFrame()).copy()
    if df.empty:
        # Backward-compatible fallback for older reports.
        df = frames.get("Expression_Frequency", pd.DataFrame()).copy()
        if df.empty:
            return go.Figure()
        df = df.rename(columns={"intermediate_expr": "path_expr"})
        df["stability_class"] = "expression_frequency"

    df["path_expr"] = df["path_expr"].astype(str)
    if "stability_class" not in df.columns:
        df["stability_class"] = "expression_frequency"

    class_order = ["cover_sensitive_path", "stable_core_path", "expression_frequency"]
    df["_class_order"] = df["stability_class"].apply(lambda x: class_order.index(x) if x in class_order else len(class_order))
    df = df.sort_values(["_class_order", "n_records", "path_expr"], ascending=[True, True, True]).reset_index(drop=True)
    y_order = df["path_expr"].tolist()

    fig = go.Figure()
    label_map = {
        "stable_core_path": "stable core path",
        "cover_sensitive_path": "cover-sensitive path",
        "expression_frequency": "expression frequency",
    }
    for cls in class_order + [c for c in df["stability_class"].unique().tolist() if c not in class_order]:
        sub = df[df["stability_class"] == cls]
        if sub.empty:
            continue
        custom_cols = []
        for c in ["stability_ratio", "record_ids", "parsimonious_ids"]:
            if c in sub.columns:
                custom_cols.append(c)
        customdata = sub[custom_cols].astype(str).to_numpy() if custom_cols else None
        if custom_cols:
            extra = "".join([f"<br>{c}=%{{customdata[{i}]}}" for i, c in enumerate(custom_cols)])
        else:
            extra = ""
        fig.add_trace(
            go.Bar(
                x=sub["n_records"],
                y=sub["path_expr"],
                orientation="h",
                name=label_map.get(cls, str(cls).replace("_", " ")),
                marker=dict(
                    color=FIGURE_COLOR.get(cls, FIGURE_COLOR["primary_blue"]),
                    line=dict(color="black", width=0.5),
                ),
                customdata=customdata,
                hovertemplate="path=%{y}<br>number of records=%{x}" + extra + "<extra></extra>",
            )
        )

    max_records = int(df["n_records"].max()) if "n_records" in df.columns and not df.empty else 0
    max_label_len = max([len(x) for x in y_order], default=8)
    left_margin = max(150, min(260, 11 * max_label_len + 65))
    fig.update_layout(
        title=_t(lang, "path_stability"),
        # Larger exported figures need more vertical space so that enlarged
        # path labels, axis ticks, and the horizontal legend never overlap.
        height=max(620, min(1100, 82 * len(df) + 260)),
        xaxis_title="number of cover-pair/expression records",
        yaxis_title="path",
        barmode="group",
        bargap=0.34,
        margin=dict(l=max(left_margin, 220), r=90, t=140, b=125),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.16,
            xanchor="center",
            x=0.5,
            traceorder="normal",
            itemsizing="constant",
        ),
    )
    fig.update_yaxes(
        categoryorder="array",
        categoryarray=y_order,
        automargin=True,
        tickfont=dict(size=24, color="black"),
        title_font=dict(size=26, color="black"),
    )
    fig.update_xaxes(
        range=[0, max_records + 0.8],
        automargin=True,
        tickfont=dict(size=24, color="black"),
        title_font=dict(size=26, color="black"),
    )
    _set_all_integer_ticks(fig, range(0, max_records + 1), axis="x")
    fig = apply_paper_style(fig, base_font_size=26, title_size=28)
    fig.update_traces(width=0.72, selector=dict(type="bar"))
    return fig

def minterm_stability_figure(lang: str, frames: Dict[str, pd.DataFrame]) -> go.Figure:
    df = frames.get("Minterm_Stability_Summary", pd.DataFrame()).copy()
    if df.empty:
        return go.Figure()
    df = df[df["row_type"] != "All"] if "row_type" in df.columns else df
    plot_df = df.melt(
        id_vars=["row_type"],
        value_vars=[c for c in ["stable_in_UT", "stable_outside_UT", "sensitive_UT_membership"] if c in df.columns],
        var_name="stability_class",
        value_name="count",
    )
    fig = px.bar(plot_df, x="row_type", y="count", color="stability_class", barmode="group", title=_t(lang, "minterm_stability_chart"))
    fig.update_layout(height=420, xaxis_title="row type", yaxis_title="number of minterms")
    return apply_paper_style(fig, base_font_size=20)

def ga_gb_figure(lang: str, frames: Dict[str, pd.DataFrame]) -> go.Figure:
    inter_df = frames.get("Intermediate_All", pd.DataFrame()).copy()
    if inter_df.empty or "|G^A_ij|" not in inter_df or "|G^B_ij|" not in inter_df:
        return go.Figure()
    plot_df = inter_df[["record_id", "cover_pair", "complex_id", "parsimonious_id", "intermediate_expr", "|G^A_ij|", "|G^B_ij|"]].melt(
        id_vars=["record_id", "cover_pair", "complex_id", "parsimonious_id", "intermediate_expr"],
        value_vars=["|G^A_ij|", "|G^B_ij|"],
        var_name="set",
        value_name="size",
    )
    fig = px.bar(plot_df, x="record_id", y="size", color="set", barmode="group",
                 hover_data=["cover_pair", "complex_id", "parsimonious_id", "intermediate_expr"], title=_t(lang, "ga_gb_chart"))
    fig.update_layout(height=430, xaxis_title="cover-pair/expression record ID", yaxis_title="size")
    _set_all_integer_ticks(fig, sorted(plot_df["record_id"].unique()), axis="x")
    return apply_paper_style(fig, base_font_size=20)


def remainder_flow_figure(lang: str, pair_result, data) -> go.Figure:
    steps = [
        ("R", len(data.R)),
        ("D = R ∩ ↑d(P)", max(0, len(pair_result.UMR) - len(data.P))),
        ("B_j ∩ D", max(0, len(pair_result.UMS) - len(data.P))),
        ("E_ij admitted remainders", len(pair_result.used_remainders)),
    ]
    fig = go.Figure(go.Funnel(y=[s[0] for s in steps], x=[s[1] for s in steps], textinfo="value+percent initial"))
    fig.update_layout(title=_t(lang, "remainder_flow"), height=430)
    return apply_paper_style(fig, base_font_size=20, show_grid=False)


def automatic_summary(lang: str, data, complex_covers, pars_covers, pair_results, conflicts) -> List[str]:
    n_unique_intermediate = len(set(r.intermediate_expr for r in pair_results))
    if pair_results:
        ga_sizes = [len(r.GA) for r in pair_results]
        gb_sizes = [len(r.GB) for r in pair_results]
        bs_sizes = [len(r.BS & data.R) for r in pair_results]
        ut_sizes = [len(r.UT) for r in pair_results]
        ga_range = f"{min(ga_sizes)}–{max(ga_sizes)}"
        gb_range = f"{min(gb_sizes)}–{max(gb_sizes)}"
        bs_range = f"{min(bs_sizes)}–{max(bs_sizes)}"
        ut_range = f"{min(ut_sizes)}–{max(ut_sizes)}"
        path_records = {}
        for idx, r in enumerate(pair_results, start=1):
            for t in getattr(r, "intermediate_cover", tuple()):
                path_records.setdefault(t, set()).add(idx)
        stable_paths = sum(1 for recs in path_records.values() if len(recs) == len(pair_results))
        sensitive_paths = sum(1 for recs in path_records.values() if len(recs) < len(pair_results))
        sensitive_minterms = 0
        stable_remainder_minterms = 0
        for x in data.R:
            n_in = sum(1 for r in pair_results if x in r.UT)
            if n_in == len(pair_results):
                stable_remainder_minterms += 1
            elif 0 < n_in < len(pair_results):
                sensitive_minterms += 1
    else:
        ga_range = gb_range = bs_range = ut_range = "0"
        stable_paths = sensitive_paths = sensitive_minterms = stable_remainder_minterms = 0
    if lang == "zh":
        return [
            f"本真值表包含 {len(data.P)} 个正向行、{len(data.N)} 个负向行和 {len(data.R)} 个逻辑余项。",
            f"当前方向预期下发现 {len(conflicts)} 个 P→N 方向冲突。",
            f"程序识别到 {len(complex_covers)} 个复杂 cover 和 {len(pars_covers)} 个由 tied prime implicants 形成的parsimonious-cover alternatives。",
            f"这些parsimonious-cover alternatives 对应 {n_unique_intermediate} 种不同中间解表达式。",
            f"不同 cover-pair records 下 |B_j| 范围为 {bs_range}，|P∪E_ij| 范围为 {ut_range}。",
            f"路径层面识别到 {stable_paths} 条稳定路径和 {sensitive_paths} 条敏感路径。",
            f"逻辑余项最小项中，有 {stable_remainder_minterms} 个稳定进入 P∪E_ij，{sensitive_minterms} 个对 PI-cover 选择敏感。",
            f"GA 数量范围为 {ga_range}，GB 数量范围为 {gb_range}。",
            "本工具不替代 fsQCA 标准软件；上述结果用于报告 cover-pair selection、directional expectations 与 logical-remainder admission/exclusion 的可见后果。",
        ]
    return [
        f"The truth table contains {len(data.P)} positive rows, {len(data.N)} negative rows, and {len(data.R)} logical remainders.",
        f"Under the current directional expectations, {len(conflicts)} P→N directional conflict(s) were detected.",
        f"The tool identified {len(complex_covers)} complex-cover alternative(s) and {len(pars_covers)} parsimonious-cover alternative(s), forming {len(pair_results)} cover-pair/expression record(s).",
        f"These cover-pair records lead to {n_unique_intermediate} unique intermediate expression(s).",
        f"Across cover-pair records, |B_j| ranges from {bs_range}, and |P∪E_ij| ranges from {ut_range}.",
        f"At the path level, {stable_paths} stable path(s) and {sensitive_paths} cover-sensitive path(s) were identified.",
        f"Among logical-remainder minterms, {stable_remainder_minterms} stably enter E_ij and {sensitive_minterms} are sensitive to PI-cover selection.",
        f"GA ranges from {ga_range}, and GB ranges from {gb_range}.",
        "The tool does not replace standard fsQCA software; these results make visible the consequences of cover-pair choice, directional expectations, and logical-remainder admission/exclusion.",
    ]


def conflict_options(data, directions: Sequence[Optional[int]]) -> List[Tuple[Minterm, Minterm]]:
    pairs = []
    for p in sorted(data.P, key=bitstr):
        for n in sorted(data.N, key=bitstr):
            if reachable(p, n, directions):
                pairs.append((p, n))
    return pairs


# ---------------------------------------------------------------------------
# Step rendering
# ---------------------------------------------------------------------------


def render_step_1(lang: str, data, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step1_title", "step1_why")
    cols = st.columns(4)
    cols[0].metric(_t(lang, "truth_table_size"), len(data.universe))
    cols[1].metric(_t(lang, "positive_rows"), len(data.P))
    cols[2].metric(_t(lang, "negative_rows"), len(data.N))
    cols[3].metric(_t(lang, "remainders"), len(data.R))
    c1, c2 = st.columns([1.05, 1.45])
    with c1:
        fig = pnr_chart(lang, data)
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step1_pnr_distribution")
    with c2:
        st.markdown(f"**{_t(lang, 'detected_columns')}**")
        st.json({
            _t(lang, "conditions"): data.condition_cols,
            _t(lang, "outcome"): data.outcome_col,
            "number": data.number_col,
            "raw consistency": data.raw_col,
            "PRI": data.pri_col,
        })
    with st.expander(_t(lang, "truth_table_classification"), expanded=False):
        display_dataframe(frames.get("Truth_Table", pd.DataFrame()), height=460)


def render_step_2(lang: str, data, directions, conflicts, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step2_title", "step2_why")
    render_audit_card(lang, diagnose_direction(lang, conflicts))
    direction_symbols = ["+" if d == 1 else "-" if d == 0 else "blank" for d in directions]
    direction_df = pd.DataFrame({"condition": data.condition_cols, "directional_expectation": direction_symbols})
    c1, c2 = st.columns([1.0, 1.4])
    with c1:
        st.markdown(f"**{_t(lang, 'direction_matrix')}**")
        display_dataframe(direction_df, height=250)
        st.caption(_t(lang, "direction_tip"))
    with c2:
        if len(conflicts) == 0:
            st.success(_t(lang, "no_conflicts"))
        else:
            st.warning(_t(lang, "has_conflicts", n=len(conflicts)))
        display_dataframe(frames.get("Direction_Check", pd.DataFrame()), height=300)
    pairs = conflict_options(data, directions)
    if pairs:
        st.markdown(f"**{_t(lang, 'conflict_path')}**")
        pick = st.selectbox(
            _t(lang, "conflict_pair"),
            list(range(len(pairs))),
            format_func=lambda i: f"{minterm_to_config(pairs[i][0], data.condition_cols)} → {minterm_to_config(pairs[i][1], data.condition_cols)}",
        )
        p, n = pairs[pick]
        fig = conflict_path_figure(data.universe, directions, p, n, data.condition_cols)
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step2_direction_conflict_path")


def render_step_3(lang: str, data, complex_covers, pars_covers, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step3_title", "step3_why")

    tab_complex, tab_pars = st.tabs([
        _t(lang, "complex_pi_chart_tab"),
        _t(lang, "parsimonious_pi_chart_tab"),
    ])

    with tab_complex:
        fig = pi_chart_figure(lang, data, set(), _t(lang, "complex_pi_chart"))
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step3_complex_pi_chart", width=1900, height=1250)
        st.caption(_t(lang, "complex_pi_chart_caption"))
        c1, c2 = st.columns([1.1, 1.0])
        with c1:
            st.markdown(f"**{_t(lang, 'complex_cover_table')}**")
            display_dataframe(frames.get("Complex_Covers", pd.DataFrame()), height=360)
        with c2:
            if complex_covers:
                idx = st.selectbox(
                    _t(lang, "selected_complex_cover"),
                    list(range(len(complex_covers))),
                    format_func=lambda i: f"C{i+1}: {cover_to_expr(complex_covers[i], data.condition_cols)}",
                    key="selected_complex_cover_idx",
                )
                st.markdown(f"**{_t(lang, 'selected_complex_cover_terms')}**")
                display_dataframe(selected_cover_chart(lang, data, complex_covers, idx), height=300)
        with st.expander("Complex PI-chart source table", expanded=False):
            display_dataframe(frames.get("Complex_PI_Chart", pd.DataFrame()), height=420)

    with tab_pars:
        fig = pi_chart_figure(lang, data, data.R, _t(lang, "parsimonious_pi_chart"))
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step3_parsimonious_pi_chart", width=1900, height=1250)
        st.caption(_t(lang, "parsimonious_pi_chart_caption"))
        c1, c2 = st.columns([1.1, 1.0])
        with c1:
            st.markdown(f"**{_t(lang, 'parsimonious_cover_table')}**")
            display_dataframe(frames.get("Parsimonious_Covers", pd.DataFrame()), height=360)
        with c2:
            if pars_covers:
                idx = st.selectbox(
                    _t(lang, "selected_parsimonious_cover"),
                    list(range(len(pars_covers))),
                    format_func=lambda i: f"S{i+1}: {cover_to_expr(pars_covers[i], data.condition_cols)}",
                    key="selected_parsimonious_cover_idx",
                )
                st.markdown(f"**{_t(lang, 'selected_parsimonious_cover_terms')}**")
                display_dataframe(selected_cover_chart(lang, data, pars_covers, idx), height=300)
        with st.expander("Parsimonious PI-chart source table", expanded=False):
            display_dataframe(frames.get("Parsimonious_PI_Chart", pd.DataFrame()), height=420)

def render_step_4(lang: str, data, pars_covers, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step4_title", "step4_why")
    c1, c2 = st.columns([1.0, 1.0])
    with c1:
        fig = boundary_size_figure(lang, frames)
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step4_boundary_size", width=1800, height=1100)
    with c2:
        if len(pars_covers) > 1:
            fig = boundary_overlap_figure(lang, data, pars_covers)
            st.plotly_chart(fig, use_container_width=True)
            render_figure_downloads(fig, "step4_boundary_overlap")
    with st.expander(_t(lang, "boundary_table"), expanded=False):
        display_dataframe(frames.get("Parsimonious_Covers", pd.DataFrame()), height=420)


def render_step_5(lang: str, data, directions, complex_covers, pars_covers, pair_results, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step5_title", "step5_why")
    render_audit_card(lang, diagnose_intermediate(lang, pars_covers, pair_results))
    st.markdown(f"**{_t(lang, 'path_stability_audit')}**")
    fig = path_stability_figure(lang, frames)
    st.plotly_chart(fig, use_container_width=True)
    render_figure_downloads(fig, "figure4_path_stability", width=1900, height=1250)
    path_df = frames.get("Path_Stability", pd.DataFrame())
    if not path_df.empty:
        p1, p2 = st.columns([1.0, 1.0])
        with p1:
            st.markdown(f"**{_t(lang, 'stable_paths')}**")
            stable_paths = path_df[path_df["stability_class"] == "stable_core_path"]
            display_dataframe(stable_paths, height=220)
        with p2:
            st.markdown(f"**{_t(lang, 'sensitive_paths')}**")
            sensitive_paths = path_df[path_df["stability_class"] == "cover_sensitive_path"]
            display_dataframe(sensitive_paths, height=220)
        with st.expander(_t(lang, "path_stability_table"), expanded=False):
            display_dataframe(path_df, height=360)

    c1, c2 = st.columns([1.0, 1.0])
    with c1:
        st.markdown(f"**{_t(lang, 'unique_intermediate_records')}**")
        display_dataframe(frames.get("Unique_Intermediates", pd.DataFrame()), height=320)
    with c2:
        st.markdown(f"**{_t(lang, 'all_intermediate_records')}**")
        df = frames.get("Intermediate_All", pd.DataFrame())
        cols = [c for c in ["record_id", "cover_pair", "complex_id", "parsimonious_id", "intermediate_expr", "|B_j|", "|P∪E_ij|", "|E_ij|", "|G^A_ij|", "|G^B_ij|"] if c in df.columns]
        display_dataframe(df[cols] if not df.empty else df, height=320)

    if len(data.condition_cols) <= 10 and pair_results:
        st.markdown(f"**{_t(lang, 'term_pair_view')}**")
        rec_idx = st.selectbox(
            _t(lang, "intermediate_record"),
            list(range(len(pair_results))),
            format_func=lambda i: f"record {i+1}: {pair_results[i].intermediate_expr}",
            key="term_pair_record",
        )
        r = pair_results[rec_idx]
        C = complex_covers[r.complex_id - 1]
        S = pars_covers[r.parsimonious_id - 1]
        pair_options = []
        for ci, c in enumerate(C):
            for si, s in enumerate(S):
                if gamma(c, data.universe) <= gamma(s, data.universe):
                    pair_options.append((ci, si, c, s))
        if not pair_options:
            st.info(_t(lang, "no_eligible_pair"))
        else:
            pick = st.selectbox(
                _t(lang, "term_pair"),
                list(range(len(pair_options))),
                format_func=lambda i: f"{term_to_expr(pair_options[i][2], data.condition_cols)} → {term_to_expr(pair_options[i][3], data.condition_cols)}",
                key="term_pair_pick",
            )
            _, _, cterm, sterm = pair_options[pick]
            fig = term_pair_subgraph(data.universe, directions, cterm, sterm, data.condition_cols, data.P, data.N, r.used_remainders, r.GA, r.GB)
            st.plotly_chart(fig, use_container_width=True)
            render_figure_downloads(fig, "step5_term_pair_local_graph")
    if len(data.condition_cols) <= 7 and pair_results:
        with st.expander(_t(lang, "overall_hasse"), expanded=False):
            r = pair_results[0]
            G = directional_hasse_graph(data.universe, directions)
            fig = graph_figure(G, data.condition_cols, data.P, data.N, r.used_remainders, r.GA, r.GB, title=_t(lang, "overall_hasse"))
            st.plotly_chart(fig, use_container_width=True)
            render_figure_downloads(fig, "step5_overall_hasse")
    elif len(data.condition_cols) > 7:
        st.info(_t(lang, "hasse_disabled_7"))


def render_step_6(lang: str, data, pair_results, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step6_title", "step6_why")
    render_audit_card(lang, diagnose_remainder_status(lang, frames))
    if pair_results:
        rec_idx = st.selectbox(
            _t(lang, "intermediate_record"),
            list(range(len(pair_results))),
            format_func=lambda i: f"record {i+1}: {pair_results[i].intermediate_expr}",
            key="flow_record",
        )
        record = pair_results[rec_idx]
        st.write(f"C{record.complex_id}: {record.complex_expr} · S{record.parsimonious_id}: {record.parsimonious_expr}")
        _, total, score = core.selected_dependence(
            record.used_remainders, core.record_frequencies(pair_results), len(pair_results))
        from sensitivity import show_dependence
        show_dependence(st, lang == "zh", score, total, len(pair_results))
        fig = remainder_flow_figure(lang, record, data)
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "step6_remainder_flow")
    fig = ga_gb_figure(lang, frames)
    st.plotly_chart(fig, use_container_width=True)
    render_figure_downloads(fig, "step6_ga_gb_counts")
    status_df = frames.get("Remainder_Status", pd.DataFrame())
    if not status_df.empty:
        fig = remainder_status_heatmap(status_df, title=_t(lang, "status_heatmap"), language=lang, base_font_size=18)
        st.plotly_chart(fig, use_container_width=True)
        render_figure_downloads(fig, "figure5_remainder_status")
    with st.expander(_t(lang, "status_table"), expanded=False):
        display_dataframe(status_df, height=460)
    with st.expander(_t(lang, "stability_summary"), expanded=False):
        display_dataframe(frames.get("Stability_Summary", pd.DataFrame()), height=420)

    st.markdown(f"**{_t(lang, 'minterm_stability_audit')}**")
    st.caption(_t(lang, "stable_minterms_note"))
    fig = minterm_stability_figure(lang, frames)
    st.plotly_chart(fig, use_container_width=True)
    render_figure_downloads(fig, "step6_minterm_stability")
    minterm_df = frames.get("Minterm_Stability", pd.DataFrame())
    if not minterm_df.empty:
        stable_in = minterm_df[minterm_df["stability_class"] == "stable_in_UT"].copy()
        sensitive = minterm_df[minterm_df["stability_class"] == "sensitive_UT_membership"].copy()
        m1, m2 = st.columns([1.0, 1.0])
        with m1:
            st.markdown(f"**{_t(lang, 'stable_minterms')}**")
            display_dataframe(stable_in, height=260)
        with m2:
            st.markdown(f"**{_t(lang, 'sensitive_minterms')}**")
            display_dataframe(sensitive, height=260)
        with st.expander(_t(lang, "minterm_stability_table"), expanded=False):
            display_dataframe(minterm_df, height=460)


def render_step_7(lang: str, data, complex_covers, pars_covers, pair_results, conflicts, report_bytes, frames: Dict[str, pd.DataFrame]) -> None:
    show_step_header(lang, "step7_title", "step7_why")
    diagnostics = collect_audit_diagnostics(lang, pars_covers, pair_results, conflicts, frames)
    st.markdown(f"**{_t(lang, 'audit_summary')}**")
    display_dataframe(diagnostics_table(lang, diagnostics), height=280)
    for d in diagnostics:
        render_audit_card(lang, d)
    st.markdown(f"**{_t(lang, 'report_note')}**")
    for item in automatic_summary(lang, data, complex_covers, pars_covers, pair_results, conflicts):
        st.markdown(f"- {item}")
    st.download_button(
        _t(lang, "download_excel"),
        data=report_bytes,
        file_name="fsqca_logical_remainder_audit_report.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        type="primary",
    )
    st.markdown(f"**{_t(lang, 'excel_sheets')}**")
    st.write(", ".join(frames.keys()))
    with st.expander(_t(lang, "show_support_tables"), expanded=False):
        sheet = st.selectbox("sheet", list(frames.keys()), label_visibility="collapsed")
        display_dataframe(frames[sheet], height=460)
    st.info(_t(lang, "rerun_notice"))


# ---------------------------------------------------------------------------
# Main app
# ---------------------------------------------------------------------------


def main() -> None:
    init_state()
    lang = get_language()
    zh = lang == "zh"
    modes = ["余项敏感性", "完整路径审查"] if zh else ["Remainder sensitivity", "Full path audit"]
    if st.sidebar.radio("分析模式" if zh else "Mode", modes) == modes[0]:
        from sensitivity import panel
        panel(st, zh)
        return
    st.title(_t(lang, "app_title"))
    st.markdown(_t(lang, "app_intro"))

    with st.sidebar:
        st.header(_t(lang, "sidebar_input"))
        uploaded = st.file_uploader(_t(lang, "upload_csv"), type=["csv"], key="truth_table_upload")
        st.header(_t(lang, "sidebar_params"))
        use_outcome = st.checkbox(_t(lang, "use_outcome"), value=True, key="use_outcome")
        frequency_cutoff = st.number_input(_t(lang, "frequency_cutoff"), min_value=0.0, value=1.0, step=1.0, key="frequency_cutoff")
        raw_cutoff = st.number_input(_t(lang, "raw_cutoff"), min_value=0.0, max_value=1.0, value=0.80, step=0.01, key="raw_cutoff")
        pri_cutoff = st.number_input(_t(lang, "pri_cutoff"), min_value=0.0, max_value=1.0, value=0.70, step=0.01, key="pri_cutoff")
        max_covers = st.number_input(_t(lang, "max_covers"), min_value=1, value=100000, step=1000, key="max_covers")
        st.caption(_t(lang, "param_caption"))

    if uploaded is None:
        st.info(_t(lang, "upload_info"))
        return

    with tempfile.TemporaryDirectory() as td:
        preview_path = Path(td) / "table.csv"
        preview_path.write_bytes(uploaded.getvalue())
        try:
            preview_data = load_truth_table(
                preview_path,
                frequency_cutoff=frequency_cutoff,
                consistency_cutoff=raw_cutoff,
                pri_cutoff=pri_cutoff,
                use_outcome_column=use_outcome,
            )
        except Exception as exc:
            st.error(f"{_t(lang, 'read_error')}: {exc}")
            return

    with st.sidebar:
        st.header(_t(lang, "sidebar_directions"))
        st.caption(_t(lang, "direction_tip"))
        directions: List[Optional[int]] = []
        for c in preview_data.condition_cols:
            val = st.selectbox(str(c), ["+", "-", "blank"], index=0, key=f"dir_{c}")
            directions.append(1 if val == "+" else 0 if val == "-" else None)
        run = st.button(_t(lang, "run_analysis"), type="primary", use_container_width=True)

    key = (uploaded.getvalue(), tuple(directions), use_outcome, frequency_cutoff, raw_cutoff, pri_cutoff, max_covers)
    if st.session_state.get("last_input") != key or run:
        st.session_state.pop("analysis", None)
        st.session_state["last_input"] = key
    if run or "analysis" not in st.session_state:
        if run:
            try:
                st.session_state["analysis"] = run_analysis(
                    uploaded,
                    frequency_cutoff,
                    raw_cutoff,
                    pri_cutoff,
                    use_outcome,
                    directions,
                    int(max_covers),
                )
                st.session_state.workflow_step = 0
            except Exception as exc:
                st.exception(exc)
                return
        else:
            st.info(_t(lang, "set_run_info"))
            st.markdown(f"**{_t(lang, 'detected_columns')}**")
            st.json({
                _t(lang, "conditions"): preview_data.condition_cols,
                _t(lang, "outcome"): preview_data.outcome_col,
                "number": preview_data.number_col,
                "raw consistency": preview_data.raw_col,
                "PRI": preview_data.pri_col,
            })
            return

    data, directions, complex_covers, pars_covers, pair_results, conflicts, report_bytes, frames = st.session_state["analysis"]

    render_stepper(lang)
    step = int(st.session_state.workflow_step)
    if step == 0:
        render_step_1(lang, data, frames)
    elif step == 1:
        render_step_2(lang, data, directions, conflicts, frames)
    elif step == 2:
        render_step_3(lang, data, complex_covers, pars_covers, frames)
    elif step == 3:
        render_step_4(lang, data, pars_covers, frames)
    elif step == 4:
        render_step_5(lang, data, directions, complex_covers, pars_covers, pair_results, frames)
    elif step == 5:
        render_step_6(lang, data, pair_results, frames)
    else:
        render_step_7(lang, data, complex_covers, pars_covers, pair_results, conflicts, report_bytes, frames)
    navigation_buttons(lang)


if __name__ == "__main__":
    main()
