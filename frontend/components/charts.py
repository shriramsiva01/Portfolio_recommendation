# ============================================================
# frontend/components/charts.py — Reusable Plotly Chart Builders
# ============================================================
# Contains functions that create Plotly charts for use across
# multiple Streamlit pages.
#
# CHARTS:
#   1. create_allocation_donut  — Portfolio pie chart
#   2. create_candlestick_chart — Stock price candlesticks
#   3. create_line_chart        — Stock closing price line
#   4. create_risk_gauge        — Risk score gauge
#   5. create_comparison_bar    — Horizontal bar comparison
#   6. create_score_radar       — Portfolio score radar chart (NEW)
#   7. create_momentum_gauge    — Momentum score gauge (NEW)
#   8. create_forecast_chart    — Price forecast range (NEW)
#   9. create_signals_chart     — Trend signals bullets (NEW)
# ============================================================

import plotly.graph_objects as go       # Low-level Plotly API for full control
import plotly.express as px             # High-level Plotly API for quick charts
from typing import List, Dict           # Type hints


def create_allocation_donut(allocations: List[Dict]) -> go.Figure:
    """
    Create a donut chart showing portfolio allocation breakdown.
    Each slice represents one asset's allocation percentage.
    """

    labels = [a["ticker"] for a in allocations]
    values = [a["weight"] for a in allocations]
    asset_classes = [a["asset_class"] for a in allocations]

    # Build custom hover text with dollar amounts
    hover_texts = []
    for a in allocations:
        text = f"<b>{a['ticker']}</b><br>Allocation: {a['weight']:.1f}%"
        if a.get("dollar_amount"):
            text += f"<br>Amount: ${a['dollar_amount']:,.2f}"
        hover_texts.append(text)

    color_map = {
        "equity_large_cap": "#3a7bd5",
        "equity_growth": "#00d2ff",
        "bond": "#2ecc71",
        "gold": "#f1c40f",
        "etf_diversified": "#9b59b6",
    }

    colors = [color_map.get(ac, "#95a5a6") for ac in asset_classes]

    fig = go.Figure(data=[
        go.Pie(
            labels=labels,
            values=values,
            hole=0.45,
            marker=dict(
                colors=colors,
                line=dict(color="#1a1a2e", width=2),
            ),
            textinfo="label+percent",
            textfont=dict(size=12, color="white"),
            hovertext=hover_texts,
            hoverinfo="text",
        )
    ])

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        showlegend=True,
        legend=dict(
            font=dict(color="white", size=11),
            bgcolor="rgba(0,0,0,0)",
        ),
        margin=dict(l=20, r=20, t=30, b=20),
        height=400,
    )

    return fig


def create_candlestick_chart(prices: List[Dict], ticker: str) -> go.Figure:
    """Create a candlestick chart for stock price history."""

    dates = [p["date"] for p in prices]
    opens = [p["open"] for p in prices]
    highs = [p["high"] for p in prices]
    lows = [p["low"] for p in prices]
    closes = [p["close"] for p in prices]

    fig = go.Figure(data=[
        go.Candlestick(
            x=dates, open=opens, high=highs, low=lows, close=closes,
            increasing=dict(line=dict(color="#2ecc71"), fillcolor="#2ecc71"),
            decreasing=dict(line=dict(color="#e74c3c"), fillcolor="#e74c3c"),
            name=ticker,
        )
    ])

    fig.update_layout(
        title=dict(text=f"{ticker} Price Chart", font=dict(color="white", size=16)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,12,41,0.5)",
        font=dict(color="white"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)", rangeslider=dict(visible=False)),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Price ($)"),
        margin=dict(l=50, r=20, t=50, b=30),
        height=450,
    )

    return fig


