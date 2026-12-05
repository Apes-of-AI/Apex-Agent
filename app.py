"""
APEX — AI Opportunity Intelligence
Apes of AI

MODULES:
1. SAM.gov Opportunity Discovery
2. Opportunity Scoring and Ranking
3. Opportunity Intelligence Reports
4. Solicitation PDF Analysis
5. Solicitation Intelligence Reports
6. System Audit Logging

Read-only research and decision-support system.
"""

from __future__ import annotations

import csv
import html as html_lib
import json
import os
import tempfile

from datetime import datetime, timezone

import gradio as gr

from sam_gov import (
    SAMGovError,
    search_opportunities,
    get_opportunity_summary,
)

from analyzer import analyze_opportunities

from solicitation_analyzer import (
    SolicitationError,
    analyze_solicitation_pdf,
)

from reports import save_solicitation_report

from llm_analyzer import analyze_solicitation_with_ai

from audit import (
    log_event,
    read_audit_log,
    get_audit_summary,
    export_audit_json,
)


# ==================================================
# OPTIONAL WORD EXPORT
# ==================================================

try:
    from docx import Document
    from docx.shared import Pt, RGBColor
    DOCX_AVAILABLE = True
except ImportError:
    DOCX_AVAILABLE = False
    Document = None
    Pt = None
    RGBColor = None


# ==================================================
# CONFIGURATION
# ==================================================

APP_NAME = "APEX"
COMPANY_NAME = "Apes of AI"

TABLE_HEADERS = [
    "Opportunity",
    "Agency",
    "Score",
    "Priority Recommendation",
    "Deadline Status",
    "NAICS",
    "Notice Type",
    "SAM.gov Link",
]


# ==================================================
# THEME + CSS
# ==================================================

APEX_THEME = gr.themes.Base(
    primary_hue=gr.themes.colors.green,
    secondary_hue=gr.themes.colors.purple,
    neutral_hue=gr.themes.colors.gray,
    font=[
        gr.themes.GoogleFont("Inter"),
        gr.themes.Font("ui-sans-serif"),
        gr.themes.Font("system-ui"),
        gr.themes.Font("-apple-system"),
        gr.themes.Font("sans-serif"),
    ],
    font_mono=[
        gr.themes.GoogleFont("JetBrains Mono"),
        gr.themes.Font("ui-monospace"),
        gr.themes.Font("SFMono-Regular"),
        gr.themes.Font("monospace"),
    ],
).set(
    body_background_fill="#0a0e14",
    body_background_fill_dark="#0a0e14",
    background_fill_primary="#0a0e14",
    background_fill_primary_dark="#0a0e14",
    background_fill_secondary="#0f141c",
    background_fill_secondary_dark="#0f141c",
    block_background_fill="#121820",
    block_background_fill_dark="#121820",
    block_border_color="#232c3b",
    block_border_color_dark="#232c3b",
    block_label_background_fill="#121820",
    block_label_background_fill_dark="#121820",
    block_label_text_color="#8b949e",
    block_label_text_color_dark="#8b949e",
    block_title_text_color="#e6edf3",
    block_title_text_color_dark="#e6edf3",
    body_text_color="#e6edf3",
    body_text_color_dark="#e6edf3",
    body_text_color_subdued="#8b949e",
    body_text_color_subdued_dark="#8b949e",
    input_background_fill="#0f141c",
    input_background_fill_dark="#0f141c",
    input_border_color="#232c3b",
    input_border_color_dark="#232c3b",
    input_placeholder_color="#5b6673",
    input_placeholder_color_dark="#5b6673",
    table_border_color="#232c3b",
    table_border_color_dark="#232c3b",
    table_even_background_fill="#121820",
    table_even_background_fill_dark="#121820",
    table_odd_background_fill="#0f141c",
    table_odd_background_fill_dark="#0f141c",
    table_row_focus="rgba(16,185,129,0.10)",
    table_row_focus_dark="rgba(16,185,129,0.10)",
    button_primary_background_fill="linear-gradient(135deg, #10b981 0%, #06b6d4 100%)",
    button_primary_background_fill_dark="linear-gradient(135deg, #10b981 0%, #06b6d4 100%)",
    button_primary_text_color="#ffffff",
    button_primary_text_color_dark="#ffffff",
    button_secondary_background_fill="#1a2130",
    button_secondary_background_fill_dark="#1a2130",
    button_secondary_text_color="#e6edf3",
    button_secondary_text_color_dark="#e6edf3",
    button_secondary_border_color="#232c3b",
    button_secondary_border_color_dark="#232c3b",
)

