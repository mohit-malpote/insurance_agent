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

def add_interested_policy(policy_name: str):
    if policy_name and policy_name != "All Policies":
        if "interested_policies" not in st.session_state:
            st.session_state["interested_policies"] = []
        if policy_name not in st.session_state["interested_policies"]:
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

# --- SIDEBAR & SYSTEM STATUS ---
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
    
    st.divider()
    st.subheader("System Infrastructure Status")

    # Redis Connection Status
    redis_available = redis_mgr.is_available
    if redis_available:
        st.markdown('Redis Cache & Memory: <span class="status-badge badge-success">ONLINE</span>', unsafe_allow_html=True)
    else:
        st.markdown('Redis Cache & Memory: <span class="status-badge badge-warning">IN-MEMORY FALLBACK</span>', unsafe_allow_html=True)

    # Neon DB Connection Status
    try:
        policies_list = neon_cli.get_all_policies()
        st.markdown('Neon Vector DB: <span class="status-badge badge-success">CONNECTED</span>', unsafe_allow_html=True)
    except Exception as e:
        policies_list = []
        st.markdown('Neon Vector DB: <span class="status-badge badge-error">DISCONNECTED</span>', unsafe_allow_html=True)
        st.caption(f"DB Error: {e}")

    # Gemini API Key Status
    gemini_key = os.getenv("GEMINI_API_KEY")
    if gemini_key:
        st.markdown('Gemini 1.5 Flash API: <span class="status-badge badge-success">ACTIVE</span>', unsafe_allow_html=True)
    else:
        st.markdown('Gemini 1.5 Flash API: <span class="status-badge badge-error">MISSING KEY</span>', unsafe_allow_html=True)

    st.divider()
    st.subheader(" Upload Custom Policy PDF")
    uploaded_file = st.file_uploader("Upload Policy Document (PDF)", type=["pdf"])
    
    if uploaded_file is not None:
        if st.button("Process & Ingest Policy"):
            with st.spinner("Processing & Ingesting PDF into Neon pgvector..."):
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

# --- MAIN HEADER ---
st.markdown("""
<div class="main-header">
    <h1>🛡️ Enterprise Insurance Copilot & AI Recommender</h1>
    <p>Powered by Neon pgvector, Gemini 1.5 Flash, Hybrid Search + BGE Cross-Encoder Reranking & Redis</p>
</div>
""", unsafe_allow_html=True)

# Build list of available policies for selectors
policy_options = {"All Policies": None}
for p in policies_list:
    policy_options[p["policy_name"]] = p["policy_id"]

# --- NAVIGATION TABS ---
tab1, tab2, tab3 = st.tabs([
    "📚 Tab 1: Policy QA & ELI5 Explainer",
    "⚖️ Tab 2: Dual-Policy Comparison Engine",
    "💡 Tab 3: AI Policy Recommender"
])

