"""Shared authentication and presentation for the packaging workspace."""
import os
import hashlib
import hmac
import streamlit as st
from pymongo import MongoClient

def start(title, admin=False):
    st.set_page_config(page_title=title+" | Packaging Estimator", page_icon="📦", layout="wide")
    st.sidebar.title("Packaging Estimator")
    st.sidebar.caption("MANUFACTURING & QUOTING")
    if not st.session_state.get("login",False):
        st.title("Packaging Estimator")
        st.caption("Sign in to create and manage packaging estimates.")
        _,center,_ = st.columns([1,2,1])
        with center:
            with st.form("sign_in"):
                email = st.text_input("Username or email")
                password = st.text_input("Password",type="password")
                submitted = st.form_submit_button("Sign in",type="primary",use_container_width=True)
            if submitted:
                uri = os.getenv("MONGODB_URI","")
                if not uri:
                    try:
                        uri = st.secrets.get("MONGODB_URI","")
                    except Exception:
                        pass
                standalone = os.getenv("ESTIMATOR_ADMIN_HASH", "")
                if not uri and standalone:
                    try:
                        salt, expected = standalone.split(":",1)
                        actual = hashlib.pbkdf2_hmac("sha256",password.encode(),bytes.fromhex(salt),600000).hex()
                        if hmac.compare_digest(email.strip(),os.getenv("ESTIMATOR_ADMIN_USER","admin")) and hmac.compare_digest(actual,expected):
                            st.session_state.login=True
                            st.session_state.result={"email":email.strip(),"role":"admin"}
                            st.rerun()
                        else:
                            st.error("Incorrect username or password.")
                    except ValueError:
                        st.error("Login configuration is invalid. Contact your administrator.")
                elif not uri:
                    st.error("Ask your administrator to configure the login service.")
                elif not email.strip() or not password:
                    st.error("Enter your email and password.")
                else:
                    try:
                        with MongoClient(uri,serverSelectionTimeoutMS=5000) as client:
                            user = client["Estimation"]["email_password"].find_one(
                                {"email":email.strip(),"password":password},
                                {"email":1,"role":1,"_id":0})
                        if user:
                            st.session_state.login = True
                            st.session_state.result = user
                            st.rerun()
                        else:
                            st.error("Incorrect email or password.")
                    except Exception:
                        st.error("Sign-in service unavailable. Contact your administrator.")
        st.stop()
    st.sidebar.caption(st.session_state.get("result",{}).get("email","Signed in"))
    if st.sidebar.button("Sign out",use_container_width=True):
        st.session_state.clear()
        st.rerun()
    if admin and st.session_state.get("result",{}).get("role") != "admin":
        st.warning("Only administrators can change rates.")
        st.stop()

def money(value):
    return f"{value:,.2f}"

def number(label,key,container=st,integer=False,default=0,minimum=0,help=None):
    if integer:
        return container.number_input(label,min_value=int(minimum),value=int(default),step=1,key=key,help=help)
    return container.number_input(label,min_value=float(minimum),value=float(default),step=0.1,key=key,help=help)