APEX_CSS = """
/* ---------- RESET / SAFETY ---------- */
*, *::before, *::after {
  box-sizing: border-box !important;
}

html {
  -webkit-text-size-adjust: 100% !important;
  text-size-adjust: 100% !important;
}

body {
  overflow-x: hidden !important;
}

:root {
  --apex-bg: #0a0e14;
  --apex-surface: #121820;
  --apex-surface-2: #161d29;
  --apex-border: #232c3b;
  --apex-text: #e6edf3;
  --apex-muted: #8b949e;
  --apex-emerald: #10b981;
  --apex-cyan: #06b6d4;
  --apex-violet: #8b5cf6;
  --apex-amber: #f59e0b;
  --apex-red: #ef4444;
}

:root,
body,
.gradio-container,
.gradio-container .table-wrap,
.gradio-container [data-testid="dataframe"],
.gradio-container .apex-dataframe {
  --table-border-color: #232c3b !important;
  --table-even-background-fill: #121820 !important;
  --table-odd-background-fill: #0f141c !important;
  --table-row-focus: rgba(16,185,129,0.10) !important;
  --background-fill-primary: #0f141c !important;
  --background-fill-secondary: #121820 !important;
  --block-background-fill: #121820 !important;
  --block-border-color: #232c3b !important;
  --border-color-primary: #232c3b !important;
}

html, body {
  background: var(--apex-bg) !important;
  -webkit-tap-highlight-color: rgba(16,185,129,0.15);
}

.gradio-container {
  max-width: 1360px !important;
  margin: 0 auto !important;
  padding: 0 20px !important;
  color: var(--apex-text) !important;
  background:
    radial-gradient(1200px 600px at 10% -10%, rgba(16,185,129,0.10), transparent 60%),
    radial-gradient(1000px 500px at 90% 0%, rgba(139,92,246,0.10), transparent 60%),
    var(--apex-bg) !important;
  font-family: 'Inter', system-ui, -apple-system, sans-serif !important;
  width: 100% !important;
}

/* ---------- HERO ---------- */
#apex-hero {
  position: relative;
  padding: 52px 44px;
  border-radius: 26px;
  margin: 26px 0 10px;
  overflow: hidden;
  background:
    radial-gradient(800px 320px at 0% 0%, rgba(16,185,129,0.22), transparent 60%),
    radial-gradient(700px 320px at 100% 100%, rgba(139,92,246,0.20), transparent 60%),
    linear-gradient(135deg, #0f1720 0%, #121820 100%);
  border: 1px solid var(--apex-border);
}
#apex-hero::before {
  content: "";
  position: absolute;
  inset: 0;
  background-image:
    linear-gradient(rgba(255,255,255,0.035) 1px, transparent 1px),
    linear-gradient(90deg, rgba(255,255,255,0.035) 1px, transparent 1px);
  background-size: 44px 44px;
  pointer-events: none;
}
#apex-hero .apex-eyebrow {
  display: inline-block;
  padding: 7px 14px;
  border-radius: 999px;
  font-size: 11.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  font-weight: 700;
  color: #a7f3d0;
  background: rgba(16,185,129,0.10);
  border: 1px solid rgba(16,185,129,0.35);
  margin-bottom: 22px;
}
#apex-hero h1 {
  font-size: 60px;
  line-height: 1.02;
  margin: 0 0 14px;
  font-weight: 900;
  letter-spacing: -0.035em;
  background: linear-gradient(135deg, #ffffff 0%, #a7f3d0 45%, #c4b5fd 100%);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
#apex-hero .apex-tagline {
  color: var(--apex-muted);
  font-size: 17px;
  max-width: 740px;
  line-height: 1.62;
  margin: 0 0 26px;
}
.apex-chips {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}
.apex-chip {
  padding: 9px 15px;
  border-radius: 999px;
  font-size: 13px;
  font-weight: 600;
  color: var(--apex-text);
  background: rgba(255,255,255,0.03);
  border: 1px solid var(--apex-border);
  backdrop-filter: blur(6px);
}
.apex-chip .dot {
  display: inline-block;
  width: 8px;
  height: 8px;
  border-radius: 50%;
  margin-right: 8px;
  background: var(--apex-emerald);
  box-shadow: 0 0 10px var(--apex-emerald);
  vertical-align: middle;
}

/* ---------- SECTION HEADERS ---------- */
.apex-section { margin: 8px 0 6px; }
.apex-section .apex-num {
  display: inline-block;
  font-family: 'JetBrains Mono', monospace;
  color: var(--apex-emerald);
  font-weight: 700;
  font-size: 11.5px;
  letter-spacing: 0.18em;
  text-transform: uppercase;
  margin-bottom: 6px;
}
.apex-section h2 {
  margin: 0;
  font-size: 22px;
  font-weight: 700;
  color: var(--apex-text);
  letter-spacing: -0.01em;
}
.apex-section p {
  margin: 6px 0 0;
  color: var(--apex-muted);
  font-size: 13.5px;
  line-height: 1.55;
}

/* ---------- CARDS ---------- */
.apex-card {
  padding: 22px !important;
  border-radius: 18px !important;
  background: linear-gradient(180deg, rgba(22,29,41,0.9), rgba(18,24,32,0.9)) !important;
  border: 1px solid var(--apex-border) !important;
  margin-bottom: 16px !important;
  transition: border-color 0.2s ease, box-shadow 0.2s ease;
  width: 100% !important;
  max-width: 100% !important;
  overflow: hidden !important;
}
.apex-card:hover {
  border-color: #2c3747 !important;
  box-shadow: 0 20px 40px -30px rgba(16,185,129,0.35);
}

/* ---------- SUMMARY / STATS ---------- */
.apex-summary {
  padding: 24px;
  border-radius: 18px;
  background: linear-gradient(135deg, rgba(22,29,41,0.92), rgba(18,24,32,0.92));
  border: 1px solid var(--apex-border);
}
.apex-summary-header {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-bottom: 20px;
  flex-wrap: wrap;
}
.apex-summary-header h2 {
  margin: 0;
  font-size: 20px;
  font-weight: 700;
  letter-spacing: -0.01em;
  color: var(--apex-text);
}
.apex-badge {
  padding: 5px 11px;
  border-radius: 8px;
  font-size: 10.5px;
  letter-spacing: 0.14em;
  text-transform: uppercase;
  font-weight: 800;
  color: #a7f3d0;
  background: rgba(16,185,129,0.12);
  border: 1px solid rgba(16,185,129,0.38);
}
.apex-badge.warn {
  color: #fcd34d;
  background: rgba(245,158,11,0.12);
  border-color: rgba(245,158,11,0.38);
}
.apex-badge.error {
  color: #fecaca;
  background: rgba(239,68,68,0.12);
  border-color: rgba(239,68,68,0.38);
}
.apex-stat-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
  gap: 14px;
  margin-bottom: 20px;
}
.apex-stat {
  padding: 18px 20px;
  border-radius: 14px;
  background: rgba(255,255,255,0.02);
  border: 1px solid var(--apex-border);
}
.apex-stat.accent {
  background: linear-gradient(135deg, rgba(16,185,129,0.14), rgba(6,182,212,0.06));
  border-color: rgba(16,185,129,0.4);
}
.apex-stat-value {
  font-family: 'JetBrains Mono', monospace;
  font-size: 32px;
  font-weight: 700;
  color: var(--apex-text);
  line-height: 1;
}
.apex-stat.accent .apex-stat-value {
  background: linear-gradient(135deg, #34d399, #22d3ee);
  -webkit-background-clip: text;
  background-clip: text;
  -webkit-text-fill-color: transparent;
}
.apex-stat-label {
  margin-top: 9px;
  font-size: 11px;
  letter-spacing: 0.1em;
  text-transform: uppercase;
  color: var(--apex-muted);
  font-weight: 600;
}
.apex-priority-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
  margin-bottom: 16px;
}
.apex-pill {
  padding: 8px 14px;
  border-radius: 999px;
  font-size: 12.5px;
  font-weight: 600;
  border: 1px solid var(--apex-border);
  background: rgba(255,255,255,0.02);
}
.apex-pill.high { color: #fca5a5; border-color: rgba(239,68,68,0.4); background: rgba(239,68,68,0.08); }
.apex-pill.moderate { color: #fcd34d; border-color: rgba(245,158,11,0.4); background: rgba(245,158,11,0.08); }
.apex-pill.low { color: #93c5fd; border-color: rgba(59,130,246,0.4); background: rgba(59,130,246,0.08); }
.apex-pill.expired { color: #cbd5e1; border-color: rgba(148,163,184,0.32); }
.apex-disclaimer {
  margin: 0;
  font-size: 12.5px;
  color: var(--apex-muted);
  line-height: 1.55;
}

/* ---------- DATAFRAME ---------- */
.gradio-container .apex-dataframe,
.gradio-container .apex-dataframe > div,
.gradio-container .apex-dataframe .table-wrap,
.gradio-container .apex-dataframe .table-wrap > div,
.gradio-container .apex-dataframe [data-testid="dataframe"],
.gradio-container [data-testid="dataframe"] .table-wrap {
  background: #0f141c !important;
  background-color: #0f141c !important;
  color: #e6edf3 !important;
  border: 1px solid #232c3b !important;
  border-radius: 14px !important;
}
.gradio-container .apex-dataframe table,
.gradio-container .apex-dataframe .table-wrap table,
.gradio-container .apex-dataframe [data-testid="dataframe"] table {
  background: #0f141c !important;
  background-color: #0f141c !important;
  color: #e6edf3 !important;
  border-collapse: separate !important;
  border-spacing: 0 !important;
  width: 100% !important;
}
.gradio-container .apex-dataframe thead,
.gradio-container .apex-dataframe thead tr,
.gradio-container .apex-dataframe thead th,
.gradio-container .apex-dataframe table thead th,
.gradio-container .apex-dataframe [data-testid="dataframe"] thead th {
  background: #161d29 !important;
  background-color: #161d29 !important;
  color: #a7f3d0 !important;
  border-bottom: 1px solid #232c3b !important;
  border-right: 1px solid #232c3b !important;
  border-top: none !important;
  border-left: none !important;
  font-weight: 700 !important;
  font-size: 11.5px !important;
  letter-spacing: 0.08em !important;
  text-transform: uppercase !important;
  padding: 11px 12px !important;
}
.gradio-container .apex-dataframe thead th *,
.gradio-container .apex-dataframe thead tr *,
.gradio-container .apex-dataframe th span,
.gradio-container .apex-dataframe th div {
  background: transparent !important;
  background-color: transparent !important;
  color: #a7f3d0 !important;
  border-color: #232c3b !important;
}
.gradio-container .apex-dataframe thead svg,
.gradio-container .apex-dataframe thead svg * {
  fill: #a7f3d0 !important;
  stroke: #a7f3d0 !important;
  color: #a7f3d0 !important;
}
.gradio-container .apex-dataframe tbody,
.gradio-container .apex-dataframe tbody tr,
.gradio-container .apex-dataframe tbody td,
.gradio-container .apex-dataframe table tbody td,
.gradio-container .apex-dataframe [data-testid="dataframe"] tbody td {
  background: #0f141c !important;
  background-color: #0f141c !important;
  color: #e6edf3 !important;
  border-bottom: 1px solid #1a2130 !important;
  border-right: 1px solid #1a2130 !important;
  border-top: none !important;
  border-left: none !important;
  padding: 10px 12px !important;
  font-size: 13px !important;
}
.gradio-container .apex-dataframe tbody td *,
.gradio-container .apex-dataframe tbody td span,
.gradio-container .apex-dataframe tbody td div,
.gradio-container .apex-dataframe tbody td .cell-wrap {
  background: transparent !important;
  background-color: transparent !important;
  color: #e6edf3 !important;
}
.gradio-container .apex-dataframe tbody tr:nth-child(even),
.gradio-container .apex-dataframe tbody tr:nth-child(even) td,
.gradio-container .apex-dataframe table tbody tr:nth-child(even) td {
  background: #121820 !important;
  background-color: #121820 !important;
}
.gradio-container .apex-dataframe tbody tr:hover,
.gradio-container .apex-dataframe tbody tr:hover td {
  background: rgba(16,185,129,0.10) !important;
  background-color: rgba(16,185,129,0.10) !important;
}
.gradio-container .apex-dataframe td input,
.gradio-container .apex-dataframe td select,
.gradio-container .apex-dataframe td textarea {
  background: #0f141c !important;
  color: #e6edf3 !important;
  border: 1px solid #232c3b !important;
}
.gradio-container .apex-dataframe > label,
.gradio-container .apex-dataframe .label-wrap,
.gradio-container .apex-dataframe .label-wrap *,
.gradio-container [data-testid="dataframe"] > label {
  background: #121820 !important;
  background-color: #121820 !important;
  color: #8b949e !important;
  border-color: #232c3b !important;
}

/* ---------- JSON + ACCORDION ---------- */
.json-holder,
.json-holder > div,
.json-holder .cm-editor,
.json-holder .cm-scroller {
  background: #0f141c !important;
  color: var(--apex-text) !important;
  border-radius: 12px !important;
}
.json-holder .cm-content,
.json-holder .cm-line,
.json-holder .cm-gutterElement {
  color: var(--apex-text) !important;
  background: transparent !important;
}
.json-holder .cm-gutters {
  background: #121820 !important;
  color: #5b6673 !important;
  border-right: 1px solid var(--apex-border) !important;
}
.accordion {
  background: #0f141c !important;
  border: 1px solid var(--apex-border) !important;
  border-radius: 12px !important;
}
.accordion > button,
.accordion .label-wrap {
  background: #121820 !important;
  color: var(--apex-text) !important;
  border-color: var(--apex-border) !important;
}

/* ---------- TABS ---------- */
.tab-nav {
  border-bottom: 1px solid var(--apex-border) !important;
  gap: 4px !important;
  padding: 8px 0 !important;
  background: transparent !important;
}
.tab-nav button {
  border-radius: 10px !important;
  padding: 10px 18px !important;
  font-weight: 600 !important;
  font-size: 14px !important;
  color: var(--apex-muted) !important;
  border: 1px solid transparent !important;
  background: transparent !important;
  transition: all 0.15s ease !important;
}
.tab-nav button:hover {
  color: var(--apex-text) !important;
  background: rgba(255,255,255,0.03) !important;
}
.tab-nav button.selected {
  color: var(--apex-text) !important;
  background: linear-gradient(135deg, rgba(16,185,129,0.16), rgba(139,92,246,0.10)) !important;
  border: 1px solid rgba(16,185,129,0.38) !important;
}

/* ---------- BUTTONS ---------- */
button.primary {
  border: none !important;
  color: #ffffff !important;
  font-weight: 700 !important;
  letter-spacing: 0.01em !important;
  padding: 13px 24px !important;
  border-radius: 12px !important;
  background: linear-gradient(135deg, #10b981 0%, #06b6d4 100%) !important;
  box-shadow: 0 12px 30px -12px rgba(16,185,129,0.7) !important;
  transition: transform 0.15s ease, box-shadow 0.15s ease !important;
  touch-action: manipulation !important;
}
button.primary:hover {
  transform: translateY(-1px);
  box-shadow: 0 16px 36px -12px rgba(16,185,129,0.9) !important;
}
button.secondary {
  border-radius: 12px !important;
  font-weight: 600 !important;
  padding: 12px 20px !important;
  border: 1px solid var(--apex-border) !important;
  background: var(--apex-surface-2) !important;
  color: var(--apex-text) !important;
  transition: border-color 0.15s ease, background 0.15s ease !important;
  touch-action: manipulation !important;
}
button.secondary:hover {
  border-color: #2c3747 !important;
  background: #1a2230 !important;
}

/* ---------- FOOTER ---------- */
#apex-footer {
  margin-top: 44px;
  padding: 30px 0 56px;
  border-top: 1px solid var(--apex-border);
  color: var(--apex-muted);
  font-size: 13px;
  line-height: 1.6;
  text-align: center;
}
#apex-footer .apex-footer-brand {
  font-weight: 800;
  letter-spacing: 0.02em;
  color: var(--apex-text);
}
#apex-footer a { color: var(--apex-emerald); text-decoration: none; }
#apex-footer a:hover { text-decoration: underline; }

::-webkit-scrollbar { width: 10px; height: 10px; }
::-webkit-scrollbar-track { background: #0f141c; }
::-webkit-scrollbar-thumb { background: #232c3b; border-radius: 8px; }
::-webkit-scrollbar-thumb:hover { background: #2f3a4d; }

/* ================================================================
   MOBILE BREAKPOINTS
   ================================================================ */

@media (max-width: 768px) {
  /* Hide Gradio's built-in footer bar (we have our own) */
  .gradio-container > footer,
  footer[class*="svelte"],
  footer[class*="footer"] {
    display: none !important;
  }

  .gradio-container {
    padding: 0 10px !important;
    max-width: 100vw !important;
    overflow-x: hidden !important;
  }

  /* ---------- STACK ALL gr.Row ---------- */
  .apex-row,
  .apex-row[class*="wrap"],
  [class*="row"].apex-row {
    flex-direction: column !important;
    flex-wrap: nowrap !important;
    gap: 10px !important;
    align-items: stretch !important;
    width: 100% !important;
  }
  .apex-row > *,
  .apex-row > * > * {
    width: 100% !important;
    max-width: 100% !important;
    min-width: 0 !important;
    flex: 0 0 auto !important;
    flex-grow: 0 !important;
    flex-shrink: 0 !important;
  }

  /* ---------- HERO ---------- */
  #apex-hero {
    padding: 26px 18px !important;
    border-radius: 16px !important;
    margin: 10px 0 6px !important;
  }
  #apex-hero .apex-eyebrow {
    font-size: 9.5px !important;
    padding: 5px 9px !important;
    letter-spacing: 0.1em !important;
    margin-bottom: 12px !important;
    display: block !important;
    width: fit-content !important;
  }
  #apex-hero h1 {
    font-size: 38px !important;
    margin-bottom: 8px !important;
  }
  #apex-hero .apex-tagline {
    font-size: 14px !important;
    line-height: 1.5 !important;
    margin-bottom: 14px !important;
  }
  .apex-chips {
    flex-direction: column !important;
    gap: 6px !important;
    align-items: stretch !important;
  }
  .apex-chip {
    display: flex !important;
    align-items: center !important;
    width: 100% !important;
    font-size: 11.5px !important;
    padding: 8px 12px !important;
  }
  .apex-chip .dot {
    width: 7px !important;
    height: 7px !important;
    margin-right: 8px !important;
    flex-shrink: 0 !important;
  }

  /* ---------- CARDS ---------- */
  .apex-card {
    padding: 14px !important;
    border-radius: 14px !important;
    margin-bottom: 10px !important;
  }
  .apex-section h2 { font-size: 17px !important; }
  .apex-section p { font-size: 12px !important; line-height: 1.5 !important; }
  .apex-section .apex-num { font-size: 9.5px !important; letter-spacing: 0.12em !important; }

  /* ---------- SUMMARY / STATS ---------- */
  .apex-summary {
    padding: 14px !important;
    border-radius: 14px !important;
  }
  .apex-summary-header {
    gap: 8px !important;
    margin-bottom: 12px !important;
  }
  .apex-summary-header h2 {
    font-size: 16px !important;
    flex-basis: 100% !important;
    margin-top: 4px !important;
  }
  .apex-badge { font-size: 9px !important; padding: 4px 8px !important; }
  .apex-stat-grid {
    grid-template-columns: repeat(2, 1fr) !important;
    gap: 8px !important;
    margin-bottom: 12px !important;
  }
  .apex-stat {
    padding: 12px !important;
    border-radius: 10px !important;
  }
  .apex-stat-value { font-size: 22px !important; }
  .apex-stat-label {
    font-size: 9px !important;
    margin-top: 4px !important;
    letter-spacing: 0.04em !important;
  }
  .apex-priority-row { gap: 5px !important; margin-bottom: 10px !important; }
  .apex-pill { font-size: 10.5px !important; padding: 5px 9px !important; }
  .apex-disclaimer { font-size: 11px !important; line-height: 1.45 !important; }

  /* ---------- FULL WIDTH BUTTONS ---------- */
  .apex-card button.primary,
  .apex-card button.secondary {
    width: 100% !important;
    padding: 13px 14px !important;
    font-size: 14px !important;
    min-height: 44px !important;
  }

  /* ---------- INPUTS (16px prevents iOS zoom) ---------- */
  .gradio-container input[type="text"],
  .gradio-container input[type="number"],
  .gradio-container input[type="email"],
  .gradio-container input[type="search"],
  .gradio-container textarea,
  .gradio-container select {
    font-size: 16px !important;
    width: 100% !important;
    min-height: 44px !important;
  }

  /* Full-width components inside cards */
  .apex-card .wrap,
  .apex-card [data-testid="block-label"],
  .apex-card label {
    width: 100% !important;
    max-width: 100% !important;
  }

  /* Slider — full width + easier thumb */
  .apex-card input[type="range"] {
    width: 100% !important;
    height: 28px !important;
  }

  /* ---------- DATA TABLES — HORIZONTAL SCROLL ---------- */
  .gradio-container .apex-dataframe,
  .gradio-container .apex-dataframe .table-wrap,
  .gradio-container [data-testid="dataframe"],
  .gradio-container [data-testid="dataframe"] .table-wrap {
    overflow-x: auto !important;
    overflow-y: auto !important;
    max-height: 70vh !important;
    -webkit-overflow-scrolling: touch !important;
    width: 100% !important;
    max-width: 100% !important;
  }
  .gradio-container .apex-dataframe table,
  .gradio-container [data-testid="dataframe"] table {
    min-width: 880px !important;
    table-layout: auto !important;
  }
  .gradio-container .apex-dataframe thead th,
  .gradio-container .apex-dataframe tbody td {
    white-space: nowrap !important;
  }

  /* ---------- TABS — HORIZONTAL SCROLL ---------- */
  .tab-nav,
  .gradio-container [role="tablist"] {
    overflow-x: auto !important;
    flex-wrap: nowrap !important;
    -webkit-overflow-scrolling: touch !important;
    scrollbar-width: thin !important;
    padding: 6px 0 !important;
    width: 100% !important;
    max-width: 100% !important;
  }
  .tab-nav button,
  .gradio-container [role="tablist"] button {
    flex-shrink: 0 !important;
    white-space: nowrap !important;
    padding: 9px 14px !important;
    font-size: 13px !important;
    min-height: 40px !important;
  }

  /* ---------- FOOTER ---------- */
  #apex-footer {
    margin-top: 24px !important;
    padding: 18px 8px 28px !important;
    font-size: 11.5px !important;
  }
  #apex-footer p {
    padding: 0 4px !important;
    margin: 8px 0 !important;
  }

  /* ---------- HIDE SOME GRADIO CHROME ---------- */
  .gradio-container .built-with,
  .gradio-container .show-api,
  .gradio-container .show-info,
  .gradio-container .settings,
  .gradio-container div[class*="api-button"] {
    display: none !important;
  }
}

@media (max-width: 480px) {
  #apex-hero { padding: 22px 14px !important; }
  #apex-hero h1 {
    font-size: 32px !important;
    letter-spacing: -0.03em !important;
  }
  #apex-hero .apex-tagline { font-size: 13px !important; }
  #apex-hero .apex-eyebrow { font-size: 9px !important; }

  .apex-stat-grid { grid-template-columns: 1fr !important; }
  .apex-stat-value { font-size: 24px !important; }

  .apex-card { padding: 12px !important; }

  .gradio-container { padding: 0 8px !important; }
}
"""


