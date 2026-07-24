import os
import uuid
import tempfile
import logging
import streamlit as st
from typing import List, Dict, Any

from src.db.neon_client import NeonClient
from src.db.redis_client import RedisManager
from src.ingestion.document_loader import DocumentLoader
from src.ingestion.chunker import DocumentChunker
from src.chains.retriever import HybridRerankRetriever
from src.chains.generator import RAGGenerator
from src.chains.eli5_summarizer import ELI5Summarizer
from src.chains.comparison_chain import ComparisonChain
from src.chains.recommender_chain import PolicyRecommenderChain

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
st.markdown("""
<style>
    /* Global Styles & Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
    }
    
    /* Main Header Banner */
    .main-header {
        background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #2563EB 100%);
        padding: 2rem;
        border-radius: 12px;
        color: white;
        margin-bottom: 2rem;
        box-shadow: 0 8px 16px rgba(0,0,0,0.1);
    }
    .main-header h1 {
        color: #F8FAFC;
        font-weight: 700;
        margin: 0;
    }
    .main-header p {
        color: #94A3B8;
        font-size: 1.1rem;
        margin-top: 0.5rem;
    }

    /* Metric & Badge Cards */
    .status-badge {
        display: inline-block;
        padding: 0.25rem 0.75rem;
        border-radius: 9999px;
        font-weight: 600;
        font-size: 0.85rem;
    }
    .badge-success { background-color: #DCFCE7; color: #166534; }
    .badge-warning { background-color: #FEF9C3; color: #854D0E; }
    .badge-error { background-color: #FEE2E2; color: #991B1B; }

    /* Custom Chat Message Styling */
    .stChatMessage {
        border-radius: 10px;
        padding: 1rem;
        margin-bottom: 0.75rem;
    }
    
    /* Citation Box */
    .citation-box {
        background-color: #F1F5F9;
        border-left: 4px solid #2563EB;
        padding: 0.75rem 1rem;
        margin-top: 0.5rem;
        border-radius: 0 6px 6px 0;
        font-size: 0.9rem;
    }

    /* FLOATING TOGGLE BUTTON ANCHOR CONTAINER AND BUTTON SIBLING */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-toggle-anchor),
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-toggle-anchor) + div[data-testid="stElementContainer"],
    .element-container:has(#whatsapp-chat-toggle-anchor),
    .element-container:has(#whatsapp-chat-toggle-anchor) + .element-container {
        position: fixed !important;
        bottom: 25px !important;
        right: 25px !important;
        z-index: 999999 !important;
        width: auto !important;
        height: auto !important;
        display: block !important;
    }

    /* TOGGLE BUTTON STYLE */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-toggle-anchor) + div[data-testid="stElementContainer"] button,
    .element-container:has(#whatsapp-chat-toggle-anchor) + .element-container button {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: white !important;
        font-size: 26px !important;
        border-radius: 50% !important;
        width: 60px !important;
        height: 60px !important;
        min-width: 60px !important;
        min-height: 60px !important;
        padding: 0 !important;
        box-shadow: 0 4px 15px rgba(0, 0, 0, 0.25) !important;
        border: none !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        cursor: pointer !important;
        position: relative !important;
        transition: all 0.3s cubic-bezier(0.175, 0.885, 0.32, 1.275) !important;
    }

    div[data-testid="stElementContainer"]:has(#whatsapp-chat-toggle-anchor) + div[data-testid="stElementContainer"] button:hover,
    .element-container:has(#whatsapp-chat-toggle-anchor) + .element-container button:hover {
        transform: scale(1.1) !important;
        box-shadow: 0 6px 20px rgba(0, 0, 0, 0.35) !important;
    }

    /* META AI GRADIENT RING ICON INSIDE BUTTON */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-toggle-anchor) + div[data-testid="stElementContainer"] button::before,
    .element-container:has(#whatsapp-chat-toggle-anchor) + .element-container button::before {
        content: '' !important;
        position: absolute !important;
        width: 32px !important;
        height: 32px !important;
        border-radius: 50% !important;
        background: transparent !important;
        border: 4px solid transparent !important;
        background-image: linear-gradient(#ffffff, #ffffff), linear-gradient(135deg, #00f2fe, #4facfe, #9b51e0, #f857a6) !important;
        background-origin: border-box !important;
        background-clip: content-box, border-box !important;
        animation: rotate-ring 4s linear infinite !important;
    }

    @keyframes rotate-ring {
        100% { transform: rotate(360deg); }
    }

    /* FLOATING CHAT CARD CONTAINER */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div,
    .element-container:has(#whatsapp-chat-anchor) + div {
        position: fixed !important;
        bottom: 95px !important;
        right: 25px !important;
        width: 380px !important;
        height: 580px !important;
        z-index: 999998 !important;
        background-color: #efeae2 !important; /* WhatsApp light wallpaper color */
        border-radius: 16px !important;
        box-shadow: 0 8px 32px rgba(0, 0, 0, 0.2) !important;
        border: 1px solid #d1d7db !important;
        display: flex !important;
        flex-direction: column !important;
        overflow: hidden !important;
    }

    /* Add a subtle WhatsApp background pattern overlay */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div::after,
    .element-container:has(#whatsapp-chat-anchor) + div::after {
        content: '' !important;
        position: absolute !important;
        top: 0 !important; left: 0 !important; right: 0 !important; bottom: 0 !important;
        opacity: 0.08 !important;
        background-image: url('https://user-images.githubusercontent.com/15075759/28719144-86dc0f70-73b1-11e7-911d-60d70fcded21.png') !important;
        pointer-events: none !important;
        z-index: 0 !important;
    }

    /* Ensure contents are above the background pattern */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div > div,
    .element-container:has(#whatsapp-chat-anchor) + div > div {
        position: relative !important;
        z-index: 1 !important;
    }

    /* WHATSAPP CHAT HEADER */
    .whatsapp-chat-header {
        background: linear-gradient(135deg, #2563EB 0%, #1D4ED8 100%) !important;
        color: white !important;
        padding: 12px 16px !important;
        display: flex !important;
        align-items: center !important;
        justify-content: space-between !important;
        border-top-left-radius: 16px !important;
        border-top-right-radius: 16px !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.1) !important;
        margin-bottom: 10px !important;
    }

    .whatsapp-header-left {
        display: flex !important;
        align-items: center !important;
        gap: 10px !important;
    }

    .whatsapp-avatar {
        width: 36px !important;
        height: 36px !important;
        border-radius: 50% !important;
        background: linear-gradient(135deg, #3B82F6 0%, #1D4ED8 100%) !important;
        display: flex !important;
        align-items: center !important;
        justify-content: center !important;
        font-size: 18px !important;
        box-shadow: 0 2px 5px rgba(0,0,0,0.2) !important;
    }

    .whatsapp-header-info {
        display: flex !important;
        flex-direction: column !important;
    }

    .whatsapp-header-title {
        font-weight: 600 !important;
        font-size: 0.95rem !important;
        margin: 0 !important;
        color: white !important;
        line-height: 1.2 !important;
    }

    .whatsapp-header-status {
        font-size: 0.75rem !important;
        color: #dbeafe !important;
        line-height: 1.2 !important;
    }

    /* CUSTOM MESSAGE BUBBLES IN FLOATING CHAT */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage,
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage {
        padding: 8px 12px !important;
        border-radius: 8px !important;
        font-size: 0.9rem !important;
        margin-bottom: 8px !important;
        box-shadow: 0 1px 1px rgba(0, 0, 0, 0.08) !important;
        width: fit-content !important;
        max-width: 85% !important;
        display: flex !important;
        flex-direction: column !important;
        position: relative !important;
    }

    /* User Message Bubble Alignment & Color */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage:has(div[data-testid="chatAvatarIcon-user"]),
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage:has(img[alt="user avatar"]),
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage:has(div[data-testid="chatAvatarIcon-user"]),
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage:has(img[alt="user avatar"]) {
        background-color: #d9fdd3 !important; /* WhatsApp User Green */
        color: #111b21 !important;
        margin-left: auto !important;
        border-top-right-radius: 0px !important;
    }

    /* Assistant Message Bubble Alignment & Color */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage:has(div[data-testid="chatAvatarIcon-assistant"]),
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage:has(img[alt="assistant avatar"]),
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage:has(div[data-testid="chatAvatarIcon-assistant"]),
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage:has(img[alt="assistant avatar"]) {
        background-color: #ffffff !important; /* WhatsApp White */
        color: #111b21 !important;
        margin-right: auto !important;
        border-top-left-radius: 0px !important;
    }

    /* Hide standard chat avatars inside floating chat to save space */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="chatAvatarIcon-user"],
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="chatAvatarIcon-assistant"],
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage img[data-testid="chatAvatarIcon-user"],
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage img[data-testid="chatAvatarIcon-assistant"],
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="stChatMessageAvatar"],
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="chatAvatarIcon-user"],
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="chatAvatarIcon-assistant"],
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage img[data-testid="chatAvatarIcon-user"],
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage img[data-testid="chatAvatarIcon-assistant"],
    .element-container:has(#whatsapp-chat-anchor) + div .stChatMessage div[data-testid="stChatMessageAvatar"] {
        display: none !important;
    }
    
    /* Remove default streamlit chat container padding */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div div[data-testid="stChatMessageContainer"],
    .element-container:has(#whatsapp-chat-anchor) + div div[data-testid="stChatMessageContainer"] {
        height: 380px !important;
        overflow-y: auto !important;
        padding: 10px !important;
    }

    /* Adjust chat input within floating container */
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div div[data-testid="stChatInput"],
    .element-container:has(#whatsapp-chat-anchor) + div div[data-testid="stChatInput"] {
        width: 100% !important;
        padding: 0 !important;
        background-color: transparent !important;
    }
    div[data-testid="stElementContainer"]:has(#whatsapp-chat-anchor) + div div[data-testid="stChatInput"] textarea,
    .element-container:has(#whatsapp-chat-anchor) + div div[data-testid="stChatInput"] textarea {
        background-color: #ffffff !important;
        border-radius: 20px !important;
        border: 1px solid #e1e1e1 !important;
        padding-left: 15px !important;
    }
</style>
""", unsafe_allow_html=True)

