import os
import logging
import streamlit as st

from src.db.neon_client import NeonClient
from src.db.redis_client import RedisManager
from src.chains.retriever import HybridRerankRetriever
from src.chains.generator import RAGGenerator
from src.chains.eli5_summarizer import ELI5Summarizer
from src.chains.comparison_chain import ComparisonChain
from src.chains.recommender_chain import PolicyRecommenderChain

from src.ui import (
    init_session_state,
    render_auth_screen,
    render_sidebar,
    render_preview_page,
    render_catalog_tab,
    render_comparison_tab,
    render_recommender_tab,
    render_floating_chatbot,
    render_chatbot_toggle_button,
)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- PAGE CONFIGURATION ---
st.set_page_config(
    page_title="Insurance Copilot & Recommendation Engine",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# --- CUSTOM STYLING (CSS) ---
css_file_path = os.path.join(os.path.dirname(__file__), "src", "ui", "styles.css")
try:
    with open(css_file_path, "r", encoding="utf-8") as f:
        custom_css = f.read()
    st.markdown(f"<style>{custom_css}</style>", unsafe_allow_html=True)
except Exception as e:
    logger.error("Failed to load custom CSS file: %s", e)

# --- INITIALIZE SESSION STATE ---
init_session_state()

# --- CACHED COMPONENT INITIALIZATION ---
@st.cache_resource
def get_db_clients():
    redis_mgr = RedisManager()
    neon_cli = NeonClient()
    retriever = HybridRerankRetriever(neon_client=neon_cli)
    generator = RAGGenerator(redis_manager=redis_mgr)
    eli5 = ELI5Summarizer()
    comparer = ComparisonChain()
    recommender = PolicyRecommenderChain()
    return redis_mgr, neon_cli, retriever, generator, eli5, comparer, recommender

redis_mgr, neon_cli, retriever, generator, eli5, comparer, recommender = get_db_clients()

# --- LOGIN SCREEN ---
if not st.session_state["logged_in"]:
    render_auth_screen(neon_cli, redis_mgr)
    st.stop()

# --- SIDEBAR ---
render_sidebar(neon_cli, redis_mgr)

# --- FETCH POLICIES LIST ---
try:
    policies_list = neon_cli.get_all_policies()
except Exception as e:
    policies_list = []
    logger.error("Failed to fetch policies: %s", e)

preloaded_policies = [p for p in policies_list if p.get("is_preloaded") is True]
custom_policies = [p for p in policies_list if p.get("is_preloaded") is False]

# --- PAGE ROUTING: PREVIEW OR DASHBOARD ---
if st.session_state.get("preview_policy_id"):
    render_preview_page(neon_cli, redis_mgr, retriever, eli5, generator)
else:
    # --- PAGE HEADER ---
    header_left, header_right = st.columns([4.5, 2.5])
    with header_left:
        st.markdown("""
        <div style="margin-bottom: 1.5rem;">
            <h1 style="font-weight: 800; margin: 0; font-size: 2.1rem; color: #0F172A;">🛡️ Enterprise Insurance Copilot</h1>
            <p style="color: #64748B; font-size: 1.05rem; margin-top: 0.2rem; margin-bottom: 0;">Compare policies, get instant plain-English explanations, and calculate suitability.</p>
        </div>
        """, unsafe_allow_html=True)
    with header_right:
        # Pass elements to catalog but let catalog render uploader under it
        pass

    # Navigation Tabs
    tab1, tab2, tab3 = st.tabs([
        "🔍 Policy Catalog & Preview",
        "⚖️ Dual-Policy Comparison Engine",
        "💡 AI Policy Recommender"
    ])

    with tab1:
        render_catalog_tab(policies_list, preloaded_policies, custom_policies, neon_cli)

    with tab2:
        render_comparison_tab(policies_list, redis_mgr, retriever, comparer)

    with tab3:
        render_recommender_tab(retriever, recommender)

# --- FLOATING CHATBOT CONTROLS & DISPLAY ---
render_floating_chatbot(policies_list, redis_mgr, retriever, generator)

# --- FLOATING ACTION TOGGLE BUTTON ---
render_chatbot_toggle_button()
