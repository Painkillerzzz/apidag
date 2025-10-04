# API客户端模块

这是一个支持多种AI API提供商的客户端模块，目前支持 OpenAI 和 Google Gemini。

## 📁 模块结构

```
api_client/
├── __init__.py           # 模块导出和工厂方法
├── base.py               # 基类定义
├── openai_client.py      # OpenAI客户端实现
├── gemini_client.py      # Gemini客户端实现
└── README.md            # 本文档
```

## 🚀 快速开始

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置模型

在 `config.yaml` 中配置模型，指定 `provider` 字段：

```yaml
models:
  gpt-4:
    provider: openai      # 使用OpenAI客户端
    api_key: ${OPENAI_API_KEY}
    temperature: 0.7
    max_tokens: 2000
    
  gemini-pro:
    provider: gemini      # 使用Gemini客户端
    api_key: ${GEMINI_API_KEY}
    temperature: 0.7
    max_tokens: 1000
```

### 3. 使用方式

#### 方式一：使用工厂方法（推荐）

```python
from api_client import create_api_client

# 自动根据配置选择合适的客户端
model_config = {
    "name": "gpt-4",
    "provider": "openai",
    "api_key": "sk-xxx..."
}
retry_config = {
    "max_attempts": 3,
    "backoff_seconds": 2
}

client = create_api_client(model_config, retry_config)
result = await client.call("你好，世界！")
print(result["content"])
print(result["tokens"])  # Token使用统计
```

#### 方式二：直接实例化

```python
from api_client import OpenAIClient, GeminiClient

# OpenAI客户端
openai_client = OpenAIClient(model_config, retry_config)
result = await openai_client.call("Hello, world!")

# Gemini客户端
gemini_client = GeminiClient(model_config, retry_config)
result = await gemini_client.call("你好，世界！")
```

## 📊 API响应格式

所有客户端返回统一的响应格式：

```python
{
    "content": "生成的文本内容",
    "tokens": {
        "prompt_tokens": 100,      # 输入token数
        "completion_tokens": 50,   # 输出token数
        "total_tokens": 150        # 总token数
    },
    "model": "gpt-4",
    "finish_reason": "stop"
}
```

## 🔧 Token计算

### OpenAI客户端
- 使用API返回的精确token统计（`response.usage`）
- 回退到简单估算（约4字符=1token）

### Gemini客户端
- 优先使用API返回的 `usage_metadata`
- 可以使用 `model.count_tokens()` 进行精确估算
- 回退到简单估算（约3字符=1token）

### 获取Token使用信息

```python
result = await client.call("提示词")
tokens = client.get_last_tokens_used()
print(f"使用了 {tokens['total_tokens']} 个tokens")
```

## 🎯 特性

### 基类（BaseAPIClient）
- ✅ 环境变量支持（`${VAR_NAME}`）
- ✅ 自动重试机制
- ✅ 指数退避策略
- ✅ Token统计和估算
- ✅ 统一的接口定义

### OpenAI客户端
- ✅ 使用官方 `openai` Python库
- ✅ 支持异步调用
- ✅ 精确的token统计
- ✅ 支持temperature、max_tokens等参数

### Gemini客户端
- ✅ 使用新版 `google-genai` 库（不是旧的generativeai）
- ✅ 支持异步调用（`client.aio.models.generate_content`）
- ✅ 精确的token计数（`client.models.count_tokens`）
- ✅ 支持temperature、top_p、top_k等参数
- ✅ 更现代的API设计和更好的性能

## 🔌 扩展新的API提供商

要添加新的API提供商（如Anthropic Claude），只需：

1. 创建新文件 `api_client/anthropic_client.py`
2. 继承 `BaseAPIClient` 基类
3. 实现 `call()` 和 `close()` 方法
4. 在 `__init__.py` 中注册

示例：

```python
# api_client/anthropic_client.py
from .base import BaseAPIClient

class AnthropicClient(BaseAPIClient):
    def __init__(self, model_config, retry_config):
        super().__init__(model_config, retry_config)
        # 初始化Anthropic客户端
        
    async def call(self, prompt: str, **kwargs):
        # 实现API调用逻辑
        pass
        
    async def close(self):
        # 清理资源
        pass
```

## 📝 注意事项

1. **API密钥安全**：建议使用环境变量存储API密钥
2. **异步上下文**：所有API调用都是异步的，需要在async函数中使用
3. **资源清理**：使用完毕后调用 `await client.close()` 释放资源
4. **错误处理**：客户端内置重试机制，但仍建议添加try-except处理

## 🔄 向后兼容

为保持向后兼容，如果配置中没有指定 `provider` 字段，将默认使用 Gemini 客户端。

建议在所有模型配置中显式指定 `provider` 字段。

