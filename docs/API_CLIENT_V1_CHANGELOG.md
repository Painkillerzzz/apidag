# 更新日志

## [2.0.0] - 2025-10-03

### 🎉 重大更新：API客户端模块化重构

#### ✨ 新增功能

- **模块化架构**
  - 将 `api_client.py` 重构为 `api_client/` 模块
  - 新增 `BaseAPIClient` 基类，定义统一接口
  - 新增 `OpenAIClient` - 使用官方 `openai` Python库
  - 新增 `GeminiClient` - 使用官方 `google-generativeai` 库
  - 新增 `create_api_client()` 工厂方法，自动选择合适的客户端

- **精确Token统计**
  - OpenAI：使用 `response.usage` 返回的实际token数
  - Gemini：使用 `usage_metadata` 和 `count_tokens()` 方法
  - 新增 `get_last_tokens_used()` 方法获取最近调用的token信息

- **官方SDK集成**
  - OpenAI：完全使用官方 `openai>=1.0.0` 库
  - Gemini：完全使用官方 `google-generativeai>=0.3.0` 库
  - 更稳定、更新的API支持

- **友好的错误提示**
  - 缺少依赖包时提供清晰的安装指引
  - 更详细的日志输出

#### 📝 模块结构

```
api_client/
├── __init__.py           # 导出接口和工厂方法
├── base.py               # BaseAPIClient 基类
├── openai_client.py      # OpenAI客户端实现
├── gemini_client.py      # Gemini客户端实现
└── README.md            # 使用文档
```

#### 🔧 配置变更

**必需更新**: 在 `config.yaml` 中为每个模型添加 `provider` 字段

```yaml
models:
  gpt-4:
    provider: openai      # 新增字段
    api_key: ${OPENAI_API_KEY}
    
  gemini-pro:
    provider: gemini      # 新增字段
    api_key: ${GEMINI_API_KEY}
```

**移除字段**: 不再需要 `endpoint` 字段（由SDK自动处理）

#### 📦 新增依赖

- `openai>=1.0.0` - OpenAI官方Python库
- `google-generativeai>=0.3.0` - Google Gemini API库
- `tiktoken>=0.5.0` - OpenAI token计数（可选）

#### 🔄 API响应格式标准化

统一的响应格式：

```python
{
    "content": "生成的文本内容",
    "tokens": {
        "prompt_tokens": 100,
        "completion_tokens": 50,
        "total_tokens": 150
    },
    "model": "gpt-4",
    "finish_reason": "stop"
}
```

#### ♻️ 向后兼容性

- ✅ `PipelineExecutor` 自动适配新模块
- ✅ 未指定 `provider` 时默认使用 Gemini（向后兼容）
- ⚠️ 需要在配置文件中添加 `provider` 字段
- ⚠️ 需要安装新的依赖包

#### 🗑️ 移除

- 删除旧的 `api_client.py` 单文件实现
- 不再使用 `aiohttp` 直接调用API（改用官方SDK）
- 移除 `endpoint` 配置项（SDK自动管理）

#### 📚 新增文档

- `api_client/README.md` - API客户端模块使用文档
- `MIGRATION_GUIDE.md` - 从v1.x迁移到v2.0的指南
- `config.example.yaml` - 配置示例文件
- `tests/test_api_clients.py` - 客户端测试示例

#### 🔍 技术细节

**基类特性 (BaseAPIClient)**:
- 环境变量解析 (`${VAR_NAME}`)
- 统一的重试机制和指数退避
- Token统计接口
- 抽象方法定义

**OpenAI客户端特性**:
- 异步API调用 (`AsyncOpenAI`)
- 支持 `chat.completions` 接口
- 精确的token计数
- 支持 `temperature`, `max_tokens` 等参数

**Gemini客户端特性**:
- 异步内容生成 (`generate_content_async`)
- 精确的token计数 (`count_tokens()`)
- 支持 `temperature`, `top_p`, `top_k` 等参数
- 详细的完成原因信息

#### 🎯 使用示例

```python
from api_client import create_api_client

# 配置
config = {
    "name": "gpt-4",
    "provider": "openai",
    "api_key": "sk-xxx...",
    "temperature": 0.7,
    "max_tokens": 2000
}
retry = {"max_attempts": 3, "backoff_seconds": 2}

# 创建客户端
client = create_api_client(config, retry)

# 调用API
result = await client.call("你好，世界！")
print(result["content"])
print(f"使用了 {result['tokens']['total_tokens']} tokens")

# 清理
await client.close()
```

#### 📖 迁移指南

详细的迁移步骤请参考 [MIGRATION_GUIDE.md](MIGRATION_GUIDE.md)

---

## [1.0.0] - 之前版本

- 基础的Pipeline执行引擎
- 单一的API客户端实现
- 速率限制功能
- DAG依赖解析

