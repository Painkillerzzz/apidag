# Gemini 图片生成功能使用指南

## 🖼️ 功能概述

Gemini API客户端现在完全支持图片生成模型（如 `gemini-2.5-flash-image`），可以自动处理返回的图片数据并保存。

## ✨ 特性

- ✅ 自动提取 `inline_data` 中的图片二进制数据
- ✅ 支持单张或多张图片
- ✅ 同时处理文本和图片响应
- ✅ 自动保存图片到指定路径
- ✅ 支持多种图片格式（PNG、JPG、WebP等）

## 📋 Gemini API 响应结构

```python
response.candidates[0].content.parts = [
    Part(text="这是一张美丽的风景图"),      # 文本部分
    Part(inline_data=InlineData(
        mime_type="image/png",
        data=b'\x89PNG\r\n...'              # 图片二进制数据
    ))
]
```

## 🚀 快速开始

### 1. 配置图片模型

在 `config.yaml` 中添加图片生成模型：

```yaml
models:
  gemini-2.5-flash-image:
    provider: gemini
    type: image
    rpm: 2000
    tpm: 3000000
    rpd: 100000
    api_key: ${GEMINI_API_KEY}
    temperature: 0.7
    max_tokens: 1000
```

### 2. 创建图片生成 Pipeline

```yaml
name: image_generation
output_dir: "outputs/images"

params:
  num_groups: 5

steps:
  - id: generate_image
    model: gemini-2.5-flash-image  # 使用图片模型
    prompt: |
      Create a picture of a serene mountain landscape 
      with a lake and pine trees
    outputs:
      image: $.image        # 图片数据（bytes）
      description: $.content  # 文本描述（如果有）
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
      path: "landscape_{group_id}.png"
```

### 3. 运行

```bash
python run.py example_pipeline/gemini_image_generation.yaml
```

## 📖 完整示例

### 示例 1: 简单图片生成

```yaml
name: simple_image_gen
output_dir: "outputs/simple"

steps:
  - id: gen_pic
    model: gemini-2.5-flash-image
    prompt: "A cute cat playing with a ball of yarn"
    outputs:
      image: $.image
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
      path: "cat_{group_id}.png"
```

### 示例 2: 带提示词生成的完整流程

```yaml
name: complete_workflow
output_dir: "outputs/artwork"
params:
  num_groups: 3
  theme: "科幻城市"

steps:
  # 步骤1：生成提示词
  - id: create_prompt
    model: gemini-2.0-flash-exp
    prompt: |
      为主题"{theme}"生成一个详细的英文图片生成提示词。
      返回JSON: {{"prompt": "英文提示词", "style": "风格"}}
    inputs:
      theme: "{theme}"
    outputs:
      prompt: $.prompt
      style: $.style
    save:
      path: "prompts/prompt_{group_id}.json"
      format: "json"
  
  # 步骤2：生成图片
  - id: generate_image
    model: gemini-2.5-flash-image
    depends_on: [create_prompt]
    prompt: "{prompt}"
    inputs_from:
      prompt: create_prompt.prompt
    outputs:
      image: $.image
      description: $.content
    save:
      format: "image"
      image_field: "image"
      image_format: "png"
      path: "images/{style}_{group_id}.png"
  
  # 步骤3：保存元数据
  - id: save_metadata
    model: gemini-2.0-flash-exp
    depends_on: [create_prompt, generate_image]
    prompt: |
      创建图片元数据JSON，包含：
      - prompt: {prompt}
      - style: {style}
      - description: {description}
      - file: images/{style}_{group_id}.png
    inputs_from:
      prompt: create_prompt.prompt
      style: create_prompt.style
      description: generate_image.description
    save:
      path: "metadata/meta_{group_id}.json"
      format: "json"
```

**输出结构**:
```
outputs/artwork/
├── prompts/
│   ├── prompt_0.json
│   ├── prompt_1.json
│   └── prompt_2.json
├── images/
│   ├── cyberpunk_0.png
│   ├── cyberpunk_1.png
│   └── cyberpunk_2.png
└── metadata/
    ├── meta_0.json
    ├── meta_1.json
    └── meta_2.json
```

## 🔧 API 客户端实现细节

### 自动提取图片数据

`GeminiClient` 会自动遍历响应的所有部分：

```python
# 在 gemini_client.py 中
for part in response.candidates[0].content.parts:
    if part.text is not None:
        content += part.text
    elif hasattr(part, 'inline_data') and part.inline_data is not None:
        images.append(part.inline_data.data)  # 二进制数据

# 返回结果
result = {
    "content": content,
    "image": images[0] if len(images) == 1 else None,
    "images": images if len(images) > 1 else None,
    ...
}
```

### 输出映射

```yaml
outputs:
  image: $.image        # 单张图片时
  images: $.images      # 多张图片时
  description: $.content  # 文本描述
```