# ==================================================
# AUDIT HELPER
# ==================================================

def record_audit_event(event_type, status="SUCCESS", details=None):
    """Record an event without interrupting the app on failure."""

    try:
        log_event(
            event_type=event_type,
            status=status,
            details=details or {},
        )
    except Exception as exc:
        print(f"APEX AUDIT WARNING: {exc}")


# ==================================================
# WORD DOCUMENT BUILDERS
# ==================================================

def _require_docx():
    """Raise a clear error if python-docx isn't installed."""
    if not DOCX_AVAILABLE:
        raise gr.Error(
            "Word document export requires the `python-docx` package. "
            "Add `python-docx>=1.1.0` to your requirements.txt and restart."
        )


def _docx_kv_table(doc, data):
    """Add a 2-column key/value table to a Word document."""
    table = doc.add_table(rows=0, cols=2)
    try:
        table.style = "Light Grid Accent 1"
    except KeyError:
        table.style = "Table Grid"
    for key, value in data.items():
        row = table.add_row().cells
        row[0].text = str(key)
        row[1].text = str(value)
    return table


def _docx_json_walk(doc, data, level=2):
    """Recursively add JSON-shaped data to a Word document."""
    level = min(level, 4)

    if isinstance(data, dict):
        for key, value in data.items():
            if isinstance(key, str) and key.startswith("_"):
                continue
            heading = str(key).replace("_", " ").strip().title()
            doc.add_heading(heading or "Section", level=level)
            _docx_json_walk(doc, value, level + 1)

    elif isinstance(data, list):
        for item in data:
            if isinstance(item, (dict, list)):
                _docx_json_walk(doc, item, level)
            else:
                doc.add_paragraph(str(item), style="List Bullet")

    else:
        text = str(data).strip()
        if text:
            doc.add_paragraph(text)


