# 图片输入功能文档

## 概述

API DAG 现在支持将图片作为输入传递给 API 调用。这使得您可以构建图片分析、图片理解、视觉问答等功能的 Pipeline。

## 支持的模型

### Gemini
- `gemini-2.5-pro`（支持视觉理解）
- `gemini-2.0-flash`（支持视觉理解）
- 其他支持多模态输入的 Gemini 模型

### OpenAI
- `gpt-4-vision-preview`
- `gpt-4o`
- 其他支持 Vision 的 GPT-4 模型

## 使用方法

### 方法 1：从文件路径读取图片

在 step 配置中使用 `image_path` 字段：

```yaml
steps:
  - id: analyze_image
    model: gemini-2.5-pro
    image_path: "path/to/image.png"  # 图片文件路径
    prompt: "请描述这张图片的内容"
```

**支持的图片格式：**
- PNG (`.png`)
- JPEG (`.jpg`, `.jpeg`)
- GIF (`.gif`)
- WebP (`.webp`)

**路径变量替换：**

`image_path` 支持变量替换，可以动态指定路径：

```yaml
steps:
  - id: analyze_image
    model: gemini-2.5-pro
    image_path: "images/{image_name}.png"  # 使用变量
    inputs:
      image_name: "sample"
    prompt: "请描述这张图片的内容"
```

### 方法 2：从其他步骤的输出获取图片

使用 `image_input` 字段指定要使用的图片字段：

```yaml
steps:
  # 步骤1：生成图片
  - id: generate_image
    model: gemini-2.5-flash-image
    prompt: "创建一张未来城市的图片"
    outputs:
      generated_image: $.image

  # 步骤2：分析生成的图片
  - id: analyze_generated
    model: gemini-2.5-pro
    depends_on: [generate_image]
    image_input: "generated_image"  # 指定图片字段名
    prompt: "请分析这张图片的内容"
    inputs_from:
      generated_image: generate_image.generated_image
```

## 图片数据格式

### 内部格式

在 Pipeline 内部，图片数据以字典格式传递：

```python
{
    "data": bytes,        # 图片的二进制数据
    "mime_type": str      # MIME 类型，如 "image/png"
}
```

### 自动转换

Pipeline 会自动处理以下格式：

1. **纯 bytes 数据**：自动检测 MIME 类型
2. **标准格式字典**：直接使用
3. **文件路径**：自动读取并转换

## API 客户端实现

### Gemini 客户端

```python
# Gemini 使用 types.Part.from_bytes
image_part = types.Part.from_bytes(
    data=image_data,
    mime_type="image/png"
)
text_part = types.Part.from_text(text=prompt)

# 图片在前，文本在后
contents = [image_part, text_part]
```

### OpenAI 客户端

```python
# OpenAI 使用 base64 编码
message_content = [
    {"type": "text", "text": prompt},
    {
        "type": "image_url",
        "image_url": {
            "url": f"data:image/png;base64,{base64_image}"
        }
    }
]
```

## 完整示例

### 示例 1：图片描述生成

```yaml
name: image_description
output_dir: "outputs/descriptions"

steps:
  - id: describe_image
    model: gemini-2.5-pro
    image_path: "photos/vacation.jpg"
    prompt: |
      请用生动的语言描述这张照片：
      1. 场景和环境
      2. 人物和动作（如果有）
      3. 色彩和光线
      4. 整体氛围
    outputs:
      description: $.content
    save:
      enabled: true
      path: "description_{timestamp}.txt"
      format: "txt"
```

### 示例 2：图片生成与分析链

```yaml
name: generate_and_analyze
output_dir: "outputs/gen_analyze"

steps:
  # 生成图片
  - id: generate
    model: gemini-2.5-flash-image
    prompt: "创建一幅宁静的山水画，水墨风格"
    outputs:
      image: $.image
    save:
      enabled: true
      path: "generated/image_{group_id}.png"
      format: "image"
      image_field: "image"

  # 分析图片
  - id: analyze
    model: gemini-2.5-pro
    depends_on: [generate]
    image_input: "image"
    prompt: "从艺术角度分析这幅画的构图、技法和意境"
    inputs_from:
      image: generate.image
    outputs:
      analysis: $.content
    save:
      enabled: true
      path: "analysis/analysis_{group_id}.md"
      format: "markdown"

  # 基于分析改进
  - id: improve
    model: gemini-2.5-flash-image
    depends_on: [analyze]
    prompt: |
      根据以下分析意见，创建一幅改进版的山水画：
      
      {analysis}
      
      请在保持水墨风格的同时，改善构图和意境。
    inputs_from:
      analysis: analyze.analysis
    outputs:
      improved_image: $.image
    save:
      enabled: true
      path: "improved/image_{group_id}.png"
      format: "image"
      image_field: "improved_image"
```