# ==========================================
# TAB 1: POLICY QA & ELI5 EXPLAINER
# ==========================================
with tab1:
    st.header("Policy QA & Plain-English Explainer")
    st.caption("Ask specific policy questions with grounded citations or generate an ELI5 summary breakdown.")

    col1, col2 = st.columns([3, 1])
    with col1:
        selected_policy_label = st.selectbox(
            "Filter Context by Policy",
            options=list(policy_options.keys()),
            key="tab1_policy_select"
        )
        selected_policy_id = policy_options[selected_policy_label]
        if selected_policy_label != "All Policies":
            add_interested_policy(selected_policy_label)

    with col2:
        st.write("") # Spacer
        st.write("")
        generate_eli5_btn = st.button("✨ Explain Policy (ELI5)", use_container_width=True)

    # Handle ELI5 Breakdown Generation
    if generate_eli5_btn:
        if not selected_policy_id:
            st.warning("Please select a specific policy from the dropdown to generate an ELI5 summary.")
        else:
            cached_summary = redis_mgr.get_policy_summary(selected_policy_id)
            if cached_summary:
                st.markdown(f"### 🎈 Plain-English Breakdown: {selected_policy_label} (Served from Cache)")
                st.info(cached_summary)
            else:
                with st.spinner(f"Generating plain-English breakdown for '{selected_policy_label}'..."):
                    # Retrieve policy chunks
                    chunks = retriever.retrieve_and_rerank(
                        query="room rent capping pre post hospitalization waiting period copay cover",
                        policy_id=selected_policy_id,
                        top_k_initial=10,
                        top_k_final=5
                    )
                    eli5_summary = eli5.summarize(policy_name=selected_policy_label, chunks=chunks)
                    redis_mgr.set_policy_summary(selected_policy_id, eli5_summary)
                    
                    st.markdown(f"### 🎈 Plain-English Breakdown: {selected_policy_label}")
                    st.info(eli5_summary)

    st.divider()
    st.subheader("💬 Interactive Policy Chat Assistant")

    # Render Chat History
    for msg in st.session_state["chat_history"]:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])

    # Chat Input
    user_query = st.chat_input("Ask a question (e.g., What is the room rent capping under Star Health policy?)")

    if user_query:
        # Check Rate Limit (15 requests / minute)
        is_allowed, count, ttl = redis_mgr.check_rate_limit(st.session_state["session_id"], limit=15, window=60)
        if not is_allowed:
            st.error(f" Rate limit exceeded ({count}/15 requests). Please wait {ttl} seconds before trying again.")
        else:
            # Scan query for policy names
            for pname in policy_options.keys():
                if pname != "All Policies" and pname.lower() in user_query.lower():
                    add_interested_policy(pname)
            # Display user message
            st.session_state["chat_history"].append({"role": "user", "content": user_query})
            with st.chat_message("user"):
                st.markdown(user_query)

            # Condense query using conversational history stored in Redis
            with st.spinner("Analyzing conversation context..."):
                condensed_query = generator.condense_question(
                    query=user_query,
                    session_id=st.session_state["session_id"]
                )

            # Retrieve context chunks using the condensed query
            with st.spinner("Retrieving & re-ranking policy context..."):
                retrieved_chunks = retriever.retrieve_and_rerank(
                    query=condensed_query,
                    policy_id=selected_policy_id,
                    user_session_id=st.session_state["session_id"],
                    top_k_initial=10,
                    top_k_final=3
                )

            # Display assistant streaming response
            with st.chat_message("assistant"):
                response_placeholder = st.empty()
                full_text = ""
                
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

                # Show citations expander
                if retrieved_chunks:
                    with st.expander("🔍 Verified Policy Sources & Rerank Scores"):
                        for idx, chunk in enumerate(retrieved_chunks, 1):
                            meta = chunk.get("metadata", {})
                            policy_name = chunk.get("policy_name") or meta.get("policy_name", "Policy")
                            page = meta.get("page", 1)
                            score = chunk.get("rerank_score", 0.0)
                            st.markdown(f"**Source {idx}:** `{policy_name}` | **Page:** {page} | **Re-rank Score:** `{score:.4f}`")
                            st.caption(f'"{chunk.get("content", "")[:200]}..."')

            st.session_state["chat_history"].append({"role": "assistant", "content": full_text})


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
            # Default to 2nd policy if available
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
                    with st.spinner(f"Retrieving policy details & comparing {policy_a_name} vs {policy_b_name}..."):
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
        help="The AI Recommender will weigh scores and benefits based on this priority."
    )

    interested_list = st.session_state.get("interested_policies", [])
    if interested_list:
        st.info(f"ℹ️ **Policies you've shown interest in this session:** {', '.join(interested_list)}")

    if st.button("💡 Calculate Policy Suitability & Recommend", use_container_width=True):
        with st.spinner("Analyzing policy rules against customer profile..."):
            # Fetch context across all policies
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
