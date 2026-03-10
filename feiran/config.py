from __future__ import annotations

from pydantic import BaseModel, Field


class Settings(BaseModel):
    upstream_base_url: str = Field(alias="FEIRAN_UPSTREAM_BASE_URL")

    enable_deidentify: bool = Field(default=True, alias="FEIRAN_ENABLE_DEIDENTIFY")
    enable_reidentify: bool = Field(default=True, alias="FEIRAN_ENABLE_REIDENTIFY")

    request_timeout_seconds: float = Field(default=60.0, alias="FEIRAN_REQUEST_TIMEOUT_SECONDS")
    mapping_ttl_seconds: int = Field(default=600, alias="FEIRAN_MAPPING_TTL_SECONDS")

    header_allowlist: str = Field(
        default="authorization,content-type,accept,user-agent",
        alias="FEIRAN_HEADER_ALLOWLIST",
    )
    header_blocklist: str = Field(default="", alias="FEIRAN_HEADER_BLOCKLIST")

    log_include_sensitive_text: bool = Field(default=False, alias="FEIRAN_LOG_INCLUDE_SENSITIVE_TEXT")

    placeholder_person_prefix: str = Field(default="@@P", alias="FEIRAN_PLACEHOLDER_PERSON_PREFIX")
    placeholder_org_prefix: str = Field(default="@@O", alias="FEIRAN_PLACEHOLDER_ORG_PREFIX")
    placeholder_suffix: str = Field(default="@@", alias="FEIRAN_PLACEHOLDER_SUFFIX")


def load_settings() -> Settings:
    import os

    # Pydantic BaseModel doesn't load env automatically; keep V1 minimal.
    data = {k: v for k, v in os.environ.items() if k.startswith("FEIRAN_")}
    if "FEIRAN_UPSTREAM_BASE_URL" not in data:
        raise RuntimeError("Missing required env: FEIRAN_UPSTREAM_BASE_URL")
    return Settings.model_validate(data)
