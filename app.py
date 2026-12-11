"""Run with:  py -m streamlit run app.py   (first page: choose User or Admin)"""
import streamlit as st

st.set_page_config(page_title="Emergency Message Network", layout="wide")
pages = [st.Page("home_page.py", title="Home", default=True),
         st.Page("user_page.py", title="User", url_path="user"),
         st.Page("admin_page.py", title="Admin", url_path="admin")]
try:
    nav = st.navigation(pages, position="hidden")   # pages are reached from the first page, not a menu
except Exception:                                   # an older Streamlit has no hidden menu
    nav = st.navigation(pages)
nav.run()
