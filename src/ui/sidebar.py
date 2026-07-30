import streamlit as st

def render_sidebar(neon_cli, redis_mgr):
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
            st.session_state["preview_query_input"] = ""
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
