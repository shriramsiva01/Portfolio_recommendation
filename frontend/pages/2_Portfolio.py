# ============================================================
# frontend/pages/2_Portfolio.py — Portfolio Recommendation Page
# ============================================================
# This page:
#   1. Generates a portfolio recommendation with dollar amounts
#   2. Displays portfolio as an interactive donut chart
#   3. Shows a detailed allocation table with $ values
#   4. Displays AI-generated portfolio quality score
#   5. Shows recommendation explanations & strengths/weaknesses
#   6. Provides CSV download
# ============================================================

import streamlit as st                                     # Streamlit UI
import requests                                            # HTTP client
import pandas as pd                                        # DataFrame for tables
from frontend.components.sidebar import render_sidebar, API_BASE_URL  # Shared
from frontend.components.charts import (                   # Chart builders
    create_allocation_donut,
    create_score_radar,
)


# ---- Page Configuration ----
st.set_page_config(
    page_title="Portfolio | AI Portfolio Advisor",
    page_icon="📊",
    layout="wide",
)

# ---- Custom CSS ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.metric-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.2rem;
    text-align: center;
}
.metric-value {
    font-size: 1.8rem;
    font-weight: 700;
    color: #00d2ff;
}
.metric-label {
    font-size: 0.85rem;
    color: #8888a0;
    margin-top: 0.3rem;
}
.score-card {
    background: linear-gradient(135deg, rgba(0,210,255,0.08), rgba(58,123,213,0.08));
    border: 1px solid rgba(0,210,255,0.2);
    border-radius: 16px;
    padding: 1.5rem 2rem;
    text-align: center;
}
.grade-badge {
    display: inline-block;
    font-size: 2.5rem;
    font-weight: 900;
    padding: 0.3rem 1.2rem;
    border-radius: 12px;
    margin: 0.5rem 0;
}
.strength-item {
    background: rgba(46,204,113,0.1);
    border-left: 3px solid #2ecc71;
    padding: 0.5rem 1rem;
    margin: 0.3rem 0;
    border-radius: 0 8px 8px 0;
    color: #e0e0e0;
    font-size: 0.9rem;
}
.weakness-item {
    background: rgba(243,156,18,0.1);
    border-left: 3px solid #f39c12;
    padding: 0.5rem 1rem;
    margin: 0.3rem 0;
    border-radius: 0 8px 8px 0;
    color: #e0e0e0;
    font-size: 0.9rem;
}
.explanation-box {
    background: rgba(255,255,255,0.04);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.2rem 1.5rem;
    color: #c0c0d0;
    font-size: 0.95rem;
    line-height: 1.7;
}
</style>
""", unsafe_allow_html=True)

# Render sidebar
render_sidebar()

# ---- Page Title ----
st.markdown("# 📊 Portfolio Recommendation")
st.markdown("AI-generated portfolio based on your risk profile with dollar allocations.")
st.markdown("---")


# ============================================================
# CHECK USER STATE
# ============================================================
if "user_id" not in st.session_state or not st.session_state.user_id:
    st.warning("⚠️ Please register on the Risk Profile page first.")
    st.stop()

if "risk_level" not in st.session_state or not st.session_state.risk_level:
    st.warning("⚠️ Please complete the risk assessment first.")
    st.stop()


# ============================================================
# INVESTMENT AMOUNT OVERRIDE
# ============================================================
inv_col1, inv_col2 = st.columns([2, 1])

with inv_col1:
    st.markdown(f"### Generating portfolio for **{st.session_state.get('user_name', 'User')}** "
                f"(Risk Level: {st.session_state.risk_level.capitalize()})")

with inv_col2:
    # Allow overriding the investment amount
    current_amount = st.session_state.get("investment_amount", 10000.0) or 10000.0
    override_amount = st.number_input(
        "💰 Investment Amount ($)",
        min_value=100.0,
        max_value=10000000.0,
        value=float(current_amount),
        step=1000.0,
        format="%.2f",
        key="portfolio_investment",
    )

# ---- Generate Button ----
if st.button("🎯 Generate Portfolio Recommendation", type="primary", use_container_width=True):
    with st.spinner("🤖 Analyzing risk profile and selecting optimal assets..."):
        try:
            response = requests.post(
                f"{API_BASE_URL}/api/portfolio/recommend/{st.session_state.user_id}",
                json={"investment_amount": override_amount},
                timeout=15,
            )

            if response.status_code == 201:
                st.session_state.portfolio_data = response.json()
                st.session_state.investment_amount = override_amount
                st.success("✅ Portfolio generated successfully!")

                # Also fetch portfolio score
                portfolio_id = response.json().get("id")
                if portfolio_id:
                    try:
                        score_resp = requests.get(
                            f"{API_BASE_URL}/api/analysis/score/{portfolio_id}",
                            timeout=10,
                        )
                        if score_resp.status_code == 200:
                            st.session_state.portfolio_score = score_resp.json()
                    except Exception:
                        pass  # Score is optional

                    # Also fetch AI narrative
                    try:
                        narr_resp = requests.get(
                            f"{API_BASE_URL}/api/insights/portfolio/{portfolio_id}/narrative",
                            timeout=10,
                        )
                        if narr_resp.status_code == 200:
                            st.session_state.portfolio_narrative = narr_resp.json()
                    except Exception:
                        pass  # Narrative is optional

            else:
                error_detail = response.json().get("detail", "Failed to generate portfolio.")
                st.error(f"⚠️ {error_detail}")

        except requests.exceptions.ConnectionError:
            st.error("🔌 Cannot connect to backend. Make sure FastAPI server is running.")
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")


# ============================================================
# DISPLAY PORTFOLIO
# ============================================================
if "portfolio_data" in st.session_state and st.session_state.portfolio_data:
    portfolio = st.session_state.portfolio_data

    st.markdown("---")

    # ---- Portfolio Name & Metrics ----
    st.markdown(f"## 💼 {portfolio['portfolio_name']}")

    # Display key metrics in 5 cards (added investment amount)
    m1, m2, m3, m4, m5 = st.columns(5)

    with m1:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{portfolio.get('expected_return', 0):.1f}%</div>
            <div class="metric-label">Expected Return</div>
        </div>
        """, unsafe_allow_html=True)

    with m2:
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{portfolio.get('risk_metric', 0):.1f}%</div>
            <div class="metric-label">Portfolio Risk</div>
        </div>
        """, unsafe_allow_html=True)

    with m3:
        inv_amt = portfolio.get("investment_amount", 0) or 0
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">${inv_amt:,.0f}</div>
            <div class="metric-label">Total Invested</div>
        </div>
        """, unsafe_allow_html=True)

    with m4:
        num_holdings = len(portfolio.get("allocations", []))
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{num_holdings}</div>
            <div class="metric-label">Holdings</div>
        </div>
        """, unsafe_allow_html=True)

    with m5:
        classes = set(a["asset_class"] for a in portfolio.get("allocations", []))
        st.markdown(f"""
        <div class="metric-card">
            <div class="metric-value">{len(classes)}</div>
            <div class="metric-label">Asset Classes</div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("")

    # ---- Chart & Table Side by Side ----
    chart_col, table_col = st.columns([1, 1])

    with chart_col:
        st.markdown("### 🍩 Allocation Breakdown")
        allocations = portfolio.get("allocations", [])

        if allocations:
            donut_fig = create_allocation_donut(allocations)
            st.plotly_chart(donut_fig, use_container_width=True)

    with table_col:
        st.markdown("### 📋 Holdings Detail")

        if allocations:
            df = pd.DataFrame(allocations)

            # Build display columns with dollar amounts
            display_data = {
                "Ticker": df["ticker"],
                "Asset Class": df["asset_class"].str.replace("_", " ").str.title(),
                "Weight (%)": df["weight"],
            }

            # Add dollar amount column if available
            if "dollar_amount" in df.columns and df["dollar_amount"].notna().any():
                display_data["Amount ($)"] = df["dollar_amount"].apply(
                    lambda x: f"${x:,.2f}" if x else "—"
                )

            display_df = pd.DataFrame(display_data)
            display_df = display_df.sort_values("Weight (%)", ascending=False)

            st.dataframe(
                display_df,
                use_container_width=True,
                hide_index=True,
            )

            # CSV Download
            st.markdown("")
            csv_data = display_df.to_csv(index=False)
            st.download_button(
                label="📥 Download Portfolio as CSV",
                data=csv_data,
                file_name=f"portfolio_{portfolio['portfolio_name'].lower().replace(' ', '_')}.csv",
                mime="text/csv",
                use_container_width=True,
            )


    # ============================================================
    # PORTFOLIO QUALITY SCORE SECTION
    # ============================================================
    if "portfolio_score" in st.session_state and st.session_state.portfolio_score:
        score_data = st.session_state.portfolio_score

        st.markdown("---")
        st.markdown("### 📈 Portfolio Quality Score")

        score_col1, score_col2 = st.columns([1, 1])

        with score_col1:
            # Grade badge with color coding
            overall = score_data.get("overall_score", 0)
            grade = score_data.get("letter_grade", "N/A")

            # Color based on grade
            if overall >= 85:
                grade_color = "#2ecc71"   # Green for A
                grade_bg = "rgba(46,204,113,0.15)"
            elif overall >= 70:
                grade_color = "#00d2ff"   # Cyan for B
                grade_bg = "rgba(0,210,255,0.15)"
            elif overall >= 55:
                grade_color = "#f39c12"   # Orange for C
                grade_bg = "rgba(243,156,18,0.15)"
            else:
                grade_color = "#e74c3c"   # Red for D
                grade_bg = "rgba(231,76,60,0.15)"

            st.markdown(f"""
            <div class="score-card">
                <div class="grade-badge" style="color: {grade_color}; background: {grade_bg};">
                    {grade}
                </div>
                <p style="font-size: 1.5rem; color: {grade_color}; margin: 0.3rem 0; font-weight: 700;">
                    {overall}/100
                </p>
                <p style="color: #8888a0; font-size: 0.85rem;">Overall Portfolio Score</p>
            </div>
            """, unsafe_allow_html=True)

            st.markdown("")

            # Score breakdown bars
            dimensions = {
                "Diversification": score_data.get("diversification_score", 0),
                "Risk-Return": score_data.get("risk_return_score", 0),
                "Concentration": score_data.get("concentration_score", 0),
                "Balance": score_data.get("balance_score", 0),
                "Size": score_data.get("size_score", 0),
            }

            # Radar chart for scores
            radar_fig = create_score_radar(dimensions)
            st.plotly_chart(radar_fig, use_container_width=True)

        with score_col2:
            # Explanation
            explanation = score_data.get("explanation", "")
            if explanation:
                st.markdown("#### 💬 AI Explanation")
                st.markdown(f'<div class="explanation-box">{explanation}</div>', unsafe_allow_html=True)

            st.markdown("")

            # Strengths
            strengths = score_data.get("strengths", [])
            if strengths:
                st.markdown("#### ✅ Strengths")
                for s in strengths:
                    st.markdown(f'<div class="strength-item">✓ {s}</div>', unsafe_allow_html=True)

            st.markdown("")

            # Weaknesses
            weaknesses = score_data.get("weaknesses", [])
            if weaknesses:
                st.markdown("#### ⚠️ Areas to Improve")
                for w in weaknesses:
                    st.markdown(f'<div class="weakness-item">• {w}</div>', unsafe_allow_html=True)


    # ============================================================
    # AI INVESTMENT NARRATIVE SECTION
    # ============================================================
    if "portfolio_narrative" in st.session_state and st.session_state.portfolio_narrative:
        narr = st.session_state.portfolio_narrative

        st.markdown("---")
        st.markdown("### 🤖 AI Investment Narrative")
        st.markdown("*Professional-grade analysis generated by the AI recommendation engine.*")

        # Use tabs for clean organization
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📋 Overview", "⚠️ Risk Analysis", "🔀 Diversification",
            "🏷️ Stock Reasoning", "📄 Full Report"
        ])

        with tab1:
            overview = narr.get("portfolio_overview", "")
            if overview:
                st.markdown(f'<div class="explanation-box">{overview}</div>', unsafe_allow_html=True)

            st.markdown("")
            strengths_text = narr.get("strengths_summary", "")
            if strengths_text:
                st.markdown(strengths_text)

            weaknesses_text = narr.get("weaknesses_summary", "")
            if weaknesses_text:
                st.markdown(weaknesses_text)

        with tab2:
            risk_text = narr.get("risk_explanation", "")
            if risk_text:
                st.markdown(risk_text)

        with tab3:
            div_text = narr.get("diversification_rationale", "")
            if div_text:
                st.markdown(div_text)

        with tab4:
            reasoning_list = narr.get("allocation_reasoning", [])
            for item in reasoning_list:
                ticker = item.get("ticker", "")
                weight = item.get("weight", 0)
                cls = item.get("asset_class", "")
                dollar = item.get("dollar_amount")
                reasoning = item.get("reasoning", "")

                dollar_str = f" — ${dollar:,.2f}" if dollar else ""
                st.markdown(f"**{ticker}** | {cls} | {weight:.1f}%{dollar_str}")
                st.markdown(f"> {reasoning}")
                st.markdown("")

        with tab5:
            full_text = narr.get("full_narrative", "")
            if full_text:
                st.markdown(full_text)

else:
    st.markdown("")
    st.info("👆 Click the button above to generate your personalized portfolio recommendation.")
