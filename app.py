import streamlit as st

from modules.database import initialize_database
from modules.auth_ui import (
    render_initial_admin_setup,
    render_login_page
)
from modules.dashboard import (
    admin_dashboard,
    user_dashboard
)

st.set_page_config(
    page_title="InsightAI | Business Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>


@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background-color: #F7F8FC;
}
/* Remove extra top whitespace */
.block-container {
    padding-top: 0rem !important;
    margin-top: 0rem !important;
}

[data-testid="stAppViewContainer"] {
    padding-top: 0rem !important;
}

[data-testid="stHeader"] {
    height: 0rem !important;
    min-height: 0rem !important;
    background: transparent !important;
}
.block-container {
    padding-top: 1.8rem;
    padding-bottom: 2rem;
    max-width: 1500px;
}

[data-testid="stSidebar"] {
    background-color: #171B35;
}

[data-testid="stSidebar"] * {
    color: #E8E9F5;
}

[data-testid="stSidebar"] .stButton > button {
    background: transparent;
    border: none;
    color: transparent;
    min-height: 2px;
    height: 2px;
    padding: 0;
    margin: 0;
}

[data-testid="stSidebar"] .stButton > button p {
    font-size: 1px;
}

h1, h2, h3 {
    color: #202544;
    font-family: 'Inter', sans-serif;
}

.stButton > button {
    border-radius: 10px;
    border: 1px solid #E1E3EF;
    background-color: white;
    color: #303657;
    font-weight: 600;
}

.stButton > button:hover {
    background-color: #EEEAFE;
    border-color: #8B7CF6;
    color: #6253D9;
}

div[data-testid="stVerticalBlockBorderWrapper"] {
    background-color: white;
    border: 1px solid #E8E9F2;
    border-radius: 14px;
}

hr {
    border-color: #E8E9F2;
}


</style>
""", unsafe_allow_html=True)


initialize_database()

if not render_initial_admin_setup():
    st.stop()

if "user" not in st.session_state:
    render_login_page()
    st.stop()

current_user = st.session_state["user"]

if current_user["role"] == "admin":
    admin_dashboard(current_user)
else:
    user_dashboard(current_user)
 