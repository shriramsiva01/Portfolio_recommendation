# ============================================================
# frontend/pages/5_Predictions.py — ML Trend Predictions Page
# ============================================================
# This page lets users:
#   1. Enter a stock ticker
#   2. Run ML trend prediction (up/down/neutral)
#   3. View prediction confidence with a visual indicator
#   4. Get AI-generated stock insights
# ============================================================

import streamlit as st                                     # Streamlit UI
import requests                                            # HTTP client
from frontend.components.sidebar import render_sidebar, API_BASE_URL  # Shared


# ---- Page Configuration ----
st.set_page_config(
    page_title="Predictions | AI Portfolio Advisor",
    page_icon="🔮",
    layout="wide",
)

# ---- Custom CSS ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.prediction-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 20px;
    padding: 2rem;
    text-align: center;
    margin: 1rem 0;
}
.trend-up {
    font-size: 3rem;
    font-weight: 800;
    color: #2ecc71;
}
.trend-down {
    font-size: 3rem;
    font-weight: 800;
    color: #e74c3c;
}
.trend-neutral {
    font-size: 3rem;
    font-weight: 800;
    color: #f39c12;
}
.confidence-bar-bg {
    width: 100%;
    height: 12px;
    background: rgba(255,255,255,0.1);
    border-radius: 6px;
    margin: 1rem 0;
    overflow: hidden;
}
.confidence-bar-fill {
    height: 100%;
    border-radius: 6px;
    transition: width 0.5s ease;
}
.insight-section {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px;
    padding: 1.5rem;
    margin-top: 1rem;
}
</style>
""", unsafe_allow_html=True)

# Render sidebar
render_sidebar()

# ---- Page Title ----
st.markdown("# 🔮 ML Trend Predictions")
st.markdown("Machine learning-powered stock trend forecasting.")
st.markdown("---")


# ============================================================
# PREDICTION INPUT
# ============================================================
st.markdown("### 🎯 Run a Prediction")

pred_col1, pred_col2 = st.columns([3, 1])

with pred_col1:
    # Stock ticker input
    predict_ticker = st.text_input(
        "Enter Stock Ticker",
        value="AAPL",
        placeholder="e.g., AAPL, MSFT, GOOGL, TSLA",
        key="predict_ticker",
    ).upper().strip()

with pred_col2:
    st.markdown("")  # Spacing
    st.markdown("")  # Align button with input field
    run_prediction = st.button("🔮 Predict", type="primary", use_container_width=True)


# ============================================================
# RUN PREDICTION
# ============================================================
if run_prediction:
    if not predict_ticker:
        st.error("⚠️ Please enter a ticker symbol.")
    else:
        with st.spinner(f"🧠 Running ML prediction for {predict_ticker}..."):
            try:
                # ---- Call Prediction API ----
                pred_response = requests.post(
                    f"{API_BASE_URL}/api/predictions/{predict_ticker}",
                    timeout=30,     # ML prediction can take a while (fetching + computing)
                )

                if pred_response.status_code == 200:
                    prediction = pred_response.json()
                    st.session_state.last_prediction = prediction

                    # ---- Display Prediction Result ----
                    st.markdown("---")

                    result_col1, result_col2 = st.columns([1, 1])

                    with result_col1:
                        # Determine trend styling
                        trend = prediction["trend"]
                        if trend == "up":
                            trend_class = "trend-up"
                            trend_icon = "↑"
                            trend_text = "BULLISH (UP)"
                            bar_color = "#2ecc71"
                        elif trend == "down":
                            trend_class = "trend-down"
                            trend_icon = "↓"
                            trend_text = "BEARISH (DOWN)"
                            bar_color = "#e74c3c"
                        else:
                            trend_class = "trend-neutral"
                            trend_icon = "→"
                            trend_text = "NEUTRAL"
                            bar_color = "#f39c12"

                        confidence = prediction["confidence"]
                        confidence_pct = round(confidence * 100, 1)

                        # Display the prediction card
                        st.markdown(f"""
                        <div class="prediction-card">
                            <div style="color: #a0a0b0; font-size: 1.1rem;">
                                Prediction for <strong style="color: #00d2ff;">{predict_ticker}</strong>
                            </div>
                            <div class="{trend_class}">
                                {trend_icon} {trend_text}
                            </div>
                            <div style="color: #a0a0b0; margin-top: 1rem; font-size: 0.95rem;">
                                Model Confidence
                            </div>
                            <div style="color: #e0e0e0; font-size: 1.8rem; font-weight: 700;">
                                {confidence_pct}%
                            </div>
                            <div class="confidence-bar-bg">
                                <div class="confidence-bar-fill"
                                     style="width: {confidence_pct}%; background: {bar_color};"></div>
                            </div>
                            <div style="color: #666; font-size: 0.8rem; margin-top: 0.5rem;">
                                Model: {prediction.get('model_version', 'v1.0')} |
                                Date: {prediction.get('prediction_date', 'N/A')}
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                    with result_col2:
                        # Explain the prediction
                        st.markdown("""
                        <div class="prediction-card">
                            <h4 style="color: #00d2ff; margin-top: 0;">📊 How It Works</h4>
                            <p style="color: #a0a0b0; text-align: left; line-height: 1.8;">
                                The prediction uses a <strong style="color: #e0e0e0;">Random Forest Classifier</strong>
                                trained on 7 technical indicators:
                            </p>
                            <ul style="color: #a0a0b0; text-align: left; line-height: 2;">
                                <li>5-Day & 20-Day Moving Averages</li>
                                <li>RSI (Relative Strength Index)</li>
                                <li>MACD (Momentum)</li>
                                <li>Price Volatility</li>
                                <li>Volume Analysis</li>
                                <li>Daily Returns</li>
                            </ul>
                            <p style="color: #666; font-size: 0.8rem; text-align: left;">
                                ⚠️ This is for educational purposes only. Not financial advice.
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

                else:
                    error = pred_response.json().get("detail", "Prediction failed.")
                    st.error(f"⚠️ {error}")

            except requests.exceptions.ConnectionError:
                st.error("🔌 Cannot connect to backend. Make sure FastAPI server is running.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")


# ============================================================
# STOCK INSIGHT
# ============================================================
st.markdown("---")
st.markdown("### 💡 Stock Analysis")

insight_ticker = st.text_input(
    "Analyze a Stock",
    value=predict_ticker if predict_ticker else "AAPL",
    key="insight_ticker_input",
).upper().strip()

if st.button("🧠 Generate Insight", use_container_width=True):
    if not insight_ticker:
        st.error("⚠️ Please enter a ticker.")
    else:
        with st.spinner(f"🤖 Analyzing {insight_ticker}..."):
            try:
                insight_response = requests.get(
                    f"{API_BASE_URL}/api/insights/{insight_ticker}",
                    timeout=15,
                )

                if insight_response.status_code == 200:
                    insight = insight_response.json()

                    # Display insight
                    st.markdown(f"""
                    <div class="insight-section">
                        <h4 style="color: #00d2ff; margin-top: 0;">
                            📋 {insight_ticker} Analysis
                        </h4>
                        <p style="color: #e0e0e0; line-height: 1.6;">
                            {insight.get('summary', 'No summary available.')}
                        </p>
                    </div>
                    """, unsafe_allow_html=True)

                    # Key Metrics
                    metrics = insight.get("key_metrics", {})
                    if metrics:
                        st.markdown("#### 📊 Key Metrics")
                        metric_cols = st.columns(min(len(metrics), 4))
                        for i, (key, value) in enumerate(metrics.items()):
                            with metric_cols[i % len(metric_cols)]:
                                display_key = key.replace("_", " ")
                                st.metric(display_key, f"{value:.2f}")

                    # Recommendation
                    st.markdown(f"""
                    <div class="insight-section">
                        <h4 style="color: #00d2ff; margin-top: 0;">💡 Recommendation</h4>
                        <p style="color: #e0e0e0;">{insight.get('recommendation', 'N/A')}</p>
                    </div>
                    """, unsafe_allow_html=True)

                    # Risk Factors
                    risk_factors = insight.get("risk_factors", [])
                    if risk_factors:
                        st.markdown("#### ⚠️ Risk Factors")
                        for factor in risk_factors:
                            st.warning(factor)

                else:
                    st.warning(f"⚠️ Could not generate insight for {insight_ticker}.")

            except requests.exceptions.ConnectionError:
                st.error("🔌 Cannot connect to backend.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")


# ============================================================
# DISCLAIMER
# ============================================================
st.markdown("---")
st.markdown("""
<div style="background: rgba(231,76,60,0.1); border: 1px solid rgba(231,76,60,0.3);
            border-radius: 12px; padding: 1rem; text-align: center;">
    <p style="color: #e74c3c; font-weight: 700; margin: 0;">⚠️ Disclaimer</p>
    <p style="color: #a0a0b0; font-size: 0.85rem; margin: 0.5rem 0 0 0;">
        These predictions are generated by a machine learning model for
        <strong>educational and demonstration purposes only</strong>.
        They should NOT be used as actual financial advice.
        Always consult a qualified financial advisor before making investment decisions.
    </p>
</div>
""", unsafe_allow_html=True)