# --- INITIALIZE SESSION STATE ---
if "session_id" not in st.session_state:
    st.session_state["session_id"] = str(uuid.uuid4())[:8]

if "chat_history" not in st.session_state:
    st.session_state["chat_history"] = []

if "logged_in" not in st.session_state:
    st.session_state["logged_in"] = False

if "username" not in st.session_state:
    st.session_state["username"] = None

if "user_profile" not in st.session_state:
    st.session_state["user_profile"] = None

if "interested_policies" not in st.session_state:
    st.session_state["interested_policies"] = []

if "preview_policy_id" not in st.session_state:
    st.session_state["preview_policy_id"] = None
if "preview_policy_name" not in st.session_state:
    st.session_state["preview_policy_name"] = None
if "preview_eli5_summary" not in st.session_state:
    st.session_state["preview_eli5_summary"] = None
if "preview_query_answer" not in st.session_state:
    st.session_state["preview_query_answer"] = None
if "preview_query" not in st.session_state:
    st.session_state["preview_query"] = None

if "show_chatbot" not in st.session_state:
    st.session_state["show_chatbot"] = False

def add_interested_policy(policy_name: str):
    if policy_name and policy_name != "All Policies":
        if "interested_policies" not in st.session_state:
            st.session_state["interested_policies"] = []
        if policy_name not in st.session_state["interested_policies"]:
            st.session_state["interested_policies"].append(policy_name)

