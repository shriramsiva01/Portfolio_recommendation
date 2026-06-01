# ============================================================
# frontend/app.py — Main Streamlit Application Entry Point
# ============================================================
# This is the home page of the Streamlit multi-page app.
# Run with: streamlit run frontend/app.py --server.port 8501
#
# Streamlit is a Python library that turns scripts into web apps.
# You write Python code, and Streamlit renders it as an interactive
# web interface — no HTML/CSS/JavaScript needed.
#
# Multi-page apps work by placing Python files in a pages/ folder.
# Streamlit automatically creates a sidebar with navigation links.
# ============================================================

import streamlit as st  # The main Streamlit library — all UI elements come from here


# ============================================================
# PAGE CONFIGURATION
# ============================================================
# st.set_page_config() MUST be the first Streamlit command in the script.
# It sets the browser tab title, icon, and layout.
st.set_page_config(
    page_title="AI Portfolio Advisor",     # Browser tab title
    page_icon="🤖",                        # Browser tab icon (emoji or image path)
    layout="wide",                          # Use the full page width (vs. "centered")
    initial_sidebar_state="expanded",       # Sidebar starts open
)


# ============================================================
# CUSTOM CSS STYLING
# ============================================================
# Streamlit allows injecting custom CSS for styling beyond the defaults.
# st.markdown() with unsafe_allow_html=True lets us embed raw HTML/CSS.
st.markdown("""
    <style>
    /* ---- Main page background gradient ---- */
    .stApp {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    }

    /* ---- Hero title styling ---- */
    .hero-title {
        font-size: 3.5rem;
        font-weight: 800;
        background: linear-gradient(90deg, #00d2ff, #3a7bd5, #00d2ff);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        text-align: center;
        margin-bottom: 0;
        animation: shimmer 3s ease-in-out infinite;
    }

    /* ---- Shimmer animation for the title ---- */
    @keyframes shimmer {
        0%, 100% { opacity: 1; }
        50% { opacity: 0.85; }
    }

    /* ---- Subtitle styling ---- */
    .hero-subtitle {
        font-size: 1.3rem;
        color: #a0a0b0;
        text-align: center;
        margin-top: 0.5rem;
        margin-bottom: 2rem;
    }

    /* ---- Feature card styling ---- */
    .feature-card {
        background: rgba(255, 255, 255, 0.05);
        border: 1px solid rgba(255, 255, 255, 0.1);
        border-radius: 16px;
        padding: 1.5rem;
        margin: 0.5rem 0;
        backdrop-filter: blur(10px);
        transition: transform 0.3s ease, box-shadow 0.3s ease;
    }

    .feature-card:hover {
        transform: translateY(-4px);
        box-shadow: 0 8px 25px rgba(0, 210, 255, 0.15);
    }

    .feature-icon {
        font-size: 2.5rem;
        margin-bottom: 0.5rem;
    }

    .feature-title {
        font-size: 1.2rem;
        font-weight: 700;
        color: #e0e0e0;
        margin-bottom: 0.3rem;
    }

    .feature-desc {
        font-size: 0.95rem;
        color: #8888a0;
        line-height: 1.5;
    }

    /* ---- Stats bar ---- */
    .stats-container {
        display: flex;
        justify-content: center;
        gap: 3rem;
        margin: 2rem 0;
        padding: 1.5rem;
        background: rgba(255,255,255,0.03);
        border-radius: 16px;
    }

    .stat-item {
        text-align: center;
    }

    .stat-value {
        font-size: 2rem;
        font-weight: 800;
        color: #00d2ff;
    }

    .stat-label {
        font-size: 0.85rem;
        color: #8888a0;
        margin-top: 0.3rem;
    }

    /* ---- Getting started section ---- */
    .getting-started {
        background: linear-gradient(135deg, rgba(0,210,255,0.1), rgba(58,123,213,0.1));
        border: 1px solid rgba(0, 210, 255, 0.2);
        border-radius: 16px;
        padding: 2rem;
        margin-top: 2rem;
    }

    .step-number {
        display: inline-block;
        width: 32px;
        height: 32px;
        line-height: 32px;
        text-align: center;
        background: #3a7bd5;
        color: white;
        border-radius: 50%;
        font-weight: 700;
        margin-right: 0.5rem;
    }
    </style>
""", unsafe_allow_html=True)


# ============================================================
# HERO SECTION
# ============================================================
# The hero section is the large, eye-catching header at the top of the page

