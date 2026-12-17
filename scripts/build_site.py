from __future__ import annotations

import html
from pathlib import Path
import sys

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.analysis_utils import (
    SELECTED_TRAJECTORY_COUNTRIES,
    country_gdp,
    expanding_arima_backtest,
    expanding_arima_projection,
    latest_gdp_ranking,
    nominal_gdp_story,
    nominal_vs_real_changes,
    projection_decision_text,
    world_gdp_series,
)
from src.data_loader import load_analysis_bundle

SITE_DIR = ROOT / "site"
OUTPUT_HTML = SITE_DIR / "index.html"
GITHUB_URL = "https://github.com/freechie/global-economic-impact-analysis"

OPEN_DISCLOSURES = {
    "gdp_annual": "World Bank Open Data, GDP (current US$). License: CC BY 4.0.",
    "gdp_real_annual": "World Bank Open Data, GDP (constant 2015 US$). License: CC BY 4.0.",
}


def trillions(value: float) -> str:
    return f"${value / 1e12:.2f}T"


def disclose(
    fig: go.Figure,
    chart_id: str,
    title: str,
    table_name: str,
    disclosure: str | None = None,
    *,
    hovermode: str | None = "x unified",
    year_axis: str | None = "x",
    height: int = 440,
) -> go.Figure:
    provenance = disclosure or OPEN_DISCLOSURES[table_name]
    fig.update_layout(
        title=None,
        template="plotly_white",
        autosize=True,
        height=height,
        hovermode=hovermode,
        hoverdistance=30,
        font={"family": "Google Sans, -apple-system, BlinkMacSystemFont, sans-serif"},
        margin={"t": 28, "r": 24, "b": 48, "l": 64},
        meta={
            "chart_id": chart_id,
            "chart_title": title,
            "classification": "open",
            "provenance": provenance,
            "table": table_name,
        },
    )
    if year_axis == "x":
        fig.update_xaxes(hoverformat=".0f")
    return fig


def trillion_hover(fig: go.Figure, *, value_axis: str = "y") -> go.Figure:
    for trace in fig.data:
        if getattr(trace, "hoverinfo", None) == "skip":
            continue
        values = trace.y if value_axis == "y" else trace.x
        if values is None:
            continue
        trace.customdata = [[float(value) / 1e12] for value in values]
        name = f"{trace.name}<br>" if trace.name else ""
        if value_axis == "y":
            trace.hovertemplate = (
                f"{name}Year=%{{x}}<br>$%{{customdata[0]:.2f}} trillion<extra></extra>"
            )
        else:
            trace.hovertemplate = "%{y}<br>$%{customdata[0]:.2f} trillion<extra></extra>"
    return fig


def percent_hover(fig: go.Figure) -> go.Figure:
    for trace in fig.data:
        name = f"{trace.name}<br>" if trace.name else ""
        trace.hovertemplate = f"{name}Year=%{{x}}<br>%{{y:.1f}}%<extra></extra>"
    return fig


def claim_box(fig: go.Figure, lines: list[str]) -> go.Figure:
    fig.add_annotation(
        xref="paper",
        yref="paper",
        x=0.01,
        y=0.99,
        xanchor="left",
        yanchor="top",
        text="<br>".join(lines),
        showarrow=False,
        align="left",
        bgcolor="rgba(255,255,255,0.92)",
        bordercolor="#d0d7de",
        borderwidth=1,
        borderpad=6,
    )
    return fig


def add_event_vlines(fig: go.Figure) -> None:
    for year, label, y_pos in (
        (2009, "2009", "top"),
        (2015, "2015 FX", "bottom"),
        (2020, "2020", "top"),
    ):
        fig.add_vline(
            x=year,
            line_dash="dot",
            annotation_text=label,
            annotation_position=y_pos,
        )


