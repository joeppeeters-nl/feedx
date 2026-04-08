import streamlit as st
from utils import google_auth

_REDIRECT_URI = "http://localhost:18789/"


def render():
    st.title("Koppeling")
    st.markdown("Verbind FeedX met je Google Merchant Center account.")
    st.markdown("---")

    # ── Merchant Center ID ───────────────────────────────────────────────────
    st.markdown("### Stap 1 — Merchant Center account")

    current_id = google_auth.get_merchant_id() or ""
    mc_id = st.text_input(
        "Merchant Center account ID",
        value=current_id,
        placeholder="bijv. 123456789",
        help="Te vinden linksboven in Google Merchant Center.",
    )

    if mc_id and mc_id != current_id:
        google_auth.save_merchant_id(mc_id)
        st.success(f"Account ID {mc_id} opgeslagen.")

    st.markdown("---")

    # ── OAuth verbinding ─────────────────────────────────────────────────────
    st.markdown("### Stap 2 — Google autorisatie")

    connected = google_auth.is_connected()

    if connected:
        st.success("Verbonden met Google. Je kunt de feed ophalen en experimenten uitvoeren.")
        if st.button("Verbinding verbreken"):
            google_auth.clear_credentials()
            st.rerun()
    else:
        if not mc_id:
            st.info("Voer eerst een Merchant Center account ID in.")
        else:
            try:
                auth_url, _ = google_auth.build_auth_url(_REDIRECT_URI)
            except Exception as e:
                st.error(f"Kan auth URL niet opbouwen: {e}")
                return

            st.markdown(
                f"""
                <a href="{auth_url}" target="_blank">
                    <button style="
                        background:#fce512;color:#070733;font-weight:700;
                        border:none;border-radius:7px;padding:0.6rem 1.8rem;
                        font-size:1rem;cursor:pointer;font-family:Montserrat,sans-serif;">
                        Verbinden met Google
                    </button>
                </a>
                """,
                unsafe_allow_html=True,
            )
            st.markdown(
                """
                **Wat er gebeurt na het klikken:**
                1. Er opent een Google-inlogpagina in een nieuw tabblad
                2. Log in en geef toestemming
                3. Je browser toont een foutpagina op `localhost` — dat is normaal
                4. Kopieer de volledige URL van die foutpagina (begint met `http://localhost:18789/?code=...`)
                5. Plak de URL hieronder
                """
            )

            pasted = st.text_input(
                "Plak hier de redirect-URL van de foutpagina",
                placeholder="http://localhost:18789/?code=4/0A...&scope=...",
            )

            if pasted and st.button("Koppeling bevestigen", type="primary"):
                _verwerk_redirect_url(pasted)

    # ── Status overzicht ─────────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("### Status")
    c1, c2 = st.columns(2)
    with c1:
        st.metric("Merchant Center ID", mc_id or "—")
    with c2:
        st.metric("Google koppeling", "Verbonden" if connected else "Niet verbonden")


def _verwerk_redirect_url(url: str):
    """Haal de code uit de geplakte redirect-URL en wissel deze in."""
    try:
        from urllib.parse import urlparse, parse_qs
        parsed = urlparse(url.strip())
        params = parse_qs(parsed.query)
        if "code" not in params:
            st.error("Geen `code` gevonden in de URL. Controleer of je de volledige URL hebt geplakt.")
            return
        code = params["code"][0]
        with st.spinner("Verbinding maken met Google..."):
            google_auth.exchange_code(code, _REDIRECT_URI)
        st.success("Verbinding geslaagd!")
        st.rerun()
    except Exception as e:
        st.error(f"Verbinding mislukt: {e}")
