# 🖼️ 图片保存功能更新

## 📋 新增功能

Pipeline 现在支持自动保存 AI 生成的图片！

## ✨ 功能特性

- ✅ **URL 下载** - 从 HTTP/HTTPS 链接自动下载图片
- ✅ **Base64 解码** - 自动解码 Data URL 和纯 base64 字符串
- ✅ **本地复制** - 复制本地文件到输出目录
- ✅ **多格式支持** - PNG、JPG、WebP、GIF 等
- ✅ **批量保存** - 支持并行生成多张图片
- ✅ **自动命名** - 支持变量替换和索引

## 🚀 快速开始

### 1. 基本配置

```yaml
steps:
  - id: generate_image
    model: your-image-model
    prompt: "生成一幅画"
    outputs:
      image_url: $.image_url
    save:
      format: "image"              # 指定为图片格式
      image_field: "image_url"     # 图片数据字段
      image_format: "png"          # 文件格式
      path: "images/img_{group_id}.png"
```

### 2. 支持的数据格式

```python
# ✅ URL (自动下载)
"https://example.com/generated_image.png"

# ✅ Base64 Data URL (自动解码)
"data:image/png;base64,iVBORw0KGgo..."

# ✅ 纯 Base64 (自动解码)
"iVBORw0KGgoAAAANSUhEUgAA..."

# ✅ 本地路径 (自动复制)
"/path/to/image.png"

# ✅ 二进制数据 (直接保存)
b'\x89PNG\r\n...'
```

## 📖 实际示例

### 示例 1: DALL-E 图片保存

```yaml
name: dalle_pipeline
output_dir: "outputs/dalle_images"

steps:
  - id: generate_dalle
    model: dall-e-3
    prompt: "A serene lake at sunset, oil painting style"
    outputs:
      image_url: $.data[0].url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "sunset_{group_id}_{timestamp}.png"
```

**运行后：**
```
outputs/dalle_images/
└── sunset_0_20250104_153045.png
```

### 示例 2: Stable Diffusion (Base64)

```yaml
steps:
  - id: generate_sd
    model: stable-diffusion-xl
    prompt: "cyberpunk city, neon lights, high quality"
    outputs:
      image_data: $.images[0]  # Base64 字符串
    save:
      format: "image"
      image_field: "image_data"
      image_format: "png"
      path: "cyberpunk/city_{group_id}.png"
```

### 示例 3: 批量生成多张图片

```yaml
name: batch_image_generation
output_dir: "outputs/gallery"
params:
  num_groups: 10  # 生成 10 张图片

steps:
  - id: generate_landscape
    model: midjourney
    prompt: "beautiful landscape, different season --ar 16:9"
    outputs:
      image_url: $.url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "jpg"
      path: "landscapes/landscape_{group_id}.jpg"
```

**运行后：**
```
outputs/gallery/landscapes/
├── landscape_0.jpg
├── landscape_1.jpg
├── ...
└── landscape_9.jpg
```

### 示例 4: 完整工作流（提示词 + 图片）

```yaml
name: complete_image_workflow
output_dir: "outputs/artwork"

steps:
  # 步骤 1: 生成提示词
  - id: create_prompt
    model: gemini-2.0-flash-exp
    prompt: |
      生成一个艺术图片的详细提示词
      JSON: {{"prompt": "...", "style": "..."}}
    outputs:
      prompt: $.prompt
      style: $.style
    save:
      path: "prompts/prompt_{group_id}.json"
      format: "json"
  
  # 步骤 2: 生成图片
  - id: generate_art
    model: dalle-3
    depends_on: [create_prompt]
    prompt: "{prompt}"
    inputs_from:
      prompt: create_prompt.prompt
    outputs:
      image_url: $.data[0].url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "art/artwork_{group_id}.png"
  
  # 步骤 3: 生成缩略图
  - id: create_thumbnail
    model: dalle-3
    depends_on: [create_prompt]
    prompt: "{prompt}, thumbnail, 512x512"
    inputs_from:
      prompt: create_prompt.prompt
    outputs:
      image_url: $.data[0].url
    save:
      format: "image"
      image_field: "image_url"
      image_format: "jpg"
      path: "thumbnails/thumb_{group_id}.jpg"
```

**输出结构：**
```
outputs/artwork/
├── prompts/
│   └── prompt_0.json
├── art/
│   └── artwork_0.png
└── thumbnails/
    └── thumb_0.jpg
```

## ⚙️ 配置参数

### `format: "image"`
必须设置为 `"image"` 来启用图片保存

### `image_field`
指定包含图片数据的字段名
- 默认值: `"image"`
- 示例: `"image_url"`, `"image_data"`, `"base64_image"`

### `image_format`
图片文件扩展名
- 默认值: `"png"`
- 常用值: `"png"`, `"jpg"`, `"jpeg"`, `"webp"`, `"gif"`

### `path`
保存路径，支持变量：
- `{step_id}` - 步骤ID
- `{group_id}` - 批次ID
- `{index}` - 图片索引（多图时）
- `{timestamp}` - 时间戳

## 🎯 不同AI服务的配置

### OpenAI DALL-E
```yaml
outputs:
  image_url: $.data[0].url
save:
  format: "image"
  image_field: "image_url"
```

### Stable Diffusion
```yaml
outputs:
  image_base64: $.images[0]
save:
  format: "image"
  image_field: "image_base64"
```

### Midjourney
```yaml
outputs:
  image_url: $.image_url
save:
  format: "image"
  image_field: "image_url"
```

## 💡 最佳实践

### 1. 选择合适的格式
```yaml
# PNG - 高质量，支持透明
image_format: "png"

# JPG - 文件更小，适合照片
image_format: "jpg"

# WebP - 现代格式，压缩比好
image_format: "webp"
```

### 2. 使用时间戳避免覆盖
```yaml
path: "images/img_{timestamp}.png"
```

### 3. 组织目录结构
```yaml
path: "originals/img_{group_id}.png"     # 原图
path: "thumbnails/thumb_{group_id}.jpg"  # 缩略图
```

### 4. 批量下载考虑网络
```yaml
params:
  num_groups: 100  # 批量生成时注意网络带宽
```

## 🔍 日志查看

```bash
# 查看保存日志
tail -f logs/runtime.log | grep "已保存图片"

# 示例输出
2025-01-04 15:30:45 - INFO - 已保存图片 generate_image (Group 0, Index 0) 到: outputs/images/img_0.png (245,678 bytes)
```

## ⚠️ 注意事项

1. **网络超时** - URL 下载超时 60 秒
2. **文件大小** - 注意磁盘空间，特别是高分辨率图片
3. **并发下载** - 多图片并发下载，注意带宽
4. **格式匹配** - 确保 `image_format` 与实际格式匹配

## 📚 更多资源

- **详细文档**: [docs/IMAGE_SAVE_FEATURE.md](docs/IMAGE_SAVE_FEATURE.md)
- **示例配置**: [example_pipeline/image_generation_with_save.yaml](example_pipeline/image_generation_with_save.yaml)
- **文本保存**: [SAVE_FEATURE_UPDATE.md](SAVE_FEATURE_UPDATE.md)

## 🧪 快速测试

```bash
# 1. 查看示例配置
cat example_pipeline/image_generation_with_save.yaml

# 2. 设置 API 密钥
export GEMINI_API_KEY="your-key"

# 3. （如果有真实图片生成API）
# 修改配置使用真实API端点

# 4. 运行（注意：示例使用模拟数据）
# python run.py example_pipeline/image_generation_with_save.yaml
```

---

**版本**: v2.2  
**更新日期**: 2025-01-04  
**新增功能**: 图片保存支持