def build_charts():
    bundle = load_analysis_bundle()
    story = nominal_gdp_story(bundle.gdp_annual)
    world_series = world_gdp_series(bundle.gdp_annual)
    real_series = world_gdp_series(bundle.gdp_real_annual)
    output_checks = nominal_vs_real_changes(world_series, real_series)
    backtest = expanding_arima_backtest(world_series)
    projection = (
        expanding_arima_projection(world_series, backtest.order)
        if backtest.publishes_projection
        else None
    )

    # Chart 1: World nominal GDP over time
    world = bundle.gdp_annual.loc[bundle.gdp_annual["country_code"] == "WLD"]
    fig1 = px.line(
        world,
        x="year",
        y="nominal_gdp_usd",
        labels={"nominal_gdp_usd": "Current US$", "year": "Year"},
    )
    add_event_vlines(fig1)
    fx = next(check for check in output_checks if check.year == 2015)
    fig1.add_annotation(
        x=2015,
        y=float(world.loc[world["year"] == 2015, "nominal_gdp_usd"].iloc[0]),
        text=f"current {fx.nominal_change_pct:.1f}%, real {fx.real_change_pct:.1f}%",
        showarrow=True,
        ax=-85,
        ay=-45,
    )
    trillion_hover(fig1)
    disclose(fig1, "gdp-world-trend", "1. World nominal GDP over time", "gdp_annual")

    # Chart 2: Nominal vs real annual change
    nominal_yoy = world_series.pct_change() * 100
    real_yoy = real_series.pct_change() * 100
    years = nominal_yoy.index.intersection(real_yoy.index)
    compare = pd.DataFrame(
        {
            "year": years,
            "Current US$": nominal_yoy.loc[years].to_numpy(),
            "Constant 2015 US$": real_yoy.loc[years].to_numpy(),
        }
    )
    long = compare.melt(id_vars="year", var_name="series", value_name="annual_change_pct")
    fig2 = px.line(
        long.dropna(),
        x="year",
        y="annual_change_pct",
        color="series",
        labels={"annual_change_pct": "Annual change (%)", "series": "Series", "year": "Year"},
    )
    fig2.add_hline(y=0, line_color="#666", line_width=1)
    add_event_vlines(fig2)
    claim_box(
        fig2,
        [
            f"{check.year}{' FX' if check.year == 2015 else ''}: "
            f"current {check.nominal_change_pct:.1f}%, real {check.real_change_pct:.1f}%"
            for check in output_checks
        ],
    )
    percent_hover(fig2)
    disclose(
        fig2,
        "gdp-nominal-vs-real",
        "2. World GDP annual change, current vs constant 2015 dollars",
        "gdp_real_annual",
        disclosure="World Bank Open Data, GDP current US dollars and constant 2015 US dollars. License: CC BY 4.0.",
    )

    # Chart 3: Selected nominal GDP trajectories (log scale)
    selected = country_gdp(bundle.gdp_annual).loc[
        lambda frame: frame["country_name"].isin(SELECTED_TRAJECTORY_COUNTRIES)
    ]
    fig3 = px.line(
        selected,
        x="year",
        y="nominal_gdp_usd",
        color="country_name",
        labels={"nominal_gdp_usd": "Current US$", "country_name": "Country", "year": "Year"},
    )
    fig3.update_yaxes(type="log")
    fig3.add_vline(
        x=story.china_passes_japan_year,
        line_dash="dot",
        annotation_text="China passes Japan",
        annotation_position="top",
    )
    trillion_hover(fig3)
    disclose(
        fig3,
        "gdp-selected-trajectories",
        "3. Selected nominal GDP trajectories, log scale",
        "gdp_annual",
    )

    # Chart 4: Latest GDP ranking
    ranking = latest_gdp_ranking(bundle.gdp_annual, limit=15)
    ranking_year = int(ranking["year"].iloc[0])
    fig4 = px.bar(
        ranking,
        x="nominal_gdp_usd",
        y="country_name",
        orientation="h",
        labels={"nominal_gdp_usd": "Current US$", "country_name": "Country"},
    )
    fig4.update_traces(
        text=[f"${value / 1e12:.1f}T" for value in ranking["nominal_gdp_usd"]],
        textposition="outside",
        cliponaxis=False,
    )
    trillion_hover(fig4, value_axis="x")
    disclose(
        fig4,
        "gdp-latest-ranking",
        f"4. Largest nominal GDP observations in {ranking_year}",
        "gdp_annual",
        hovermode="closest",
        year_axis=None,
        height=520,
    )
    fig4.update_layout(margin={"t": 28, "r": 72, "b": 48, "l": 130})

    # Chart 5: ARIMA one-step backtest
    backtest_frame = pd.DataFrame(
        {
            "year": list(backtest.years),
            "Observed": list(backtest.observed),
            f"ARIMA{backtest.order}": list(backtest.arima_one_step),
            "Previous-year baseline": list(backtest.naive_one_step),
        }
    )
    fig5 = go.Figure()
    fig5.add_trace(
        go.Scatter(
            x=backtest_frame["year"],
            y=backtest_frame["Observed"],
            mode="lines+markers",
            name="Observed",
        )
    )
    fig5.add_trace(
        go.Scatter(
            x=backtest_frame["year"],
            y=backtest_frame[f"ARIMA{backtest.order}"],
            mode="lines+markers",
            name=f"ARIMA{backtest.order}",
            line={"dash": "dash"},
        )
    )
    fig5.add_trace(
        go.Scatter(
            x=backtest_frame["year"],
            y=backtest_frame["Previous-year baseline"],
            mode="lines+markers",
            name="Previous-year baseline",
            line={"dash": "dot"},
        )
    )
    disclose(
        fig5,
        "gdp-arima-backtest",
        "5. Nominal World GDP expanding one-step backtest",
        "gdp_annual",
    )
    fig5.update_layout(xaxis_title="Year", yaxis_title="Nominal GDP, current US$")
    claim_box(
        fig5,
        [f"ARIMA MAPE {backtest.arima_mape:.3f}%. Previous-year {backtest.naive_mape:.3f}%."],
    )
    trillion_hover(fig5)

    # Chart 6: Ten-year projection
    fig6 = None
    if projection is not None:
        recent = world_series.loc[world_series.index >= projection.origin_year - 14]
        fig6 = go.Figure()
        fig6.add_trace(
            go.Scatter(
                x=list(recent.index),
                y=list(recent.to_numpy()),
                mode="lines+markers",
                name="Observed",
            )
        )
        fig6.add_trace(
            go.Scatter(
                x=list(projection.years),
                y=list(projection.upper),
                mode="lines",
                line={"width": 0},
                showlegend=False,
                hoverinfo="skip",
                name="95% upper",
            )
        )
        fig6.add_trace(
            go.Scatter(
                x=list(projection.years),
                y=list(projection.lower),
                mode="lines",
                line={"width": 0},
                fill="tonexty",
                name="95% interval",
            )
        )
        fig6.add_trace(
            go.Scatter(
                x=list(projection.years),
                y=list(projection.median),
                mode="lines+markers",
                name=f"ARIMA{projection.order} median",
            )
        )
        disclose(
            fig6,
            "gdp-arima-projection",
            "6. Ten-year World GDP projection",
            "gdp_annual",
        )
        fig6.update_layout(xaxis_title="Year", yaxis_title="Nominal GDP, current US$")
        fig6.add_annotation(
            x=projection.years[-1],
            y=projection.median[-1],
            text=f"{projection.years[-1]} median {projection.median[-1] / 1e12:.2f} trillion",
            showarrow=True,
            ax=-80,
            ay=-30,
        )
        claim_box(
            fig6,
            [
                f"95% interval in {projection.years[-1]}",
                f"{projection.lower[-1] / 1e12:.2f} to {projection.upper[-1] / 1e12:.2f} trillion",
            ],
        )
        trillion_hover(fig6)

    return {
        "story": story,
        "output_checks": output_checks,
        "backtest": backtest,
        "projection": projection,
        "ranking_year": ranking_year,
        "figures": [
            (
                "world-trend",
                "1. World nominal GDP over time",
                OPEN_DISCLOSURES["gdp_annual"],
                fig1,
            ),
            (
                "nominal-vs-real",
                "2. World GDP annual change, current vs constant 2015 dollars",
                "World Bank Open Data, GDP current US dollars and constant 2015 US dollars. License: CC BY 4.0.",
                fig2,
            ),
            (
                "trajectories",
                "3. Selected nominal GDP trajectories, log scale",
                OPEN_DISCLOSURES["gdp_annual"],
                fig3,
            ),
            (
                "rankings",
                f"4. Largest nominal GDP observations in {ranking_year}",
                OPEN_DISCLOSURES["gdp_annual"],
                fig4,
            ),
            (
                "arima-backtest",
                "5. Nominal World GDP expanding one-step backtest",
                OPEN_DISCLOSURES["gdp_annual"],
                fig5,
            ),
            (
                "arima-projection",
                "6. Ten-year World GDP projection",
                OPEN_DISCLOSURES["gdp_annual"],
                fig6,
            ),
        ],
    }


