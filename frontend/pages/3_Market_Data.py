# ============================================================
# frontend/pages/3_Market_Data.py — Live Stock Market Data Page
# ============================================================
# This page lets users:
#   1. Search for any stock ticker
#   2. View current price and key stats
#   3. Toggle between candlestick and line charts
#   4. Select different time periods
#   5. View a market overview of major indices
# ============================================================

import streamlit as st                                     # Streamlit UI
import requests                                            # HTTP client
from frontend.components.sidebar import render_sidebar, API_BASE_URL  # Shared
from frontend.components.charts import (                   # Chart builders
    create_candlestick_chart,
    create_line_chart,
)


# ---- Page Configuration ----
st.set_page_config(
    page_title="Market Data | AI Portfolio Advisor",
    page_icon="📈",
    layout="wide",
)

# ---- Custom CSS ----
st.markdown("""
<style>
.stApp {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
}
.price-card {
    background: rgba(255,255,255,0.05);
    border: 1px solid rgba(255,255,255,0.1);
    border-radius: 16px;
    padding: 1.5rem;
    text-align: center;
}
.price-main {
    font-size: 2.5rem;
    font-weight: 800;
    color: #00d2ff;
}
.price-change-up { color: #2ecc71; font-size: 1.2rem; font-weight: 600; }
.price-change-down { color: #e74c3c; font-size: 1.2rem; font-weight: 600; }
.index-card {
    background: rgba(255,255,255,0.03);
    border: 1px solid rgba(255,255,255,0.08);
    border-radius: 12px;
    padding: 1rem;
    text-align: center;
}
</style>
""", unsafe_allow_html=True)

# Render sidebar
render_sidebar()

# ---- Page Title ----
st.markdown("# 📈 Market Data")
st.markdown("Search stocks and view real-time market data.")
st.markdown("---")


# ============================================================
# MARKET OVERVIEW
# ============================================================
st.markdown("### 🌍 Market Overview")

try:
    # Fetch market overview from API
    overview_response = requests.get(
        f"{API_BASE_URL}/api/stocks/market-overview",
        timeout=15,
    )

    if overview_response.status_code == 200:
        indices = overview_response.json()

        # Display each index in a column
        idx_cols = st.columns(len(indices))

        for i, index_data in enumerate(indices):
            with idx_cols[i]:
                change = index_data.get("change", 0)
                change_pct = index_data.get("change_percent", 0)
                change_class = "price-change-up" if change >= 0 else "price-change-down"
                arrow = "↑" if change >= 0 else "↓"

                st.markdown(f"""
                <div class="index-card">
                    <div style="color: #a0a0b0; font-size: 0.85rem;">{index_data['name']}</div>
                    <div style="color: #e0e0e0; font-size: 1.5rem; font-weight: 700;">
                        {index_data['price']:,.2f}
                    </div>
                    <div class="{change_class}">
                        {arrow} {abs(change):,.2f} ({abs(change_pct):.2f}%)
                    </div>
                </div>
                """, unsafe_allow_html=True)
    else:
        st.warning("⚠️ Could not load market overview.")

except requests.exceptions.ConnectionError:
    st.warning("🔌 Backend not available. Market overview requires the FastAPI server.")
except Exception as e:
    st.warning(f"⚠️ Market overview error: {str(e)}")


# ============================================================
# STOCK SEARCH
# ============================================================
st.markdown("---")
st.markdown("### 🔍 Stock Search")

# Create search controls in columns
search_col1, search_col2, search_col3 = st.columns([2, 1, 1])

with search_col1:
    # Text input for the stock ticker
    ticker_input = st.text_input(
        "Stock Ticker",
        value="AAPL",                              # Default to Apple
        placeholder="Enter ticker (e.g., AAPL, MSFT, GOOGL)",
        key="ticker_search",
    ).upper().strip()                               # Normalize to uppercase, remove whitespace

