"""
Talks to the analysis code.

By default it runs the backend inside the Streamlit process, so one app is all
you need to deploy. To use a separate FastAPI server instead, set BACKEND_URL
(or [backend] url in .streamlit/secrets.toml).
"""
import asyncio
import json
import os
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Dict, List

import requests
import streamlit as st

try:
    from dotenv import load_dotenv
    load_dotenv(Path(__file__).resolve().parents[2] / ".env")
except ImportError:
    pass


def _backend_url() -> str:
    if os.getenv("BACKEND_URL"):
        return os.environ["BACKEND_URL"].rstrip("/")
    try:
        return st.secrets["backend"]["url"].rstrip("/")
    except (KeyError, FileNotFoundError):
        return ""  # run in-process


# ---------------------------------------------------------------- in-process

def _export_secrets() -> None:
    """The backend reads environment variables, so copy Streamlit secrets there."""
    try:
        for key, value in st.secrets.items():
            if isinstance(value, str):
                os.environ.setdefault(key, value)
    except FileNotFoundError:
        pass


@st.cache_resource(show_spinner="Loading the analysis models (first run only)...")
def _models():
    import spacy
    from sentence_transformers import SentenceTransformer

    _export_secrets()
    from backend.core import config

    try:
        nlp = spacy.load(config.SPACY_MODEL_PRIMARY)
    except OSError:
        nlp = spacy.load(config.SPACY_MODEL_SECONDARY)
    return nlp, SentenceTransformer(config.SENTENCE_TRANSFORMER_MODEL)


class _Upload:
    """The two parts of FastAPI's UploadFile that the route uses."""

    def __init__(self, filename: str, data: bytes):
        self.filename, self._data = filename, data

    async def read(self) -> bytes:
        return self._data


def _error(status: int, detail: str) -> requests.HTTPError:
    """Same exception type as the HTTP mode, so the pages handle both alike."""
    response = requests.Response()
    response.status_code = status
    response._content = json.dumps({"detail": detail}).encode()
    return requests.HTTPError(detail, response=response)


def _run(route_name: str, access_token: str, **kwargs):
    """Verify the token, then call a backend route function directly."""
    _export_secrets()
    from fastapi import HTTPException

    try:
        from backend.api import routes
        from backend.api.auth import get_current_user

        user_id = get_current_user(SimpleNamespace(credentials=access_token))
        return asyncio.run(getattr(routes, route_name)(user_id=user_id, **kwargs))
    except HTTPException as exc:
        raise _error(exc.status_code, str(exc.detail))
    except Exception as exc:
        raise _error(500, str(exc))


# ---------------------------------------------------------------- public API

def _auth_headers(access_token: str) -> Dict[str, str]:
    return {"Authorization": f"Bearer {access_token}"}


def _request(method: str, path: str, access_token: str, timeout: int, **kwargs):
    response = requests.request(
        method, f"{_backend_url()}/api/v1{path}",
        headers=_auth_headers(access_token), timeout=timeout, **kwargs,
    )
    response.raise_for_status()
    return response


def analyze_resume(resume_file, access_token: str, job_description: str = "") -> Dict[str, Any]:
    if _backend_url():
        files = {"resume": (resume_file.name, resume_file.getvalue(), resume_file.type)}
        return _request("POST", "/analyze-resume", access_token, 180,
                        files=files, data={"job_description": job_description}).json()

    nlp, embedder = _models()
    app_state = SimpleNamespace(nlp=nlp, embedder=embedder)
    result = _run(
        "analyze_resume", access_token,
        request=SimpleNamespace(app=SimpleNamespace(state=app_state)),
        resume=_Upload(resume_file.name, resume_file.getvalue()),
        job_description=job_description,
    )
    return result.model_dump()


def get_history(access_token: str) -> List[Dict[str, Any]]:
    if _backend_url():
        return _request("GET", "/history", access_token, 30).json()
    return _run("get_history", access_token)


def delete_history_entry(analysis_id: str, access_token: str) -> None:
    if _backend_url():
        _request("DELETE", f"/history/{analysis_id}", access_token, 30)
        return
    _run("delete_history_entry", access_token, analysis_id=analysis_id)


def generate_pdf(analysis_data: Dict[str, Any], access_token: str) -> bytes:
    if _backend_url():
        return _request("POST", "/generate-pdf", access_token, 60, json=analysis_data).content
    _export_secrets()
    from backend.models.schemas import AnalysisResponse
    return _run("generate_pdf", access_token, data=AnalysisResponse(**analysis_data)).body


def get_history_pdf(analysis_id: str, access_token: str) -> bytes:
    if _backend_url():
        return _request("GET", f"/history/{analysis_id}/pdf", access_token, 60).content
    return _run("generate_history_pdf", access_token, analysis_id=analysis_id).body
