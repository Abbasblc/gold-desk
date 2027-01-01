"""Mforex: password-protected Streamlit wrapper for the gold (XAU/USD) trading desk."""
import hmac
import threading
import time
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

MAX_TRIES, LOCK_SECONDS = 5, 300

st.set_page_config(page_title="Mforex", page_icon="📈", layout="wide")
st.markdown(
    """<style>
    .block-container{padding:1rem 1rem 0;max-width:100%}
    </style>""",
    unsafe_allow_html=True,
)

LOGIN_CSS = """<style>
.stApp{background:#0a2540}
.block-container{padding-top:6vh}
.st-key-card{max-width:460px;margin:0 auto;direction:rtl;text-align:right;background:#0f3054;border-radius:16px;padding:28px 26px 30px;gap:.9rem}
.st-key-card svg{display:block;width:100%;height:auto}
.st-key-card [data-testid="stMarkdownContainer"]{width:100%}
.st-key-card .t{direction:ltr;text-align:right;font-size:36px;line-height:1.4;font-weight:800;color:#fff;margin:6px 0 0;padding:0}
.st-key-card .w{direction:rtl;text-align:right;font-size:19px;line-height:1.8;color:#fff;margin:6px 0 8px}
.st-key-card .w b{color:#ffd84d;font-size:22px}
.st-key-card .s{direction:rtl;text-align:right;font-size:16px;color:#bcd3e6;margin:2px 0 0}
.st-key-card [data-testid="stForm"]{border:0;padding:0}
.st-key-card label p{font-size:18px!important;font-weight:700;color:#ffd84d!important;text-align:right}
.st-key-card label{width:100%;justify-content:flex-start;direction:rtl}
.st-key-card [data-testid="stTextInputRootElement"]{height:58px;background:#fff!important;border:3px solid #ffd84d!important;border-radius:10px}
.st-key-card [data-testid="stTextInputRootElement"]:focus-within{border-color:#8fd3ff!important;box-shadow:0 0 0 4px rgba(143,211,255,.35)}
.st-key-card [data-testid="stTextInputRootElement"] *{background:transparent!important}
.st-key-card input{color:#0a2540!important;-webkit-text-fill-color:#0a2540;caret-color:#0a2540;font-size:20px!important;direction:ltr;text-align:left}
.st-key-card input:placeholder-shown{direction:rtl;text-align:right}
.st-key-card input::placeholder{color:#5d7488!important;-webkit-text-fill-color:#5d7488;font-size:16px;opacity:1}
.st-key-card [data-testid="stTextInputRootElement"] button{color:#0a2540!important}
.st-key-card [data-testid="InputInstructions"]{display:none}
.st-key-card [data-testid="stFormSubmitButton"] button{min-height:56px;background:#2fce7b!important;border:0!important;border-radius:10px}
.st-key-card [data-testid="stFormSubmitButton"] button p{font-size:19px;font-weight:800;color:#04301a!important}
.st-key-card [data-testid="stFormSubmitButton"] button:hover{background:#4fe093!important}
.st-key-card [data-testid="stFormSubmitButton"] button:disabled{background:#35506a!important}
.st-key-card [data-testid="stFormSubmitButton"] button:disabled p{color:#c5d5e2!important}
.st-key-card .stAlert,.st-key-card .stAlert p{direction:rtl;text-align:right;font-size:16px}
</style>"""

# (x, open, close, high, low) in drawing units; up candles gold, down candles blue
CANDLES = [(20, 84, 70, 64, 90), (56, 70, 76, 64, 84), (92, 76, 56, 50, 80), (128, 56, 62, 50, 70), (164, 62, 44, 38, 66),
           (200, 44, 52, 40, 60), (236, 52, 34, 28, 56), (272, 34, 40, 28, 48), (308, 40, 22, 16, 44), (344, 22, 28, 14, 34), (380, 28, 12, 6, 32)]


def candles_svg() -> str:
    parts = []
    for x, o, c, h, low in CANDLES:
        color = "#ffd84d" if c < o else "#5f9fd0"
        parts.append(f'<path d="M{x} {h}V{low}" stroke="{color}" stroke-width="2"/><rect x="{x - 9}" y="{min(o, c)}" width="18" height="{abs(o - c)}" rx="2" fill="{color}"/>')
    return f'<svg viewBox="0 0 400 96" aria-hidden="true">{"".join(parts)}</svg>'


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
    ready = len(password) >= 8
    st.markdown(LOGIN_CSS, unsafe_allow_html=True)
    with st.container(key="card"):
        st.markdown(f'{candles_svg()}<div class="t">Mforex</div><div class="w">دکتر محمد عزیز، خوش آمدید<br><b>سلطان آیندهٔ دنیای فارکس</b></div><div class="s">میز ترید طلا. برای دیدن نمودار، رمز را وارد کنید.</div>', unsafe_allow_html=True)
        with st.form("login"):
            typed = st.text_input("رمز ورود", type="password", placeholder="رمز را اینجا بنویسید", disabled=not ready)
            sent = st.form_submit_button("ورود به برنامه", use_container_width=True, disabled=not ready)
        if not ready:
            st.warning("رمز برنامه هنوز تنظیم نشده یا کمتر از ۸ حرف است. صاحب برنامه باید آن را در بخش Secrets بنویسد.")
        elif sent:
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
                    st.error("رمز درست نیست. دوباره امتحان کنید.")
            if st.session_state.get("ok"):
                st.rerun()
    st.stop()


if not st.session_state.get("ok"):
    login()

if st.button("خروج"):
    st.session_state.clear()
    st.rerun()

components.html(Path(__file__).with_name("desk.html").read_text(encoding="utf-8"), height=2600, scrolling=True)
