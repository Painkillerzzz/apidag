# 图片保存功能使用指南

## 🖼️ 功能概述

Pipeline现在支持自动保存AI生成的图片，支持多种图片来源格式。

## ✨ 支持的图片来源

| 来源类型 | 格式 | 说明 |
|---------|------|------|
| **URL** | `http://...` 或 `https://...` | 自动从网络下载图片 |
| **Base64** | `data:image/png;base64,...` | 解码Data URL格式的图片 |
| **Base64纯文本** | `iVBORw0KGgo...` | 解码纯base64字符串 |
| **本地路径** | `/path/to/image.png` | 复制本地图片文件 |
| **二进制数据** | `bytes` | 直接保存二进制数据 |

## 🚀 快速开始

### 基本配置

```yaml
steps:
  - id: generate_image
    model: your-image-model
    prompt: "生成图片..."
    outputs:
      image_url: $.image_url  # 或 image_data, image_base64等
    save:
      format: "image"              # 指定为图片格式
      image_field: "image_url"     # 图片数据所在字段
      image_format: "png"          # 图片文件格式
      path: "images/img_{group_id}.png"
```

## 📋 配置参数详解

### 1. `format: "image"`

**必需**: 是  
**说明**: 指定保存格式为图片，触发图片保存逻辑

```yaml
save:
  format: "image"  # 必须设置为 "image"
```

### 2. `image_field`

**类型**: `string`  
**默认值**: `"image"`  
**说明**: 指定包含图片数据的字段名

```yaml
save:
  image_field: "image_url"      # 如果输出是 {"image_url": "..."}
  # 或
  image_field: "image_data"     # 如果输出是 {"image_data": "..."}
  # 或
  image_field: "base64_image"   # 如果输出是 {"base64_image": "..."}
```

### 3. `image_format`

**类型**: `string`  
**默认值**: `"png"`  
**常用值**: `png`, `jpg`, `jpeg`, `webp`, `gif`  
**说明**: 保存的图片文件扩展名

```yaml
save:
  image_format: "png"   # 高质量，支持透明
  # 或
  image_format: "jpg"   # 较小文件，不支持透明
  # 或
  image_format: "webp"  # 现代格式，高压缩比
```

### 4. `path`

**类型**: `string`  
**默认值**: `{step_id}/{step_id}_{group_id}.{image_format}`  
**说明**: 图片保存路径，支持变量：

- `{step_id}` - 步骤ID
- `{group_id}` - 批次ID
- `{index}` - 图片索引（多图时）
- `{timestamp}` - 时间戳

```yaml
# 单张图片
path: "images/image_{group_id}.png"

# 多张图片（自动添加索引）
path: "images/image_{group_id}_{index}.png"

# 使用时间戳
path: "images/image_{timestamp}.png"

# 复杂路径
path: "gallery/{step_id}/img_{group_id}_{timestamp}.png"
```

## 📚 完整示例

### 示例 1: 从URL下载图片

```yaml
steps:
  - id: generate_dalle
    model: gpt-4
    prompt: "生成一幅画：{description}"
    outputs:
      image_url: $.data[0].url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "dalle/image_{group_id}.png"
```

**假设API返回**:
```json
{
  "data": [
    {
      "url": "https://api.openai.com/v1/images/abc123.png"
    }
  ]
}
```

**保存结果**:
```
outputs/dalle/image_0.png
outputs/dalle/image_1.png
```

### 示例 2: 保存Base64图片

```yaml
steps:
  - id: generate_sd
    model: stable-diffusion
    prompt: "生成图片"
    outputs:
      image_base64: $.images[0]
    save:
      format: "image"
      image_field: "image_base64"
      image_format: "png"
      path: "sd/generated_{group_id}.png"
```

**假设API返回**:
```json
{
  "images": [
    "data:image/png;base64,iVBORw0KGgoAAAANSUhEUgAA..."
  ]
}
```

### 示例 3: 并行生成多张图片

```yaml
steps:
  - id: generate_variants
    model: image-model
    parallel_for: "prompts.list[*]"  # 假设有多个提示词
    prompt: "生成图片：{item}"
    outputs:
      image_url: $.url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "variants/variant_{group_id}_{index}.png"
```

