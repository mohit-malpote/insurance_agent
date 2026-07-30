import streamlit as st

def render_auth_screen(neon_cli, redis_mgr):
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
