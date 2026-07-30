import streamlit as st

def render_recommender_tab(retriever, recommender):
    st.header("AI Policy Recommender & Suitability Scoring")
    st.caption("Enter customer profile details to calculate policy compatibility and top recommended plan.")

    profile = st.session_state.get("user_profile") or {
        "age": 35,
        "family_members": 4,
        "budget": 25000.0,
        "pre_existing_conditions": "None"
    }
    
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