**输出**:
```
outputs/variants/variant_0_0.png
outputs/variants/variant_0_1.png
outputs/variants/variant_0_2.png
```

### 示例 4: 完整的图片生成流程

```yaml
name: image_generation_pipeline
output_dir: "outputs/artwork"

params:
  num_groups: 5
  theme: "自然风景"

steps:
  # 步骤1：生成提示词
  - id: create_prompt
    model: gemini-2.0-flash-exp
    prompt: |
      为主题"{theme}"生成一个详细的图片生成提示词。
      返回JSON: {{"prompt": "英文提示词", "style": "艺术风格"}}
    inputs:
      theme: "{theme}"
    outputs:
      prompt: $.prompt
      style: $.style
    save:
      path: "prompts/prompt_{group_id}.json"
      format: "json"
  
  # 步骤2：生成主图
  - id: generate_main_image
    model: image-generation-api
    depends_on: [create_prompt]
    prompt: "{prompt}"
    inputs_from:
      prompt: create_prompt.prompt
    outputs:
      image_url: $.url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "main/image_{group_id}_{timestamp}.png"
  
  # 步骤3：生成缩略图
  - id: generate_thumbnail
    model: image-generation-api
    depends_on: [create_prompt]
    prompt: "{prompt}, thumbnail, 512x512"
    inputs_from:
      prompt: create_prompt.prompt
    outputs:
      image_url: $.url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "jpg"
      path: "thumbnails/thumb_{group_id}.jpg"
  
  # 步骤4：保存元数据
  - id: save_metadata
    model: gemini-2.0-flash-exp
    depends_on: [create_prompt, generate_main_image]
    prompt: |
      创建图片元数据JSON：
      {{
        "prompt": "{prompt}",
        "style": "{style}",
        "timestamp": "当前时间",
        "files": {{
          "main": "main/image_{group_id}.png",
          "thumbnail": "thumbnails/thumb_{group_id}.jpg"
        }}
      }}
    inputs_from:
      prompt: create_prompt.prompt
      style: create_prompt.style
    save:
      path: "metadata/meta_{group_id}.json"
      format: "json"
```

**输出结构**:
```
outputs/artwork/
├── prompts/
│   ├── prompt_0.json
│   └── prompt_1.json
├── main/
│   ├── image_0_20250104_153045.png
│   └── image_1_20250104_153046.png
├── thumbnails/
│   ├── thumb_0.jpg
│   └── thumb_1.jpg
└── metadata/
    ├── meta_0.json
    └── meta_1.json
```

## 🎯 不同API的配置示例

### OpenAI DALL-E

```yaml
steps:
  - id: dalle
    model: dall-e-3
    prompt: "A beautiful sunset over mountains"
    outputs:
      image_url: $.data[0].url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "dalle/img_{group_id}.png"
```

### Stable Diffusion (返回Base64)

```yaml
steps:
  - id: sd
    model: stable-diffusion
    prompt: "masterpiece, best quality, landscape"
    outputs:
      image_base64: $.images[0]
    save:
      format: "image"
      image_field: "image_base64"
      image_format: "png"
      path: "sd/img_{group_id}.png"
```

### Midjourney (通过Bot获取URL)

```yaml
steps:
  - id: midjourney
    model: midjourney-bot
    prompt: "/imagine beautiful landscape --ar 16:9"
    outputs:
      image_url: $.image_url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "mj/img_{group_id}.png"
```

## 🔍 数据格式识别

系统会自动识别图片数据格式：

```python
# 1. HTTP/HTTPS URL
"https://example.com/image.png"
→ 自动下载

# 2. Data URL (base64)
"data:image/png;base64,iVBORw0KGgo..."
→ 自动解码

# 3. 纯Base64
"iVBORw0KGgoAAAANSUhEUgAA..."
→ 自动解码（需要较长且包含逗号）

# 4. 本地路径
"/tmp/generated_image.png"
→ 复制文件

# 5. 二进制数据 (bytes)
b'\x89PNG\r\n...'
→ 直接保存
```

## ⚙️ 高级功能

### 1. 批量下载多张图片