def _docx_header(doc, title):
    """Add a consistent branded header to a Word document."""
    doc.add_heading(title, level=0)

    meta = doc.add_paragraph()
    run = meta.add_run(
        "Apes of AI  ·  APEX  ·  Generated "
        + datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    )
    run.font.size = Pt(9)
    run.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)


def _docx_disclaimer(doc):
    """Add the APEX decision-support disclaimer at the end of a doc."""
    doc.add_paragraph()
    p = doc.add_paragraph()
    run = p.add_run("Decision Support Notice")
    run.bold = True
    run.font.size = Pt(10)
    run.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)

    disclaimer = doc.add_paragraph(
        "APEX provides preliminary opportunity analysis and document extraction. "
        "It does not establish eligibility, guarantee awards, or replace a formal "
        "bid/no-bid review. Verify all solicitation requirements, amendments, "
        "deadlines, security obligations, and submission instructions against the "
        "official government documents."
    )
    for r in disclaimer.runs:
        r.font.size = Pt(9)
        r.font.color.rgb = RGBColor(0x8B, 0x94, 0x9E)


def _build_opportunities_docx(state):
    """Build a Word document from the opportunity search state."""
    doc = Document()
    _docx_header(doc, "APEX Opportunity Intelligence Report")

    analyses = state.get("analyses", [])
    params = state.get("search_parameters", {}) or {}

    doc.add_heading("Search Parameters", level=1)
    _docx_kv_table(doc, {
        "Keyword": params.get("keyword") or "—",
        "NAICS Code": params.get("naics") or "—",
        "Posted Within (Days)": params.get("posted_days", "—"),
        "Result Limit": params.get("result_limit", "—"),
        "Active Only": "Yes" if params.get("active_only") else "No",
        "Opportunities Returned": len(analyses),
    })

    if not analyses:
        doc.add_paragraph("No opportunities were returned by this search.")
        _docx_disclaimer(doc)
        return doc

    high = sum(1 for i in analyses if i.get("recommendation") == "HIGH PRIORITY — REVIEW")
    moderate = sum(1 for i in analyses if i.get("recommendation") == "MODERATE PRIORITY — INVESTIGATE")
    low = sum(1 for i in analyses if i.get("recommendation") == "LOW PRIORITY — MONITOR")
    avg = round(sum(i.get("score", 0) for i in analyses) / len(analyses), 1)

    doc.add_heading("Summary", level=1)
    _docx_kv_table(doc, {
        "High Priority": high,
        "Moderate Priority": moderate,
        "Low Priority": low,
        "Average Score": f"{avg}/100",
    })

    doc.add_heading("Ranked Opportunities", level=1)

    for idx, item in enumerate(analyses, 1):
        doc.add_heading(
            f"{idx}. {item.get('title', 'Untitled Opportunity')}",
            level=2,
        )

        _docx_kv_table(doc, {
            "Agency": item.get("agency", "") or "—",
            "Score": f"{item.get('score', 0)}/100",
            "Recommendation": item.get("recommendation", "") or "—",
            "Deadline Status": item.get("deadline_status", "") or "—",
            "NAICS": item.get("naics_code", "") or "—",
            "Notice Type": item.get("notice_type", "") or "—",
            "Notice ID": item.get("notice_id", "") or "—",
            "SAM.gov Link": item.get("url", "") or "—",
        })

        matched = item.get("matched_keywords") or []
        if matched:
            doc.add_paragraph("Matched Keywords:")
            for kw in matched:
                doc.add_paragraph(str(kw), style="List Bullet")

        reasons = item.get("reasons") or []
        if reasons:
            doc.add_paragraph("Analysis:")
            for r in reasons:
                doc.add_paragraph(str(r), style="List Bullet")

        warnings = item.get("warnings") or []
        if warnings:
            doc.add_paragraph("Warnings:")
            for w in warnings:
                doc.add_paragraph(str(w), style="List Bullet")

        doc.add_paragraph()

    _docx_disclaimer(doc)
    return doc


