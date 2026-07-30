import os
import tempfile
import logging
import streamlit as st

from src.ingestion.document_loader import DocumentLoader
from src.ingestion.chunker import DocumentChunker
from src.ui.constants import POLICY_METRICS, calculate_premium
from src.ui.state import toggle_interested_policy

logger = logging.getLogger(__name__)

def render_catalog_tab(policies_list, preloaded_policies, custom_policies, neon_cli):
    # --- PDF Ingestion Area ---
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

    # --- My Uploaded Policies Folder ---
    with st.expander("📁 My Uploaded Policies Folder", expanded=False):
        if not custom_policies:
            st.info("No custom policies uploaded yet. Use the upload tool above to import custom policy documents.")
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
                        st.session_state["preview_query_input"] = ""
                        st.rerun()

    # --- Catalog Sorting & Filtering row ---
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
    profile = st.session_state.get("user_profile") or {"age": 35}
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
                        st.session_state["preview_query_input"] = ""
                        st.rerun()