```yaml
steps:
  - id: generate_gallery
    model: image-model
    prompt: "生成10张变体"
    outputs:
      images: $.images  # 假设返回数组
    # 如果返回的是数组，需要在并行步骤中处理
    # 或者在代码中遍历
```

### 2. 同时保存图片和元数据

```yaml
steps:
  - id: generate_with_meta
    model: image-model
    prompt: "生成图片"
    outputs:
      image_url: $.url
      metadata: $.metadata
    # 保存1：图片
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "images/img_{group_id}.png"
  
  # 额外步骤保存元数据
  - id: save_meta
    model: gpt-4
    depends_on: [generate_with_meta]
    # ... 提取并保存元数据
    save:
      format: "json"
      path: "metadata/meta_{group_id}.json"
```

### 3. 错误处理

如果图片下载失败，系统会：
- 记录错误日志
- 继续执行其他任务
- 不会中断整个Pipeline

```
2025-01-04 15:30:45 - ERROR - 保存图片失败 (Index 0): 下载图片失败: HTTP 404
```

## 💡 最佳实践

### 1. 选择合适的图片格式

```yaml
# PNG - 高质量，支持透明，文件较大
image_format: "png"

# JPG - 适合照片，不支持透明，文件较小
image_format: "jpg"

# WebP - 现代格式，压缩比高，兼容性略低
image_format: "webp"
```

### 2. 组织目录结构

```yaml
# 推荐：按用途分目录
output_dir: "outputs/gallery"
path: "originals/img_{group_id}.png"      # 原图
path: "thumbnails/thumb_{group_id}.jpg"   # 缩略图
path: "watermarked/wm_{group_id}.png"     # 水印版
```

### 3. 使用时间戳避免覆盖

```yaml
path: "images/img_{timestamp}.png"
# 结果：img_20250104_153045.png
```

### 4. 命名规范

```yaml
# ✅ 清晰的命名
path: "portraits/portrait_{group_id}_{style}.png"

# ❌ 模糊的命名
path: "output_{group_id}.png"
```

## ⚠️ 注意事项

1. **网络超时**: URL下载超时设置为60秒
2. **文件大小**: 注意磁盘空间，特别是批量生成时
3. **图片格式**: 确保`image_format`与实际数据匹配
4. **Base64长度**: 纯base64识别需要较长字符串（>100字符）
5. **并发下载**: 多个URL会并发下载，注意网络带宽

## 🔧 调试

### 查看日志

```bash
tail -f logs/runtime.log | grep "已保存图片"
```

输出示例：
```
2025-01-04 15:30:45 - INFO - 已保存图片 generate_image (Group 0, Index 0) 到: outputs/images/img_0.png (245,678 bytes)
```

### 验证图片

```bash
# 检查图片文件
ls -lh outputs/images/

# 查看图片信息
file outputs/images/img_0.png

# 使用工具查看
# Linux: eog, feh, display
# Mac: open
# Windows: start
```

## 📊 性能考虑

### URL下载速度

- 并发数量：根据网络带宽调整`num_groups`
- 超时设置：默认60秒，可在代码中调整
- 重试机制：下载失败会记录但不重试

### 文件大小估算

| 分辨率 | PNG | JPG | WebP |
|--------|-----|-----|------|
| 512x512 | ~500KB | ~100KB | ~80KB |
| 1024x1024 | ~2MB | ~400KB | ~300KB |
| 2048x2048 | ~8MB | ~1.5MB | ~1MB |

## 🆘 常见问题

**Q: 如何保存多张图片？**  
A: 在并行步骤中使用，系统会自动为每张图片添加索引。

**Q: 支持GIF动图吗？**  
A: 支持，设置 `image_format: "gif"`。

**Q: Base64数据太长怎么办？**  
A: Base64会自动解码，不影响性能。只是日志中会截断显示。

**Q: 如何同时保存原图和缩略图？**  
A: 创建两个步骤，分别保存不同尺寸。

**Q: 下载失败会怎样？**  
A: 记录错误但继续执行，不会中断Pipeline。

---

更多信息请参考：
- [保存功能总览](SAVE_FEATURE.md)
- [图片生成示例](../example_pipeline/image_generation_with_save.yaml)
- [Pipeline配置文档](../README.md)

