import uuid
import streamlit as st

def init_session_state():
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
    if "preview_query_input" not in st.session_state:
        st.session_state["preview_query_input"] = ""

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