def _build_solicitation_docx(analysis):
    """Build a Word document from a solicitation analysis dict."""
    doc = Document()
    _docx_header(doc, "APEX Solicitation Intelligence Report")

    doc.add_heading("Document", level=1)
    doc.add_paragraph(analysis.get("filename", "Unknown"))

    quality = analysis.get("document_quality") or analysis.get("quality") or {}
    doc.add_heading("Document Quality", level=1)
    _docx_kv_table(doc, {
        "Total Pages": quality.get("total_pages", 0),
        "Readable Pages": quality.get("readable_pages", 0),
        "Characters Extracted": f"{quality.get('character_count', 0):,}",
    })

    identifiers = analysis.get("identifiers") or {}
    doc.add_heading("Identified Contracting Information", level=1)
    _docx_kv_table(doc, {
        "Solicitation Numbers": ", ".join(identifiers.get("solicitation_numbers") or []) or "Not identified",
        "NAICS Codes": ", ".join(identifiers.get("naics_codes") or []) or "Not identified",
        "PSC Codes": ", ".join(identifiers.get("psc_codes") or []) or "Not identified",
    })

    deadlines = analysis.get("deadline_candidates") or []
    if deadlines:
        doc.add_heading("Deadline Candidates", level=1)
        for d in deadlines:
            if isinstance(d, dict):
                text = d.get("text") or d.get("value") or d.get("date") or str(d)
                doc.add_paragraph(str(text), style="List Bullet")
            else:
                doc.add_paragraph(str(d), style="List Bullet")

    sections = analysis.get("sections") or {}
    if sections:
        doc.add_heading("Document Sections", level=1)
        _docx_json_walk(doc, sections, level=2)

    requirements = analysis.get("requirements") or {}
    if requirements:
        doc.add_heading("Requirements", level=1)
        _docx_json_walk(doc, requirements, level=2)

    notes = analysis.get("review_notes") or []
    if notes:
        doc.add_heading("Human Review Checklist", level=1)
        for note in notes:
            doc.add_paragraph(str(note), style="List Bullet")

    extracted = analysis.get("extracted_text") or ""
    if extracted:
        doc.add_page_break()
        doc.add_heading("Appendix: Extracted Text", level=1)
        p = doc.add_paragraph(extracted[:50000])
        for r in p.runs:
            r.font.size = Pt(9)

    _docx_disclaimer(doc)
    return doc


def _build_ai_analysis_docx(ai_result, source_filename="Unknown"):
    """Build a Word document from an AI analysis result dict."""
    doc = Document()
    _docx_header(doc, "APEX AI Solicitation Intelligence Report")

    doc.add_heading("Source Document", level=1)
    doc.add_paragraph(source_filename)

    metadata = ai_result.get("_apex_metadata", {}) or {}
    if metadata:
        doc.add_heading("Analysis Metadata", level=1)
        _docx_kv_table(doc, {
            "Model": metadata.get("model", "Unknown"),
            "Source Characters": metadata.get("source_characters", 0),
            "Source Truncated": metadata.get("source_truncated", False),
        })

    doc.add_heading("AI Findings", level=1)
    _docx_json_walk(doc, ai_result, level=2)

    _docx_disclaimer(doc)
    return doc


# ==================================================
# HTML / MARKDOWN BUILDERS
# ==================================================

HERO_HTML = """
<div id="apex-hero">
    <span class="apex-eyebrow">Apes of AI &middot; Gov Contracting Intelligence</span>
    <h1>APEX</h1>
    <p class="apex-tagline">
        AI-powered opportunity intelligence for federal contracting.
        Discover, score, and dissect SAM.gov opportunities &mdash; then
        interrogate solicitation PDFs with an AI interpretation layer.
    </p>
    <div class="apex-chips">
        <span class="apex-chip"><span class="dot"></span>SAM.gov Live Search</span>
        <span class="apex-chip"><span class="dot" style="background:#8b5cf6;box-shadow:0 0 10px #8b5cf6;"></span>AI Solicitation Analysis</span>
        <span class="apex-chip"><span class="dot" style="background:#06b6d4;box-shadow:0 0 10px #06b6d4;"></span>Word Report Export</span>
        <span class="apex-chip"><span class="dot" style="background:#f59e0b;box-shadow:0 0 10px #f59e0b;"></span>Decision Support</span>
    </div>
</div>
"""


def section_header(num, title, subtitle=""):
    sub = f"<p>{subtitle}</p>" if subtitle else ""
    return f"""
    <div class="apex-section">
        <span class="apex-num">Section {num}</span>
        <h2>{title}</h2>
        {sub}
    </div>
    """


def _search_summary_html(total, agencies, naics_count, avg_score,
                          high, moderate, low, expired):
    def stat(label, value, accent=False):
        cls = "apex-stat accent" if accent else "apex-stat"
        return f"""
        <div class="{cls}">
            <div class="apex-stat-value">{value}</div>
            <div class="apex-stat-label">{label}</div>
        </div>
        """

    return f"""
    <div class="apex-summary">
        <div class="apex-summary-header">
            <span class="apex-badge">Search Complete</span>
            <h2>Opportunity Intelligence Snapshot</h2>
        </div>
        <div class="apex-stat-grid">
            {stat("Opportunities", total)}
            {stat("Agencies", agencies)}
            {stat("NAICS Codes", naics_count)}
            {stat("Avg Score", f"{avg_score}/100", accent=True)}
        </div>
        <div class="apex-priority-row">
            <div class="apex-pill high">High &middot; {high}</div>
            <div class="apex-pill moderate">Moderate &middot; {moderate}</div>
            <div class="apex-pill low">Low &middot; {low}</div>
            <div class="apex-pill expired">Expired / inconsistent &middot; {expired}</div>
        </div>
        <p class="apex-disclaimer">
            Scores are preliminary decision-support indicators.
            Verify the official notice before pursuing an opportunity.
        </p>
    </div>
    """


def _search_empty_html(search_parameters):
    kw = search_parameters.get("keyword") or ""
    kw_line = (
        f"<br>Keyword: <code>{html_lib.escape(kw)}</code>" if kw else ""
    )
    return f"""
    <div class="apex-summary">
        <div class="apex-summary-header">
            <span class="apex-badge warn">No Results</span>
            <h2>No opportunities found</h2>
        </div>
        <p class="apex-disclaimer">
            Try a broader keyword, a different NAICS code, or a wider posting window.
            {kw_line}
        </p>
    </div>
    """


def _search_error_html(title, message):
    return f"""
    <div class="apex-summary">
        <div class="apex-summary-header">
            <span class="apex-badge error">Error</span>
            <h2>{html_lib.escape(str(title))}</h2>
        </div>
        <p class="apex-disclaimer">{html_lib.escape(str(message))}</p>
    </div>
    """


# ==================================================
# STATE
# ==================================================

def empty_state():
    return {
        "opportunities": [],
        "analyses": [],
        "search_parameters": {},
        "created_at": None,
    }


# ==================================================
# MODULE 1 — OPPORTUNITY DISCOVERY
# ==================================================

