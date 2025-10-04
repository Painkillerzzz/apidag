# 图片输入功能更新

## 📝 更新概述

API DAG 现在支持将图片作为输入传递给 API 调用，实现图片分析、视觉理解、图文结合等强大功能。

## ✨ 新功能

### 1. API 客户端支持图片输入

#### 基类更新
- `BaseAPIClient.call()` 方法新增 `image` 参数
- 图片数据格式：`{"data": bytes, "mime_type": str}`

#### Gemini 客户端
```python
# 使用 types.Part.from_bytes 处理图片
image_part = types.Part.from_bytes(
    data=image_data,
    mime_type="image/png"
)
text_part = types.Part.from_text(text=prompt)
contents = [image_part, text_part]  # 图片在前，文本在后
```

#### OpenAI 客户端
```python
# 使用 base64 编码传递图片
message_content = [
    {"type": "text", "text": prompt},
    {
        "type": "image_url",
        "image_url": {"url": f"data:{mime_type};base64,{base64_image}"}
    }
]
```

### 2. Pipeline 支持图片输入

#### 方式一：从文件读取
```yaml
steps:
  - id: analyze_image
    model: gemini-2.5-pro
    image_path: "path/to/image.png"  # 从文件路径读取
    prompt: "请描述这张图片"
```

#### 方式二：从其他步骤获取
```yaml
steps:
  - id: generate_image
    model: gemini-2.5-flash-image
    prompt: "创建一张图片"
    outputs:
      image: $.image
  
  - id: analyze_generated
    model: gemini-2.5-pro
    image_input: "image"  # 从 inputs 中获取图片
    inputs_from:
      image: generate_image.image
    prompt: "分析这张图片"
```

### 3. 智能图片处理

#### 自动 MIME 类型检测
- 通过文件头识别：PNG、JPEG、GIF、WebP
- 通过文件扩展名推断
- 默认使用 `image/png`

#### 支持的格式
- **PNG**: `.png` → `image/png`
- **JPEG**: `.jpg`, `.jpeg` → `image/jpeg`
- **GIF**: `.gif` → `image/gif`
- **WebP**: `.webp` → `image/webp`

## 🔧 修改的文件

### 核心文件

1. **`api_client/base.py`**
   - 更新 `call()` 方法签名，添加 `image` 参数

2. **`api_client/gemini_client.py`**
   - 实现图片输入处理
   - 使用 `types.Part.from_bytes()` 构建多部分内容

3. **`api_client/openai_client.py`**
   - 实现 Vision API 支持
   - 使用 base64 编码传递图片

4. **`pipeline_executor.py`**
   - 新增 `_prepare_image_input()` 方法
   - 新增 `_detect_image_mime_type()` 方法
   - 新增 `_get_mime_type_from_path()` 方法
   - 更新 `_execute_step()` 和 `_execute_parallel_item()` 支持图片传递

### 文档和示例

5. **`docs/IMAGE_INPUT_FEATURE.md`** (新建)
   - 完整的图片输入功能文档
   - 使用示例和最佳实践

6. **`example_pipeline/image_analysis.yaml`** (新建)
   - 图片分析 Pipeline 示例
   - 展示多种图片输入方式

## 📊 使用场景

### 1. 图片描述生成
```yaml
- id: describe
  model: gemini-2.5-pro
  image_path: "photos/vacation.jpg"
  prompt: "描述这张照片的内容、氛围和细节"
```

### 2. 图片生成 + 分析链
```yaml
# 生成 → 分析 → 改进
- id: generate
  model: gemini-2.5-flash-image
  prompt: "创建一幅山水画"

- id: analyze
  model: gemini-2.5-pro
  image_input: "image"
  inputs_from: {image: generate.image}
  prompt: "分析这幅画的构图和意境"

- id: improve
  model: gemini-2.5-flash-image
  prompt: "根据分析改进这幅画：{analysis}"
```

### 3. 批量图片处理
```yaml
params:
  images: ["img1.jpg", "img2.jpg", "img3.jpg"]

steps:
  - id: batch_process
    image_path: "dataset/{image_name}"
    inputs: {image_name: "{images[{group_id}]}"}
```

### 4. OCR 文字提取
```yaml
- id: extract_text
  model: gemini-2.5-pro
  image_path: "documents/invoice.png"
  prompt: "提取这张发票中的所有文字信息，以 JSON 格式输出"
```

### 5. 图片问答
```yaml
- id: visual_qa
  model: gemini-2.5-pro
  image_path: "photos/scene.jpg"
  prompt: |
    请回答以下问题：
    1. 这张照片拍摄于什么时间（早晨/中午/傍晚）？
    2. 场景中有多少人？
    3. 天气如何？
```

## 🎯 技术亮点

### 1. 多种输入方式
- 文件路径（支持变量替换）
- 其他步骤的输出
- 自动格式转换

### 2. 智能处理
- 自动 MIME 类型检测
- bytes 数据自动包装
- 文件读取错误处理

### 3. 跨平台支持
- Gemini: 原生 `types.Part` 支持
- OpenAI: base64 编码兼容

### 4. 完善的日志
```
INFO: Group 0 - 执行步骤: analyze_image
DEBUG: 携带图片输入: image/png, 245678 bytes
INFO: gemini-2.5-pro 调用成功
```

## 📋 配置参数说明

### Step 级别配置

| 参数 | 类型 | 说明 | 示例 |
|------|------|------|------|
| `image_path` | string | 图片文件路径（支持变量） | `"photos/{name}.jpg"` |
| `image_input` | string | 从 inputs 中获取图片的字段名 | `"generated_image"` |

### 图片数据格式

```python
{
    "data": bytes,           # 图片二进制数据
    "mime_type": str        # MIME 类型
}
```

## ⚠️ 注意事项

1. **文件大小限制**
   - Gemini: 最大 20MB
   - OpenAI: 最大 20MB（编码前）

2. **Token 消耗**
   - 图片会消耗额外的 token
   - 图片越大，消耗越多

3. **模型支持**
   - 确保使用支持视觉的模型
   - Gemini: `gemini-2.5-pro`, `gemini-2.0-flash` 等
   - OpenAI: `gpt-4-vision-preview`, `gpt-4o` 等

4. **路径处理**
   - 使用绝对路径或相对于工作目录的路径
   - 支持路径中的变量替换

## 🚀 快速开始

### 1. 基础使用

```yaml
name: quick_start
output_dir: "outputs"

steps:
  - id: analyze
    model: gemini-2.5-pro
    image_path: "my_image.png"
    prompt: "这张图片里有什么？"
    outputs:
      description: $.content
```

### 2. 运行

```bash
python main.py --pipeline example_pipeline/image_analysis.yaml --config config.yaml
```

### 3. 查看结果

输出保存在 `outputs/` 目录中。

## 📚 相关文档

- [完整功能文档](docs/IMAGE_INPUT_FEATURE.md)
- [示例 Pipeline](example_pipeline/image_analysis.yaml)
- [API 客户端文档](api_client/README.md)
- [保存功能文档](docs/SAVE_FEATURE.md)

## 🎉 总结

图片输入功能为 API DAG 带来了强大的多模态能力，支持：

✅ 灵活的图片输入方式  
✅ 自动格式检测和转换  
✅ 完善的错误处理  
✅ 跨平台 API 支持  
✅ 丰富的使用场景  

现在您可以构建更复杂、更智能的 AI Pipeline，充分利用视觉理解能力！
