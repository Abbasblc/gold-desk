"""Password-protected Streamlit wrapper for the gold (XAU/USD) trading desk."""
import hmac
import threading
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

MAX_TRIES, LOCK_SECONDS = 5, 300

st.set_page_config(page_title="میز ترید طلا", page_icon="📈", layout="wide")
st.markdown(
    """<style>
    .block-container{padding:1rem 1rem 0;max-width:100%}
    [data-testid="stForm"],.stAlert,h1,p,label{direction:rtl;text-align:right}
    </style>""",
    unsafe_allow_html=True,
)


@st.cache_resource
def guard():
    """Failed-login counter shared by every visitor, so a new tab does not reset it."""
    return {"fails": 0, "until": 0.0, "lock": threading.Lock()}


def saved_password() -> str:
    try:
        return str(st.secrets["APP_PASSWORD"])
    except (KeyError, FileNotFoundError):
        return ""


def login() -> None:
    password, g = saved_password(), guard()
    _, mid, _ = st.columns([1, 2, 1])
    with mid:
        st.title("ورود به میز ترید طلا")
        if len(password) < 8:
            st.error("رمز برنامه هنوز تنظیم نشده یا کمتر از ۸ حرف است. در تنظیمات Secrets مقدار APP_PASSWORD را بنویسید.")
            st.stop()
        with st.form("login"):
            typed = st.text_input("رمز ورود", type="password")
            sent = st.form_submit_button("ورود", use_container_width=True)
        if sent:
            with g["lock"]:
                if time.time() < g["until"]:
                    st.error("تلاش ناموفق زیاد بود. چند دقیقه بعد دوباره امتحان کنید.")
                elif hmac.compare_digest(typed.encode(), password.encode()):
                    g["fails"] = 0
                    st.session_state["ok"] = True
                else:
                    g["fails"] += 1
                    if g["fails"] >= MAX_TRIES:
                        g["fails"], g["until"] = 0, time.time() + LOCK_SECONDS
                    st.error("رمز درست نیست.")
            if st.session_state.get("ok"):
                st.rerun()
    st.stop()


if not st.session_state.get("ok"):
    login()

if st.button("خروج"):
    st.session_state.clear()
    st.rerun()

components.html(Path(__file__).with_name("desk.html").read_text(encoding="utf-8"), height=2600, scrolling=True)