def run_search(keyword, naics, posted_days, result_limit, active_only):
    """Retrieve and analyze SAM.gov opportunities."""

    state = empty_state()

    search_parameters = {
        "keyword": keyword or "",
        "naics": naics or "",
        "posted_days": int(posted_days),
        "result_limit": int(result_limit),
        "active_only": bool(active_only),
    }

    try:
        opportunities = search_opportunities(
            keyword=keyword or "",
            naics=naics or "",
            posted_days=int(posted_days),
            limit=int(result_limit),
            active_only=bool(active_only),
        )

        if not opportunities:
            record_audit_event(
                "SAM_GOV_SEARCH",
                details={**search_parameters, "results_found": 0},
            )
            return (
                _search_empty_html(search_parameters),
                [],
                [],
                state,
            )

        analyses = analyze_opportunities(opportunities)
        summary = get_opportunity_summary(opportunities)

        state = {
            "opportunities": opportunities,
            "analyses": analyses,
            "search_parameters": search_parameters,
            "created_at": datetime.now(timezone.utc).isoformat(),
        }

        table = []
        for item in analyses:
            table.append([
                item.get("title", ""),
                item.get("agency", ""),
                item.get("score", 0),
                item.get("recommendation", ""),
                item.get("deadline_status", ""),
                item.get("naics_code", ""),
                item.get("notice_type", ""),
                item.get("url", ""),
            ])

        high_priority = sum(
            item["recommendation"] == "HIGH PRIORITY — REVIEW"
            for item in analyses
        )
        moderate_priority = sum(
            item["recommendation"] == "MODERATE PRIORITY — INVESTIGATE"
            for item in analyses
        )
        low_priority = sum(
            item["recommendation"] == "LOW PRIORITY — MONITOR"
            for item in analyses
        )
        expired = sum(
            item["deadline_status"] in ["Expired", "Date inconsistency"]
            for item in analyses
        )
        average_score = round(
            sum(item["score"] for item in analyses) / len(analyses), 1
        )

        message = _search_summary_html(
            total=summary["total_results"],
            agencies=summary["unique_agencies"],
            naics_count=summary["unique_naics"],
            avg_score=average_score,
            high=high_priority,
            moderate=moderate_priority,
            low=low_priority,
            expired=expired,
        )

        details = [
            {
                "Opportunity": item.get("title"),
                "Notice ID": item.get("notice_id"),
                "Agency": item.get("agency"),
                "Score": item.get("score"),
                "Recommendation": item.get("recommendation"),
                "Deadline Status": item.get("deadline_status"),
                "NAICS": item.get("naics_code"),
                "Notice Type": item.get("notice_type"),
                "Matched Keywords": item.get("matched_keywords"),
                "Reasons": item.get("reasons"),
                "Warnings": item.get("warnings"),
                "SAM.gov Link": item.get("url"),
            }
            for item in analyses
        ]

        record_audit_event(
            "SAM_GOV_SEARCH",
            details={
                **search_parameters,
                "results_found": len(opportunities),
                "high_priority": high_priority,
                "moderate_priority": moderate_priority,
                "low_priority": low_priority,
            },
        )
        record_audit_event(
            "OPPORTUNITY_ANALYSIS",
            details={
                "opportunities_analyzed": len(analyses),
                "average_score": average_score,
            },
        )

        return message, table, details, state

    except SAMGovError as exc:
        record_audit_event(
            "SAM_GOV_SEARCH",
            status="FAILED",
            details={**search_parameters, "error": str(exc)},
        )
        return _search_error_html("SAM.gov search failed", exc), [], [], state

    except Exception as exc:
        record_audit_event(
            "OPPORTUNITY_ANALYSIS",
            status="FAILED",
            details={**search_parameters, "error": str(exc)},
        )
        return _search_error_html("Unexpected application error", exc), [], [], state


# ==================================================
# MODULE 2 — OPPORTUNITY REPORT EXPORTS
# ==================================================

def generate_report(state):
    """Export the latest opportunity analysis as CSV (for Excel)."""

    if not state or not state.get("analyses"):
        raise gr.Error("Run an opportunity search before generating a report.")

    report_directory = tempfile.mkdtemp(prefix="apex_report_")
    filename = os.path.join(
        report_directory, "APEX_Opportunity_Intelligence_Report.csv"
    )

    fields = [
        "Notice ID", "Opportunity", "Agency", "Score",
        "Recommendation", "Deadline Status", "NAICS", "Notice Type",
        "Matched Keywords", "Analysis Reasons", "Warnings", "SAM.gov Link",
    ]

    with open(filename, "w", newline="", encoding="utf-8-sig") as file:
        writer = csv.DictWriter(file, fieldnames=fields)
        writer.writeheader()
        for item in state["analyses"]:
            writer.writerow({
                "Notice ID": item.get("notice_id", ""),
                "Opportunity": item.get("title", ""),
                "Agency": item.get("agency", ""),
                "Score": item.get("score", ""),
                "Recommendation": item.get("recommendation", ""),
                "Deadline Status": item.get("deadline_status", ""),
                "NAICS": item.get("naics_code", ""),
                "Notice Type": item.get("notice_type", ""),
                "Matched Keywords": "; ".join(item.get("matched_keywords", [])),
                "Analysis Reasons": "; ".join(item.get("reasons", [])),
                "Warnings": "; ".join(item.get("warnings", [])),
                "SAM.gov Link": item.get("url", ""),
            })

    record_audit_event(
        "OPPORTUNITY_CSV_EXPORT",
        details={
            "opportunities_exported": len(state["analyses"]),
            "filename": os.path.basename(filename),
        },
    )

    return filename


def generate_report_docx(state):
    """Export the latest opportunity analysis as a Word document."""

    _require_docx()

    if not state or not state.get("analyses"):
        raise gr.Error("Run an opportunity search before generating a report.")

    doc = _build_opportunities_docx(state)

    report_directory = tempfile.mkdtemp(prefix="apex_docx_")
    filename = os.path.join(
        report_directory, "APEX_Opportunity_Intelligence_Report.docx"
    )
    doc.save(filename)

    record_audit_event(
        "OPPORTUNITY_DOCX_EXPORT",
        details={
            "opportunities_exported": len(state["analyses"]),
            "filename": os.path.basename(filename),
        },
    )

    return filename


# ==================================================
# MODULE 3 — SOLICITATION DOCUMENT ANALYSIS
# ==================================================

def run_solicitation_analysis(pdf_file):
    """Analyze an uploaded solicitation PDF."""

    if not pdf_file:
        raise gr.Error("Upload a PDF solicitation before starting analysis.")

    filename = os.path.basename(str(pdf_file))

    try:
        result = analyze_solicitation_pdf(pdf_file)
        quality = result["document_quality"]
        identifiers = result["identifiers"]

        sol_nums = ", ".join(identifiers["solicitation_numbers"]) or "Not identified"
        naics_codes = ", ".join(identifiers["naics_codes"]) or "Not identified"
        psc_codes = ", ".join(identifiers["psc_codes"]) or "Not identified"

        summary = f"""### ✅ Solicitation Analysis Complete

**Document:** `{result['filename']}`

| Metric | Value |
| --- | --- |
| Pages | {quality['total_pages']} |
| Readable pages | {quality['readable_pages']} |
| Characters extracted | {quality['character_count']:,} |
| Deadline candidates | {len(result['deadline_candidates'])} |

#### Identified Contracting Information

- **Solicitation numbers:** {sol_nums}
- **NAICS codes:** {naics_codes}
- **PSC codes:** {psc_codes}

> Review all extracted information against the original solicitation and its amendments.
"""

        display_result = {
            key: value
            for key, value in result.items()
            if key != "extracted_text"
        }

        record_audit_event(
            "SOLICITATION_PDF_ANALYSIS",
            details={
                "filename": result.get("filename", filename),
                "pages": quality.get("total_pages"),
                "readable_pages": quality.get("readable_pages"),
                "characters_extracted": quality.get("character_count"),
                "deadline_candidates": len(result.get("deadline_candidates", [])),
                "solicitation_numbers_found": len(identifiers.get("solicitation_numbers", [])),
                "naics_codes_found": len(identifiers.get("naics_codes", [])),
            },
        )

        return (
            summary,
            display_result,
            result["extracted_text"],
            result,
        )

    except SolicitationError as exc:
        record_audit_event(
            "SOLICITATION_PDF_ANALYSIS",
            status="FAILED",
            details={"filename": filename, "error": str(exc)},
        )
        raise gr.Error(str(exc))

    except Exception as exc:
        record_audit_event(
            "SOLICITATION_PDF_ANALYSIS",
            status="FAILED",
            details={"filename": filename, "error": str(exc)},
        )
        raise gr.Error(f"Solicitation analysis failed: {exc}")


# ==================================================
# MODULE 4 — AI-POWERED SOLICITATION INTELLIGENCE
# ==================================================

