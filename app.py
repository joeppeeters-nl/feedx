import streamlit as st
import os
from utils.style import HH_CSS

# Laad API key uit .env
_env_path = "/root/.env"
if os.path.exists(_env_path):
    for line in open(_env_path):
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            k, v = line.split("=", 1)
            os.environ.setdefault(k.strip(), v.strip())

st.set_page_config(
    page_title="FeedX — Happy Horizon",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(HH_CSS, unsafe_allow_html=True)

# Sidebar navigatie
with st.sidebar:
    st.markdown("## ⚡ FeedX")
    st.markdown("---")
    pagina = st.radio(
        "Navigatie",
        ["Koppeling", "Experiment designer", "Simulaties", "Resultaten", "Creatief lab"],
        label_visibility="collapsed",
    )
    st.markdown("---")
    st.markdown(
        "<small style='color:#5E5E7A'>Powered by FeedX · Happy Horizon</small>",
        unsafe_allow_html=True,
    )

# Pagina routing
if pagina == "Koppeling":
    from sections import koppeling
    koppeling.render()
elif pagina == "Experiment designer":
    from sections import designer
    designer.render()
elif pagina == "Simulaties":
    from sections import simulaties
    simulaties.render()
elif pagina == "Resultaten":
    from sections import analyse
    analyse.render()
elif pagina == "Creatief lab":
    from sections import creatief
    creatief.render()