def toggle_interested_policy(policy_name: str):
    if policy_name and policy_name != "All Policies":
        if "interested_policies" not in st.session_state:
            st.session_state["interested_policies"] = []
        if policy_name in st.session_state["interested_policies"]:
            st.session_state["interested_policies"].remove(policy_name)
        else:
            st.session_state["interested_policies"].append(policy_name)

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
    # Custom styling for Login Header banner
    st.markdown("""
    <div style="background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #2563EB 100%); padding: 3rem 2rem; border-radius: 16px; color: white; text-align: center; margin-bottom: 2rem; box-shadow: 0 10px 25px rgba(0,0,0,0.2);">
        <img src="https://img.icons8.com/isometric/100/shield.png" width="90" style="margin-bottom: 1rem;">
        <h1 style="color: #F8FAFC; font-weight: 700; margin: 0; font-size: 2.3rem;">🛡️ Insurance Copilot & AI Recommender</h1>
        <p style="color: #94A3B8; font-size: 1.1rem; margin-top: 0.5rem; font-weight: 300;">Log in or create an account to tailor your insurance coverage analytics</p>
    </div>
    """, unsafe_allow_html=True)

    auth_tab1, auth_tab2 = st.tabs(["🔐 Sign In", "📝 Create Account & Profile Onboarding"])
    
    with auth_tab1:
        st.subheader("Login to Your Account")
        login_user = st.text_input("Username", key="login_username_input").strip()
        login_pass = st.text_input("Password", type="password", key="login_password_input")
        if st.button("Login", use_container_width=True):
            if not login_user or not login_pass:
                st.error("Please enter both username and password.")
            else:
                user_info = neon_cli.authenticate_user(login_user, login_pass)
                if user_info:
                    st.session_state["logged_in"] = True
                    st.session_state["username"] = user_info["username"]
                    st.session_state["user_profile"] = {
                        "age": user_info["age"],
                        "family_members": user_info["family_members"],
                        "budget": user_info["budget"],
                        "pre_existing_conditions": user_info["pre_existing_conditions"]
                    }
                    st.session_state["chat_history"] = [] # Clear history on fresh login
                    st.session_state["interested_policies"] = []
                    redis_mgr.clear_session(st.session_state["session_id"])
                    st.success(f"Welcome back, {user_info['username']}!")
                    st.rerun()
                else:
                    st.error("Invalid username or password.")
                
    with auth_tab2:
        st.subheader("Register a New Account")
        st.caption("Answer a few quick questions to construct your AI Copilot profile.")
        
        reg_col1, reg_col2 = st.columns(2)
        with reg_col1:
            st.markdown("##### Account Setup")
            reg_user = st.text_input("Choose Username", key="reg_username_input").strip()
            reg_pass = st.text_input("Choose Password", type="password", key="reg_password_input")
            reg_pass_conf = st.text_input("Confirm Password", type="password", key="reg_password_conf_input")
        
        with reg_col2:
            st.markdown("##### Onboarding Questions")
            reg_age = st.slider("Your Age (Years)", min_value=18, max_value=85, value=35, key="reg_age_input")
            reg_members = st.number_input("Family Members to Cover", min_value=1, max_value=10, value=4, key="reg_members_input")
            reg_budget = st.number_input("Annual Premium Budget (INR)", min_value=5000, max_value=200000, value=25000, step=2500, key="reg_budget_input")
            reg_conditions = st.text_input("Pre-Existing Health Conditions / Illnesses", value="None", help="e.g. Asthma, Hypertension (or None)", key="reg_conditions_input").strip()
            
        if st.button("Create Account & Profile", use_container_width=True):
            if not reg_user or not reg_pass:
                st.error("Username and password cannot be empty.")
            elif reg_pass != reg_pass_conf:
                st.error("Passwords do not match.")
            else:
                success = neon_cli.register_user(
                    username=reg_user,
                    password=reg_pass,
                    age=reg_age,
                    family_members=int(reg_members),
                    budget=float(reg_budget),
                    pre_existing_conditions=reg_conditions
                )
                if success:
                    st.success("Account successfully created! Logging in...")
                    # Automatically log them in
                    user_info = neon_cli.authenticate_user(reg_user, reg_pass)
                    if user_info:
                        st.session_state["logged_in"] = True
                        st.session_state["username"] = user_info["username"]
                        st.session_state["user_profile"] = {
                            "age": user_info["age"],
                            "family_members": user_info["family_members"],
                            "budget": user_info["budget"],
                            "pre_existing_conditions": user_info["pre_existing_conditions"]
                        }
                        st.session_state["chat_history"] = []
                        st.session_state["interested_policies"] = []
                        redis_mgr.clear_session(st.session_state["session_id"])
                        st.rerun()
                else:
                    st.error("Username already exists. Please pick another one.")
    st.stop()

# --- SIDEBAR ---
with st.sidebar:
    st.image("https://img.icons8.com/isometric/100/shield.png", width=64)
    st.title("System Control Panel")
    st.caption(f"Session ID: `{st.session_state['session_id']}`")
    
    st.divider()
    st.subheader(f"👤 User: {st.session_state['username']}")
    
    # Show Profile details
    profile = st.session_state["user_profile"]
    st.markdown(f"""
    **Demographics:**
    - **Age:** {profile['age']} years
    - **Family Members:** {profile['family_members']}
    - **Premium Budget:** INR {profile['budget']:,}
    - **Pre-existing:** {profile['pre_existing_conditions']}
    """)
    
    if st.button("🚪 Sign Out", use_container_width=True):
        st.session_state["logged_in"] = False
        st.session_state["username"] = None
        st.session_state["user_profile"] = None
        st.session_state["chat_history"] = []
        st.session_state["interested_policies"] = []
        st.session_state["preview_policy_id"] = None
        st.session_state["preview_policy_name"] = None
        st.session_state["preview_eli5_summary"] = None
        st.session_state["preview_query_answer"] = None
        st.session_state["preview_query"] = None
        redis_mgr.clear_session(st.session_state["session_id"])
        st.rerun()
        
    with st.expander("✏️ Edit Profile Context"):
        new_age = st.slider("Age", min_value=18, max_value=85, value=int(profile['age']), key="edit_age")
        new_members = st.number_input("Family Members", min_value=1, max_value=10, value=int(profile['family_members']), key="edit_members")
        new_budget = st.number_input("Annual Budget (INR)", min_value=5000, max_value=200000, value=int(profile['budget']), step=2500, key="edit_budget")
        new_conditions = st.text_input("Pre-Existing Conditions", value=profile['pre_existing_conditions'], key="edit_conditions")
        
        if st.button("Save Profile Changes", use_container_width=True):
            success = neon_cli.update_user_profile(
                username=st.session_state["username"],
                age=new_age,
                family_members=int(new_members),
                budget=float(new_budget),
                pre_existing_conditions=new_conditions
            )
            if success:
                st.session_state["user_profile"] = {
                    "age": new_age,
                    "family_members": new_members,
                    "budget": new_budget,
                    "pre_existing_conditions": new_conditions
                }
                st.success("Profile updated!")
                st.rerun()
            else:
                st.error("Failed to update profile.")

