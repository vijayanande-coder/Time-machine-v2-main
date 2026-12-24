from typing import Any
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

LIGHT_LAYOUT = dict(
    template="plotly_white",
    paper_bgcolor="rgba(255, 255, 255, 0.0)",
    plot_bgcolor="#FFFFFF",
    font=dict(color="#1A2421", family="Inter, -apple-system, sans-serif", size=12),
    xaxis=dict(gridcolor="#E8EEEA", zerolinecolor="#CBD5E1", linecolor="#D4DDD7"),
    yaxis=dict(gridcolor="#E8EEEA", zerolinecolor="#CBD5E1", linecolor="#D4DDD7"),
)

FOREST_PALETTE = ["#64748B", "#B91C1C", "#D97706", "#059669", "#143628"]


def build_scenario_bar_chart(scenarios: list[dict[str, Any]], metric: str, title: str | None = None) -> go.Figure:
    """Clean editorial bar chart comparing scenarios on a selected numeric metric."""
    df = pd.DataFrame(scenarios)
    fig = px.bar(
        df,
        x="scenario",
        y=metric,
        color="scenario",
        color_discrete_sequence=FOREST_PALETTE,
        title=title or f"Scenario Comparison: {metric.replace('_', ' ').title()}",
        text_auto=".3s",
    )
    fig.update_layout(**LIGHT_LAYOUT, showlegend=False, height=360, margin=dict(l=20, r=20, t=50, b=30))
    fig.update_traces(marker_line_width=0, textposition="outside")
    return fig