### 示例 3：批量图片分析

```yaml
name: batch_image_analysis
output_dir: "outputs/batch_analysis"

params:
  num_groups: 3
  images: ["image1.jpg", "image2.jpg", "image3.jpg"]

steps:
  - id: analyze_batch
    model: gemini-2.5-pro
    image_path: "dataset/{image_name}"
    prompt: |
      请识别这张图片中的对象，并提供：
      1. 主要对象列表
      2. 对象的位置关系
      3. 场景类型
      4. 建议的标签
      
      以 JSON 格式输出。
    inputs:
      image_name: "{images[{group_id}]}"
    outputs:
      analysis: $.content
    save:
      enabled: true
      path: "analysis/image_{group_id}.json"
      format: "json"
```

## 性能和限制

### 图片大小限制

- **Gemini**: 最大 20MB
- **OpenAI**: 最大 20MB（base64 编码后）

建议在上传前调整图片大小以提高性能。

### MIME 类型检测

系统会自动检测图片的 MIME 类型：

1. **通过文件头**：分析二进制数据的前几个字节
2. **通过文件扩展名**：基于文件路径
3. **默认值**：如果无法确定，使用 `image/png`

### Token 消耗

图片输入会消耗额外的 token：
- 图片大小越大，token 消耗越多
- 不同模型的计算方式可能不同
- 建议查看各 API 提供商的文档

## 错误处理

### 常见错误

1. **文件不存在**
   ```
   错误：读取图片文件失败 path/to/image.png: [Errno 2] No such file or directory
   解决：检查文件路径是否正确
   ```

2. **不支持的格式**
   ```
   警告：无法识别的图片数据格式
   解决：确保使用支持的图片格式（PNG、JPEG、GIF、WebP）
   ```

3. **图片数据为空**
   ```
   警告：不支持的图片数据类型: <class 'NoneType'>
   解决：确保前置步骤正确生成了图片数据
   ```

## 调试

启用调试日志查看图片输入详情：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

调试输出示例：
```
DEBUG: 携带图片输入: image/png, 245678 bytes
```

## 最佳实践

1. **图片预处理**：在传入 API 前调整图片大小和质量
2. **错误处理**：使用 `try-catch` 处理文件读取错误
3. **路径管理**：使用相对路径或环境变量管理图片路径
4. **批量处理**：使用 `parallel_for` 并行处理多张图片
5. **成本控制**：注意图片大小对 token 消耗的影响

## 完整工作流示例

```yaml
name: image_workflow
description: 完整的图片处理工作流
output_dir: "outputs/workflow"

params:
  num_groups: 1

steps:
  # 1. 分析原始图片
  - id: analyze_original
    model: gemini-2.5-pro
    image_path: "input/original.jpg"
    prompt: "分析这张图片，找出可以改进的地方"
    outputs:
      suggestions: $.content

  # 2. 根据分析生成改进版图片
  - id: generate_improved
    model: gemini-2.5-flash-image
    depends_on: [analyze_original]
    prompt: |
      创建一张改进版的图片：
      
      改进建议：
      {suggestions}
    inputs_from:
      suggestions: analyze_original.suggestions
    outputs:
      improved: $.image

  # 3. 对比分析
  - id: compare
    model: gemini-2.5-pro
    depends_on: [generate_improved]
    image_input: "improved"
    prompt: |
      比较改进后的图片与原始建议：
      
      原始建议：
      {suggestions}
      
      请评价改进效果。
    inputs_from:
      improved: generate_improved.improved
      suggestions: analyze_original.suggestions
    outputs:
      comparison: $.content
    save:
      enabled: true
      path: "comparison_{timestamp}.md"
      format: "markdown"
```

## 更多资源

- [Pipeline 配置指南](./PIPELINE_CONFIG.md)
- [保存功能文档](./SAVE_FEATURE.md)
- [API 客户端文档](../api_client/README.md)
