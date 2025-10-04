# Gemini API 升级说明

## 🎉 已升级到新版 google-genai API

Gemini客户端已从旧版 `google-generativeai` 升级到新版 `google-genai` 库。

## 📦 安装

```bash
pip install google-genai
```

**注意**：这是新版API库，不是旧的 `google-generativeai`！

## 🆕 新版 API 特点

### 1. 更现代的API设计

**旧版：**
```python
import google.generativeai as genai

genai.configure(api_key="...")
model = genai.GenerativeModel("gemini-pro")
response = await model.generate_content_async("prompt")
```

**新版：**
```python
from google import genai
from google.genai import types

client = genai.Client(api_key="...")
response = await client.aio.models.generate_content(
    model="gemini-pro",
    contents="prompt",
    config=types.GenerateContentConfig(...)
)
```

### 2. 关键变更

| 功能 | 旧版 API | 新版 API |
|------|---------|----------|
| **导入** | `import google.generativeai as genai` | `from google import genai`<br>`from google.genai import types` |
| **初始化** | `genai.configure(api_key="...")`<br>`model = genai.GenerativeModel("...")` | `client = genai.Client(api_key="...")` |
| **生成内容** | `model.generate_content_async(prompt, config)` | `client.aio.models.generate_content(model, contents, config)` |
| **配置** | `genai.GenerationConfig(...)` | `types.GenerateContentConfig(...)` |
| **Token计数** | `model.count_tokens(text)` | `client.models.count_tokens(model, contents)` |
| **关闭客户端** | 无需关闭 | `await client.close()` |

## 💻 代码示例

### 基本使用

```python
from google import genai
from google.genai import types

# 创建客户端
client = genai.Client(api_key="your-api-key")

# 配置生成参数
config = types.GenerateContentConfig(
    temperature=0.7,
    max_output_tokens=1000,
    top_p=0.95,
    top_k=40
)

# 异步调用
response = await client.aio.models.generate_content(
    model="gemini-2.5-pro",
    contents="用一句话介绍人工智能",
    config=config
)

print(response.text)
print(response.usage_metadata)

# 关闭客户端
await client.close()
```

### Token 计数

```python
# 精确计算token数
count_result = client.models.count_tokens(
    model="gemini-2.5-pro",
    contents="这是一段测试文本"
)
print(f"Token数量: {count_result.total_tokens}")
```

### 在 APIdag 中使用

使用我们的封装后，您无需担心底层API变化：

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

# 自动使用新版API
client = create_api_client(config, retry)
result = await client.call("你好，世界！")
print(result)
```

## 🔄 响应格式

新版API的响应结构：

```python
response = await client.aio.models.generate_content(...)

# 访问生成的文本
text = response.text

# 访问token使用信息
usage = response.usage_metadata
print(f"输入tokens: {usage.prompt_token_count}")
print(f"输出tokens: {usage.candidates_token_count}")
print(f"总计tokens: {usage.total_token_count}")

# 访问候选结果
for candidate in response.candidates:
    print(f"完成原因: {candidate.finish_reason}")
```

## ✨ 新版优势

1. **更好的类型支持** - 使用 `types` 模块提供清晰的类型定义
2. **统一的客户端接口** - 通过 `Client` 对象管理所有操作
3. **更清晰的API层次** - `client.aio.models.generate_content` 结构更明确
4. **显式的模型参数** - 模型名称作为参数传递，而不是绑定到对象
5. **资源管理** - 支持 `close()` 方法正确清理资源

## 📝 迁移检查清单

- [x] ✅ 卸载旧版 `google-generativeai`
- [x] ✅ 安装新版 `google-genai`
- [x] ✅ 更新导入语句
- [x] ✅ 使用 `genai.Client` 而非 `GenerativeModel`
- [x] ✅ 使用 `client.aio.models.generate_content` 进行异步调用
- [x] ✅ 使用 `types.GenerateContentConfig` 配置生成参数
- [x] ✅ 调用 `await client.close()` 清理资源

## 🆘 常见问题

### Q: 新旧版本可以共存吗？
**A:** 不建议。最好卸载旧版后再安装新版，以避免命名冲突。

```bash
pip uninstall google-generativeai
pip install google-genai
```

### Q: 需要更改配置文件吗？
**A:** 不需要！如果使用我们的 `GeminiClient` 封装，配置文件保持不变。

### Q: Token计数更准确了吗？
**A:** 是的，新版API提供的 `usage_metadata` 更详细和准确。

### Q: 性能有提升吗？
**A:** 新版API的设计更现代，性能和稳定性都有提升。

## 📚 参考资源

- [Google GenAI Python SDK](https://github.com/google/generative-ai-python)
- [Gemini API 文档](https://ai.google.dev/docs)
- [API客户端模块文档](./README.md)

## 🎯 总结

新版 `google-genai` API 提供了：
- ✅ 更现代的API设计
- ✅ 更好的类型支持
- ✅ 更清晰的代码结构
- ✅ 更准确的token统计
- ✅ 更好的资源管理

我们的 `GeminiClient` 已完全适配新版API，您可以无缝使用！
