"""Per-user SurplusToken credentials for the managed multi-user deployment."""

from __future__ import annotations

from base64 import urlsafe_b64encode
from dataclasses import replace
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet, InvalidToken

from deeptutor.multi_user.context import get_current_user
from deeptutor.multi_user.identity import load_or_create_auth_secret
from deeptutor.multi_user.paths import get_current_path_service

DEFAULT_SURPLUS_TOKEN_BASE_URL = "https://surplustoken.com/v1"
SURPLUS_TOKEN_BASE_URL_ENV = "DEEPTUTOR_SURPLUS_TOKEN_BASE_URL"


class SurplusTokenCredentialRequired(RuntimeError):
    """Raised when a regular user has not connected a SurplusToken API key."""


def surplus_token_base_url() -> str:
    return (
        os.environ.get(SURPLUS_TOKEN_BASE_URL_ENV, DEFAULT_SURPLUS_TOKEN_BASE_URL).strip()
        or DEFAULT_SURPLUS_TOKEN_BASE_URL
    ).rstrip("/")


def _credential_path() -> Path:
    return get_current_path_service().get_settings_file("surplus_token")


def _fernet() -> Fernet:
    digest = hashlib.sha256(load_or_create_auth_secret().encode("utf-8")).digest()
    return Fernet(urlsafe_b64encode(digest))


def _read_record() -> dict[str, Any]:
    path = _credential_path()
    try:
        value = json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError, OSError):
        return {}
    return value if isinstance(value, dict) else {}


def credential_status() -> dict[str, Any]:
    record = _read_record()
    return {
        "configured": bool(record.get("api_key_ciphertext")),
        "base_url": surplus_token_base_url(),
        "key_hint": str(record.get("key_hint") or ""),
        "validated_at": str(record.get("validated_at") or ""),
    }


def save_api_key(api_key: str) -> dict[str, Any]:
    key = api_key.strip()
    if not key:
        raise ValueError("API key is required.")
    if len(key) > 2048:
        raise ValueError("API key is too long.")

    path = _credential_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    record = {
        "version": 1,
        "api_key_ciphertext": _fernet().encrypt(key.encode("utf-8")).decode("ascii"),
        "key_hint": f"...{key[-4:]}" if len(key) > 4 else "configured",
        "validated_at": datetime.now(timezone.utc).isoformat(),
    }
    path.write_text(json.dumps(record, indent=2, ensure_ascii=False), encoding="utf-8")
    try:
        path.chmod(0o600)
    except OSError:
        pass
    return credential_status()


def delete_api_key() -> None:
    _credential_path().unlink(missing_ok=True)


def load_api_key() -> str:
    ciphertext = str(_read_record().get("api_key_ciphertext") or "")
    if not ciphertext:
        return ""
    try:
        return _fernet().decrypt(ciphertext.encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError, UnicodeError):
        return ""


def apply_user_surplus_token_credential(config: Any) -> Any:
    """Replace the shared provider credential for a regular authenticated user."""
    user = get_current_user()
    if user.is_admin:
        return config

    api_key = load_api_key()
    if not api_key:
        raise SurplusTokenCredentialRequired(
            "Connect your SurplusToken API key in Settings > Models > LLM before chatting."
        )
    return replace(
        config,
        api_key=api_key,
        base_url=surplus_token_base_url(),
        effective_url=surplus_token_base_url(),
        binding="custom",
        binding_hint="custom",
        provider_name="custom",
        provider_mode="direct",
    )


__all__ = [
    "DEFAULT_SURPLUS_TOKEN_BASE_URL",
    "SURPLUS_TOKEN_BASE_URL_ENV",
    "SurplusTokenCredentialRequired",
    "apply_user_surplus_token_credential",
    "credential_status",
    "delete_api_key",
    "load_api_key",
    "save_api_key",
    "surplus_token_base_url",
]