# --- FETCH POLICIES LIST ---
try:
    policies_list = neon_cli.get_all_policies()
except Exception as e:
    policies_list = []
    logger.error("Failed to fetch policies: %s", e)

# Separate preloaded vs custom policies
preloaded_policies = [p for p in policies_list if p.get("is_preloaded") is True]
custom_policies = [p for p in policies_list if p.get("is_preloaded") is False]

# Premium Calculation Formula
def calculate_premium(age: int, cover_in_lakhs: float, cover_till: int, base_rate: float, yearly: bool) -> float:
    age_factor = (age / 30.0)
    cover_factor = (cover_in_lakhs / 10.0)
    till_factor = (cover_till / 65.0)
    
    monthly = base_rate * age_factor * cover_factor * till_factor
    monthly = max(monthly, 150.0)
    
    if yearly:
        return round(monthly * 12.0 * 0.95, 2)
    return round(monthly, 2)

# Standard Health Policies Metadata Mapping
POLICY_METRICS = {
    "star_health_comprehensive": {
        "brand": "Star Health",
        "base_rate": 280.0,
        "csr": 99.0,
        "emoji": "⭐",
        "highlights": ["Automatic restoration", "No room rent capping", "Deluxe rooms excluded"]
    },
    "hdfc_ergo_optima_secure": {
        "brand": "HDFC ERGO",
        "base_rate": 360.0,
        "csr": 99.2,
        "emoji": "🏦",
        "highlights": ["2X Secure Benefit", "Protect Benefit", "Zero co-pay"]
    },
    "niva_bupa_reassure_2_0": {
        "brand": "Niva Bupa",
        "base_rate": 310.0,
        "csr": 98.8,
        "emoji": "🟢",
        "highlights": ["ReAssure Forever Benefit", "Lock-in age premium", "Smart Cut rider"]
    },
    "care_health_supreme": {
        "brand": "Care Health",
        "base_rate": 260.0,
        "csr": 97.9,
        "emoji": "🩹",
        "highlights": ["Cumulative Bonus", "No room capping >= 10L", "Wellness discounts"]
    },
    "aditya_birla_activ_health": {
        "brand": "Aditya Birla",
        "base_rate": 330.0,
        "csr": 98.2,
        "emoji": "☀️",
        "highlights": ["Earn 100% HealthReturns", "Chronic care management", "No room rent capping"]
    },
    "icici_lombard_complete_health": {
        "brand": "ICICI Lombard",
        "base_rate": 350.0,
        "csr": 99.1,
        "emoji": "💠",
        "highlights": ["Reset Benefit 100%", "Donor cover included", "No room category capping"]
    },
    "bajaj_allianz_health_guard": {
        "brand": "Bajaj Allianz",
        "base_rate": 290.0,
        "csr": 98.5,
        "emoji": "🛡️",
        "highlights": ["Preventive health checkup", "Co-pay only > 60 Yrs", "Gold plan features"]
    },
    "manipalcigna_prohealth": {
        "brand": "ManipalCigna",
        "base_rate": 320.0,
        "csr": 97.5,
        "emoji": "🌿",
        "highlights": ["Worldwide emergency cover", "Zero co-pay up to 65", "No capping single room"]
    },
    "tata_aig_medicare_premier": {
        "brand": "Tata AIG",
        "base_rate": 370.0,
        "csr": 99.0,
        "emoji": "👔",
        "highlights": ["High-end OPD cover", "Maternity benefit included", "All room categories"]
    },
    "sbi_general_health_edge": {
        "brand": "SBI General",
        "base_rate": 240.0,
        "csr": 96.8,
        "emoji": "🦁",
        "highlights": ["Affordable budget plan", "Wide network hospital coverage", "10% co-payment"]
    }
}

