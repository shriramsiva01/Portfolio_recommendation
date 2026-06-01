# ============================================================
# frontend/pages/4_Risk_Dashboard.py — Risk Analysis Dashboard
# ============================================================
# This page displays:
#   1. Portfolio-level risk metrics (volatility, Sharpe ratio, etc.)
#   2. AI-generated portfolio insights
#   3. Asset class diversification analysis
#   4. Risk factor warnings
# ============================================================

import streamlit as st                                     # Streamlit UI
import requests                                            # HTTP client
from frontend.components.sidebar import render_sidebar, API_BASE_URL  # Shared
from frontend.components.charts import create_comparison_bar           # Bar chart


# ---- Page Configuration ----
st.set_page_config(
    page_title="Risk Dashboard | AI Portfolio Advisor",
    page_icon="⚠️",
    layout="wide",
)

# ---- Custom CSS ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.risk-stat {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
}
.risk-stat-value {
    font-size: 2rem;
    font-weight: 700;
}
.risk-stat-label {
    color: #8888a0;
    font-size: 0.85rem;
    margin-top: 0.3rem;
}
.insight-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 1.5rem;
    margin: 1rem 0;
}
.risk-factor {
    background: rgba(231, 76, 60, 0.1);
    border-left: 4px solid #e74c3c;
    padding: 0.8rem 1rem;
    margin: 0.5rem 0;
    border-radius: 0 8px 8px 0;
    color: #e0e0e0;
}
</style>
""", unsafe_allow_html=True)

# Render sidebar
render_sidebar()

# ---- Page Title ----
st.markdown("# ⚠️ Risk Analysis Dashboard")
st.markdown("Comprehensive risk metrics and analysis for your portfolio.")
st.markdown("---")


# ============================================================
# CHECK FOR PORTFOLIO DATA
# ============================================================
if "portfolio_data" not in st.session_state or not st.session_state.portfolio_data:
    st.warning(
        "⚠️ No portfolio found. Please generate a portfolio on the Portfolio page first."
    )
    st.stop()

portfolio = st.session_state.portfolio_data


# ============================================================
# PORTFOLIO RISK METRICS
# ============================================================
st.markdown(f"### 📊 Risk Metrics for: {portfolio['portfolio_name']}")

# Calculate additional risk metrics
expected_return = portfolio.get("expected_return", 0) or 0
risk_metric = portfolio.get("risk_metric", 0) or 0
num_holdings = len(portfolio.get("allocations", []))

# Sharpe Ratio calculation
# Sharpe = (Return - Risk-Free Rate) / Risk
# Using 4% risk-free rate (approximate T-bill rate)
risk_free_rate = 4.0  # 4% annual
sharpe = round((expected_return - risk_free_rate) / risk_metric, 2) if risk_metric > 0 else 0

# Max single position (concentration risk)
allocations = portfolio.get("allocations", [])
max_weight = max((a["weight"] for a in allocations), default=0)
max_ticker = next((a["ticker"] for a in allocations if a["weight"] == max_weight), "N/A")

# Display metrics in cards
met_col1, met_col2, met_col3, met_col4 = st.columns(4)

with met_col1:
    # Color Sharpe ratio based on quality
    if sharpe > 1:
        sharpe_color = "#2ecc71"   # Green = good
    elif sharpe > 0.5:
        sharpe_color = "#f39c12"   # Orange = moderate
    else:
        sharpe_color = "#e74c3c"   # Red = poor

    st.markdown(f"""
    <div class="risk-stat">
        <div class="risk-stat-value" style="color: {sharpe_color};">{sharpe}</div>
        <div class="risk-stat-label">Sharpe Ratio</div>
    </div>
    """, unsafe_allow_html=True)

with met_col2:
    # Color volatility based on level
    vol_color = "#2ecc71" if risk_metric < 15 else "#f39c12" if risk_metric < 25 else "#e74c3c"
    st.markdown(f"""
    <div class="risk-stat">
        <div class="risk-stat-value" style="color: {vol_color};">{risk_metric:.1f}%</div>
        <div class="risk-stat-label">Portfolio Volatility</div>
    </div>
    """, unsafe_allow_html=True)

with met_col3:
    st.markdown(f"""
    <div class="risk-stat">
        <div class="risk-stat-value" style="color: #00d2ff;">{expected_return:.1f}%</div>
        <div class="risk-stat-label">Expected Return</div>
    </div>
    """, unsafe_allow_html=True)

with met_col4:
    conc_color = "#2ecc71" if max_weight < 15 else "#f39c12" if max_weight < 25 else "#e74c3c"
    st.markdown(f"""
    <div class="risk-stat">
        <div class="risk-stat-value" style="color: {conc_color};">{max_weight:.1f}%</div>
        <div class="risk-stat-label">Max Position ({max_ticker})</div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# ASSET CLASS BREAKDOWN
