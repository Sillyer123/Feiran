import json

import pytest
import respx
from httpx import AsyncClient, Response
from httpx import ASGITransport


@pytest.mark.asyncio
async def test_proxy_deidentify_and_reidentify(monkeypatch):
    monkeypatch.setenv("FEIRAN_UPSTREAM_BASE_URL", "https://upstream.test")

    # import after env set
    from feiran.app import app

    with respx.mock(assert_all_called=True) as rsps:
        def handler(request):
            payload = json.loads(request.content)
            content = payload["messages"][0]["content"]
            # should be deidentified
            assert "@@P" in content
            # respond with same content
            return Response(200, json={"choices": [{"message": {"content": content}}]})

        rsps.post("https://upstream.test/v1/chat/completions").mock(side_effect=handler)

        transport = ASGITransport(app=app)
        async with AsyncClient(transport=transport, base_url="http://test") as ac:
            r = await ac.post(
                "/v1/chat/completions",
                headers={"content-type": "application/json", "authorization": "Bearer x"},
                json={"messages": [{"role": "user", "content": "请帮我总结张三的情况"}]},
            )
            assert r.status_code == 200
            # reidentified
            assert "张三" in r.json()["choices"][0]["message"]["content"]
