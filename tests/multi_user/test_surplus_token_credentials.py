from __future__ import annotations

import json

from fastapi import HTTPException
import pytest

from deeptutor.api.routers import surplus_token as surplus_router
from deeptutor.services.config.provider_runtime import ResolvedLLMConfig
from deeptutor.services.config.surplus_token_credentials import (
    SurplusTokenCredentialRequired,
    apply_user_surplus_token_credential,
    credential_status,
    delete_api_key,
    load_api_key,
    save_api_key,
)
from deeptutor.services.llm.client import get_llm_client, reset_llm_client
from deeptutor.services.llm.config import LLMConfig


def _resolved(api_key: str = "admin-key") -> ResolvedLLMConfig:
    return ResolvedLLMConfig(
        model="gpt-test",
        provider_name="openai",
        provider_mode="standard",
        binding="openai",
        api_key=api_key,
        base_url="https://admin.example/v1",
        effective_url="https://admin.example/v1",
    )


def test_user_key_is_encrypted_and_scoped_per_user(mu_isolated_root, as_user, monkeypatch) -> None:
    monkeypatch.setenv("DEEPTUTOR_SURPLUS_TOKEN_BASE_URL", "https://api.example/v1/")

    with as_user("u_alice"):
        result = save_api_key("sk-alice-secret")
        assert result["configured"] is True
        assert result["base_url"] == "https://api.example/v1"
        assert result["key_hint"] == "...cret"
        assert load_api_key() == "sk-alice-secret"

        record_path = (
            mu_isolated_root
            / "data"
            / "users"
            / "u_alice"
            / "user"
            / "settings"
            / "surplus_token.json"
        )
        serialized = record_path.read_text(encoding="utf-8")
        assert "sk-alice-secret" not in serialized
        assert json.loads(serialized)["api_key_ciphertext"]

    with as_user("u_bob"):
        assert load_api_key() == ""
        assert credential_status()["configured"] is False


def test_runtime_override_never_falls_back_to_admin_key(as_user, monkeypatch) -> None:
    monkeypatch.setenv("DEEPTUTOR_SURPLUS_TOKEN_BASE_URL", "https://api.example/v1")

    with as_user("u_alice"):
        with pytest.raises(SurplusTokenCredentialRequired):
            apply_user_surplus_token_credential(_resolved())

        save_api_key("sk-alice")
        result = apply_user_surplus_token_credential(_resolved())
        assert result.api_key == "sk-alice"
        assert result.base_url == "https://api.example/v1"
        assert result.binding == "custom"
        assert result.provider_mode == "direct"

    with as_user("u_admin", role="admin"):
        result = apply_user_surplus_token_credential(_resolved())
        assert result.api_key == "admin-key"
        assert result.base_url == "https://admin.example/v1"


def test_regular_user_llm_clients_are_not_process_singletons(as_user) -> None:
    reset_llm_client()
    alice_config = LLMConfig(
        model="gpt-test",
        api_key="sk-alice",
        base_url="https://api.example/v1",
        binding="custom",
    )
    bob_config = alice_config.model_copy(update={"api_key": "sk-bob"})

    with as_user("u_alice"):
        alice_client = get_llm_client(alice_config)
    with as_user("u_bob"):
        bob_client = get_llm_client(bob_config)

    assert alice_client is not bob_client
    assert alice_client.config.api_key == "sk-alice"
    assert bob_client.config.api_key == "sk-bob"


@pytest.mark.asyncio
async def test_user_can_validate_save_and_remove_key(as_user, monkeypatch) -> None:
    async def validate(api_key: str) -> int:
        assert api_key == "sk-valid"
        return 7

    monkeypatch.setattr(surplus_router, "_validate_api_key", validate)

    with as_user("u_alice"):
        updated = await surplus_router.update_surplus_token_credential(
            surplus_router.SurplusTokenCredentialUpdate(api_key=" sk-valid ")
        )
        assert updated["configured"] is True
        assert updated["model_count"] == 7

        removed = await surplus_router.remove_surplus_token_credential()
        assert removed["configured"] is False
        assert load_api_key() == ""


@pytest.mark.asyncio
async def test_admin_cannot_use_user_key_endpoint(as_user) -> None:
    with as_user("u_admin", role="admin"):
        with pytest.raises(HTTPException) as exc:
            await surplus_router.get_surplus_token_credential_status()
        assert exc.value.status_code == 403


def test_delete_missing_key_is_idempotent(as_user) -> None:
    with as_user("u_alice"):
        delete_api_key()
        delete_api_key()
        assert credential_status()["configured"] is False