# --- PAGE ROUTING: PREVIEW OR DASHBOARD ---
if st.session_state.get("preview_policy_id"):
    preview_id = st.session_state["preview_policy_id"]
    preview_name = st.session_state["preview_policy_name"]
    
    st.markdown(f"""
    <div style="background: linear-gradient(135deg, #0F172A 0%, #1E293B 50%, #10B981 100%); padding: 2rem; border-radius: 12px; color: white; margin-bottom: 2rem; box-shadow: 0 8px 16px rgba(0,0,0,0.1);">
        <h1 style="color: #F8FAFC; font-weight: 700; margin: 0; font-size: 2.1rem;">📋 Policy Preview: {preview_name}</h1>
        <p style="color: #D1FAE5; font-size: 1.1rem; margin-top: 0.5rem; margin-bottom: 0;">Review details, ask questions, or generate a plain-English ELI5 summary of the policy terms.</p>
    </div>
    """, unsafe_allow_html=True)
    
    if st.button("⬅️ Return to Catalog & Main Dashboard", key="preview_back_btn_top", use_container_width=True):
        st.session_state["preview_policy_id"] = None
        st.session_state["preview_policy_name"] = None
        st.session_state["preview_eli5_summary"] = None
        st.session_state["preview_query_answer"] = None
        st.session_state["preview_query"] = None
        st.rerun()
        
    with st.spinner("Loading policy document content..."):
        policy_text = neon_cli.get_policy_content(preview_id)
    
    import html
    escaped_policy_text = html.escape(policy_text)
    
    st.markdown(f"""
    <div style="background-color: #F8FAFC; border: 1px solid #CBD5E1; border-radius: 8px; padding: 1.2rem; max-height: 400px; overflow-y: auto; color: #0F172A; font-family: monospace; font-size: 0.95rem; line-height: 1.6; white-space: pre-wrap; margin-bottom: 1.2rem; border-left: 5px solid #10B981; font-weight: 500;">
{escaped_policy_text}
    </div>
    """, unsafe_allow_html=True)
    
    p_col1, p_col2, p_col3 = st.columns([2, 4, 1.2])
    with p_col1:
        if st.button("✨ Explain Policy (ELI5)", key="preview_eli5_btn", use_container_width=True):
            with st.spinner("Generating ELI5 summary..."):
                cached_sum = redis_mgr.get_policy_summary(preview_id)
                if cached_sum:
                    st.session_state["preview_eli5_summary"] = cached_sum
                else:
                    chunks = retriever.retrieve_and_rerank(
                        query="room rent capping pre post hospitalization waiting period copay cover",
                        policy_id=preview_id,
                        top_k_initial=10,
                        top_k_final=5
                    )
                    summary = eli5.summarize(policy_name=preview_name, chunks=chunks)
                    redis_mgr.set_policy_summary(preview_id, summary)
                    st.session_state["preview_eli5_summary"] = summary
            st.rerun()
    with p_col2:
        preview_q = st.text_input("Ask a question about this policy specifically...", key="preview_query_input", placeholder="e.g. Is there any copay?")
        if st.button("🔍 Submit Policy Query", key="preview_query_btn", use_container_width=True):
            if preview_q:
                with st.spinner("Analyzing policy context..."):
                    p_chunks = retriever.retrieve_and_rerank(
                        query=preview_q,
                        policy_id=preview_id,
                        user_session_id=st.session_state["session_id"],
                        top_k_initial=10,
                        top_k_final=3
                    )
                    user_profile_str = "None"
                    if st.session_state.get("user_profile"):
                        p = st.session_state["user_profile"]
                        user_profile_str = f"- Age: {p['age']}\n- Family Members to Cover: {p['family_members']}\n- Annual Budget: INR {p['budget']:,}\n- Pre-Existing Health Conditions: {p['pre_existing_conditions']}"
                    
                    ans = generator.generate_response(
                        query=preview_q,
                        chunks=p_chunks,
                        session_id=st.session_state["session_id"],
                        user_profile=user_profile_str
                    )
                    st.session_state["preview_query_answer"] = ans
                    st.session_state["preview_query"] = preview_q
                st.rerun()
    with p_col3:
        if st.button("❌ Close & Return", key="close_preview_btn", use_container_width=True):
            st.session_state["preview_policy_id"] = None
            st.session_state["preview_policy_name"] = None
            st.session_state["preview_eli5_summary"] = None
            st.session_state["preview_query_answer"] = None
            st.session_state["preview_query"] = None
            st.rerun()
    
    if st.session_state.get("preview_eli5_summary"):
        st.info(f"**Plain-English ELI5 Summary:**\n\n{st.session_state['preview_eli5_summary']}")
    if st.session_state.get("preview_query_answer"):
        st.success(f"**Q: {st.session_state.get('preview_query')}**\n\n{st.session_state['preview_query_answer']}")

