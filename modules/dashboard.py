import streamlit as st
import html

from modules.admin_ui import render_user_management
from modules.dataset_ui import render_dataset_management
from modules.cleaning_ui import render_data_cleaning
from modules.eda_ui import render_eda
from modules.insights_ui import render_insights
from modules.ai_assistant_ui import render_ai_assistant


# --------------------------------------------------
# SIDEBAR NAVIGATION
# --------------------------------------------------

def render_sidebar(user, pages):

    page_key = f"dashboard_page_{user['id']}"
    current_page = st.session_state.get(page_key, "Overview")

    if current_page not in pages:
        current_page = "Overview"

    icons = {
        "Overview": "⌂",
        "User Management": "♙",
        "Datasets": "▤",
        "Cleaning": "✧",
        "Analytics": "▥",
        "Insights": "◈",
        "AI Assistant": "✳"
    }

    labels = {
        "Overview": "Overview",
        "User Management": "User Management",
        "Datasets": "Datasets",
        "Cleaning": "Data Cleaning",
        "Analytics": "Analytics",
        "Insights": "Business Insights",
        "AI Assistant": "AI Assistant"
    }

    with st.sidebar:

        st.markdown("""
        <div style="padding:15px 8px 25px;">
            <div style="
                font-size:26px;
                font-weight:800;
                color:#B9AEFF;
            ">✦ InsightAI</div>
            <div style="
                font-size:11px;
                letter-spacing:2px;
                color:#A6AAC8;
            ">BUSINESS INTELLIGENCE</div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <div style="
            color:#858BAF;
            font-size:11px;
            font-weight:700;
            letter-spacing:1.5px;
            padding-left:8px;
            margin-bottom:12px;
        ">WORKSPACE</div>
        """, unsafe_allow_html=True)

        for page in pages:

            active = current_page == page

            background = "#39345F" if active else "transparent"
            color = "#D8D1FF" if active else "#BFC3D9"

            st.markdown(f"""
            <div style="
                background:{background};
                color:{color};
                padding:10px 13px;
                border-radius:10px;
                margin:5px 0;
                display:flex;
                align-items:center;
                gap:13px;
                font-size:14px;
                font-weight:600;
            ">
                <span style="font-size:19px;width:22px;">
                    {icons.get(page, "•")}
                </span>
                {labels.get(page, page)}
            </div>
            """, unsafe_allow_html=True)

            if st.button(
                f"Open {labels.get(page, page)}",
                key=f"nav_{user['id']}_{page}",
                use_container_width=True
            ):
                st.session_state[page_key] = page
                st.rerun()

        st.divider()

        st.markdown("""
        <div style="
            color:#858BAF;
            font-size:11px;
            font-weight:700;
            letter-spacing:1.5px;
        ">YOUR PROFILE</div>
        """, unsafe_allow_html=True)

        st.markdown(
            f"<div style='color:#FFFFFF;font-weight:700;padding-top:8px;'>"
            f"{html.escape(str(user['name']))}</div>",
            unsafe_allow_html=True
        )

        st.caption(user.get("email", "InsightAI User"))
        st.caption(f"Role: {user['role'].title()}")

        st.write("")

        if st.button(
            "↪ Logout",
            key=f"logout_{user['id']}",
            use_container_width=True
        ):
            st.session_state.pop("user", None)
            st.session_state.pop(page_key, None)
            st.rerun()

    return current_page


# --------------------------------------------------
# HEADER
# --------------------------------------------------

def render_header():

    # Removed the two unwanted header texts.
    # Reduced spacing below the header.
    st.markdown(
        """
        <style>
        .block-container {
            padding-top: 0.8rem !important;
        }

        div[data-testid="stVerticalBlock"] {
            gap: 0.8rem;
        }
        </style>
        """,
        unsafe_allow_html=True
    )


# --------------------------------------------------
# WELCOME BANNER
# --------------------------------------------------

def render_hero(user):

    username = html.escape(str(user.get("name", "User")))

    st.html(f"""
    <div style="
        background:linear-gradient(115deg,#20264A,#51458F,#7769C9);
        padding:32px;
        border-radius:18px;
        margin-bottom:25px;
        font-family:'Inter',sans-serif;
    ">
        <div style="
            font-size:11px;
            letter-spacing:2px;
            color:#D8D2FF;
            font-weight:700;
        ">INSIGHTAI DASHBOARD</div>

        <h1 style="
            color:#FFFFFF;
            font-family:'Inter',sans-serif;
            font-size:30px;
            font-weight:700;
            margin-top:14px;
            margin-bottom:8px;
        ">Welcome back, {username}!</h1>

        <p style="
            color:#E7E4FF;
            font-size:14px;
            margin:0;
        ">Your data. Your insights. One platform.</p>
    </div>
    """)


