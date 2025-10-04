# 🖼️ 图片保存功能 - 最终更新

## 📋 更新概述

图片保存功能已简化并专注于 **API生成的图片**，完全支持 Gemini 图片生成模型。

## ✅ 实现的功能

### 1. **支持的图片格式**
- ✅ **二进制数据 (bytes)** - Gemini `inline_data.data`
- ✅ **Base64编码** - Data URL 或纯 base64 字符串
- ❌ 移除URL下载（不需要）
- ❌ 移除本地文件复制（不需要）

### 2. **Gemini客户端增强**

`api_client/gemini_client.py` 现在完全支持图片生成：

```python
# 自动提取响应中的图片和文本
response.candidates[0].content.parts:
  - part.text → content字段
  - part.inline_data.data → image字段 (bytes)

# 返回格式
{
    "content": "文本描述",
    "image": b'\x89PNG...',  # 单张图片
    "tokens": {...},
    "model": "gemini-2.5-flash-image"
}
```

### 3. **Pipeline保存配置**

```yaml
steps:
  - id: generate_image
    model: gemini-2.5-flash-image
    prompt: "Generate a beautiful landscape"
    outputs:
      image: $.image          # 二进制图片数据
      description: $.content  # 文本描述（可选）
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
      path: "images/img_{group_id}.png"
```

## 🔧 技术细节

### Pipeline执行器更新

`pipeline_executor.py` 的 `_save_images` 方法：

```python
# 支持的数据类型
if isinstance(image_data, bytes):
    # 直接保存二进制数据
    with open(full_path, "wb") as f:
        f.write(image_data)

elif isinstance(image_data, str):
    # Base64 字符串
    await self._save_base64_image(image_data, full_path)
```

### Gemini客户端更新

`api_client/gemini_client.py` 的 `call` 方法：

```python
# 遍历响应的所有部分
for part in response.candidates[0].content.parts:
    if part.text is not None:
        content += part.text
    elif hasattr(part, 'inline_data') and part.inline_data is not None:
        images.append(part.inline_data.data)  # bytes

# 返回结果
result = {
    "content": content,
    "image": images[0] if len(images) == 1 else None,
    "images": images if len(images) > 1 else None,
    "tokens": {...}
}
```

## 📚 示例文件

### 1. **Gemini图片生成示例**
`example_pipeline/gemini_image_generation.yaml`

```yaml
steps:
  # 生成提示词
  - id: create_prompt
    model: gemini-2.0-flash-exp
    prompt: "生成图片描述..."
    
  # 生成图片
  - id: generate_image
    model: gemini-2.5-flash-image
    prompt: "{prompt}"
    outputs:
      image: $.image
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
```

### 2. **完整文档**
- `docs/GEMINI_IMAGE_GENERATION.md` - Gemini图片生成完整指南
- `docs/IMAGE_SAVE_FEATURE.md` - 图片保存功能文档（已更新）
- `docs/SAVE_FEATURE.md` - 保存功能总文档

## 🚀 使用方法

### 第一步：配置模型

在 `config.yaml` 中添加：

```yaml
models:
  gemini-2.5-flash-image:
    provider: gemini
    type: image
    api_key: ${GEMINI_API_KEY}
    temperature: 0.7
```

### 第二步：创建Pipeline

```yaml
name: my_image_gen
output_dir: "outputs/images"

steps:
  - id: gen
    model: gemini-2.5-flash-image
    prompt: "A serene landscape"
    outputs:
      image: $.image
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
      path: "landscape_{group_id}.png"
```

### 第三步：运行

```bash
export GEMINI_API_KEY="your-key"
python run.py example_pipeline/gemini_image_generation.yaml
```

### 第四步：查看结果

```bash
ls -lh outputs/images/
# landscape_0.png
# landscape_1.png
# ...
```

## 📊 数据流

```
用户提示词
    ↓
gemini-2.5-flash-image API
    ↓
response.candidates[0].content.parts
    ├─ part.text: "描述"
    └─ part.inline_data.data: b'\x89PNG...'
        ↓
GeminiClient.call()
    ↓
{
  "content": "描述",
  "image": b'\x89PNG...',
  "tokens": {...}
}
    ↓
Pipeline 输出提取
    ↓
outputs:
  image: $.image
    ↓
保存配置处理
    ↓
outputs/images/img_0.png (PNG文件)
```

