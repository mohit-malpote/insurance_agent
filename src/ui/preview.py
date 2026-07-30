import html
import streamlit as st

def render_preview_page(neon_cli, redis_mgr, retriever, eli5, generator):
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
        st.session_state["preview_query_input"] = ""
        st.rerun()
        
    with st.spinner("Loading policy document content..."):
        policy_text = neon_cli.get_policy_content(preview_id)
    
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
        with st.form(key="preview_query_form", border=False):
            preview_q = st.text_input("Ask a question about this policy specifically...", key="preview_query_input", placeholder="e.g. Is there any copay?")
            submitted = st.form_submit_button("🔍 Submit Policy Query", use_container_width=True)
            if submitted and preview_q:
                st.session_state["preview_query_answer"] = None
                st.session_state["preview_query"] = None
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
            st.session_state["preview_query_input"] = ""
            st.rerun()
    
    if st.session_state.get("preview_eli5_summary"):
        st.info(f"**Plain-English ELI5 Summary:**\n\n{st.session_state['preview_eli5_summary']}")
    if st.session_state.get("preview_query_answer"):
        st.success(f"**Q: {st.session_state.get('preview_query')}**\n\n{st.session_state['preview_query_answer']}")
