# ============================================================
# frontend/pages/1_Risk_Profile.py — Risk Profiling Page
# ============================================================
# This page lets users:
#   1. Register with name, email, investment amount, risk slider
#   2. OR complete a 6-question risk assessment questionnaire
#   3. View their computed risk profile with a gauge chart
#
# TWO MODES:
#   - Quick Mode: Use the risk tolerance slider (low/medium/high)
#   - Detailed Mode: Answer 6 questions for a precise score
# ============================================================

import streamlit as st                                     # Streamlit UI library
import requests                                            # HTTP client for API calls
from frontend.components.sidebar import render_sidebar, API_BASE_URL  # Shared components
from frontend.components.charts import create_risk_gauge   # Gauge chart builder


# ---- Page Configuration ----
st.set_page_config(
    page_title="Risk Profile | AI Portfolio Advisor",
    page_icon="📋",
    layout="wide",
)

# ---- Custom CSS for this page ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.risk-question {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1rem 1.2rem;
    margin-bottom: 0.5rem;
}
.result-card {
    background: linear-gradient(135deg, rgba(0,210,255,0.1), rgba(58,123,213,0.1));
    border: 1px solid rgba(0,210,255,0.3);
    border-radius: 16px;
    padding: 2rem;
    text-align: center;
}
.mode-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 12px;
    padding: 1.5rem;
    text-align: center;
}
.mode-card:hover {
    border-color: rgba(0,210,255,0.3);
}
.investment-display {
    background: rgba(0,210,255,0.08);
    border: 1px solid rgba(0,210,255,0.2);
    border-radius: 12px;
    padding: 1rem 1.5rem;
    text-align: center;
    margin-top: 0.5rem;
}
</style>
""", unsafe_allow_html=True)

# Render the shared sidebar
render_sidebar()

# ---- Page Title ----
st.markdown("# 📋 Risk Profile & Registration")
st.markdown("Register, set your investment amount, and determine your risk tolerance.")
st.markdown("---")


# ============================================================
# SECTION 1: USER REGISTRATION WITH INVESTMENT AMOUNT
# ============================================================
st.markdown("### 👤 User Registration")
st.markdown("Create your account and specify how much you want to invest.")

# Three-column layout: name, email, investment amount
reg_col1, reg_col2, reg_col3 = st.columns(3)

with reg_col1:
    user_name = st.text_input(
        "Full Name",
        placeholder="Enter your full name",
        key="reg_name",
    )

with reg_col2:
    user_email = st.text_input(
        "Email Address",
        placeholder="you@example.com",
        key="reg_email",
    )

with reg_col3:
    # Investment amount input — key new feature
    # st.number_input creates a numeric field with up/down arrows
    investment_amount = st.number_input(
        "💰 Investment Amount (USD)",
        min_value=100.0,             # Minimum $100
        max_value=10000000.0,        # Maximum $10M
        value=10000.0,               # Default $10,000
        step=1000.0,                 # Increment by $1,000
        format="%.2f",               # Show 2 decimal places
        key="reg_investment",
        help="How much money do you want to invest? This will be used to calculate dollar allocations.",
    )

# ---- Risk Tolerance Slider ----
st.markdown("")
st.markdown("#### 🎚️ Quick Risk Tolerance")
st.markdown("*Drag the slider to select your risk comfort level:*")

# Create a labeled slider for risk tolerance
# This maps to the new simplified risk-tolerance endpoint
risk_slider = st.select_slider(
    "Risk Tolerance Level",
    options=["🟢 Low (Conservative)", "🟡 Medium (Balanced)", "🔴 High (Aggressive)"],
    value="🟡 Medium (Balanced)",
    key="risk_slider",
    help="Low = safety first, Medium = balanced growth, High = maximum returns with more risk",
)

# Map slider labels to API values
risk_map = {
    "🟢 Low (Conservative)": "low",
    "🟡 Medium (Balanced)": "medium",
    "🔴 High (Aggressive)": "high",
}
selected_risk = risk_map[risk_slider]

# Show a preview of what this risk level means
risk_descriptions = {
    "low": "📌 **Conservative:** Focus on bonds, blue-chip stocks, and gold. Lower returns but stable.",
    "medium": "📌 **Balanced:** Mix of equities, bonds, and ETFs. Moderate growth with managed risk.",
    "high": "📌 **Aggressive:** Heavy on growth stocks and equities. Higher potential returns with more volatility.",
}
st.info(risk_descriptions[selected_risk])

# ---- Register Button ----
if st.button("🚀 Register & Set Risk Profile", type="primary", use_container_width=True):
    if not user_name or not user_email:
        st.error("⚠️ Please fill in both name and email.")
    else:
        try:
            # Send registration with investment_amount and risk_tolerance
            response = requests.post(
                f"{API_BASE_URL}/api/users/register",
                json={
                    "name": user_name,
                    "email": user_email,
                    "investment_amount": investment_amount,
                    "risk_tolerance": selected_risk,
                },
                timeout=10,
            )

            if response.status_code == 201:
                user_data = response.json()

                # Store all user info in session state
                st.session_state.user_id = user_data["id"]
                st.session_state.user_name = user_data["name"]
                st.session_state.risk_level = user_data.get("risk_level")
                st.session_state.risk_score = user_data.get("risk_score")
                st.session_state.investment_amount = user_data.get("investment_amount")

                st.success(
                    f"✅ Registered successfully! User ID: {user_data['id']} | "
                    f"Risk: {user_data.get('risk_level', 'N/A').upper()} | "
                    f"Investment: ${investment_amount:,.2f}"
                )
                st.balloons()

                # Show result card
                level = user_data.get("risk_level", "medium")
                colors = {"low": "#2ecc71", "medium": "#f39c12", "high": "#e74c3c"}
                color = colors.get(level, "#95a5a6")

                st.markdown(f"""
                <div class="result-card">
                    <h2 style="color: {color}; margin-bottom: 0.5rem;">
                        {level.upper()} RISK
                    </h2>
                    <p style="font-size: 1.5rem; color: #00d2ff; margin: 0.5rem 0;">
                        Score: {user_data.get('risk_score', 0)}/10
                    </p>
                    <p style="font-size: 1.3rem; color: #e0e0e0; margin: 0.5rem 0;">
                        💰 Investment: ${investment_amount:,.2f}
                    </p>
                </div>
                """, unsafe_allow_html=True)

            elif response.status_code == 400:
                error_detail = response.json().get("detail", "Registration failed.")
                st.error(f"⚠️ {error_detail}")
            else:
                st.error(f"❌ Server error: {response.status_code}")

        except requests.exceptions.ConnectionError:
            st.error(
                "🔌 Cannot connect to the backend. "
                "Make sure the FastAPI server is running on port 8000."
            )
        except Exception as e:
            st.error(f"❌ Error: {str(e)}")


# ============================================================
# SECTION 2: DETAILED RISK QUESTIONNAIRE (Optional)
# ============================================================
st.markdown("---")
st.markdown("### 📝 Detailed Risk Assessment (Optional)")
st.markdown("*Already registered with the slider? You can refine your profile with these 6 questions.*")

# Only show questionnaire if user is registered
if "user_id" not in st.session_state or not st.session_state.user_id:
    st.info("👆 Please register first to take the detailed assessment.")
else:
    # Expandable section — keeps the page clean
    with st.expander("🔍 Take Detailed 6-Question Assessment", expanded=False):
        st.markdown(f"*Refining profile for User ID: {st.session_state.user_id}*")

        # ---- Question 1: Investment Horizon ----
        q1 = st.select_slider(
            "1️⃣ What is your investment time horizon?",
            options=["Less than 1 year", "1-3 years", "3-5 years", "More than 5 years"],
            value="3-5 years",
            key="q_horizon",
        )

        # ---- Question 2: Loss Tolerance ----
        q2 = st.select_slider(
            "2️⃣ If your portfolio lost 20% in a month, what would you do?",
            options=["Sell everything immediately", "Sell some positions",
                     "Hold and wait for recovery", "Buy more at lower prices"],
            value="Hold and wait for recovery",
            key="q_loss",
        )

        # ---- Question 3: Income Stability ----
        q3 = st.select_slider(
            "3️⃣ How stable is your current income?",
            options=["Very unstable / No income", "Somewhat stable",
                     "Stable salary", "Very stable with savings"],
            value="Stable salary",
            key="q_income",
        )

        # ---- Question 4: Investment Experience ----
        q4 = st.select_slider(
            "4️⃣ What is your investment experience?",
            options=["No experience", "Beginner (< 1 year)",
                     "Intermediate (1-5 years)", "Expert (5+ years)"],
            value="Beginner (< 1 year)",
            key="q_experience",
        )

        # ---- Question 5: Primary Goal ----
        q5 = st.select_slider(
            "5️⃣ What is your primary investment goal?",
            options=["Preserve capital", "Generate income",
                     "Balanced growth", "Aggressive growth"],
            value="Balanced growth",
            key="q_goal",
        )

        # ---- Question 6: Age Range ----
        q6 = st.select_slider(
            "6️⃣ What is your age range?",
            options=["55 or older", "40-54", "25-39", "18-24"],
            value="25-39",
            key="q_age",
        )

        # ---- Answer Mapping ----
        horizon_map = {"Less than 1 year": 1, "1-3 years": 2, "3-5 years": 3, "More than 5 years": 4}
        loss_map = {"Sell everything immediately": 1, "Sell some positions": 2, "Hold and wait for recovery": 3, "Buy more at lower prices": 4}
        income_map = {"Very unstable / No income": 1, "Somewhat stable": 2, "Stable salary": 3, "Very stable with savings": 4}
        exp_map = {"No experience": 1, "Beginner (< 1 year)": 2, "Intermediate (1-5 years)": 3, "Expert (5+ years)": 4}
        goal_map = {"Preserve capital": 1, "Generate income": 2, "Balanced growth": 3, "Aggressive growth": 4}
        age_map = {"55 or older": 1, "40-54": 2, "25-39": 3, "18-24": 4}

        if st.button("📊 Recalculate Risk Profile", type="primary", use_container_width=True):
            try:
                response = requests.post(
                    f"{API_BASE_URL}/api/users/{st.session_state.user_id}/risk-profile",
                    json={
                        "investment_horizon": horizon_map[q1],
                        "loss_tolerance": loss_map[q2],
                        "income_stability": income_map[q3],
                        "investment_experience": exp_map[q4],
                        "primary_goal": goal_map[q5],
                        "age_range": age_map[q6],
                    },
                    timeout=10,
                )

                if response.status_code == 200:
                    result = response.json()
                    st.session_state.risk_level = result["risk_level"]
                    st.session_state.risk_score = result["risk_score"]

                    st.markdown("---")
                    st.markdown("### 📊 Updated Risk Profile")

                    res_col1, res_col2 = st.columns([1, 1])

                    with res_col1:
                        gauge_fig = create_risk_gauge(result["risk_score"])
                        st.plotly_chart(gauge_fig, use_container_width=True)

                    with res_col2:
                        level = result["risk_level"]
                        colors = {"low": "#2ecc71", "medium": "#f39c12", "high": "#e74c3c"}
                        color = colors.get(level, "#95a5a6")

                        st.markdown(f"""
                        <div class="result-card">
                            <h2 style="color: {color}; margin-bottom: 0.5rem;">
                                {level.upper()} RISK
                            </h2>
                            <p style="font-size: 2rem; color: #00d2ff; margin: 0.5rem 0;">
                                {result['risk_score']}/10
                            </p>
                            <p style="color: #a0a0b0; font-size: 0.95rem; line-height: 1.6;">
                                {result['description']}
                            </p>
                        </div>
                        """, unsafe_allow_html=True)

                    st.success("✅ Risk profile updated! Navigate to Portfolio for recommendations.")

                else:
                    error_detail = response.json().get("detail", "Failed to compute risk profile.")
                    st.error(f"⚠️ {error_detail}")

            except requests.exceptions.ConnectionError:
                st.error("🔌 Cannot connect to backend. Make sure FastAPI server is running.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
