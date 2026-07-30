import streamlit as st

from src.ui.state import add_interested_policy

def render_comparison_tab(policies_list, redis_mgr, retriever, comparer):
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
