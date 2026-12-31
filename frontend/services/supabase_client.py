import os
import logging
import secrets
import time
from pathlib import Path
from typing import Any, Dict, Tuple
import streamlit as st
from supabase import Client, ClientOptions, create_client

logger = logging.getLogger('ats_resume_scorer')


try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / '.env')
except ImportError:
    pass


def _secret(key: str, section: str = 'supabase') -> str:
    """Read from env first, then fall back to st.secrets[section][key]."""
    val = os.getenv(key, '')
    if val:
        return val
    try:
        if key in st.secrets:  # top-level secret, as on Streamlit Cloud
            return st.secrets[key]
        return st.secrets[section][key]
    except (KeyError, FileNotFoundError, AttributeError):
        return ''


SUPABASE_URL = _secret('SUPABASE_URL')
SUPABASE_ANON_KEY = _secret('SUPABASE_ANON_KEY')

OAUTH_REDIRECT_URL = (
    _secret('AUTH_REDIRECT_URL')
    or _secret('redirect_uri', 'google_oauth')
    or 'http://localhost:8501'
)


def _missing_config() -> str | None:
    if not SUPABASE_URL or not SUPABASE_ANON_KEY:
        return 'Supabase is not configured — set SUPABASE_URL and SUPABASE_ANON_KEY in .env or .streamlit/secrets.toml'
    return None


def get_client() -> Client | None:
    """A new client on every call, so visitors never share a signed-in session."""
    if _missing_config():
        return None
    return create_client(
        SUPABASE_URL,
        SUPABASE_ANON_KEY,
        options=ClientOptions(
            flow_type='pkce', auto_refresh_token=False, persist_session=False
        ),
    )


# Google sign-in returns in a new browser tab, which is a new Streamlit session.
# Each visitor's one-time PKCE verifier is kept here under a random flow id that
# travels with the redirect URL.
_FLOW_LIFETIME_SECONDS = 3600


@st.cache_resource
def _pending_flows() -> Dict[str, Tuple[str, str, float]]:
    return {}  # flow id -> (verifier, sign-in url, created at)


def _session_dict(session, user) -> Dict[str, Any]:
    return {
        'access_token':  session.access_token,
        'refresh_token': session.refresh_token,
        'user_id':       user.id,
        'email':         user.email,
    }


def sign_in_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    try:
        resp = get_client().auth.sign_in_with_password(
            {'email': email, 'password': password}
        )
        if not resp.session or not resp.user:
            return {'error': 'Invalid credentials'}
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        logger.warning(f'sign_in_with_password failed: {exc}')
        return {'error': _humanize(exc)}


def sign_up_with_password(email: str, password: str) -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    try:
        resp = get_client().auth.sign_up({'email': email, 'password': password})
        if resp.session and resp.user:
            return _session_dict(resp.session, resp.user)
        if resp.user:
            return {'pending_confirmation': True, 'email': email}
        return {'error': 'Sign-up failed'}
    except Exception as exc:
        logger.warning(f'sign_up failed: {exc}')
        return {'error': _humanize(exc)}


def google_oauth_url() -> Dict[str, Any]:
    err = _missing_config()
    if err:
        return {'error': err}
    try:
        flows = _pending_flows()
        now = time.time()
        for key, (_, _, created) in list(flows.items()):
            if now - created > _FLOW_LIFETIME_SECONDS:
                flows.pop(key, None)

        # Reuse this visitor's link across Streamlit reruns.
        flow_id = st.session_state.get('oauth_flow')
        if flow_id in flows:
            return {'url': flows[flow_id][1]}

        flow_id = secrets.token_urlsafe(16)
        client = get_client()
        resp = client.auth.sign_in_with_oauth({
            'provider': 'google',
            'options': {'redirect_to': f"{OAUTH_REDIRECT_URL.rstrip('/')}/?flow={flow_id}"},
        })
        verifier = client.auth._storage.get_item(f'{client.auth._storage_key}-code-verifier')
        flows[flow_id] = (verifier, resp.url, now)
        st.session_state['oauth_flow'] = flow_id
        return {'url': resp.url}
    except Exception as exc:
        logger.warning(f'oauth url generation failed: {exc}')
        return {'error': _humanize(exc)}


def exchange_code_for_session(auth_code: str, flow_id: str) -> Dict[str, Any]:
    """Called once after the OAuth provider redirects back with `?code=...`."""
    err = _missing_config()
    if err:
        return {'error': err}
    flow = _pending_flows().pop(flow_id, None)
    if not flow:
        return {'error': 'This sign-in link expired. Click "Continue with Google" again.'}
    try:
        resp = get_client().auth.exchange_code_for_session({
            'auth_code': auth_code,
            'code_verifier': flow[0],
        })
        if not resp.session or not resp.user:
            return {'error': 'OAuth exchange returned no session'}
        return _session_dict(resp.session, resp.user)
    except Exception as exc:
        logger.warning(f'exchange_code_for_session failed: {exc}')
        return {'error': _humanize(exc)}


def sign_out(access_token: str, refresh_token: str) -> None:
    if _missing_config():
        return
    try:
        client = get_client()
        client.auth.set_session(access_token, refresh_token)
        client.auth.sign_out({'scope': 'local'})
    except Exception as exc:
        logger.warning(f'sign_out failed: {exc}')


def _humanize(exc: Exception) -> str:
    msg = str(exc)
    # supabase errors arrive as "<status>: {json blob}" — surface the human bit
    if 'invalid_grant' in msg.lower() or 'invalid login' in msg.lower():
        return 'Wrong email or password'
    if 'user already registered' in msg.lower() or 'already been registered' in msg.lower():
        return 'An account with this email already exists — try signing in'
    if 'password should be at least' in msg.lower():
        return 'Password too short (Supabase default is 6 characters)'
    return msg