def create_line_chart(prices: List[Dict], ticker: str) -> go.Figure:
    """Create a simple line chart for stock closing prices with gradient fill."""

    dates = [p["date"] for p in prices]
    closes = [p["close"] for p in prices]

    fig = go.Figure()
    fig.add_trace(go.Scatter(
        x=dates, y=closes, mode="lines", name=ticker,
        line=dict(color="#00d2ff", width=2),
        fill="tozeroy", fillcolor="rgba(0,210,255,0.1)",
    ))

    fig.update_layout(
        title=dict(text=f"{ticker} Closing Price", font=dict(color="white", size=16)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,12,41,0.5)",
        font=dict(color="white"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Price ($)"),
        margin=dict(l=50, r=20, t=50, b=30),
        height=400,
    )

    return fig


def create_risk_gauge(score: float, max_score: float = 10.0) -> go.Figure:
    """Create a gauge chart showing the user's risk score (0-10)."""

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title=dict(text="Risk Score", font=dict(color="white", size=16)),
        number=dict(font=dict(color="white", size=36), suffix="/10"),
        gauge=dict(
            axis=dict(range=[0, max_score], tickcolor="white"),
            bar=dict(color="#00d2ff"),
            bgcolor="rgba(0,0,0,0)",
            steps=[
                dict(range=[0, 3.5], color="#2ecc71"),
                dict(range=[3.5, 6.5], color="#f39c12"),
                dict(range=[6.5, 10], color="#e74c3c"),
            ],
            threshold=dict(line=dict(color="white", width=3), thickness=0.8, value=score),
        ),
    ))

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        height=300,
        margin=dict(l=30, r=30, t=50, b=10),
    )

    return fig