def run_ai_solicitation_analysis(analysis):
    """Run the AI interpretation layer on extracted solicitation evidence."""

    if not analysis:
        raise gr.Error("Analyze a solicitation PDF before running AI analysis.")

    if not analysis.get("extracted_text"):
        raise gr.Error("No extracted solicitation text is available for AI analysis.")

    source_filename = analysis.get("filename", "Unknown")

    try:
        ai_result = analyze_solicitation_with_ai(analysis)
        metadata = ai_result.get("_apex_metadata", {})

        record_audit_event(
            "AI_SOLICITATION_ANALYSIS",
            details={
                "source_document": source_filename,
                "model": metadata.get("model", "Unknown"),
                "source_characters": metadata.get("source_characters", 0),
                "source_truncated": metadata.get("source_truncated", False),
                "analysis_status": "Completed",
            },
        )
        return ai_result

    except Exception as exc:
        record_audit_event(
            "AI_SOLICITATION_ANALYSIS",
            status="FAILED",
            details={
                "source_document": source_filename,
                "error": str(exc)[:500],
            },
        )
        raise gr.Error(f"AI solicitation analysis failed: {exc}")


def run_ai_solicitation_analysis_with_state(analysis):
    """Return both the display value and a state copy for later export."""
    result = run_ai_solicitation_analysis(analysis)
    return result, result


# ==================================================
# MODULE 5 — SOLICITATION EXPORTS
# ==================================================

def export_solicitation_report(analysis):
    """Export the complete solicitation findings as JSON."""

    if not analysis:
        raise gr.Error("Analyze a solicitation before exporting a report.")

    report_directory = tempfile.mkdtemp(prefix="apex_solicitation_")
    filename = os.path.join(
        report_directory, "APEX_Solicitation_Analysis.json"
    )

    with open(filename, "w", encoding="utf-8") as file:
        json.dump(analysis, file, indent=2, ensure_ascii=False, default=str)

    record_audit_event(
        "SOLICITATION_JSON_EXPORT",
        details={
            "source_document": analysis.get("filename", "Unknown"),
            "filename": os.path.basename(filename),
        },
    )

    return filename


def export_solicitation_markdown(analysis):
    """Generate a downloadable Markdown intelligence report."""

    if not analysis:
        raise gr.Error("Analyze a solicitation before generating its intelligence report.")

    try:
        report_data = dict(analysis)
        report_data["quality"] = analysis.get("quality") or analysis.get("document_quality") or {}
        report_data["metadata"] = analysis.get("metadata") or {}
        report_data["identifiers"] = analysis.get("identifiers") or {}
        report_data["sections"] = analysis.get("sections") or {}
        report_data["requirements"] = analysis.get("requirements") or {}
        report_data["deadline_candidates"] = analysis.get("deadline_candidates") or []
        report_data["review_notes"] = analysis.get("review_notes") or []
        report_data["extracted_text"] = analysis.get("extracted_text") or ""

        filename = save_solicitation_report(report_data)

        record_audit_event(
            "SOLICITATION_MARKDOWN_EXPORT",
            details={
                "source_document": analysis.get("filename", "Unknown"),
                "filename": os.path.basename(filename),
            },
        )
        return filename

    except Exception as exc:
        record_audit_event(
            "SOLICITATION_MARKDOWN_EXPORT",
            status="FAILED",
            details={
                "source_document": analysis.get("filename", "Unknown"),
                "error": str(exc),
            },
        )
        raise gr.Error(f"Could not generate the Markdown report: {exc}")


def export_solicitation_docx(analysis):
    """Generate a professional Word (.docx) solicitation report."""

    _require_docx()

    if not analysis:
        raise gr.Error("Analyze a solicitation before generating a Word report.")

    doc = _build_solicitation_docx(analysis)

    report_directory = tempfile.mkdtemp(prefix="apex_docx_")
    filename = os.path.join(
        report_directory, "APEX_Solicitation_Intelligence_Report.docx"
    )
    doc.save(filename)

    record_audit_event(
        "SOLICITATION_DOCX_EXPORT",
        details={
            "source_document": analysis.get("filename", "Unknown"),
            "filename": os.path.basename(filename),
        },
    )

    return filename


def export_ai_docx(solicitation_analysis, ai_result):
    """Generate a Word (.docx) report for the AI analysis results."""

    _require_docx()

    if not ai_result:
        raise gr.Error("Run the AI analysis before downloading a Word report.")

    source = "Unknown"
    if solicitation_analysis:
        source = solicitation_analysis.get("filename", "Unknown")

    doc = _build_ai_analysis_docx(ai_result, source)

    report_directory = tempfile.mkdtemp(prefix="apex_docx_")
    filename = os.path.join(
        report_directory, "APEX_AI_Solicitation_Analysis.docx"
    )
    doc.save(filename)

    record_audit_event(
        "AI_ANALYSIS_DOCX_EXPORT",
        details={
            "source_document": source,
            "filename": os.path.basename(filename),
        },
    )

    return filename


# ==================================================
# MODULE 6 — SYSTEM AUDIT
# ==================================================

def refresh_audit_view():
    """Refresh the audit dashboard."""

    try:
        summary = get_audit_summary()
        events = read_audit_log(limit=500)

        lines = [
            "### APEX System Audit Summary",
            "",
            f"- **Total events:** {summary['total_events']}",
            f"- **Successful:** {summary['successful_events']}",
            f"- **Failed:** {summary['failed_events']}",
            "",
            "#### Event Distribution",
            "",
        ]

        if summary["event_types"]:
            for event_type, count in sorted(summary["event_types"].items()):
                lines.append(f"- `{event_type}` — {count}")
        else:
            lines.append("_No events recorded yet._")

        summary_text = "\n".join(lines)

        table = []
        for event in events:
            details = event.get("details", {})
            table.append([
                event.get("timestamp", ""),
                event.get("event_type", ""),
                event.get("status", ""),
                json.dumps(details, ensure_ascii=False, default=str),
                event.get("event_id", ""),
            ])

        return summary_text, table, {"summary": summary, "events": events}

    except Exception as exc:
        raise gr.Error(f"Could not load audit history: {exc}")


def export_system_audit():
    """Export the complete current audit history."""

    try:
        record_audit_event("SYSTEM_AUDIT_EXPORT", details={"export_type": "JSON"})
        return export_audit_json()
    except Exception as exc:
        raise gr.Error(f"Could not export audit history: {exc}")


# ==================================================
# APPLICATION INTERFACE
# ==================================================

