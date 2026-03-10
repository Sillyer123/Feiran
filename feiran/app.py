from __future__ import annotations

import json
import uuid
from typing import Any, Dict

import httpx
from fastapi import FastAPI, Request, Response

from .config import load_settings
from .deidentify import deidentify_text, reidentify_text
from .mapping_store import InMemoryMappingStore
from .ner import NaiveHeuristicNER
from .text_extract import iter_text_fields, set_at_path

settings = load_settings()

app = FastAPI(title="Feiran LLM Deidentify Proxy", version="0.1.0")

ner = NaiveHeuristicNER()
store = InMemoryMappingStore(ttl_seconds=settings.mapping_ttl_seconds)


def filter_headers(in_headers: Dict[str, str]) -> Dict[str, str]:
    allow = {h.strip().lower() for h in settings.header_allowlist.split(",") if h.strip()}
    block = {h.strip().lower() for h in settings.header_blocklist.split(",") if h.strip()}

    out: Dict[str, str] = {}
    for k, v in in_headers.items():
        lk = k.lower()
        if lk in block:
            continue
        if allow and lk not in allow:
            continue
        out[k] = v
    return out


@app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
async def proxy(full_path: str, request: Request) -> Response:
    request_id = request.headers.get("x-request-id") or str(uuid.uuid4())

    upstream_url = settings.upstream_base_url.rstrip("/") + "/" + full_path
    if request.url.query:
        upstream_url += "?" + request.url.query

    raw_body = await request.body()

    mapping = []
    body_to_upstream = raw_body

    content_type = request.headers.get("content-type", "")
    is_json = "application/json" in content_type.lower()

    if is_json and settings.enable_deidentify and raw_body:
        try:
            payload = json.loads(raw_body)
            for path, text in list(iter_text_fields(payload)):
                new_text, m = deidentify_text(
                    text,
                    ner,
                    person_prefix=settings.placeholder_person_prefix,
                    org_prefix=settings.placeholder_org_prefix,
                    suffix=settings.placeholder_suffix,
                )
                if m:
                    mapping.extend(m)
                set_at_path(payload, path, new_text)

            if mapping:
                store.set(request_id, mapping)

            body_to_upstream = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        except Exception:
            # fail-open for V1: just proxy original
            body_to_upstream = raw_body

    headers = filter_headers(dict(request.headers))
    headers["x-request-id"] = request_id

    timeout = httpx.Timeout(settings.request_timeout_seconds)
    async with httpx.AsyncClient(timeout=timeout, follow_redirects=False) as client:
        upstream_resp = await client.request(
            method=request.method,
            url=upstream_url,
            headers=headers,
            content=body_to_upstream,
        )

    resp_headers = {k: v for k, v in upstream_resp.headers.items() if k.lower() != "content-encoding"}

    content = upstream_resp.content

    # Response reidentify only for JSON for V1.
    if is_json and settings.enable_reidentify and content:
        try:
            mapping2 = store.get(request_id) or []
            if mapping2:
                payload = upstream_resp.json()
                # best-effort: replace in common response fields
                def walk(obj: Any) -> Any:
                    if isinstance(obj, str):
                        return reidentify_text(obj, mapping2)
                    if isinstance(obj, list):
                        return [walk(x) for x in obj]
                    if isinstance(obj, dict):
                        return {k: walk(v) for k, v in obj.items()}
                    return obj

                payload2 = walk(payload)
                content = json.dumps(payload2, ensure_ascii=False).encode("utf-8")
        except Exception:
            pass

    return Response(content=content, status_code=upstream_resp.status_code, headers=resp_headers)
