# Feiran V1 测试计划

## 项目概述

**项目**: LLM 脱敏反向代理 V1  
**功能**: 在请求侧识别人名/组织名并替换为占位符；在响应侧还原占位符  
**测试范围**: 非流式响应场景  

---

## 测试分类

### 1. 单元测试 (Unit Tests)

#### 1.1 配置模块 (`feiran/config.py`)

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| UT-001 | 正常加载所有配置项 | 配置正确解析，环境变量映射正确 |
| UT-002 | 缺少必填项 `FEIRAN_UPSTREAM_BASE_URL` | 抛出 RuntimeError |
| UT-003 | 使用默认值的可选配置 | 默认值生效 (enable_deidentify=true, TTL=600s 等) |
| UT-004 | 自定义占位符前缀/后缀 | 自定义值正确解析 |

#### 1.2 映射存储模块 (`feiran/mapping_store.py`)

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| UT-005 | 存入映射并根据 request_id 取出 | 返回正确的 MappingEntry 列表 |
| UT-006 | 获取不存在的 request_id | 返回 None |
| UT-007 | TTL 过期后获取 | 返回 None，数据已清理 |
| UT-008 | cleanup 方法清理过期数据 | 返回清理数量，过期数据已删除 |
| UT-009 | 相同 request_id 多次 set | 覆盖旧数据 |
| UT-010 | 并发读写安全性 | 线程安全 (如使用 ThreadSafe) |

#### 1.3 文本提取模块 (`feiran/text_extract.py`)

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| UT-011 | 提取 `messages[0].content` (字符串) | 返回正确的路径和文本 |
| UT-012 | 提取顶层的 `prompt` 字段 | 返回正确的路径和文本 |
| UT-013 | 提取顶层的 `input` 字段 | 返回正确的路径和文本 |
| UT-014 | 多条消息 `messages` | 返回所有消息的 (path, text) 对 |
| UT-015 | `content` 为非字符串 (如数组) | 跳过该字段 |
| UT-016 | `messages` 为空列表 | 不返回任何结果 |
| UT-017 | 嵌套结构中不存在目标字段 | 不返回任何结果 |
| UT-018 | 通过 set_at_path 回写值 | 在正确的位置设置值 |

#### 1.4 脱敏逻辑 (需在 app 模块实现)

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| UT-019 | 单个人名替换 | 替换为 `@@P001@@` |
| UT-020 | 多个同名人名 | 使用相同占位符 (去重) |
| UT-021 | 多个不同人名 | 按出现顺序编号 `@@P001@@, @@P002@@` |
| UT-022 | 单个组织名替换 | 替换为 `@@O001@@` |
| UT-023 | 多个不同组织名 | 按出现顺序编号 `@@O001@@, @@O002@@` |
| UT-024 | 同时存在人名和组织名 | 分别独立编号 |
| UT-025 | 无需脱敏的纯文本 | 原文返回，占位符无需生成 |
| UT-026 | 占位符冲突检测 (原文包含 `@@P001@@`) | 正确处理，不重复替换或转义 |
| UT-027 | NER 模型无法识别的名字 | 保持原文 (漏检可接受) |
| UT-028 | NER 误识别 (将非名字识别为名字) | 按配置处理 (可接受误检) |

#### 1.5 响应还原逻辑

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| UT-029 | 响应包含人名占位符 | 还原为原始人名 |
| UT-030 | 响应包含组织名占位符 | 还原为原始组织名 |
| UT-031 | 占位符不存在于映射表中 | 保持原文 (安全策略) |
| UT-032 | 响应包含非目标占位符 (如 `@@U001@@`) | 保持原文 |
| UT-033 | 响应文本中占位符被截断 | 保持原文 |

---

### 2. 集成测试 (Integration Tests)

#### 2.1 完整请求-响应流程

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| IT-001 | 正常请求流程：请求脱敏 → 上游调用 → 响应还原 → 返回客户端 | 响应正确还原，上游正确调用 |
| IT-002 | 禁用脱敏 (`FEIRAN_ENABLE_DEIDENTIFY=false`) | 请求直接转发，不做脱敏 |
| IT-003 | 禁用还原 (`FEIRAN_ENABLE_REIDENTIFY=false`) | 响应直接返回，不做还原 |

#### 2.2 请求格式适配

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| IT-004 | OpenAI 格式: `messages[].content` (字符串) | 正确脱敏 |
| IT-005 |  Anthropic 格式: `messages[].content` (数组) | 数组内容被忽略或提取 text 字段 |
| IT-006 | 纯 prompt 格式: `{ "prompt": "..." }` | 正确脱敏 |
| IT-007 | 纯 input 格式: `{ "input": "..." }` | 正确脱敏 |
| IT-008 | 空 messages 数组 | 请求正常转发 |
| IT-009 | 空 content 字符串 | 该消息被跳过 |

#### 2.3 HTTP 头透传

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| IT-010 | 白名单头 `Authorization` | 正确透传到上游 |
| IT-011 | 白名单头 `Content-Type` | 正确透传 |
| IT-012 | 非白名单头 (如 `X-Debug`) | 默认被过滤 |
| IT-013 | 黑名单头 (配置中指定) | 被过滤 |
| IT-014 | 透传 HTTP 方法 (GET/POST) | 方法正确转发 |
| IT-015 | 透传查询参数 | 参数正确转发 |

