import streamlit as st

from src.ui.state import add_interested_policy

def render_floating_chatbot(policies_list, redis_mgr, retriever, generator):
    if not st.session_state.get("show_chatbot"):
        return
        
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

def render_chatbot_toggle_button():
    st.markdown('<div id="whatsapp-chat-toggle-anchor"></div>', unsafe_allow_html=True)
    if st.button("💬", key="toggle_chat_btn"):
        st.session_state["show_chatbot"] = not st.session_state["show_chatbot"]
        st.rerun()
