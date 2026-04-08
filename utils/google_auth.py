import json
import os
from pathlib import Path

import streamlit as st
from google.oauth2.credentials import Credentials
from google.auth.transport.requests import Request
from google_auth_oauthlib.flow import Flow

SCOPES = [
    "https://www.googleapis.com/auth/content",
]

# Pad naar credentials: via env var (server) of naast de projectroot (Replit)
_CREDENTIALS_FILE = os.environ.get(
    "GOOGLE_CREDENTIALS_FILE",
    str(Path(__file__).parent.parent / "google_credentials.json"),
)
_CONFIG_FILE = Path(__file__).parent.parent / ".mc_config.json"

_SESSION_KEY = "_google_credentials"


def _load_client_config() -> dict:
    with open(_CREDENTIALS_FILE) as f:
        return json.load(f)


# ── Merchant Center ID ────────────────────────────────────────────────────────

def get_merchant_id() -> str | None:
    if _CONFIG_FILE.exists():
        return json.loads(_CONFIG_FILE.read_text()).get("merchant_id")
    return None


def save_merchant_id(merchant_id: str):
    _CONFIG_FILE.write_text(json.dumps({"merchant_id": str(merchant_id)}))


# ── Credentials (per-sessie in session_state) ─────────────────────────────────

def load_credentials() -> Credentials | None:
    """Laad credentials uit session_state en vernieuw ze indien verlopen."""
    creds_json = st.session_state.get(_SESSION_KEY)
    if not creds_json:
        return None
    try:
        creds = Credentials.from_authorized_user_info(json.loads(creds_json), SCOPES)
    except Exception:
        return None
    if creds and creds.expired and creds.refresh_token:
        try:
            creds.refresh(Request())
            st.session_state[_SESSION_KEY] = creds.to_json()
        except Exception:
            del st.session_state[_SESSION_KEY]
            return None
    return creds if creds and creds.valid else None


def save_credentials(creds: Credentials):
    """Sla credentials op in session_state (niet op schijf)."""
    st.session_state[_SESSION_KEY] = creds.to_json()


def clear_credentials():
    st.session_state.pop(_SESSION_KEY, None)


def is_connected() -> bool:
    return load_credentials() is not None


# ── OAuth flow ────────────────────────────────────────────────────────────────

def build_auth_url(redirect_uri: str) -> tuple[str, str]:
    """Returns (auth_url, state)."""
    flow = Flow.from_client_config(
        _load_client_config(),
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )
    auth_url, state = flow.authorization_url(
        access_type="offline",
        prompt="consent",
        include_granted_scopes="true",
    )
    return auth_url, state


def exchange_code(code: str, redirect_uri: str) -> Credentials:
    """Wissel auth code in voor credentials."""
    flow = Flow.from_client_config(
        _load_client_config(),
        scopes=SCOPES,
        redirect_uri=redirect_uri,
    )
    flow.fetch_token(code=code)
    creds = flow.credentials
    save_credentials(creds)
    return creds