else:
    # --- PAGE HEADER (Title + PDF Upload in top right) ---
    header_left, header_right = st.columns([4.5, 2.5])
    with header_left:
        st.markdown("""
        <div style="margin-bottom: 1.5rem;">
            <h1 style="font-weight: 800; margin: 0; font-size: 2.1rem; color: #0F172A;">🛡️ Enterprise Insurance Copilot</h1>
            <p style="color: #64748B; font-size: 1.05rem; margin-top: 0.2rem; margin-bottom: 0;">Compare policies, get instant plain-English explanations, and calculate suitability.</p>
        </div>
        """, unsafe_allow_html=True)
    with header_right:
        with st.expander("📤 Ingest Custom Policy PDF", expanded=False):
            uploaded_file = st.file_uploader("Select PDF file", type=["pdf"], key="header_uploader", label_visibility="collapsed")
            if uploaded_file is not None:
                if st.button("Process & Ingest", key="header_upload_btn", use_container_width=True):
                    with st.spinner("Processing & Ingesting PDF..."):
                        try:
                            with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp_file:
                                tmp_file.write(uploaded_file.getvalue())
                                tmp_path = tmp_file.name

                            loader = DocumentLoader(
                                file_path=tmp_path,
                                policy_name=uploaded_file.name.replace(".pdf", "")
                            )
                            docs = loader.load()
                            chunker = DocumentChunker(chunk_size=600, chunk_overlap=100)
                            chunks = chunker.split_documents(docs)

                            inserted = neon_cli.insert_documents(
                                docs=chunks,
                                policy_id=loader.policy_id,
                                policy_name=loader.policy_name,
                                is_preloaded=False,
                                user_session_id=st.session_state["session_id"]
                            )
                            st.success(f"Successfully ingested '{loader.policy_name}' ({inserted} chunks)!")
                            st.rerun()
                        except Exception as ex:
                            st.error(f"Failed to ingest policy: {ex}")

    # Navigation Tabs
    tab1, tab2, tab3 = st.tabs([
        "🔍 Policy Catalog & Preview",
        "⚖️ Dual-Policy Comparison Engine",
        "💡 AI Policy Recommender"
    ])

    # ==========================================
    # TAB 1: POLICY CATALOG & PREVIEW
    # ==========================================
    with tab1:
        # My Policies Folder Expander
        with st.expander("📁 My Uploaded Policies Folder", expanded=False):
            if not custom_policies:
                st.info("No custom policies uploaded yet. Use the upload tool in the top right to import custom policy documents.")
            else:
                for cp in custom_policies:
                    cp_col1, cp_col2 = st.columns([5, 2])
                    with cp_col1:
                        st.markdown(f"📄 **{cp['policy_name']}** (Custom Upload)")
                    with cp_col2:
                        if st.button("👁️ Preview Custom", key=f"preview_custom_{cp['policy_id']}", use_container_width=True):
                            st.session_state["preview_policy_id"] = cp["policy_id"]
                            st.session_state["preview_policy_name"] = cp["policy_name"]
                            st.session_state["preview_eli5_summary"] = None
                            st.session_state["preview_query_answer"] = None
                            st.session_state["preview_query"] = None
                            st.rerun()

        # Catalog Sorting & Filtering row
        st.subheader("🔎 Filter & Sort Catalog")
        filt_col1, filt_col2, filt_col3, filt_col4 = st.columns([1.5, 1.2, 1.2, 2.1])
        with filt_col1:
            sort_by = st.selectbox(
                "Sort By",
                options=[
                    "Premium: Low to High",
                    "Premium: High to Low",
                    "Claim Settled %: High to Low",
                    "Policy Name"
                ],
                key="catalog_sort_select"
            )
        with filt_col2:
            life_cover_opt = ["5 Lakhs", "10 Lakhs", "25 Lakhs", "50 Lakhs", "1 Crore"]
            life_cover = st.selectbox(
                "Life Cover",
                options=life_cover_opt,
                index=2, # Default 25 Lakhs
                key="catalog_cover_select"
            )
        with filt_col3:
            cover_till_opt = ["60 Yrs", "65 Yrs", "75 Yrs", "85 Yrs"]
            cover_till = st.selectbox(
                "Cover Till Age",
                options=cover_till_opt,
                index=0, # Default 60 Yrs
                key="catalog_till_select"
            )
        with filt_col4:
            premium_mode = st.radio(
                "Premium Frequency",
                options=["Monthly", "Yearly (Save 5%)"],
                index=0,
                horizontal=True,
                key="catalog_premium_mode"
            )

        # Parse filter details
        cover_map = {"5 Lakhs": 5.0, "10 Lakhs": 10.0, "25 Lakhs": 25.0, "50 Lakhs": 50.0, "1 Crore": 100.0}
        life_cover_val = cover_map.get(life_cover, 25.0)
        till_map = {"60 Yrs": 60, "65 Yrs": 65, "75 Yrs": 75, "85 Yrs": 85}
        cover_till_val = till_map.get(cover_till, 60)
        yearly = (premium_mode != "Monthly")
        user_age = int(profile.get("age", 35))

        # Build list of preloaded policy cards
        catalog_data = []
        for p in preloaded_policies:
            metrics = POLICY_METRICS.get(p["policy_id"], {
                "brand": "Standard Policy",
                "base_rate": 300.0,
                "csr": 95.0,
                "emoji": "🛡️",
                "highlights": ["Comprehensive cover"]
            })
            premium = calculate_premium(user_age, life_cover_val, cover_till_val, metrics["base_rate"], yearly)
            catalog_data.append({
                "policy_id": p["policy_id"],
                "policy_name": p["policy_name"],
                "brand": metrics["brand"],
                "csr": metrics["csr"],
                "emoji": metrics["emoji"],
                "highlights": metrics["highlights"],
                "premium": premium
            })

        # Apply sorting
        if sort_by == "Premium: Low to High":
            catalog_data.sort(key=lambda x: x["premium"])
        elif sort_by == "Premium: High to Low":
            catalog_data.sort(key=lambda x: x["premium"], reverse=True)
        elif sort_by == "Claim Settled %: High to Low":
            catalog_data.sort(key=lambda x: x["csr"], reverse=True)
        elif sort_by == "Policy Name":
            catalog_data.sort(key=lambda x: x["policy_name"])

        # Render Policy Cards
        st.markdown("<div style='margin-top: 1rem;'></div>", unsafe_allow_html=True)
        for item in catalog_data:
            p_id = item["policy_id"]
            p_name = item["policy_name"]
            p_brand = item["brand"]
            p_csr = item["csr"]
            p_emoji = item["emoji"]
            p_highlights = item["highlights"]
            p_premium = item["premium"]
            
            is_shortlisted = p_name in st.session_state.get("interested_policies", [])
            heart_emoji = "❤️" if is_shortlisted else "🤍"
            
            with st.container(border=True):
                card_left, card_mid, card_right = st.columns([1.5, 4.5, 2.5])
                
                with card_left:
                    st.markdown(f"<div style='font-size: 2.8rem; text-align: center; margin-top: 5px;'>{p_emoji}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div style='text-align: center; font-weight: 700; color: #1E293B; font-size: 1.05rem;'>{p_brand}</div>", unsafe_allow_html=True)
                    st.markdown(f"<div style='text-align: center; font-size: 0.8rem; color: #94A3B8;'>Lowest Price Guarantee</div>", unsafe_allow_html=True)
                    
                with card_mid:
                    st.markdown(f"<h4 style='margin: 0; color: #1E293B; font-weight: 700;'>{p_name}</h4>", unsafe_allow_html=True)
                    
                    m_col1, m_col2, m_col3 = st.columns(3)
                    with m_col1:
                        st.markdown(f"<span style='color: #64748B; font-size: 0.85rem;'>Life cover</span><br><b style='font-size: 1.05rem;'>₹{life_cover}</b>", unsafe_allow_html=True)
                    with m_col2:
                        st.markdown(f"<span style='color: #64748B; font-size: 0.85rem;'>Cover till age</span><br><b style='font-size: 1.05rem;'>{cover_till}</b>", unsafe_allow_html=True)
                    with m_col3:
                        st.markdown(f"<span style='color: #64748B; font-size: 0.85rem;'>Claim settled</span><br><b style='color: #16A34A; font-size: 1.05rem;'>{p_csr}%</b>", unsafe_allow_html=True)
                    
                    pills_html = " ".join([f"<span style='background-color: #F1F5F9; color: #475569; padding: 3px 8px; border-radius: 6px; font-size: 0.75rem; margin-right: 4px; display: inline-block; margin-top: 5px;'>{h}</span>" for h in p_highlights])
                    st.markdown(f"<div style='margin-top: 0.3rem;'>{pills_html}</div>", unsafe_allow_html=True)
                    
                with card_right:
                    term_suffix = "/ yr" if yearly else "/ month"
                    discount_html = "<span style='background-color: #DCFCE7; color: #166534; padding: 2px 6px; border-radius: 4px; font-size: 0.75rem; font-weight: bold;'>5% Online Discount</span><br>" if yearly else ""
                    
                    st.markdown(f"""
                    <div style='text-align: right; margin-bottom: 0.5rem;'>
                        {discount_html}
                        <span style='font-size: 1.35rem; font-weight: 800; color: #EA580C;'>₹{p_premium:,}{term_suffix}</span>
                    </div>
                    """, unsafe_allow_html=True)
                    
                    act_col1, act_col2 = st.columns([1, 3.2])
                    with act_col1:
                        if st.button(heart_emoji, key=f"fav_{p_id}", help="Toggle Shortlist", use_container_width=True):
                            toggle_interested_policy(p_name)
                            st.rerun()
                    with act_col2:
                        if st.button("📋 Plan Details", key=f"preview_btn_{p_id}", use_container_width=True, type="primary"):
                            st.session_state["preview_policy_id"] = p_id
                            st.session_state["preview_policy_name"] = p_name
                            st.session_state["preview_eli5_summary"] = None
                            st.session_state["preview_query_answer"] = None
                            st.session_state["preview_query"] = None
                            st.rerun()

    # ==========================================
    # TAB 2: DUAL-POLICY COMPARISON ENGINE
    # ==========================================
    with tab2:
        st.header("Side-by-Side Dual-Policy Comparison Engine")
        st.caption("Select two insurance policies to build a side-by-side feature comparison matrix.")

        policy_names_list = [p["policy_name"] for p in policies_list]
        
        if len(policy_names_list) < 2:
            st.warning("At least 2 policies must be present in database to perform comparison.")
        else:
            col_a, col_b = st.columns(2)
            with col_a:
                policy_a_name = st.selectbox("Select Policy A", options=policy_names_list, index=0)
                policy_a_id = next(p["policy_id"] for p in policies_list if p["policy_name"] == policy_a_name)
                add_interested_policy(policy_a_name)

            with col_b:
                default_index = 1 if len(policy_names_list) > 1 else 0
                policy_b_name = st.selectbox("Select Policy B", options=policy_names_list, index=default_index)
                policy_b_id = next(p["policy_id"] for p in policies_list if p["policy_name"] == policy_b_name)
                add_interested_policy(policy_b_name)

            if st.button("⚖️ Build Comparison Matrix", use_container_width=True):
                if policy_a_id == policy_b_id:
                    st.error("Please select two distinct policies to compare.")
                else:
                    cached_comparison = redis_mgr.get_policy_comparison(policy_a_id, policy_b_id)
                    if cached_comparison:
                        st.markdown("### 📊 Policy Comparison Matrix (Served from Cache)")
                        st.markdown(cached_comparison)
                    else:
                        with st.spinner(f"Comparing {policy_a_name} vs {policy_b_name}..."):
                            chunks_a = retriever.retrieve_and_rerank(
                                query="room rent capping pre post hospitalization waiting period copay clause",
                                policy_id=policy_a_id,
                                top_k_final=5
                            )
                            chunks_b = retriever.retrieve_and_rerank(
                                query="room rent capping pre post hospitalization waiting period copay clause",
                                policy_id=policy_b_id,
                                top_k_final=5
                            )

                            matrix_md = comparer.compare_policies(
                                policy_a_name=policy_a_name,
                                policy_a_chunks=chunks_a,
                                policy_b_name=policy_b_name,
                                policy_b_chunks=chunks_b
                            )
                            redis_mgr.set_policy_comparison(policy_a_id, policy_b_id, matrix_md)

                            st.markdown("### 📊 Policy Comparison Matrix")
                            st.markdown(matrix_md)

    # ==========================================
    # TAB 3: AI POLICY RECOMMENDER
    # ==========================================
    with tab3:
        st.header("AI Policy Recommender & Suitability Scoring")
        st.caption("Enter customer profile details to calculate policy compatibility and top recommended plan.")

        profile = st.session_state.get("user_profile") or {"age": 35, "family_members": 4, "budget": 25000.0, "pre_existing_conditions": "None"}
        
        st.markdown("##### 🔍 Custom Recommendation Parameters")
        rec_col1, rec_col2 = st.columns(2)
        with rec_col1:
            age = st.slider("Customer Age (Years)", min_value=18, max_value=85, value=int(profile["age"]))
            family_members = st.number_input("Family Members to Cover", min_value=1, max_value=10, value=int(profile["family_members"]))

        with rec_col2:
            budget = st.number_input("Annual Premium Budget (INR)", min_value=5000, max_value=200000, value=int(float(profile["budget"])), step=2500)
            pre_existing = st.text_input("Pre-Existing Conditions / Illnesses", value=profile["pre_existing_conditions"])
            
        focus_goal = st.selectbox(
            "🎯 Select Your Primary Insurance Goal",
            options=[
                "Maximize Coverage Benefits",
                "Budget Optimization",
                "Minimize Waiting Period for Pre-Existing Conditions",
                "Zero Co-payment"
            ],
            key="recommender_focus_goal",
            help="The AI Recommender will weigh scores and benefits based on this priority."
        )

        interested_list = st.session_state.get("interested_policies", [])
        if interested_list:
            st.info(f"ℹ️ **Policies you've shown interest in this session:** {', '.join(interested_list)}")

        if st.button("💡 Calculate Policy Suitability & Recommend", use_container_width=True):
            with st.spinner("Analyzing policy rules against customer profile..."):
                all_chunks = retriever.retrieve_and_rerank(
                    query="room rent limit pre existing disease waiting period entry age co pay premium budget",
                    user_session_id=st.session_state["session_id"],
                    top_k_initial=15,
                    top_k_final=6
                )

                interested_policies_str = ", ".join(interested_list) if interested_list else "None"
                recommendation_res = recommender.recommend(
                    age=age,
                    family_members=family_members,
                    budget=budget,
                    pre_existing_conditions=pre_existing,
                    focus_goal=focus_goal,
                    policy_chunks=all_chunks,
                    interested_policies=interested_policies_str
                )

                st.markdown("### 🌟 AI Policy Portfolio Recommendation")
                st.markdown(recommendation_res)

                with st.expander("📋 Verified Policy References Used"):
                    for idx, chunk in enumerate(all_chunks, 1):
                        meta = chunk.get("metadata", {})
                        pname = chunk.get("policy_name") or meta.get("policy_name", "Policy")
                        st.markdown(f"- **{pname}** (Page {meta.get('page', 1)})")

