"""User-facing SurplusToken API-key binding endpoints."""

from __future__ import annotations

from typing import Any

from fastapi import APIRouter, HTTPException, status
import httpx
from pydantic import BaseModel, Field

from deeptutor.multi_user.context import get_current_user
from deeptutor.services.config.surplus_token_credentials import (
    credential_status,
    delete_api_key,
    save_api_key,
    surplus_token_base_url,
)

router = APIRouter()


class SurplusTokenCredentialUpdate(BaseModel):
    api_key: str = Field(min_length=1, max_length=2048)


def _require_regular_user() -> None:
    if get_current_user().is_admin:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Administrators manage provider credentials in the model catalog.",
        )


def _model_count(payload: Any) -> int:
    if not isinstance(payload, dict):
        return 0
    models = payload.get("data")
    if isinstance(models, list):
        return len(models)
    wrapped = payload.get("data")
    if isinstance(wrapped, dict) and isinstance(wrapped.get("data"), list):
        return len(wrapped["data"])
    return 0


async def _validate_api_key(api_key: str) -> int:
    try:
        async with httpx.AsyncClient(timeout=10.0, follow_redirects=False) as client:
            response = await client.get(
                f"{surplus_token_base_url()}/models",
                headers={"Authorization": f"Bearer {api_key}"},
            )
    except httpx.RequestError as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Could not reach the SurplusToken API.",
        ) from exc

    if response.status_code in {status.HTTP_401_UNAUTHORIZED, status.HTTP_403_FORBIDDEN}:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="SurplusToken rejected this API key.",
        )
    if not response.is_success:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail=f"SurplusToken validation failed with HTTP {response.status_code}.",
        )
    try:
        return _model_count(response.json())
    except ValueError:
        return 0


@router.get("")
async def get_surplus_token_credential_status() -> dict[str, Any]:
    _require_regular_user()
    return credential_status()


@router.put("")
async def update_surplus_token_credential(
    payload: SurplusTokenCredentialUpdate,
) -> dict[str, Any]:
    _require_regular_user()
    api_key = payload.api_key.strip()
    model_count = await _validate_api_key(api_key)
    result = save_api_key(api_key)
    return {**result, "model_count": model_count}


@router.delete("")
async def remove_surplus_token_credential() -> dict[str, Any]:
    _require_regular_user()
    delete_api_key()
    return credential_status()


__all__ = ["router"]