st.markdown('<p class="hero-title">🤖 AI Portfolio Advisor</p>', unsafe_allow_html=True)
st.markdown(
    '<p class="hero-subtitle">'
    'Intelligent investment recommendations powered by machine learning'
    '</p>',
    unsafe_allow_html=True,
)

# ---- Stats Bar ----
# Shows impressive-looking numbers to make the app feel professional
st.markdown("""
<div class="stats-container">
    <div class="stat-item">
        <div class="stat-value">12+</div>
        <div class="stat-label">Asset Universe</div>
    </div>
    <div class="stat-item">
        <div class="stat-value">7</div>
        <div class="stat-label">Technical Indicators</div>
    </div>
    <div class="stat-item">
        <div class="stat-value">3</div>
        <div class="stat-label">Risk Profiles</div>
    </div>
    <div class="stat-item">
        <div class="stat-value">ML</div>
        <div class="stat-label">Powered Predictions</div>
    </div>
</div>
""", unsafe_allow_html=True)


# ============================================================
# FEATURE CARDS
# ============================================================
# Display the main features of the application in a grid layout

st.markdown("---")
st.markdown("### ✨ Features")

# Streamlit columns create a horizontal layout
# col1, col2, col3 = st.columns(3) creates 3 equal-width columns
col1, col2, col3 = st.columns(3)

with col1:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📋</div>
        <div class="feature-title">Risk Profiling</div>
        <div class="feature-desc">
            Complete a personalized questionnaire to determine your
            investment risk tolerance — low, medium, or high.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">💡</div>
        <div class="feature-title">AI Insights</div>
        <div class="feature-desc">
            Get intelligent analysis on stocks and portfolios
            with risk factors and recommendations.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📊</div>
        <div class="feature-title">Smart Portfolios</div>
        <div class="feature-desc">
            Receive AI-generated portfolio recommendations with
            optimal asset allocation based on your risk profile.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">⚠️</div>
        <div class="feature-title">Risk Dashboard</div>
        <div class="feature-desc">
            Monitor portfolio risk metrics including volatility,
            Sharpe ratio, and maximum drawdown.
        </div>
    </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">📈</div>
        <div class="feature-title">Live Market Data</div>
        <div class="feature-desc">
            Real-time stock prices, interactive charts, and
            market overview powered by Yahoo Finance.
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.markdown("""
    <div class="feature-card">
        <div class="feature-icon">🔮</div>
        <div class="feature-title">ML Predictions</div>
        <div class="feature-desc">
            Machine learning trend predictions using Random Forest
            with 7 technical indicators.
        </div>
    </div>
    """, unsafe_allow_html=True)


# ============================================================
# GETTING STARTED SECTION
# ============================================================
st.markdown("---")
st.markdown("""
<div class="getting-started">
    <h3 style="color: #00d2ff; margin-top: 0;">🚀 Getting Started</h3>
    <p style="color: #a0a0b0;">Follow these steps to get your personalized portfolio:</p>
    <p style="color: #e0e0e0;">
        <span class="step-number">1</span>
        <strong>Complete Risk Profile</strong> — Answer 6 questions about your investment preferences
    </p>
    <p style="color: #e0e0e0;">
        <span class="step-number">2</span>
        <strong>Get Portfolio</strong> — Receive a personalized portfolio recommendation
    </p>
    <p style="color: #e0e0e0;">
        <span class="step-number">3</span>
        <strong>Explore Markets</strong> — View live stock data and interactive charts
    </p>
    <p style="color: #e0e0e0;">
        <span class="step-number">4</span>
        <strong>Analyze Risk</strong> — Review your portfolio's risk metrics
    </p>
    <p style="color: #e0e0e0;">
        <span class="step-number">5</span>
        <strong>Get Predictions</strong> — Run ML predictions on any stock
    </p>
</div>
""", unsafe_allow_html=True)


# ============================================================
# SIDEBAR
# ============================================================
# The sidebar provides additional context and navigation

with st.sidebar:
    st.markdown("### 🤖 AI Portfolio Advisor")
    st.markdown("---")
    st.markdown("""
    **Tech Stack:**
    - 🐍 Python + FastAPI
    - 📊 Streamlit + Plotly
    - 🤖 Scikit-learn (Random Forest)
    - 📈 yfinance (Yahoo Finance)
    - 🗄️ SQLite + SQLAlchemy

    **Navigate** using the pages in the sidebar above.
    """)

    st.markdown("---")
    st.markdown(
        '<p style="color: #666; font-size: 0.8rem; text-align: center;">'
        'Built for portfolio demonstration purposes'
        '</p>',
        unsafe_allow_html=True,
    )