## 📊 数据流

```
用户提示词
    ↓
Gemini 图片模型 API
    ↓
response.candidates[0].content.parts
    ├─ part.text → "描述文字"
    └─ part.inline_data.data → b'\x89PNG...'
        ↓
GeminiClient 提取
    ↓
{
  "content": "描述文字",
  "image": b'\x89PNG...',  # bytes
  "tokens": {...}
}
    ↓
Pipeline 保存配置
    ↓
outputs/images/image_0.png
```

## 💡 最佳实践

### 1. 提示词工程

```yaml
# ✅ 详细的描述
prompt: |
  Create a photorealistic image of a sunset over mountains,
  with vibrant orange and purple colors,
  professional photography style,
  high quality, 4k

# ❌ 模糊的描述
prompt: "sunset"
```

### 2. 图片格式选择

```yaml
# PNG - 高质量，支持透明，文件较大
image_format: "png"

# JPG - 适合照片，文件较小
image_format: "jpg"

# WebP - 现代格式，压缩比好
image_format: "webp"
```

### 3. 批量生成

```yaml
params:
  num_groups: 10  # 批量生成10张

# 使用变量避免文件名冲突
save:
  path: "batch/image_{group_id}_{timestamp}.png"
```

### 4. 组织输出

```yaml
output_dir: "outputs/project_name"

steps:
  - id: draft
    save:
      path: "drafts/draft_{group_id}.png"
  
  - id: final
    save:
      path: "final/final_{group_id}.png"
```

## ⚙️ 配置参数

### 模型配置

```yaml
gemini-2.5-flash-image:
  provider: gemini
  type: image          # 标记为图片类型
  temperature: 0.7     # 创造性（0.0-1.0）
  max_tokens: 1000     # 文本描述的最大token数
  api_key: ${GEMINI_API_KEY}
```

### 保存配置

```yaml
save:
  format: "image"              # 必须设置为 "image"
  image_field: "image"         # 图片数据字段（单张）或 "images"（多张）
  image_format: "png"          # 文件扩展名
  path: "images/img_{group_id}.png"  # 保存路径
```

## 🔍 调试和日志

### 查看图片生成日志

```bash
# 实时查看
tail -f logs/runtime.log | grep "image"

# 查看保存日志
tail -f logs/runtime.log | grep "已保存图片"
```

### 示例输出

```
2025-01-04 16:30:45 - INFO - 调用 gemini-2.5-flash-image (尝试 1/3)
2025-01-04 16:30:48 - DEBUG - 保存二进制图片数据
2025-01-04 16:30:48 - INFO - 已保存图片 generate_image (Group 0, Index 0) 到: outputs/images/landscape_0.png (345,678 bytes)
```

### 验证图片

```bash
# 检查文件
ls -lh outputs/images/

# 查看图片信息
file outputs/images/landscape_0.png
# 输出: landscape_0.png: PNG image data, 1024 x 1024, 8-bit/color RGBA

# 在Linux上查看
eog outputs/images/landscape_0.png

# 在Mac上查看
open outputs/images/landscape_0.png
```

## ⚠️ 注意事项

1. **模型名称** - 确保使用正确的图片生成模型（如 `gemini-2.5-flash-image`）
2. **API密钥** - 确保有权限访问图片生成API
3. **磁盘空间** - 图片文件可能较大（通常500KB-5MB）
4. **速率限制** - 注意图片生成的RPM和RPD限制
5. **提示词** - 使用英文提示词通常效果更好

## 🆘 常见问题

**Q: 如何同时保存文本和图片？**  
A: 使用两个保存配置：
```yaml
outputs:
  image: $.image
  description: $.content

# 保存1：图片
save:
  format: "image"
  image_field: "image"
  path: "images/img_{group_id}.png"

# 然后在另一个步骤保存文本
```

**Q: 图片质量如何控制？**  
A: 通过提示词指定：
```yaml
prompt: "high quality, professional photography, 4k resolution, ..."
```

**Q: 支持生成多张图片吗？**  
A: 如果模型返回多张图片，会自动处理：
```yaml
outputs:
  images: $.images  # 注意是复数

save:
  image_field: "images"  # 会自动为每张添加索引
  path: "multi/img_{group_id}_{index}.png"
```

**Q: 如何处理生成失败？**  
A: Pipeline会自动重试，失败会记录但不中断：
```yaml
runtime:
  retry:
    max_attempts: 3    # 最多重试3次
    backoff_seconds: 2  # 退避时间
```

## 📚 更多资源

- [图片保存功能文档](IMAGE_SAVE_FEATURE.md)
- [完整示例配置](../example_pipeline/gemini_image_generation.yaml)
- [Gemini API文档](https://ai.google.dev/docs)

---

**提示**: 图片生成API通常比文本生成慢，建议合理设置 `num_groups` 和并发数。