with gr.Blocks(
    title="APEX | Apes of AI",
    theme=APEX_THEME,
    css=APEX_CSS,
) as demo:

    search_state = gr.State(empty_state())
    solicitation_state = gr.State(None)
    ai_analysis_state = gr.State(None)

    # ---------- HERO ----------
    gr.HTML(HERO_HTML)

    # ==================================================
    # TAB 1 — OPPORTUNITY INTELLIGENCE
    # ==================================================

    with gr.Tab("🔍 Opportunity Intelligence"):

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "01",
                "Opportunity Discovery",
                "Search federal opportunities by keyword, NAICS code, and posting date.",
            ))

            with gr.Row(elem_classes=["apex-row"]):
                keyword = gr.Textbox(
                    label="Opportunity Keyword",
                    placeholder="Example: artificial intelligence",
                    scale=2,
                )
                naics = gr.Textbox(
                    label="NAICS Code",
                    placeholder="Example: 541511",
                    scale=1,
                )

            with gr.Row(elem_classes=["apex-row"]):
                posted_days = gr.Slider(
                    minimum=1, maximum=365, value=30, step=1,
                    label="Posted Within (Days)",
                )
                result_limit = gr.Dropdown(
                    choices=[10, 25, 50, 100], value=25,
                    label="Maximum Results",
                )

            active_only = gr.Checkbox(
                value=True, label="Active opportunities only"
            )

            search_button = gr.Button(
                "Discover and Analyze Opportunities",
                variant="primary",
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "02",
                "Search Intelligence",
                "Snapshot of agencies, NAICS diversity, priority distribution, and average score.",
            ))
            search_status = gr.HTML(
                value=(
                    "<div class='apex-summary'>"
                    "<div class='apex-summary-header'>"
                    "<span class='apex-badge'>Ready</span>"
                    "<h2>Awaiting Search</h2>"
                    "</div>"
                    "<p class='apex-disclaimer'>"
                    "Configure your filters above and click "
                    "<strong>Discover and Analyze Opportunities</strong>."
                    "</p></div>"
                )
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "03",
                "Ranked Opportunity Pipeline",
                "Opportunities scored and sorted by APEX decision-support model. Swipe table horizontally on mobile.",
            ))
            results_table = gr.Dataframe(
                headers=TABLE_HEADERS,
                datatype=["str", "str", "number", "str", "str", "str", "str", "str"],
                label="APEX Opportunity Rankings",
                interactive=False,
                wrap=True,
                elem_classes=["apex-dataframe"],
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "04",
                "Detailed Opportunity Analysis",
                "Full scoring rationale, matched keywords, warnings, and source links.",
            ))
            with gr.Accordion("View detailed analysis (JSON)", open=False):
                analysis_details = gr.JSON(label="Opportunity Analysis Details")

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "05",
                "Intelligence Reports",
                "Download a formatted Word report for reading, or a CSV for spreadsheet analysis.",
            ))
            with gr.Row(elem_classes=["apex-row"]):
                report_docx_button = gr.Button(
                    "📄 Download Word Report (.docx)",
                    variant="primary",
                )
                report_button = gr.Button(
                    "📊 Download Data (CSV)",
                    variant="secondary",
                )
            with gr.Row(elem_classes=["apex-row"]):
                report_docx_file = gr.File(
                    label="Word Report (.docx)",
                    interactive=False,
                )
                report_file = gr.File(
                    label="Data Export (CSV)",
                    interactive=False,
                )

        search_button.click(
            fn=run_search,
            inputs=[keyword, naics, posted_days, result_limit, active_only],
            outputs=[search_status, results_table, analysis_details, search_state],
        )
        report_docx_button.click(
            fn=generate_report_docx,
            inputs=[search_state],
            outputs=[report_docx_file],
        )
        report_button.click(
            fn=generate_report,
            inputs=[search_state],
            outputs=[report_file],
        )

    # ==================================================
    # TAB 2 — SOLICITATION INTELLIGENCE
    # ==================================================

    with gr.Tab("📄 Solicitation Intelligence"):

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "01",
                "Upload Solicitation",
                "Upload a government solicitation PDF to extract contracting information and identify requirements. Supported format: PDF · Maximum size: 50 MB.",
            ))
            pdf_upload = gr.File(
                label="Upload Solicitation PDF",
                file_types=[".pdf"],
                type="filepath",
            )
            analyze_pdf_button = gr.Button(
                "Analyze Solicitation Document",
                variant="primary",
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "02",
                "Document Analysis Summary",
                "Extraction quality, identifiers, and deadline candidates.",
            ))
            solicitation_summary = gr.Markdown(
                value="_Awaiting solicitation upload…_"
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "03",
                "Extracted Contracting Intelligence",
                "Structured sections, requirements, identifiers, and deadline candidates.",
            ))
            solicitation_details = gr.JSON(
                label="Extracted Sections, Requirements, and Deadlines",
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "04",
                "Original Extracted Text",
                "Raw text extracted from the uploaded PDF for verification.",
            ))
            with gr.Accordion("View extracted text", open=False):
                extracted_text = gr.Textbox(
                    label="PDF Text Extraction",
                    lines=15,
                    interactive=False,
                )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "05",
                "AI-Powered Solicitation Intelligence",
                "Identify documented facts, potential implications, requirements, risks, unknowns, capability gaps, and questions for the contracting officer.",
            ))
            gr.Markdown(
                "> AI findings are preliminary decision support and must be "
                "checked against the complete official solicitation."
            )
            ai_analysis_button = gr.Button(
                "Run AI Solicitation Analysis",
                variant="primary",
            )
            ai_analysis_results = gr.JSON(
                label="APEX AI Solicitation Intelligence Results",
            )

            gr.Markdown("#### Download AI Report")
            ai_docx_button = gr.Button(
                "📄 Download AI Report (.docx)",
                variant="secondary",
            )
            ai_docx_file = gr.File(
                label="AI Solicitation Report (.docx)",
                interactive=False,
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "06",
                "Export Findings",
                "Download a formatted Word report for reading, or the raw data exports for technical use.",
            ))
            with gr.Row(elem_classes=["apex-row"]):
                export_markdown_button = gr.Button(
                    "📄 Download Word Report (.docx)",
                    variant="primary",
                )
                export_pdf_analysis_button = gr.Button(
                    "🗂 Download Data (JSON)",
                    variant="secondary",
                )
            with gr.Row(elem_classes=["apex-row"]):
                markdown_report_file = gr.File(
                    label="Solicitation Report (.docx)",
                    interactive=False,
                )
                solicitation_report_file = gr.File(
                    label="Raw Data (.json)",
                    interactive=False,
                )

        analyze_pdf_button.click(
            fn=run_solicitation_analysis,
            inputs=[pdf_upload],
            outputs=[
                solicitation_summary,
                solicitation_details,
                extracted_text,
                solicitation_state,
            ],
        )
        ai_analysis_button.click(
            fn=run_ai_solicitation_analysis_with_state,
            inputs=[solicitation_state],
            outputs=[ai_analysis_results, ai_analysis_state],
        )
        ai_docx_button.click(
            fn=export_ai_docx,
            inputs=[solicitation_state, ai_analysis_state],
            outputs=[ai_docx_file],
        )
        export_markdown_button.click(
            fn=export_solicitation_docx,
            inputs=[solicitation_state],
            outputs=[markdown_report_file],
        )
        export_pdf_analysis_button.click(
            fn=export_solicitation_report,
            inputs=[solicitation_state],
            outputs=[solicitation_report_file],
        )

    # ==================================================
    # TAB 3 — SYSTEM AUDIT
    # ==================================================

    with gr.Tab("🛡️ System Audit"):

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "01",
                "System Audit Dashboard",
                "Review recorded system activity, monitor successful and failed operations, and export the audit history.",
            ))
            gr.Markdown(
                "> Audit records contain operational metadata and timestamps. "
                "Uploaded document contents and API credentials are not intentionally recorded."
            )
            refresh_audit_button = gr.Button(
                "Refresh Audit Dashboard",
                variant="primary",
            )
            audit_summary_display = gr.Markdown(
                value="_Click **Refresh Audit Dashboard** to load activity._"
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "02",
                "Recent Activity",
                "The 500 most recent APEX system events. Swipe table horizontally on mobile.",
            ))
            audit_table = gr.Dataframe(
                headers=["Timestamp", "Event Type", "Status", "Event Details", "Event ID"],
                datatype=["str", "str", "str", "str", "str"],
                label="APEX Audit Events",
                interactive=False,
                wrap=True,
                elem_classes=["apex-dataframe"],
            )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "03",
                "Complete Audit Data",
                "Structured audit history with event details.",
            ))
            with gr.Accordion("View complete audit JSON", open=False):
                audit_json_display = gr.JSON(
                    label="Audit History and Event Details",
                )

        with gr.Column(elem_classes="apex-card"):
            gr.HTML(section_header(
                "04",
                "Export Audit History",
                "Download the full audit trail as JSON.",
            ))
            export_audit_button = gr.Button(
                "Download System Audit History",
                variant="secondary",
            )
            audit_export_file = gr.File(
                label="Download APEX Audit JSON",
                interactive=False,
            )

        refresh_audit_button.click(
            fn=refresh_audit_view,
            inputs=[],
            outputs=[audit_summary_display, audit_table, audit_json_display],
        )
        export_audit_button.click(
            fn=export_system_audit,
            inputs=[],
            outputs=[audit_export_file],
        )

    # ==================================================
    # FOOTER
    # ==================================================

    gr.HTML("""
    <div id="apex-footer">
        <p>
            <span class="apex-footer-brand">APEX</span> &nbsp;·&nbsp;
            <span>Apes of AI</span> &nbsp;·&nbsp;
            AI-powered government contracting intelligence
        </p>
        <p>
            Data source: <a href="https://sam.gov/" target="_blank" rel="noopener">SAM.gov</a>
            &nbsp;·&nbsp;
            <a href="https://apesofai.com" target="_blank" rel="noopener">apesofai.com</a>
        </p>
        <p style="max-width:720px;margin:14px auto 0;">
            <strong style="color:#cbd5e1;"></strong>
        </p>
    </div>
    """)


# ==================================================
# LAUNCH
# ==================================================

if __name__ == "__main__":
    demo.launch()