# ============================================================
st.markdown("---")

dash_col1, dash_col2 = st.columns([1, 1])

with dash_col1:
    st.markdown("### 📊 Asset Class Distribution")

    # Aggregate allocations by asset class
    class_weights = {}
    for alloc in allocations:
        cls = alloc["asset_class"].replace("_", " ").title()
        class_weights[cls] = class_weights.get(cls, 0) + alloc["weight"]

    # Create bar chart
    bar_fig = create_comparison_bar(class_weights, "Allocation by Asset Class (%)")
    st.plotly_chart(bar_fig, use_container_width=True)

with dash_col2:
    st.markdown("### 📈 Risk-Return Analysis")

    # Create a comparison of key metrics
    comparison_metrics = {
        "Expected Return (%)": expected_return,
        "Portfolio Risk (%)": risk_metric,
        "Sharpe Ratio": sharpe,
        "Holdings Count": float(num_holdings),
    }

    comp_fig = create_comparison_bar(comparison_metrics, "Portfolio Metrics Overview")
    st.plotly_chart(comp_fig, use_container_width=True)


# ============================================================
# AI PORTFOLIO INSIGHT
# ============================================================
st.markdown("---")
st.markdown("### 💡 AI Portfolio Analysis")

if st.button("🧠 Generate Portfolio Insight", type="primary", use_container_width=True):
    with st.spinner("🤖 Analyzing portfolio..."):
        try:
            response = requests.get(
                f"{API_BASE_URL}/api/insights/portfolio/{portfolio['id']}",
                timeout=15,
            )

            if response.status_code == 200:
                insight = response.json()

                # Display the insight
                st.markdown(f"""
                <div class="insight-card">
                    <h4 style="color: #00d2ff; margin-top: 0;">📋 Analysis Summary</h4>
                    <p style="color: #e0e0e0; line-height: 1.6;">{insight['summary']}</p>

                    <h4 style="color: #00d2ff;">💡 Recommendation</h4>
                    <p style="color: #e0e0e0;">{insight['recommendation']}</p>
                </div>
                """, unsafe_allow_html=True)

                # Display risk factors
                st.markdown("### ⚠️ Risk Factors")
                for factor in insight.get("risk_factors", []):
                    st.markdown(f"""
                    <div class="risk-factor">⚠️ {factor}</div>
                    """, unsafe_allow_html=True)

            else:
                st.warning("⚠️ Could not generate portfolio insight.")

        except requests.exceptions.ConnectionError:
            st.error("🔌 Cannot connect to backend.")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")


# ============================================================
# RISK LEVEL GUIDE
# ============================================================
st.markdown("---")
st.markdown("### 📖 Understanding Risk Metrics")

guide_col1, guide_col2 = st.columns(2)

with guide_col1:
    st.markdown("""
    **Sharpe Ratio** — Measures risk-adjusted return.
    - 🟢 > 1.0: Good (returns justify the risk)
    - 🟡 0.5 - 1.0: Moderate
    - 🔴 < 0.5: Poor (not enough return for the risk)

    **Volatility** — How much the portfolio value fluctuates.
    - 🟢 < 15%: Low volatility (stable)
    - 🟡 15-25%: Moderate volatility
    - 🔴 > 25%: High volatility (risky)
    """)

with guide_col2:
    st.markdown("""
    **Max Position** — Largest single holding (concentration risk).
    - 🟢 < 15%: Well-diversified
    - 🟡 15-25%: Moderate concentration
    - 🔴 > 25%: High concentration risk

    **Expected Return** — Projected annual gain.
    - Based on historical average returns of each asset
    - Past performance does not guarantee future results
    """)