#### 2.4 错误处理

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| IT-016 | 上游返回 400 错误 | 错误正确返回给客户端 |
| IT-017 | 上游返回 401 认证失败 | 错误正确返回 |
| IT-018 | 上游返回 500 错误 | 错误正确返回 |
| IT-019 | 上游超时 | 返回 504 或客户端超时错误 |
| IT-020 | 上游不可达 | 返回 502 或连接错误 |
| IT-021 | 请求超时 (`FEIRAN_REQUEST_TIMEOUT_SECONDS`) | 超时错误返回 |

#### 2.5 映射表管理

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| IT-022 | request_id 正确传递 (通过 header) | 映射表正确关联 |
| IT-023 | 并发多个请求 | 各请求映射独立，互不干扰 |
| IT-024 | 长时间空闲后请求 (TTL 内) | 映射未过期，仍可还原 |
| IT-025 | TTL 过期后请求 | 映射已清除，响应占位符保留原文 |

---

### 3. 端到端测试 (E2E Tests)

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| E2E-001 | 完整 Happy Path：客户端 → 脱敏 → 上游 → 还原 → 客户端 | 客户端收到完整还原后的响应 |
| E2E-002 | 多轮对话中占位符跨消息一致性 | 同名实体在不同消息中使用相同占位符 |
| E2E-003 | Docker 容器部署 | 服务正常启动，可处理请求 |
| E2E-004 | 高并发压测 (100+ 并发) | 服务稳定，无内存泄漏 |

---

### 4. 边界与异常用例

| 用例ID | 描述 | 预期结果 |
|--------|------|----------|
| EDGE-001 | 超大请求体 (10MB+) | 正确处理或返回适当错误 |
| EDGE-002 | 恶意输入 (SQL 注入、XSS 模式) | 不崩溃，保持安全 |
| EDGE-003 | 请求体非 JSON | 返回 400 错误 |
| EDGE-004 | content 字段为 null | 该消息被跳过 |
| EDGE-005 | 非 UTF-8 编码文本 | 正确处理或报错 |
| EDGE-006 | 响应体非 JSON | 尝试处理或返回原始响应 |
| EDGE-007 | 上游返回非 200 状态码 | 错误正确透传 |
| EDGE-008 | 极短 TTL (如 1 秒) | 映射快速过期 |
| EDGE-009 | 映射表达到内存上限 | 合理的内存管理和清理策略 |

---

## pytest 建议

### 测试框架配置

```python
# pytest.ini 或 pyproject.toml
[tool.pytest.ini_options]
asyncio_mode = "auto"
testpaths = ["tests"]
python_files = ["test_*.py"]
python_classes = ["Test*"]
python_functions = ["test_*"]
addopts = "-v --tb=short"
```

### 依赖

```toml
[project.optional-dependencies]
test = [
    "pytest>=8.0",
    "pytest-asyncio>=0.23",
    "respx>=0.21",  # HTTP mock
    "httpx>=0.27",
]
```

### 示例测试结构

```
Feiran/
├── tests/
│   ├── __init__.py
│   ├── conftest.py          # 共享 fixtures
│   ├── test_config.py       # 配置模块测试
│   ├── test_mapping_store.py # 映射存储测试
│   ├── test_text_extract.py  # 文本提取测试
│   ├── test_deidentify.py    # 脱敏逻辑测试
│   ├── test_reidentify.py    # 还原逻辑测试
│   ├── test_integration.py   # 集成测试
│   └── test_e2e.py           # E2E 测试
└── feiran/
    └── ...
```

### 关键 Fixtures

```python
# conftest.py 示例
import pytest
from feiran.config import Settings, load_settings

@pytest.fixture
def mock_settings():
    return Settings(
        upstream_base_url="https://api.example.com",
        enable_deidentify=True,
        enable_reidentify=True,
        mapping_ttl_seconds=600,
    )

@pytest.fixture
def mock_mapping_store():
    return InMemoryMappingStore(ttl_seconds=600)

# 使用 respx mock 上游服务
@pytest.fixture
def mock_upstream():
    with respx.mock as respx_mock:
        respx_mock.post("https://api.example.com/v1/chat/completions").mock(
            return_value=httpx.Response(200, json={...})
        )
        yield respx_mock
```

### Mock 建议

- **上游 API**: 使用 `respx` 库 mock HTTP 请求
- **NER 模型**: 单元测试时直接 mock NER 结果，避免加载大模型
- **映射存储**: 使用真实 `InMemoryMappingStore` 或内存版测试

---

## 验收用例 (来自需求文档)

1. **正常对话**: 用户发送包含人名/组织名的文本，代理脱敏后转发，响应还原后返回
2. **禁用脱敏**: 配置关闭脱敏时，请求直接转发
3. **禁用还原**: 配置关闭还原时，响应保留占位符
4. **纯文本请求**: prompt/input 格式的请求正确处理
5. **TTL 过期**: 长时间后映射过期，占位符无法还原

---

## 后续扩展

- 流式响应支持 (V2)
- 持久化映射存储 (Redis)
- 自定义 NER 模型
- 更多实体类型 (电话、邮箱、地址等)