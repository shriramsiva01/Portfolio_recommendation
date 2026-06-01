# ============================================================
# frontend/components/sidebar.py — Sidebar Helper
# ============================================================
# Provides a shared sidebar configuration used across all pages.
# ============================================================

import streamlit as st  # Streamlit library


# ---- Backend API URL ----
# This is the URL the frontend uses to call the FastAPI backend.
# Change this if your backend is running on a different host/port.
API_BASE_URL = "http://localhost:8000"


def render_sidebar():
    """
    Render the shared sidebar content for all pages.

    Displays:
      - App branding
      - Current user info (if logged in)
      - Backend connection status indicator
    """

    with st.sidebar:
        st.markdown("### 🤖 AI Portfolio Advisor")
        st.markdown("---")

        # Show currently selected user (stored in session state)
        if "user_id" in st.session_state and st.session_state.user_id:
            st.success(f"👤 User ID: {st.session_state.user_id}")

            if "user_name" in st.session_state:
                st.markdown(f"**Name:** {st.session_state.user_name}")

            if "risk_level" in st.session_state and st.session_state.risk_level:
                # Color-code the risk level
                risk_colors = {"low": "🟢", "medium": "🟡", "high": "🔴"}
                icon = risk_colors.get(st.session_state.risk_level, "⚪")
                st.markdown(f"**Risk Level:** {icon} {st.session_state.risk_level.capitalize()}")
        else:
            st.info("👤 No user selected. Go to Risk Profile to register.")

        st.markdown("---")
        st.markdown(
            '<p style="color: #666; font-size: 0.8rem; text-align: center;">'
            'AI Portfolio Recommendation System v1.0'
            '</p>',
            unsafe_allow_html=True,
        )
