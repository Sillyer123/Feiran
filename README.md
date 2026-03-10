# Feiran — LLM 脱敏反向代理（V1）

V1 目标：在不改造现有大模型网关的前提下，新增一层反向代理服务：
- 请求侧：识别人名/公司名(组织名)并替换为占位符，再转发到上游网关
- 响应侧：将模型返回中的占位符按本次请求映射表还原后返回客户端

## 功能范围（V1）
- 反向代理：透传路径/方法/查询参数/大多数 header
- 请求文本提取：`messages[].content` / `prompt` / `input`（仅字符串）
- 脱敏类型：人名（PERSON）、组织名（ORG）
- 占位符：人名 `@@P001@@`，组织名 `@@O001@@`
- 映射表：内存 + TTL
- 响应：非流式（整包后处理）

## 快速开始

### 方式一：本地运行

```bash
python -m venv .venv && source .venv/bin/activate
pip install -U pip
pip install -e '.[test]'

export FEIRAN_UPSTREAM_BASE_URL='https://your-upstream.example.com'
# 默认透传 Authorization
# export FEIRAN_HEADER_ALLOWLIST='authorization,content-type'

uvicorn feiran.app:app --host 0.0.0.0 --port 8080
```

### 方式二：Docker

```bash
docker build -t feiran:dev .
docker run --rm -p 8080:8080 \
  -e FEIRAN_UPSTREAM_BASE_URL='https://your-upstream.example.com' \
  feiran:dev
```

## 配置

支持环境变量：
- `FEIRAN_UPSTREAM_BASE_URL` (必填)
- `FEIRAN_ENABLE_DEIDENTIFY` (默认 true)
- `FEIRAN_ENABLE_REIDENTIFY` (默认 true)
- `FEIRAN_REQUEST_TIMEOUT_SECONDS` (默认 60)
- `FEIRAN_MAPPING_TTL_SECONDS` (默认 600)
- `FEIRAN_HEADER_ALLOWLIST` 逗号分隔，默认：`authorization,content-type,accept,user-agent`
- `FEIRAN_HEADER_BLOCKLIST` 逗号分隔，默认：空
- `FEIRAN_LOG_INCLUDE_SENSITIVE_TEXT` (默认 false)

## 测试

```bash
pytest -q
```

## 验收用例（V1）
见需求文档中的 5 个用例；也可在 `tests/` 中查看对应测试。
