# ============================================================
# frontend/pages/6_Trend_Analysis.py — Stock Trend Analysis Page
# ============================================================
# This page provides:
#   1. Stock ticker search with trend analysis
#   2. Momentum score gauge (0-100)
#   3. Volatility profile card
#   4. Support & resistance levels
#   5. 30-day price forecast chart
#   6. Technical signals checklist (5 signals)
#   7. AI-generated trend explanation
# ============================================================

import streamlit as st
import requests
from frontend.components.sidebar import render_sidebar, API_BASE_URL
from frontend.components.charts import create_momentum_gauge, create_forecast_chart


# ---- Page Configuration ----
st.set_page_config(
    page_title="Trend Analysis | AI Portfolio Advisor",
    page_icon="📈",
    layout="wide",
)

# ---- Custom CSS ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.trend-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
}
.trend-value {
    font-size: 1.6rem;
    font-weight: 700;
}
.trend-label {
    font-size: 0.8rem;
    color: #8888a0;
    margin-top: 0.3rem;
}
.signal-row {
    display: flex;
    align-items: center;
    gap: 0.8rem;
    padding: 0.7rem 1rem;
    margin: 0.4rem 0;
    border-radius: 10px;
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.06);
}
.signal-badge {
    display: inline-block;
    padding: 0.2rem 0.7rem;
    border-radius: 20px;
    font-size: 0.75rem;
    font-weight: 700;
    text-transform: uppercase;
    min-width: 70px;
    text-align: center;
}
.badge-bullish { background: rgba(46,204,113,0.2); color: #2ecc71; }
.badge-bearish { background: rgba(231,76,60,0.2); color: #e74c3c; }
.badge-neutral { background: rgba(243,156,18,0.2); color: #f39c12; }
.signal-name { color: #e0e0e0; font-weight: 600; font-size: 0.9rem; }
.signal-desc { color: #8888a0; font-size: 0.82rem; }
.level-row {
    display: flex;
    justify-content: space-between;
    padding: 0.4rem 0;
    border-bottom: 1px solid rgba(255,255,255,0.05);
}
.level-label { color: #8888a0; font-size: 0.85rem; }
.level-value { color: #e0e0e0; font-weight: 600; font-size: 0.9rem; }
.explanation-box {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    color: #c0c0d0;
    font-size: 0.95rem;
    line-height: 1.7;
    margin-top: 0.5rem;
}
.overall-trend {
    font-size: 1.5rem;
    font-weight: 800;
    text-align: center;
    padding: 0.8rem;
    border-radius: 12px;
    margin: 0.5rem 0;
}
</style>
""", unsafe_allow_html=True)

render_sidebar()

# ---- Page Title ----
st.markdown("# 📈 Stock Trend Analysis")
st.markdown("Comprehensive momentum, volatility, and forecast analysis powered by ML indicators.")
st.markdown("---")

# ============================================================
# STOCK TICKER INPUT
# ============================================================
input_col, btn_col = st.columns([3, 1])

with input_col:
    ticker_input = st.text_input(
        "Enter Stock Ticker",
        value="AAPL",
        placeholder="e.g., AAPL, MSFT, TSLA, GOOGL",
        key="trend_ticker",
    )

with btn_col:
    st.markdown("")  # Spacing to align with input
    analyze_clicked = st.button("🔍 Analyze Trend", type="primary", use_container_width=True)

# Popular stocks quick-select
st.markdown("**Quick Select:** ", unsafe_allow_html=True)
quick_cols = st.columns(8)
popular_tickers = ["AAPL", "MSFT", "GOOGL", "TSLA", "AMZN", "NVDA", "META", "SPY"]

for i, tick in enumerate(popular_tickers):
    with quick_cols[i]:
        if st.button(tick, key=f"quick_{tick}", use_container_width=True):
            st.session_state.trend_ticker = tick
            analyze_clicked = True
            ticker_input = tick

# ============================================================
# RUN TREND ANALYSIS
# ============================================================
if analyze_clicked and ticker_input:
    ticker = ticker_input.strip().upper()

    with st.spinner(f"🔍 Analyzing {ticker} — fetching data & computing indicators..."):
        try:
            response = requests.get(
                f"{API_BASE_URL}/api/analysis/trend/{ticker}",
                timeout=30,
            )

            if response.status_code == 200:
                data = response.json()
                st.session_state.trend_data = data
                st.session_state.trend_ticker_display = ticker
            else:
                error = response.json().get("detail", "Analysis failed.")
                st.error(f"⚠️ {error}")

        except requests.exceptions.ConnectionError:
            st.error("🔌 Cannot connect to backend. Make sure FastAPI server is running.")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")


# ============================================================
# DISPLAY TREND ANALYSIS
# ============================================================
if "trend_data" in st.session_state and st.session_state.trend_data:
    data = st.session_state.trend_data
    ticker = st.session_state.get("trend_ticker_display", "")

    st.markdown("---")
    st.markdown(f"## 📊 {ticker} Trend Analysis")

    # ---- Overall Trend Badge ----
    overall = data.get("overall_trend", "neutral")
    trend_colors = {
        "bullish": ("#2ecc71", "rgba(46,204,113,0.12)", "↗️ BULLISH"),
        "bearish": ("#e74c3c", "rgba(231,76,60,0.12)", "↘️ BEARISH"),
        "neutral": ("#f39c12", "rgba(243,156,18,0.12)", "↔️ NEUTRAL"),
        "unknown": ("#95a5a6", "rgba(149,165,166,0.12)", "❓ INSUFFICIENT DATA"),
    }
    t_color, t_bg, t_label = trend_colors.get(overall, trend_colors["neutral"])

    st.markdown(f"""
    <div class="overall-trend" style="color: {t_color}; background: {t_bg}; border: 1px solid {t_color}40;">
        {t_label}
    </div>
    """, unsafe_allow_html=True)

    # ---- Row 1: Momentum Gauge + Volatility + Support/Resistance ----
    r1c1, r1c2, r1c3 = st.columns([1, 1, 1])

    with r1c1:
        momentum = data.get("momentum_score", {})
        m_score = momentum.get("score", 50)
        gauge_fig = create_momentum_gauge(m_score)
        st.plotly_chart(gauge_fig, use_container_width=True)

        # Momentum details
        details = momentum.get("details", {})
        if details:
            st.markdown(f"""
            <div class="trend-card" style="font-size: 0.8rem; text-align: left; padding: 0.8rem;">
                <div class="level-row">
                    <span class="level-label">vs 20-day MA</span>
                    <span class="level-value">{details.get('price_vs_sma20_pct', 0):+.2f}%</span>
                </div>
                <div class="level-row">
                    <span class="level-label">vs 50-day MA</span>
                    <span class="level-value">{details.get('price_vs_sma50_pct', 0):+.2f}%</span>
                </div>
            </div>
            """, unsafe_allow_html=True)

    with r1c2:
        st.markdown("#### 📊 Volatility Profile")
        vol = data.get("volatility_profile", {})
        vol_class = vol.get("classification", "unknown")
        vol_colors = {"low": "#2ecc71", "medium": "#f39c12", "high": "#e74c3c", "unknown": "#95a5a6"}
        vc = vol_colors.get(vol_class, "#95a5a6")

        st.markdown(f"""
        <div class="trend-card">
            <div class="trend-value" style="color: {vc};">{vol.get('annualized_volatility', 0):.1f}%</div>
            <div class="trend-label">Annualized Volatility ({vol_class.upper()})</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("")

        st.markdown(f"""
        <div class="trend-card" style="text-align: left; padding: 0.8rem;">
            <div class="level-row">
                <span class="level-label">Daily Vol</span>
                <span class="level-value">{vol.get('daily_volatility', 0):.3f}%</span>
            </div>
            <div class="level-row">
                <span class="level-label">Max Daily Drop</span>
                <span class="level-value" style="color: #e74c3c;">{vol.get('max_daily_drop_pct', 0):.2f}%</span>
            </div>
            <div class="level-row">
                <span class="level-label">Max Daily Gain</span>
                <span class="level-value" style="color: #2ecc71;">+{vol.get('max_daily_gain_pct', 0):.2f}%</span>
            </div>
        </div>
        """, unsafe_allow_html=True)

    with r1c3:
        st.markdown("#### 🎯 Support & Resistance")
        sr = data.get("support_resistance", {})
        current = sr.get("current_price", 0)
        position = sr.get("position", "mid_range")
        supports = sr.get("support", [])
        resistances = sr.get("resistance", [])

        pos_labels = {
            "near_resistance": ("⬆️ Near Resistance", "#e74c3c"),
            "near_support": ("⬇️ Near Support", "#2ecc71"),
            "mid_range": ("↔️ Mid Range", "#f39c12"),
            "unknown": ("❓ Unknown", "#95a5a6"),
        }
        pos_text, pos_color = pos_labels.get(position, pos_labels["mid_range"])

        st.markdown(f"""
        <div class="trend-card">
            <div class="trend-value" style="color: #00d2ff;">${current:,.2f}</div>
            <div class="trend-label">Current Price</div>
            <div style="color: {pos_color}; font-size: 0.85rem; margin-top: 0.3rem; font-weight: 600;">
                {pos_text}
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("")

        st.markdown(f"""
        <div class="trend-card" style="text-align: left; padding: 0.8rem;">
            <div style="color: #2ecc71; font-weight: 600; font-size: 0.85rem; margin-bottom: 0.3rem;">
                Support Levels
            </div>
            {"".join(f'<div class="level-row"><span class="level-label">S{i+1}</span><span class="level-value" style="color: #2ecc71;">${s:,.2f}</span></div>' for i, s in enumerate(supports))}
            <div style="color: #e74c3c; font-weight: 600; font-size: 0.85rem; margin-top: 0.5rem; margin-bottom: 0.3rem;">
                Resistance Levels
            </div>
            {"".join(f'<div class="level-row"><span class="level-label">R{i+1}</span><span class="level-value" style="color: #e74c3c;">${r:,.2f}</span></div>' for i, r in enumerate(resistances))}
        </div>
        """, unsafe_allow_html=True)

    # ---- Row 2: Forecast Chart + Signals ----
    st.markdown("---")
    r2c1, r2c2 = st.columns([1, 1])

    with r2c1:
        st.markdown("### 🔮 30-Day Price Forecast")
        forecast = data.get("performance_forecast", {})
        if forecast.get("current_price", 0) > 0:
            forecast_fig = create_forecast_chart(forecast)
            st.plotly_chart(forecast_fig, use_container_width=True)

            # Forecast metrics
            exp_ret = forecast.get("expected_return_pct", 0)
            ret_color = "#2ecc71" if exp_ret > 0 else "#e74c3c"
            ann_ret = forecast.get("annualized_return_pct", 0)

            fc1, fc2, fc3 = st.columns(3)
            with fc1:
                st.markdown(f"""
                <div class="trend-card">
                    <div class="trend-value" style="color: {ret_color};">{exp_ret:+.1f}%</div>
                    <div class="trend-label">30-Day Return</div>
                </div>""", unsafe_allow_html=True)
            with fc2:
                st.markdown(f"""
                <div class="trend-card">
                    <div class="trend-value" style="color: {ret_color};">{ann_ret:+.1f}%</div>
                    <div class="trend-label">Annualized Return</div>
                </div>""", unsafe_allow_html=True)
            with fc3:
                st.markdown(f"""
                <div class="trend-card">
                    <div class="trend-value" style="color: #00d2ff;">${forecast.get('projected_price', 0):,.2f}</div>
                    <div class="trend-label">Projected Price</div>
                </div>""", unsafe_allow_html=True)
        else:
            st.info("Insufficient data for price forecast.")

    with r2c2:
        st.markdown("### 🚦 Technical Signals")
        signals = data.get("trend_signals", [])

        if signals:
            for sig in signals:
                name = sig.get("name", "")
                signal = sig.get("signal", "neutral")
                desc = sig.get("description", "")

                badge_class = f"badge-{signal}"

                st.markdown(f"""
                <div class="signal-row">
                    <span class="signal-badge {badge_class}">{signal}</span>
                    <div>
                        <div class="signal-name">{name}</div>
                        <div class="signal-desc">{desc}</div>
                    </div>
                </div>
                """, unsafe_allow_html=True)
        else:
            st.info("No signals available — insufficient data.")

    # ---- Row 3: AI Explanation ----
    explanation = data.get("explanation", "")
    if explanation:
        st.markdown("---")
        st.markdown("### 💬 AI Analysis Summary")
        st.markdown(f'<div class="explanation-box">{explanation}</div>', unsafe_allow_html=True)