# --------------------------------------------------
# FEATURE CARDS
# --------------------------------------------------

def change_page(page, user):

    page_key = f"dashboard_page_{user['id']}"
    st.session_state[page_key] = page
    st.rerun()


def render_feature_cards(cards, user):

    st.subheader("Explore InsightAI")
    st.caption("Select a feature to continue.")

    for start in range(0, len(cards), 2):

        columns = st.columns(2)

        for index, card in enumerate(cards[start:start + 2]):

            with columns[index]:

                with st.container(border=True):

                    st.markdown(
                        f"### {card['icon']} {card['title']}"
                    )

                    st.write(card["description"])
                    st.write("")

                    if st.button(
                        "Explore →",
                        key=f"open_{user['id']}_{card['page']}",
                        use_container_width=True
                    ):
                        change_page(card["page"], user)


# --------------------------------------------------
# USER OVERVIEW
# --------------------------------------------------

def render_user_home(user):

    render_hero(user)

    cards = [
        {
            "icon": "📁",
            "title": "Dataset Management",
            "description": "Upload and manage your datasets.",
            "page": "Datasets"
        },
        {
            "icon": "🧹",
            "title": "Data Cleaning",
            "description": "Clean and prepare your data.",
            "page": "Cleaning"
        },
        {
            "icon": "📊",
            "title": "Analytics",
            "description": "Explore data and visualizations.",
            "page": "Analytics"
        },
        {
            "icon": "💡",
            "title": "Business Insights",
            "description": "Discover useful business findings.",
            "page": "Insights"
        },
        {
            "icon": "🤖",
            "title": "AI Business Assistant",
            "description": "Ask questions about your data.",
            "page": "AI Assistant"
        }
    ]

    render_feature_cards(cards, user)


# --------------------------------------------------
# ADMIN OVERVIEW
# --------------------------------------------------

def render_admin_home(user):

    render_hero(user)

    cards = [
        {
            "icon": "👥",
            "title": "User Management",
            "description": "Manage registered platform users.",
            "page": "User Management"
        }
    ]

    render_feature_cards(cards, user)


# --------------------------------------------------
# PAGE TITLE + BACK TO DASHBOARD
# --------------------------------------------------

def render_page_title(title, description=None, user=None):

    col1, col2 = st.columns([5, 2])

    with col1:
        st.title(title)

        if description:
            st.caption(description)

    with col2:

        st.write("")

        if st.button(
            "← Back to Dashboard",
            key=f"back_dashboard_{user['id']}" if user else "back_dashboard",
            use_container_width=True
        ):

            if user:
                st.session_state[
                    f"dashboard_page_{user['id']}"
                ] = "Overview"

            st.rerun()

    st.divider()


# --------------------------------------------------
# ADMIN DASHBOARD
# --------------------------------------------------

def admin_dashboard(user):

    pages = [
        "Overview",
        "User Management"
    ]

    page = render_sidebar(user, pages)

    render_header()

    if page == "Overview":

        render_admin_home(user)

    elif page == "User Management":

        render_page_title(
            "User Management",
            "Manage registered platform users.",
            user=user
        )

        render_user_management(user)


# --------------------------------------------------
# USER DASHBOARD
# --------------------------------------------------

def user_dashboard(user):

    pages = [
        "Overview",
        "Datasets",
        "Cleaning",
        "Analytics",
        "Insights",
        "AI Assistant"
    ]

    page = render_sidebar(user, pages)

    render_header()

    if page == "Overview":

        render_user_home(user)

    elif page == "Datasets":

        render_page_title(
            "Dataset Management",
            "Upload and manage your datasets.",
            user=user
        )

        render_dataset_management(user)

    elif page == "Cleaning":

        render_page_title(
            "Data Cleaning",
            "Prepare your data for analysis.",
            user=user
        )

        render_data_cleaning(user)

    elif page == "Analytics":

        render_page_title(
            "Analytics",
            "Explore patterns and visualizations.",
            user=user
        )

        render_eda(user)

    elif page == "Insights":

        render_page_title(
            "Business Insights",
            "Discover meaningful findings.",
            user=user
        )

        render_insights(user)

    elif page == "AI Assistant":

        render_page_title(
            "AI Business Assistant",
            "Ask questions about your data.",
            user=user
        )

        render_ai_assistant(user)