def build_timeline_comparison_chart(
    timeline_series: list[dict[str, Any]],
    selected_year: int | None = None,
    title: str = "Past, Present & Modelled Future Sustainability Index (1990–2060)",
) -> go.Figure:
    """Plot Past (1990–2020), Present (2025), and Modelled Future (2030–2060) pathways."""
    df = pd.DataFrame(timeline_series)
    fig = go.Figure()

    line_specs = [
        ("Business as Usual", "#64748B", "dot", 2.4),
        ("Proposed Development", "#B91C1C", "dash", 2.8),
        ("Modified Proposal", "#D97706", "dashdot", 2.4),
        ("Sustainable Alternative", "#059669", "solid", 3.4),
    ]
    for col, color, dash, width in line_specs:
        actual_col = col if col in df.columns else (
            "Do Nothing" if col == "Business as Usual" else ("Original Proposal" if col == "Proposed Development" else col)
        )
        if actual_col in df.columns:
            fig.add_trace(
                go.Scatter(
                    x=df["year"],
                    y=df[actual_col],
                    mode="lines+markers",
                    name=col,
                    line=dict(color=color, width=width, dash=dash),
                    marker=dict(size=7),
                    hovertemplate=f"<b>{col}</b><br>Year: %{{x}}<br>Index: %{{y:.1f}}/100<extra></extra>",
                )
            )

    fig.add_vline(
        x=2025, line_width=1.8, line_dash="dash", line_color="#143628",
        annotation_text="Present (2025)", annotation_position="top left",
    )
    fig.add_vrect(x0=2025, x1=2060, fillcolor="rgba(5, 150, 105, 0.045)", line_width=0)

    if selected_year and selected_year >= 2030:
        fig.add_vline(
            x=selected_year, line_width=2.0, line_dash="solid", line_color="#059669",
            annotation_text=f"Selected: {selected_year}", annotation_position="bottom right",
        )

    fig.update_layout(
        **LIGHT_LAYOUT,
        title=title,
        xaxis_title="Year",
        yaxis_title="Environmental Sustainability Index (0–100)",
        yaxis_range=[0, 105],
        height=400,
        margin=dict(l=20, r=20, t=60, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def build_water_balance_chart(water_metrics: dict[str, Any]) -> go.Figure:
    """Grouped bar chart of annual & seasonal water availability vs demand & eco reserve."""
    labels = ["Annual Availability", "Monsoon (75%)", "Dry Season (25%)", "Estimated Demand", "Eco-Flow Reserve", "Net Balance"]
    vals = [
        float(water_metrics.get("annual_availability_mcm", 0)),
        float(water_metrics.get("monsoon_availability_mcm", 0)),
        float(water_metrics.get("dry_season_availability_mcm", 0)),
        float(water_metrics.get("estimated_demand_mcm", 0)),
        float(water_metrics.get("env_flow_reserve_mcm", 0)),
        float(water_metrics.get("net_balance_mcm", 0)),
    ]
    colors = ["#0369A1", "#0284C7", "#38BDF8", "#D97706", "#059669", "#143628" if vals[-1] >= 0 else "#B91C1C"]
    fig = go.Figure(go.Bar(x=labels, y=vals, marker_color=colors, text=[f"{v:,.1f}" for v in vals], textposition="outside"))
    fig.update_layout(
        **LIGHT_LAYOUT,
        title="Annual & Seasonal Water Balance (MCM/year)",
        yaxis_title="Million Cubic Metres (MCM/yr)",
        height=340,
        margin=dict(l=20, r=20, t=48, b=30),
    )
    return fig


def build_future_water_chart(future_series: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(future_series)
    fig = go.Figure()
    for col, color in [("Business as Usual", "#64748B"), ("Proposed Development", "#B91C1C"), ("Sustainable Alternative", "#059669")]:
        if col in df.columns:
            fig.add_trace(go.Scatter(x=df["year"], y=df[col], mode="lines+markers", name=col, line=dict(color=color, width=2.8)))
    fig.update_layout(
        **LIGHT_LAYOUT,
        title="Modelled Future Net Water Availability (2030–2060)",
        xaxis_title="Year",
        yaxis_title="Available Surplus (MCM/yr)",
        height=330,
        margin=dict(l=20, r=20, t=55, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def build_land_use_comparison_chart(breakdown: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(breakdown)
    melted = df.melt(id_vars="Land Class", var_name="Scenario", value_name="Hectares (ha)")
    fig = px.bar(
        melted, x="Land Class", y="Hectares (ha)", color="Scenario", barmode="group",
        color_discrete_map={"Original Proposal (ha)": "#B91C1C", "Sustainable Alternative (ha)": "#059669"},
        title="Land-Use Conversion: Original vs Sustainable Design (ha)",
        text_auto=".0f",
    )
    fig.update_layout(**LIGHT_LAYOUT, height=340, margin=dict(l=20, r=20, t=55, b=20),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


def build_nasa_climate_chart(monthly_precip: dict[str, float], monthly_temp: dict[str, float] | None = None) -> go.Figure | None:
    """Dual-axis NASA POWER monthly precipitation & temperature climatology chart."""
    months = ["JAN", "FEB", "MAR", "APR", "MAY", "JUN", "JUL", "AUG", "SEP", "OCT", "NOV", "DEC"]
    p_vals = [monthly_precip.get(m) for m in months]
    if not any(v is not None for v in p_vals):
        return None

    fig = go.Figure()
    fig.add_trace(
        go.Bar(x=months, y=[float(v or 0.0) for v in p_vals], name="Precipitation (mm/day)", marker_color="#1F513B")
    )
    if monthly_temp and any(monthly_temp.get(m) is not None for m in months):
        t_vals = [float(monthly_temp.get(m) or 0.0) for m in months]
        fig.add_trace(
            go.Scatter(
                x=months, y=t_vals, name="Mean Temp (°C)", yaxis="y2",
                mode="lines+markers", line=dict(color="#D97706", width=2.6), marker=dict(size=6),
            )
        )
        fig.update_layout(
            yaxis2=dict(title="Temperature (°C)", overlaying="y", side="right", showgrid=False)
        )

    fig.update_layout(
        **LIGHT_LAYOUT,
        title="NASA POWER Monthly Climatology (1981–2020 Average)",
        yaxis_title="Precipitation (mm/day)",
        height=350,
        margin=dict(l=20, r=20, t=58, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0),
    )
    return fig


def build_nasa_monthly_precip_chart(monthly_precip: dict[str, float]) -> go.Figure | None:
    """Backward-compatible wrapper."""
    return build_nasa_climate_chart(monthly_precip)


def build_forestry_projection_chart(forest_proj: dict[str, Any]) -> go.Figure | None:
    series = forest_proj.get("annual_series", [])
    if not series:
        return None
    df = pd.DataFrame(series)
    fig = px.line(
        df, x="year", y="forest_area_ha", color="scenario",
        title="30-Year Synthetic Forest Cover Projection (ha)",
        color_discrete_map={
            "Business as usual": "#B91C1C",
            "Conservation": "#D97706",
            "Conservation + restoration": "#059669",
        },
        labels={"year": "Year", "forest_area_ha": "Forest Area (ha)", "scenario": "Scenario"},
    )
    fig.update_layout(**LIGHT_LAYOUT, height=350, margin=dict(l=20, r=20, t=55, b=20),
                      legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0))
    return fig


def build_transport_emissions_chart(comparison: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(comparison)
    fig = px.bar(
        df, x="Option", y="Annual Emissions (tCO2e)", color="Option",
        color_discrete_sequence=FOREST_PALETTE,
        title="Estimated Annual Transport Emissions (tCO₂e/yr)",
        text_auto=".0f",
    )
    fig.update_layout(**LIGHT_LAYOUT, showlegend=False, height=340, margin=dict(l=20, r=20, t=50, b=30))
    return fig


def build_alternatives_radar_chart(alternatives: list[dict[str, Any]]) -> go.Figure:
    """Multi-criteria spider/radar chart comparing Original vs Sustainable alternatives."""
    cats = ["Env. Impact", "Water Eff.", "Land Eff.", "Social Equity", "Sustainability", "Feasibility"]
    keys = ["env_impact_score", "water_efficiency_score", "land_efficiency_score", "social_equity_score", "sustainability_score", "feasibility_score"]
    colors = ["#B91C1C", "#64748B", "#D97706", "#059669"]

    fig = go.Figure()
    for i, alt in enumerate(alternatives):
        vals = [float(alt.get(k, 50.0)) for k in keys]
        vals.append(vals[0])
        fig.add_trace(
            go.Scatterpolar(
                r=vals, theta=cats + [cats[0]], fill="toself",
                name=alt.get("option", f"Option {i + 1}")[:28],
                line=dict(color=colors[i % len(colors)], width=2.2),
                opacity=0.68,
            )
        )
    fig.update_layout(
        polar=dict(radialaxis=dict(visible=True, range=[0, 100], gridcolor="#DCE5DF")),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="#1A2421", family="Inter, sans-serif"),
        title="Multi-Criteria Decision Comparison (0–100 Transparent Weights)",
        height=400,
        margin=dict(l=30, r=30, t=65, b=25),
        legend=dict(orientation="h", yanchor="top", y=-0.08, xanchor="center", x=0.5),
    )
    return fig


def build_alternatives_weighted_bar(alternatives: list[dict[str, Any]]) -> go.Figure:
    df = pd.DataFrame(
        [{"Option": a.get("option", ""), "Weighted Score": float(a.get("weighted_score", 0.0))} for a in alternatives]
    )
    fig = px.bar(
        df, x="Weighted Score", y="Option", orientation="h",
        color="Weighted Score",
        color_continuous_scale=["#FCA5A5", "#FCD34D", "#059669"],
        range_color=[30, 95],
        title="Overall Transparent Weighted Score (0–100)",
        text_auto=".1f",
    )
    fig.update_layout(**LIGHT_LAYOUT, coloraxis_showscale=False, height=320, margin=dict(l=20, r=20, t=50, b=20))
    return fig