def render_html(data: dict) -> str:
    story = data["story"]
    output_checks = data["output_checks"]
    backtest = data["backtest"]
    projection = data["projection"]
    ranking_year = data["ranking_year"]

    fx_2015 = next(c for c in output_checks if c.year == 2015)

    plotly_config = {
        "responsive": True,
        "displaylogo": False,
        "scrollZoom": False,
        "doubleClick": "reset",
        "modeBarButtonsToRemove": ["lasso2d", "select2d"],
    }

    chart_blocks: dict[str, str] = {}
    included_js = False
    for key, title, provenance, fig in data["figures"]:
        header = (
            f'<div class="card-header">'
            f'<h3>{html.escape(title)}</h3>'
            f'<p class="chart-sub">{html.escape(provenance)}</p>'
            f"</div>"
        )
        if fig is None:
            body = f'<p class="notice">{html.escape(projection_decision_text(backtest))}</p>'
        else:
            body = fig.to_html(
                full_html=False,
                include_plotlyjs="cdn" if not included_js else False,
                config=plotly_config,
            )
            included_js = True
        chart_blocks[key] = f'{header}<div class="chart-wrap">{body}</div>'

    proj_kpi = (
        f"{trillions(projection.median[-1])}"
        if projection is not None
        else "Withheld"
    )
    proj_sub = (
        f"2035 ARIMA{projection.order} median (95% CI: "
        f"{projection.lower[-1] / 1e12:.0f}T–{projection.upper[-1] / 1e12:.0f}T)"
        if projection is not None
        else "ARIMA did not beat naive baseline"
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="utf-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1" />
  <title>Global Economic Impact Analysis — Interactive Report</title>
  <link rel="icon" type="image/svg+xml" href="./favicon.svg" />
  <meta name="description" content="Interactive World Bank GDP analysis (1960–2025) comparing nominal vs. constant 2015 USD, country trajectories, and ARIMA(1,1,1) projections." />
  <script>
    (function () {{
      try {{
        var saved = localStorage.getItem("geia-theme");
        var prefersDark = window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches;
        document.documentElement.dataset.theme = saved || (prefersDark ? "dark" : "light");
      }} catch (e) {{
        document.documentElement.dataset.theme = "light";
      }}
    }})();
  </script>
  <style>
    @font-face {{
      font-family: "Google Sans";
      font-style: normal;
      font-weight: 400 700;
      font-display: swap;
      src: url("./fonts/google-sans-latin.woff2") format("woff2");
    }}
    :root {{
      --bg: #f6f8fa;
      --surface: #ffffff;
      --topbar-bg: rgba(255, 255, 255, 0.92);
      --border: #d0d7de;
      --divider: #eaeef2;
      --text: #1f2328;
      --muted: #59636e;
      --accent: #0969da;
      --accent-soft: #ddf4ff;
      --notice-bg: #fff8c5;
      --notice-border: #d4a72c;
      --radius: 12px;
      --max-w: 1120px;
    }}
    [data-theme="dark"] {{
      --bg: #0d1117;
      --surface: #161b22;
      --topbar-bg: rgba(22, 27, 34, 0.92);
      --border: #30363d;
      --divider: #21262d;
      --text: #e6edf3;
      --muted: #8b949e;
      --accent: #58a6ff;
      --accent-soft: rgba(56, 139, 253, 0.16);
      --notice-bg: rgba(187, 128, 9, 0.15);
      --notice-border: #9e6a03;
    }}
    * {{ box-sizing: border-box; }}
    html {{
      scroll-behavior: smooth;
      overflow-x: clip;
    }}
    body {{
      margin: 0;
      font-family: "Google Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      background: var(--bg);
      color: var(--text);
      line-height: 1.6;
      -webkit-font-smoothing: antialiased;
      overflow-x: clip;
      transition: background-color 0.2s ease, color 0.2s ease;
    }}
    a {{ color: var(--accent); text-decoration: none; }}
    a:hover {{ text-decoration: underline; }}

    .topbar {{
      position: sticky;
      top: 0;
      z-index: 50;
      background: var(--topbar-bg);
      backdrop-filter: blur(8px);
      border-bottom: 1px solid var(--border);
    }}
    .topbar-inner {{
      max-width: var(--max-w);
      margin: 0 auto;
      padding: 12px 24px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      flex-wrap: wrap;
    }}
    .brand {{
      font-weight: 700;
      font-size: 0.95rem;
      color: var(--text);
      letter-spacing: -0.01em;
    }}
    .topbar-right {{
      display: flex;
      align-items: center;
      gap: 16px;
      flex-wrap: wrap;
    }}
    .nav {{
      display: flex;
      gap: 16px;
      flex-wrap: wrap;
      font-size: 0.875rem;
    }}
    .nav a {{ color: var(--muted); font-weight: 500; white-space: nowrap; }}
    .nav a:hover {{ color: var(--accent); text-decoration: none; }}

    .theme-btn {{
      display: inline-flex;
      align-items: center;
      gap: 6px;
      padding: 6px 11px;
      border-radius: 999px;
      border: 1px solid var(--border);
      background: var(--surface);
      color: var(--text);
      font-size: 0.8rem;
      font-weight: 600;
      cursor: pointer;
      white-space: nowrap;
      transition: border-color 0.15s ease, background-color 0.15s ease;
    }}
    .theme-btn:hover {{
      border-color: var(--accent);
    }}

    .container {{
      max-width: var(--max-w);
      margin: 0 auto;
      padding: 36px 24px 64px;
    }}

    .hero {{
      margin-bottom: 28px;
    }}
    .eyebrow {{
      display: inline-block;
      font-size: 0.75rem;
      font-weight: 600;
      text-transform: uppercase;
      letter-spacing: 0.06em;
      color: var(--accent);
      background: var(--accent-soft);
      padding: 4px 10px;
      border-radius: 999px;
      margin-bottom: 12px;
    }}
    h1 {{
      margin: 0 0 12px;
      font-family: "Google Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: clamp(1.85rem, 3.2vw, 2.5rem);
      font-weight: 700;
      line-height: 1.15;
      letter-spacing: -0.02em;
    }}
    .lead {{
      margin: 0;
      font-size: 1.05rem;
      color: var(--muted);
      max-width: 72ch;
    }}
    .tip {{
      margin-top: 14px;
      font-size: 0.85rem;
      color: var(--muted);
    }}

    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
      gap: 16px;
      margin: 28px 0 40px;
    }}
    .kpi {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 18px 20px;
      min-width: 0;
    }}
    .kpi-label {{
      font-size: 0.78rem;
      font-weight: 600;
      color: var(--muted);
      text-transform: uppercase;
      letter-spacing: 0.04em;
    }}
    .kpi-value {{
      font-size: 1.6rem;
      font-weight: 700;
      font-variant-numeric: tabular-nums;
      margin: 6px 0 4px;
      letter-spacing: -0.02em;
    }}
    .kpi-sub {{
      font-size: 0.85rem;
      color: var(--muted);
    }}
    .findings-list {{
      margin: 0;
      padding-left: 20px;
      display: grid;
      gap: 10px;
    }}
    .findings-list li {{
      color: var(--text);
    }}

    .section {{
      margin-bottom: 36px;
      scroll-margin-top: 68px;
    }}
    .section-title {{
      font-family: "Google Sans", -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif;
      font-size: 1.35rem;
      font-weight: 600;
      margin: 0 0 16px;
      letter-spacing: -0.015em;
    }}

    .card {{
      background: var(--surface);
      border: 1px solid var(--border);
      border-radius: var(--radius);
      padding: 20px 22px 16px;
      margin-bottom: 24px;
      min-width: 0;
    }}
    .card-header {{
      margin-bottom: 8px;
    }}
    .card-header h3 {{
      margin: 0 0 2px;
      font-size: 1.06rem;
      line-height: 1.35;
      color: var(--text);
    }}
    .chart-sub {{
      margin: 0;
      font-size: 0.8rem;
      color: var(--muted);
    }}
    .chart-wrap {{
      width: 100%;
      min-width: 0;
      overflow: hidden;
      touch-action: pan-y;
    }}
    .chart-wrap .js-plotly-plot {{
      touch-action: pan-y;
    }}
    @media (pointer: coarse) {{
      .modebar-btn {{
        padding: 4px 6px !important;
      }}
    }}
    .card-note {{
      margin: 10px 0 0;
      padding-top: 12px;
      border-top: 1px solid var(--divider);
      font-size: 0.94rem;
      color: var(--muted);
    }}
    .notice {{
      padding: 16px;
      background: var(--notice-bg);
      border: 1px solid var(--notice-border);
      border-radius: 8px;
    }}

    .footer {{
      margin-top: 48px;
      padding-top: 24px;
      border-top: 1px solid var(--border);
      font-size: 0.875rem;
      color: var(--muted);
      display: flex;
      justify-content: space-between;
      flex-wrap: wrap;
      gap: 12px;
    }}

    @media (max-width: 720px) {{
      .topbar-inner {{
        padding: 10px 16px;
      }}
      .topbar-right {{
        width: 100%;
        justify-content: space-between;
        gap: 10px;
      }}
      .nav {{
        gap: 12px;
        font-size: 0.82rem;
        overflow-x: auto;
        padding-bottom: 2px;
      }}
      .container {{
        padding: 24px 16px 48px;
      }}
      .kpi-grid {{
        grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
        gap: 12px;
        margin: 20px 0 28px;
      }}
      .kpi {{
        padding: 14px 16px;
      }}
      .kpi-value {{
        font-size: 1.35rem;
      }}
      .card {{
        padding: 14px 14px 12px;
        margin-bottom: 18px;
      }}
    }}
  </style>