def create_comparison_bar(metrics: Dict[str, float], title: str = "") -> go.Figure:
    """Create a horizontal bar chart for comparing metrics."""

    names = list(metrics.keys())
    values = list(metrics.values())
    colors = [f"rgba({0 + i*30}, {210 - i*20}, {255 - i*10}, 0.8)" for i in range(len(names))]

    fig = go.Figure(go.Bar(
        y=names, x=values, orientation="h",
        marker=dict(color=colors, line=dict(color="rgba(255,255,255,0.2)", width=1)),
        text=[f"{v:.2f}" for v in values],
        textposition="auto", textfont=dict(color="white"),
    ))

    fig.update_layout(
        title=dict(text=title, font=dict(color="white", size=14)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,12,41,0.5)",
        font=dict(color="white"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        margin=dict(l=120, r=20, t=50, b=30),
        height=300,
    )

    return fig


# ============================================================
# NEW CHARTS FOR ML FEATURES
# ============================================================


def create_score_radar(scores: Dict[str, float]) -> go.Figure:
    """
    Create a radar/spider chart for portfolio quality scores.

    Each axis represents one scoring dimension (0-100).
    The shape shows where the portfolio is strong vs weak.

    Args:
        scores: Dict of {dimension_name: score_value}
                Example: {"Diversification": 100, "Risk-Return": 78, ...}

    Returns:
        go.Figure: Radar chart with filled area
    """

    categories = list(scores.keys())
    values = list(scores.values())

    # Close the polygon by repeating the first value
    categories += [categories[0]]
    values += [values[0]]

    fig = go.Figure()

    # Filled area
    fig.add_trace(go.Scatterpolar(
        r=values,
        theta=categories,
        fill="toself",                                  # Fill the area inside
        fillcolor="rgba(0,210,255,0.15)",               # Light cyan fill
        line=dict(color="#00d2ff", width=2),             # Cyan border
        marker=dict(size=8, color="#00d2ff"),            # Data points
        name="Score",
    ))

    fig.update_layout(
        polar=dict(
            bgcolor="rgba(0,0,0,0)",
            radialaxis=dict(
                visible=True,
                range=[0, 100],                          # All scores are 0-100
                gridcolor="rgba(255,255,255,0.1)",
                tickfont=dict(color="rgba(255,255,255,0.5)", size=9),
            ),
            angularaxis=dict(
                gridcolor="rgba(255,255,255,0.1)",
                tickfont=dict(color="white", size=11),
            ),
        ),
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        showlegend=False,
        margin=dict(l=60, r=60, t=30, b=30),
        height=350,
    )

    return fig


def create_momentum_gauge(score: float) -> go.Figure:
    """
    Create a momentum gauge chart (0-100).

    Different from risk gauge — this shows bullish/bearish momentum:
      0-30 = Bearish (red)
      30-70 = Neutral (yellow)
      70-100 = Bullish (green)

    Args:
        score: Momentum score (0-100)

    Returns:
        go.Figure: Gauge chart
    """

    # Determine color based on score
    if score > 60:
        bar_color = "#2ecc71"   # Green for bullish
    elif score < 40:
        bar_color = "#e74c3c"   # Red for bearish
    else:
        bar_color = "#f39c12"   # Orange for neutral

    fig = go.Figure(go.Indicator(
        mode="gauge+number",
        value=score,
        title=dict(text="Momentum Score", font=dict(color="white", size=14)),
        number=dict(font=dict(color="white", size=32), suffix="/100"),
        gauge=dict(
            axis=dict(range=[0, 100], tickcolor="white"),
            bar=dict(color=bar_color),
            bgcolor="rgba(0,0,0,0)",
            steps=[
                dict(range=[0, 30], color="rgba(231,76,60,0.3)"),     # Bearish zone
                dict(range=[30, 70], color="rgba(243,156,18,0.3)"),   # Neutral zone
                dict(range=[70, 100], color="rgba(46,204,113,0.3)"),  # Bullish zone
            ],
        ),
    ))

    fig.update_layout(
        paper_bgcolor="rgba(0,0,0,0)",
        font=dict(color="white"),
        height=250,
        margin=dict(l=20, r=20, t=40, b=10),
    )

    return fig


def create_forecast_chart(forecast: Dict) -> go.Figure:
    """
    Create a price forecast visualization showing projected price range.

    Shows current price as a point, projected price as a line,
    and optimistic/pessimistic range as a shaded area.

    Args:
        forecast: Dict with 'current_price', 'projected_price',
                  'optimistic_price', 'pessimistic_price', 'horizon_days'

    Returns:
        go.Figure: Forecast range chart
    """

    current = forecast.get("current_price", 0)
    projected = forecast.get("projected_price", 0)
    optimistic = forecast.get("optimistic_price", 0)
    pessimistic = forecast.get("pessimistic_price", 0)
    horizon = forecast.get("horizon_days", 30)

    # Create x-axis (days)
    days = [0, horizon]
    labels = ["Today", f"Day {horizon}"]

    fig = go.Figure()

    # Optimistic/pessimistic range (shaded area)
    fig.add_trace(go.Scatter(
        x=labels + labels[::-1],
        y=[current, optimistic, pessimistic, current],
        fill="toself",
        fillcolor="rgba(0,210,255,0.08)",
        line=dict(color="rgba(0,0,0,0)"),
        name="Price Range",
        showlegend=True,
    ))

    # Projected price line
    fig.add_trace(go.Scatter(
        x=labels, y=[current, projected],
        mode="lines+markers",
        line=dict(color="#00d2ff", width=3, dash="dash"),
        marker=dict(size=10, color="#00d2ff"),
        name=f"Projected (${projected:,.0f})",
    ))

    # Optimistic line
    fig.add_trace(go.Scatter(
        x=labels, y=[current, optimistic],
        mode="lines",
        line=dict(color="#2ecc71", width=1, dash="dot"),
        name=f"Optimistic (${optimistic:,.0f})",
    ))

    # Pessimistic line
    fig.add_trace(go.Scatter(
        x=labels, y=[current, pessimistic],
        mode="lines",
        line=dict(color="#e74c3c", width=1, dash="dot"),
        name=f"Pessimistic (${pessimistic:,.0f})",
    ))

    fig.update_layout(
        title=dict(text="30-Day Price Forecast", font=dict(color="white", size=14)),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,12,41,0.5)",
        font=dict(color="white"),
        xaxis=dict(gridcolor="rgba(255,255,255,0.05)"),
        yaxis=dict(gridcolor="rgba(255,255,255,0.05)", title="Price ($)"),
        legend=dict(font=dict(size=10, color="white"), bgcolor="rgba(0,0,0,0)"),
        margin=dict(l=50, r=20, t=50, b=30),
        height=350,
    )

    return fig