# --- FLOATING CHATBOT CONTROLS & DISPLAY ---
if st.session_state.get("show_chatbot"):
    # Inject HTML anchor
    st.markdown('<div id="whatsapp-chat-anchor"></div>', unsafe_allow_html=True)
    with st.container():
        
        # WhatsApp Header Banner
        st.markdown("""
        <div class="whatsapp-chat-header">
            <div class="whatsapp-header-left">
                <div class="whatsapp-avatar">🤖</div>
                <div class="whatsapp-header-info">
                    <span class="whatsapp-header-title">Insurance Chat Bot 🤖</span>
                    <span class="whatsapp-header-status">Online • Ask me anything</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        chat_policy_options = ["All Policies"] + [p["policy_name"] for p in policies_list]
        
        c_col1, c_col2, c_col3 = st.columns([4, 2, 2.2])
        with c_col1:
            chat_focus = st.selectbox(
                "Focus",
                options=chat_policy_options,
                key="chat_focus_select",
                label_visibility="collapsed"
            )
        with c_col2:
            if st.button("🧹 Clear", key="clear_chat_history_btn", use_container_width=True):
                st.session_state["chat_history"] = []
                redis_mgr.clear_session(st.session_state["session_id"])
                st.rerun()
        with c_col3:
            if st.button("❌ Close", key="close_chat_header_btn", use_container_width=True):
                st.session_state["show_chatbot"] = False
                st.rerun()
                
        chat_container = st.container(height=350)
        with chat_container:
            for msg in st.session_state["chat_history"]:
                with st.chat_message(msg["role"]):
                    st.markdown(msg["content"])
                    
        user_query = st.chat_input("Ask a question about policies...", key="chat_input_query")
        
        if user_query:
            is_allowed, count, ttl = redis_mgr.check_rate_limit(st.session_state["session_id"], limit=15, window=60)
            if not is_allowed:
                st.error(f"Rate limit exceeded ({count}/15 requests). Please wait {ttl} seconds.")
            else:
                selected_policy_id = None
                if chat_focus != "All Policies":
                    selected_policy_id = next((p["policy_id"] for p in policies_list if p["policy_name"] == chat_focus), None)
                    add_interested_policy(chat_focus)
                else:
                    for p in policies_list:
                        if p["policy_name"].lower() in user_query.lower():
                            add_interested_policy(p["policy_name"])
                
                st.session_state["chat_history"].append({"role": "user", "content": user_query})
                with chat_container:
                    with st.chat_message("user"):
                        st.markdown(user_query)
                
                with chat_container:
                    with st.chat_message("assistant"):
                        response_placeholder = st.empty()
                        full_text = ""
                        
                        condensed_query = generator.condense_question(
                            query=user_query,
                            session_id=st.session_state["session_id"]
                        )
                        
                        retrieved_chunks = retriever.retrieve_and_rerank(
                            query=condensed_query,
                            policy_id=selected_policy_id,
                            user_session_id=st.session_state["session_id"],
                            top_k_initial=10,
                            top_k_final=3
                        )
                        
                        user_profile_str = "None"
                        if st.session_state.get("user_profile"):
                            p = st.session_state["user_profile"]
                            user_profile_str = f"- Age: {p['age']}\n- Family Members to Cover: {p['family_members']}\n- Annual Budget: INR {p['budget']:,}\n- Pre-Existing Health Conditions: {p['pre_existing_conditions']}"
                        
                        for token in generator.stream_response(
                            query=user_query,
                            chunks=retrieved_chunks,
                            session_id=st.session_state["session_id"],
                            user_profile=user_profile_str
                        ):
                            full_text += token
                            response_placeholder.markdown(full_text + "▌")
                        
                        response_placeholder.markdown(full_text)
                        
                        if retrieved_chunks:
                            with st.expander("🔍 Verified Sources"):
                                for idx, chunk in enumerate(retrieved_chunks, 1):
                                    meta = chunk.get("metadata", {})
                                    p_name = chunk.get("policy_name") or meta.get("policy_name", "Policy")
                                    page = meta.get("page", 1)
                                    score = chunk.get("rerank_score", 0.0)
                                    st.markdown(f"**Source {idx}:** `{p_name}` | **Page:** {page} | **Score:** `{score:.4f}`")
                                    st.caption(f'"{chunk.get("content", "")[:150]}..."')
                
                st.session_state["chat_history"].append({"role": "assistant", "content": full_text})
                st.rerun()

# --- FLOATING ACTION TOGGLE BUTTON ---
st.markdown('<div id="whatsapp-chat-toggle-anchor"></div>', unsafe_allow_html=True)
if st.button("💬", key="toggle_chat_btn"):
    st.session_state["show_chatbot"] = not st.session_state["show_chatbot"]
    st.rerun()