</head>
<body>
  <header class="topbar">
    <div class="topbar-inner">
      <div class="brand">Global Economic Impact Analysis</div>
      <div class="topbar-right">
        <nav class="nav" aria-label="Section navigation">
          <a href="#findings">Findings</a>
          <a href="#nominal-vs-real">Nominal vs. Real</a>
          <a href="#trajectories">Trajectories</a>
          <a href="#rankings">Rankings</a>
          <a href="#arima">ARIMA Forecast</a>
          <a href="#methodology">Methodology</a>
          <a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">GitHub ↗</a>
        </nav>
        <button id="theme-toggle" class="theme-btn" type="button" aria-label="Toggle color theme">
          <span id="theme-label">Dark</span>
        </button>
      </div>
    </div>
  </header>

  <main class="container">
    <section class="hero" id="findings">
      <span class="eyebrow">World Bank Open Data · 1960–{story.end_year}</span>
      <h1>Global Economic Impact Analysis</h1>
      <p class="lead">
        World nominal GDP rose from {trillions(story.start_usd)} in {story.start_year} to
        {trillions(story.end_usd)} in {story.end_year} ({story.growth_multiple:.1f}×).
        Comparing current US dollars against constant 2015 US dollars separates real
        output contractions (2009, 2020) from exchange-rate artifacts (2015).
      </p>
      <p class="tip">
        <strong>Interactive charts:</strong> Hover or tap any series for exact values, click or tap legend items to toggle series, and double-tap or double-click a chart to reset.
      </p>
    </section>

    <section class="kpi-grid" aria-label="Key findings">
      <div class="kpi">
        <div class="kpi-label">World Nominal GDP ({story.end_year})</div>
        <div class="kpi-value">{trillions(story.end_usd)}</div>
        <div class="kpi-sub">Up {story.growth_multiple:.1f}× from {trillions(story.start_usd)} in {story.start_year}</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">2015 FX Divergence</div>
        <div class="kpi-value">{fx_2015.nominal_change_pct:.1f}% vs +{fx_2015.real_change_pct:.1f}%</div>
        <div class="kpi-sub">Current USD fell; constant 2015 USD grew</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">China vs. U.S. GDP</div>
        <div class="kpi-value">{story.china_share_latest_pct:.1f}%</div>
        <div class="kpi-sub">In {story.latest_year} (up from {story.china_share_1990_pct:.1f}% in 1990)</div>
      </div>
      <div class="kpi">
        <div class="kpi-label">10-Year Projection</div>
        <div class="kpi-value">{proj_kpi}</div>
        <div class="kpi-sub">{proj_sub}</div>
      </div>
    </section>

    <section class="section">
      <h2 class="section-title">Key Findings</h2>
      <div class="card">
        <ul class="findings-list">
          <li><strong>{story.growth_multiple:.1f}× nominal growth:</strong> World nominal GDP rose from {trillions(story.start_usd)} in {story.start_year} to {trillions(story.end_usd)} in {story.end_year}.</li>
          <li><strong>2015 was a dollar year, not a recession:</strong> Current-dollar World GDP fell {abs(fx_2015.nominal_change_pct):.1f}% in 2015, while constant 2015 dollars grew +{fx_2015.real_change_pct:.1f}%. By contrast, 2009 and 2020 fell in both current and constant dollars, marking real contractions.</li>
          <li><strong>China's rise:</strong> China grew from {story.china_share_1990_pct:.1f}% of U.S. GDP in 1990 to {story.china_share_latest_pct:.1f}% in {story.latest_year}, passing Japan in {story.china_passes_japan_year}.</li>
          <li><strong>ARIMA{backtest.order} forecast:</strong> Expanding one-step backtests (2013–{story.end_year}) achieved {backtest.arima_mape:.3f}% MAPE, beating the previous-year naive baseline ({backtest.naive_mape:.3f}%). The {projection.years[-1] if projection is not None else 2035} median projection is {proj_kpi} ({proj_sub}).</li>
        </ul>
      </div>
    </section>

    <section class="section" id="nominal-vs-real">
      <h2 class="section-title">Nominal vs. Real Output</h2>
      <div class="card">
        {chart_blocks["world-trend"]}
        <p class="card-note">
          Current-dollar World GDP mixes real output, inflation, and exchange rates. 2015 is the largest drop in this series. 2009 and 2020 were recessions. 2015 was not.
        </p>
      </div>
      <div class="card">
        {chart_blocks["nominal-vs-real"]}
        <p class="card-note">
          Constant 2015 dollars remove most of the exchange-rate and US-inflation movement in the current-dollar series. 2015 is a dollar year. 2009 and 2020 remain real contractions.
        </p>
      </div>
    </section>

    <section class="section" id="trajectories">
      <h2 class="section-title">Country Trajectories</h2>
      <div class="card">
        {chart_blocks["trajectories"]}
        <p class="card-note">
          Log scale keeps early China and India visible. A linear axis hides them behind the United States. China sits above Japan in 1960 in this file — an early World Bank current-dollar artifact. The first year China exceeds Japan after 1980 is {story.china_passes_japan_year}.
        </p>
      </div>
    </section>

    <section class="section" id="rankings">
      <h2 class="section-title">Latest Country Rankings ({ranking_year})</h2>
      <div class="card">
        {chart_blocks["rankings"]}
        <p class="card-note">
          The ranking uses current US dollars in the latest year. Exchange rates can change the order. World Bank aggregates are excluded.
        </p>
      </div>
    </section>

    <section class="section" id="arima">
      <h2 class="section-title">ARIMA Backtest &amp; 10-Year Projection</h2>
      <div class="card">
        {chart_blocks["arima-backtest"]}
        <p class="card-note">
          Expanding one-step forecasts from 2013 through {story.end_year} on log nominal GDP. Selected ARIMA{backtest.order} achieved {backtest.arima_mape:.3f}% MAPE vs. {backtest.naive_mape:.3f}% for the previous-year naive baseline.
        </p>
      </div>
      <div class="card">
        {chart_blocks["arima-projection"]}
        <p class="card-note">
          The projection uses the selected log ARIMA order on current-dollar World GDP. Interval bands widen quickly and represent statistical uncertainty, not a policy forecast.
        </p>
      </div>
    </section>

    <section class="section" id="methodology">
      <h2 class="section-title">Methodology &amp; Limitations</h2>
      <div class="card">
        <p style="margin-top: 0;">
          <strong>Data &amp; Provenance:</strong> Built from World Bank Open Data —
          <code>NY.GDP.MKTP.CD</code> (GDP, current US$) and <code>NY.GDP.MKTP.KD</code> (GDP, constant 2015 US$),
          licensed under <a href="https://datacatalog.worldbank.org/public-licenses#cc-by" target="_blank" rel="noopener noreferrer">CC BY 4.0</a>.
          Normalization drops invalid or nonpositive rows and flags World Bank aggregate regions so country rankings remain strictly sovereign/territorial.
        </p>
        <p>
          <strong>Scope:</strong> These charts describe historical macroeconomic series and a univariate log-ARIMA baseline. They cannot measure the causal effect of a specific event, which requires a causal design.
        </p>
        <p style="margin-bottom: 0;">
          <strong>About &amp; Credits:</strong> Data wrangling, modeling, and interactive visualization created by <strong>John R. Molina</strong>. Inspired by a data science final project examining market movements during the COVID-19 pandemic, expanded here to explore a broader view of global economic and financial markets.
        </p>
      </div>
    </section>

    <footer class="footer">
      <span>Created by John R. Molina · Code: MIT License · Data: World Bank CC BY 4.0</span>
      <span><a href="{GITHUB_URL}" target="_blank" rel="noopener noreferrer">View source &amp; Jupyter notebook on GitHub ↗</a></span>
    </footer>
  </main>

  <script>
    (function () {{
      var root = document.documentElement;
      var btn = document.getElementById("theme-toggle");
      var label = document.getElementById("theme-label");

      function currentTheme() {{
        return root.dataset.theme === "dark" ? "dark" : "light";
      }}

      function updateToggleUI(theme) {{
        if (!btn) return;
        label.textContent = theme === "dark" ? "Light" : "Dark";
      }}

      function syncPlotlyCharts() {{
        if (typeof Plotly === "undefined") return;
        var dark = currentTheme() === "dark";
        var mobile = window.innerWidth < 640;
        var isTouch = (window.matchMedia && window.matchMedia("(pointer: coarse)").matches) || mobile;

        var textColor = dark ? "#e6edf3" : "#1f2328";
        var gridColor = dark ? "#21262d" : "#ebf0f4";
        var zeroColor = dark ? "#444c56" : "#c8d1da";
        var boxBg = dark ? "rgba(22, 27, 34, 0.9)" : "rgba(255, 255, 255, 0.92)";
        var boxBorder = dark ? "#30363d" : "#d0d7de";

        var plots = document.querySelectorAll(".js-plotly-plot");
        plots.forEach(function (el) {{
          var chartId = el.layout && el.layout.meta && el.layout.meta.chart_id;
          var isRanking = chartId === "gdp-latest-ranking";
          var containerWidth = el.parentElement ? Math.floor(el.parentElement.clientWidth) : 0;

          var update = {{
            autosize: true,
            paper_bgcolor: "rgba(0,0,0,0)",
            plot_bgcolor: "rgba(0,0,0,0)",
            dragmode: isTouch ? false : "zoom",
            "font.family": "Google Sans, -apple-system, BlinkMacSystemFont, sans-serif",
            "font.color": textColor,
            "xaxis.gridcolor": gridColor,
            "xaxis.linecolor": gridColor,
            "xaxis.zerolinecolor": zeroColor,
            "yaxis.gridcolor": gridColor,
            "yaxis.linecolor": gridColor,
            "yaxis.zerolinecolor": zeroColor,
            "legend.font.color": textColor,
            "hoverlabel.bgcolor": dark ? "#161b22" : "#ffffff",
            "hoverlabel.bordercolor": boxBorder,
            "hoverlabel.font.color": textColor
          }};

          if (containerWidth > 0) {{
            update.width = containerWidth;
          }}

          if (mobile) {{
            update["margin.l"] = isRanking ? 105 : 46;
            update["margin.r"] = isRanking ? 42 : 12;
            update["margin.t"] = 24;
            update["margin.b"] = 52;
            update["legend.orientation"] = "h";
            update["legend.y"] = -0.22;
            update["legend.x"] = 0;
            update.height = isRanking ? 460 : 360;
          }} else {{
            update["margin.l"] = isRanking ? 130 : 64;
            update["margin.r"] = isRanking ? 72 : 24;
            update["margin.t"] = 28;
            update["margin.b"] = 48;
            update["legend.orientation"] = "v";
            update["legend.y"] = 1;
            update["legend.x"] = 1.02;
            update.height = isRanking ? 520 : 440;
          }}

          var anns = (el.layout && el.layout.annotations) || [];
          anns.forEach(function (ann, idx) {{
            update["annotations[" + idx + "].font.color"] = textColor;
            if (ann.bgcolor) {{
              update["annotations[" + idx + "].bgcolor"] = boxBg;
              update["annotations[" + idx + "].bordercolor"] = boxBorder;
            }}
          }});

          Plotly.relayout(el, update).then(function () {{
            Plotly.Plots.resize(el);
          }});
        }});
      }}

      function applyTheme(theme, persist) {{
        root.dataset.theme = theme;
        updateToggleUI(theme);
        if (persist) {{
          try {{ localStorage.setItem("geia-theme", theme); }} catch (e) {{}}
        }}
        syncPlotlyCharts();
      }}

      updateToggleUI(currentTheme());

      if (btn) {{
        btn.addEventListener("click", function () {{
          applyTheme(currentTheme() === "dark" ? "light" : "dark", true);
        }});
      }}

      if (window.matchMedia) {{
        var mq = window.matchMedia("(prefers-color-scheme: dark)");
        var onMediaChange = function (e) {{
          try {{
            if (localStorage.getItem("geia-theme")) return;
          }} catch (err) {{}}
          applyTheme(e.matches ? "dark" : "light", false);
        }};
        if (mq.addEventListener) {{
          mq.addEventListener("change", onMediaChange);
        }} else if (mq.addListener) {{
          mq.addListener(onMediaChange);
        }}
      }}

      var resizeTimer = null;
      function scheduleSync() {{
        clearTimeout(resizeTimer);
        resizeTimer = setTimeout(syncPlotlyCharts, 150);
      }}
      window.addEventListener("resize", scheduleSync);
      window.addEventListener("orientationchange", scheduleSync);
      if (window.screen && window.screen.orientation && window.screen.orientation.addEventListener) {{
        window.screen.orientation.addEventListener("change", scheduleSync);
      }}
      if (typeof ResizeObserver !== "undefined") {{
        var ro = new ResizeObserver(scheduleSync);
        document.querySelectorAll(".chart-wrap").forEach(function (wrap) {{
          ro.observe(wrap);
        }});
      }}

      window.addEventListener("load", syncPlotlyCharts);
    }})();
  </script>
</body>
</html>
"""


def main() -> None:
    SITE_DIR.mkdir(parents=True, exist_ok=True)
    data = build_charts()
    OUTPUT_HTML.write_text(render_html(data), encoding="utf-8")
    print(f"Wrote {OUTPUT_HTML.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