## 💡 最佳实践

### 1. 提示词优化

```yaml
# ✅ 详细且清晰
prompt: |
  Create a photorealistic image of:
  - A mountain landscape at sunset
  - With a lake in the foreground
  - Pine trees on the sides
  - Orange and purple sky colors
  - Professional photography style

# ❌ 过于简单
prompt: "mountain"
```

### 2. 批量生成

```yaml
params:
  num_groups: 10  # 生成10张

# 使用时间戳避免覆盖
save:
  path: "batch/img_{group_id}_{timestamp}.png"
```

### 3. 完整工作流

```yaml
steps:
  # 1. 生成提示词
  - id: prompt
    model: gemini-2.0-flash-exp
    save: {path: "prompts/p_{group_id}.json"}
  
  # 2. 生成图片
  - id: image
    model: gemini-2.5-flash-image
    depends_on: [prompt]
    save: {format: "image", path: "images/i_{group_id}.png"}
  
  # 3. 保存元数据
  - id: meta
    model: gemini-2.0-flash-exp
    depends_on: [prompt, image]
    save: {path: "meta/m_{group_id}.json"}
```

## 🔍 调试

### 查看日志

```bash
tail -f logs/runtime.log | grep -E "(image|图片)"
```

### 验证输出

```bash
# 检查文件
file outputs/images/img_0.png
# PNG image data, 1024 x 1024, 8-bit/color RGBA

# 查看文件大小
du -h outputs/images/*.png

# 预览图片
open outputs/images/img_0.png  # Mac
eog outputs/images/img_0.png   # Linux
```

## ⚠️ 重要注意事项

1. **模型类型** - 必须使用图片生成模型（如 `gemini-2.5-flash-image`）
2. **数据格式** - 输出是 `bytes` 类型，不是字符串
3. **字段映射** - 使用 `outputs: image: $.image` 提取图片
4. **保存格式** - 必须设置 `format: "image"`
5. **文件大小** - PNG图片通常500KB-5MB，注意磁盘空间

## 📊 性能考虑

| 项目 | 说明 |
|------|------|
| **生成时间** | 通常2-5秒/张 |
| **文件大小** | PNG: 500KB-5MB, JPG: 100KB-1MB |
| **并发数** | 建议不超过10 |
| **速率限制** | 注意RPM和RPD限制 |

## 🆘 常见问题

**Q: 如何同时生成文本和图片？**  
A: Gemini图片模型返回的 `content` 包含描述，`image` 包含图片。

**Q: 支持多张图片吗？**  
A: 如果API返回多张，会自动处理并使用 `images` 字段。

**Q: 如何修改图片格式？**  
A: 设置 `image_format: "jpg"` 或 `"webp"`。

**Q: 保存失败怎么办？**  
A: 检查日志，保存失败不会中断Pipeline，会继续执行。

## 📁 相关文件

### 核心代码
- `pipeline_executor.py` - 添加了 `_save_images()` 方法
- `api_client/gemini_client.py` - 支持图片响应提取

### 示例配置
- `example_pipeline/gemini_image_generation.yaml` - 完整示例
- `config.example.yaml` - 配置示例

### 文档
- `docs/GEMINI_IMAGE_GENERATION.md` - Gemini图片生成指南
- `docs/IMAGE_SAVE_FEATURE.md` - 图片保存功能文档
- `SAVE_FEATURE_UPDATE.md` - 保存功能总更新

## 🎯 总结

图片保存功能现在：
- ✅ 简洁高效 - 只支持API生成的图片
- ✅ 完全集成 - Gemini客户端自动处理
- ✅ 易于使用 - 简单的YAML配置
- ✅ 功能完整 - 支持批量、多格式、元数据

完美适配 Gemini 图片生成API的工作流程！

---

**版本**: v2.2  
**更新日期**: 2025-01-04  
**专注**: API生成的图片（Gemini inline_data）

