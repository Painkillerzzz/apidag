# API客户端 v2.0 更新日志

## 🎉 重大更新概述

API客户端已从单文件重构为模块化架构，并升级到使用最新的官方SDK。

## 📦 新增依赖

```bash
pip install -r requirements.txt
```

**依赖变更：**
- ✅ 新增：`openai>=1.0.0` - OpenAI官方Python库
- ✅ 新增：`google-genai` - Google Gemini新版API库
- ✅ 新增：`tiktoken>=0.5.0` - Token计数（可选）
- ❌ 移除：不再直接使用 `aiohttp` 调用API
- ⚠️ **重要**：使用 `google-genai`，不是旧的 `google-generativeai`

## 🏗️ 模块结构

```
api_client/
├── __init__.py              # 工厂方法和导出
├── base.py                  # BaseAPIClient 基类
├── openai_client.py         # OpenAI客户端（使用openai库）
├── gemini_client.py         # Gemini客户端（使用google-genai新版）
├── README.md               # 使用文档
└── GEMINI_API_UPGRADE.md   # Gemini新版API说明
```

## 🔑 关键变更

### 1. Gemini 使用新版 API

**之前（旧版 google-generativeai）：**
```python
import google.generativeai as genai

genai.configure(api_key="...")
model = genai.GenerativeModel("gemini-pro")
response = await model.generate_content_async(prompt)
```

**现在（新版 google-genai）：**
```python
from google import genai
from google.genai import types

client = genai.Client(api_key="...")
response = await client.aio.models.generate_content(
    model="gemini-pro",
    contents=prompt,
    config=types.GenerateContentConfig(...)
)
```

### 2. OpenAI 使用官方 SDK

**之前（手动 HTTP 请求）：**
```python
async with session.post(endpoint, json=payload) as response:
    result = await response.json()
```

**现在（官方 SDK）：**
```python
from openai import AsyncOpenAI

client = AsyncOpenAI(api_key="...")
response = await client.chat.completions.create(
    model="gpt-4",
    messages=[{"role": "user", "content": prompt}]
)
```

### 3. 工厂模式

```python
from api_client import create_api_client

# 自动根据 provider 选择合适的客户端
config = {"name": "gpt-4", "provider": "openai", "api_key": "..."}
client = create_api_client(config, retry_config)
```

### 4. 统一的响应格式

```python
{
    "content": "生成的文本",
    "tokens": {
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "total_tokens": 150
    },
    "model": "gpt-4",
    "finish_reason": "stop"
}
```

## ⚙️ 配置更新

### 必需添加 `provider` 字段

**config.yaml:**
```yaml
models:
  gpt-4:
    provider: openai      # 新增：必需
    api_key: ${OPENAI_API_KEY}
    temperature: 0.7
    max_tokens: 2000
    
  gemini-2.5-pro:
    provider: gemini      # 新增：必需
    api_key: ${GEMINI_API_KEY}
    temperature: 0.7
    max_tokens: 1000
```

### 移除不再需要的字段

- ❌ `endpoint` - SDK自动管理端点

## ✨ 新特性

### 1. 精确的Token统计

```python
result = await client.call("你好")
print(result["tokens"])  # API返回的实际token数

# 或者
tokens = client.get_last_tokens_used()
print(f"使用了 {tokens['total_tokens']} tokens")
```

### 2. 更准确的Token估算

**Gemini:**
```python
# 使用官方 count_tokens API
estimated = client.estimate_tokens("测试文本")
```

**OpenAI:**
```python
# 基于tiktoken的估算（可选）
estimated = client.estimate_tokens("test text")
```

### 3. 统一的重试机制

所有客户端继承自 `BaseAPIClient`，享有：
- ✅ 自动重试（默认3次）
- ✅ 指数退避
- ✅ 详细日志
- ✅ 环境变量解析

## 🔄 向后兼容

| 项目 | 状态 | 说明 |
|------|------|------|
| Pipeline执行器 | ✅ 兼容 | 自动使用新客户端 |
| 配置文件 | ⚠️ 需更新 | 添加 `provider` 字段 |
| API调用方式 | ✅ 兼容 | 接口保持不变 |
| 响应格式 | ✅ 改进 | 更详细的token信息 |

## 📊 对比表

| 功能 | v1.0 (旧版) | v2.0 (新版) |
|------|-------------|-------------|
| **架构** | 单文件 | 模块化 |
| **OpenAI** | 手动HTTP | 官方SDK |
| **Gemini** | generativeai旧版 | google-genai新版 |
| **Token统计** | 估算 | API返回的精确值 |
| **Provider支持** | 单一 | 多个（可扩展） |
| **类型提示** | 基础 | 完善 |
| **错误提示** | 简单 | 详细友好 |

## 🚀 使用示例

### 基本使用

```python
from api_client import create_api_client

config = {
    "name": "gemini-2.5-pro",
    "provider": "gemini",
    "api_key": "your-api-key",
    "temperature": 0.7,
    "max_tokens": 1000
}
retry = {"max_attempts": 3, "backoff_seconds": 2}

# 创建客户端
client = create_api_client(config, retry)

# 调用API
result = await client.call("你好，世界！")
print(f"回复: {result['content']}")
print(f"Tokens: {result['tokens']['total_tokens']}")

# 清理
await client.close()
```

### 在Pipeline中使用

配置文件添加 `provider` 后，Pipeline会自动使用正确的客户端：

```yaml
# config.yaml
models:
  gpt-4:
    provider: openai
    api_key: ${OPENAI_API_KEY}
```

Pipeline YAML无需修改，会自动工作！

## 🧪 测试

运行测试以验证设置：

```bash
# 设置环境变量
export OPENAI_API_KEY="sk-..."
export GEMINI_API_KEY="..."

# 运行测试
python tests/test_api_clients.py
```

## 📚 文档

- [API客户端模块文档](api_client/README.md)
- [Gemini新版API说明](api_client/GEMINI_API_UPGRADE.md)
- [配置示例](config.example.yaml)

## 🎯 迁移步骤

1. ✅ 安装新依赖：`pip install -r requirements.txt`
2. ✅ 在 `config.yaml` 中添加 `provider` 字段
3. ✅ 移除不需要的 `endpoint` 字段
4. ✅ 测试运行：`python tests/test_api_clients.py`
5. ✅ 运行你的Pipeline

## 💡 提示

- 新版 `google-genai` API 性能更好、更稳定
- Token统计现在使用API返回的实际值，更准确
- 可以通过继承 `BaseAPIClient` 轻松添加新的Provider
- 配置中未指定 `provider` 时默认使用 Gemini（向后兼容）

## 🆘 问题排查

### ModuleNotFoundError: No module named 'google.genai'

```bash
pip uninstall google-generativeai  # 卸载旧版
pip install google-genai            # 安装新版
```

### 配置文件错误

确保添加了 `provider` 字段：
```yaml
models:
  your-model:
    provider: gemini  # 或 openai
    api_key: ...
```

---

**升级时间**: 2025-10-04
**版本**: v2.0
**兼容性**: 向后兼容（需更新配置文件）