with search_col2:
    # Dropdown for time period selection
    period = st.selectbox(
        "Time Period",
        options=["1mo", "3mo", "6mo", "1y", "2y", "5y"],
        index=2,                                    # Default to "6mo" (index 2)
        key="period_select",
    )

with search_col3:
    # Radio buttons for chart type selection
    chart_type = st.radio(
        "Chart Type",
        options=["Candlestick", "Line"],
        horizontal=True,                            # Display side by side
        key="chart_type",
    )

# ---- Search Button ----
if st.button("🔍 Search", type="primary", use_container_width=True):
    if not ticker_input:
        st.error("⚠️ Please enter a ticker symbol.")
    else:
        # ---- Fetch Current Stock Info ----
        with st.spinner(f"Fetching data for {ticker_input}..."):
            try:
                # Get current stock info
                info_response = requests.get(
                    f"{API_BASE_URL}/api/stocks/{ticker_input}",
                    timeout=15,
                )

                if info_response.status_code == 200:
                    stock_info = info_response.json()

                    # Store in session state for persistence
                    st.session_state.stock_info = stock_info
                    st.session_state.searched_ticker = ticker_input

                    # ---- Display Stock Info Cards ----
                    st.markdown("---")
                    st.markdown(f"### {stock_info.get('company_name', ticker_input)} ({ticker_input})")

                    info_col1, info_col2, info_col3, info_col4 = st.columns(4)

                    change = stock_info.get("change", 0)
                    change_pct = stock_info.get("change_percent", 0)

                    with info_col1:
                        change_class = "price-change-up" if change >= 0 else "price-change-down"
                        arrow = "↑" if change >= 0 else "↓"
                        st.markdown(f"""
                        <div class="price-card">
                            <div class="price-main">${stock_info['current_price']:,.2f}</div>
                            <div class="{change_class}">
                                {arrow} ${abs(change):.2f} ({abs(change_pct):.2f}%)
                            </div>
                        </div>
                        """, unsafe_allow_html=True)

                    with info_col2:
                        st.metric("Day High", f"${stock_info.get('day_high', 0):,.2f}")
                        st.metric("Day Low", f"${stock_info.get('day_low', 0):,.2f}")

                    with info_col3:
                        vol = stock_info.get("volume", 0)
                        vol_str = f"{vol:,.0f}" if vol else "N/A"
                        st.metric("Volume", vol_str)

                        cap = stock_info.get("market_cap")
                        if cap:
                            cap_str = f"${cap/1e9:.1f}B" if cap >= 1e9 else f"${cap/1e6:.1f}M"
                        else:
                            cap_str = "N/A"
                        st.metric("Market Cap", cap_str)

                    with info_col4:
                        w52_high = stock_info.get("fifty_two_week_high")
                        w52_low = stock_info.get("fifty_two_week_low")
                        st.metric("52-Week High", f"${w52_high:,.2f}" if w52_high else "N/A")
                        st.metric("52-Week Low", f"${w52_low:,.2f}" if w52_low else "N/A")

                else:
                    st.error(f"⚠️ Could not fetch info for '{ticker_input}'.")

                # ---- Fetch Historical Data & Chart ----
                history_response = requests.get(
                    f"{API_BASE_URL}/api/stocks/{ticker_input}/history",
                    params={"period": period},
                    timeout=15,
                )

                if history_response.status_code == 200:
                    history_data = history_response.json()
                    prices = history_data.get("prices", [])

                    if prices:
                        st.markdown("---")

                        # Create the selected chart type
                        if chart_type == "Candlestick":
                            fig = create_candlestick_chart(prices, ticker_input)
                        else:
                            fig = create_line_chart(prices, ticker_input)

                        # Display the chart
                        st.plotly_chart(fig, use_container_width=True)
                    else:
                        st.warning("⚠️ No historical data available for this period.")
                else:
                    st.warning("⚠️ Could not fetch historical data.")

            except requests.exceptions.ConnectionError:
                st.error("🔌 Cannot connect to backend. Make sure FastAPI server is running.")
            except Exception as e:
                st.error(f"❌ Error: {str(e)}")
