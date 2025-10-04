# 🎉 新功能：Pipeline 自动保存

## 📋 更新内容

为 Pipeline 执行器添加了强大的自动保存功能，支持将步骤输出自动保存到文件。

## ✨ 主要特性

- ✅ **多格式支持** - JSON、TXT、Markdown、**图片** 四种格式
- ✅ **图片保存** 🖼️ **新功能** - 支持URL下载、Base64解码、多种图片格式
- ✅ **灵活路径配置** - 支持变量替换（step_id、group_id、timestamp、index）
- ✅ **字段选择** - 可以只保存指定字段
- ✅ **自动目录创建** - 无需手动创建输出目录
- ✅ **批量保存** - 支持批量生成并自动归档
- ✅ **错误容错** - 保存失败不影响 Pipeline 执行

## 🚀 快速开始

### 1. 基本使用

在 Pipeline YAML 中添加 `save` 配置：

```yaml
name: my_pipeline
output_dir: "outputs/articles"  # 全局输出目录（可选）

steps:
  - id: generate_article
    model: gemini-2.0-flash-exp
    prompt: "写一篇文章"
    outputs:
      content: $.content
    # 添加保存配置
    save:
      path: "article_{group_id}.md"
      format: "markdown"
      fields: ["content"]
```

### 2. 运行示例

```bash
# 查看示例配置
cat example_pipeline/simple_text_generation_with_save.yaml

# 运行演示（需要设置 GEMINI_API_KEY）
python example_save_usage.py
```

### 3. 查看输出

```bash
# 查看生成的文件
ls -la outputs/articles/

# 查看具体内容
cat outputs/articles/article_0.md
```

## 📚 配置说明

### 全局配置

```yaml
output_dir: "outputs/my_results"  # 所有文件保存的基础目录
```

### 步骤级配置

```yaml
save:
  enabled: true                         # 是否启用（默认 true）
  path: "results/output_{group_id}.md"  # 文件路径
  format: "markdown"                    # 格式：json/txt/markdown
  fields: ["content", "title"]          # 要保存的字段（可选）
```

### 路径变量

- `{step_id}` - 步骤 ID
- `{group_id}` - 批次 ID（0, 1, 2...）
- `{timestamp}` - 时间戳（YYYYMMDD_HHMMSS）

### 支持的格式

| 格式 | 用途 | 示例 |
|------|------|------|
| `json` | 结构化数据 | `{"title": "...", "content": "..."}` |
| `txt` | 纯文本 | 字段分节显示 |
| `markdown` | 文档/报告 | 自动添加标题和格式 |
| `image` 🆕 | 图片文件 | PNG、JPG、WebP等 |

## 📖 完整示例

### 示例 1：简单文章保存

```yaml
steps:
  - id: write_article
    model: gemini-2.0-flash-exp
    prompt: "写一篇关于 {topic} 的文章"
    save:
      path: "articles/article_{group_id}.md"
      format: "markdown"
```

### 示例 2：多步骤保存

```yaml
steps:
  # 步骤 1：生成大纲
  - id: outline
    model: gemini-2.0-flash-exp
    prompt: "生成大纲"
    save:
      path: "01_outlines/outline_{group_id}.json"
      format: "json"
  
  # 步骤 2：生成文章
  - id: article
    model: gemini-2.0-flash-exp
    depends_on: [outline]
    prompt: "写文章"
    save:
      path: "02_articles/article_{group_id}.md"
      format: "markdown"
      fields: ["content"]  # 只保存 content 字段
  
  # 步骤 3：生成摘要
  - id: summary
    model: gemini-2.0-flash-exp
    depends_on: [article]
    prompt: "生成摘要"
    save:
      path: "03_summaries/summary_{group_id}.txt"
      format: "txt"
```

**输出结构：**
```
outputs/
├── 01_outlines/
│   ├── outline_0.json
│   └── outline_1.json
├── 02_articles/
│   ├── article_0.md
│   └── article_1.md
└── 03_summaries/
    ├── summary_0.txt
    └── summary_1.txt
```

### 示例 3：使用时间戳

```yaml
steps:
  - id: daily_report
    model: gemini-2.0-flash-exp
    prompt: "生成报告"
    save:
      path: "reports/report_{timestamp}.md"
      format: "markdown"
```

## 🎯 实际应用场景

### 1. 批量内容生成

```yaml
name: content_generator
output_dir: "outputs/blog_posts"
params:
  num_groups: 100  # 生成 100 篇文章

steps:
  - id: generate_post
    model: gemini-2.0-flash-exp
    prompt: "写一篇博客文章"
    save:
      path: "post_{group_id}.md"
      format: "markdown"
```

### 2. 数据处理管道

```yaml
name: data_pipeline
output_dir: "outputs/processed"

steps:
  - id: extract
    model: gemini-2.0-flash-exp
    prompt: "提取信息"
    save:
      path: "01_extracted/data_{group_id}.json"
      format: "json"
  
  - id: transform
    model: gemini-2.0-flash-exp
    depends_on: [extract]
    prompt: "转换数据"
    save:
      path: "02_transformed/data_{group_id}.json"
      format: "json"
  
  - id: summarize
    model: gemini-2.0-flash-exp
    depends_on: [transform]
    prompt: "生成总结"
    save:
      path: "03_summaries/summary_{group_id}.txt"
      format: "txt"
```

### 3. 报告生成

```yaml
name: report_generator
output_dir: "outputs/reports"

steps:
  - id: analyze
    model: gemini-2.0-flash-exp
    prompt: "分析数据"
    save:
      path: "analysis/analysis_{timestamp}.json"
      format: "json"
  
  - id: visualize
    model: gemini-2.0-flash-exp
    depends_on: [analyze]
    prompt: "生成可视化描述"
    save:
      path: "charts/chart_{group_id}.json"
      format: "json"
  
  - id: report
    model: gemini-2.0-flash-exp
    depends_on: [analyze, visualize]
    prompt: "生成完整报告"
    save:
      path: "final/report_{timestamp}.md"
      format: "markdown"
```

## 🖼️ 图片保存示例 **新功能**

### 示例 4：保存AI生成的图片

```yaml
steps:
  - id: generate_image
    model: dalle-3
    prompt: "A beautiful sunset over mountains"
    outputs:
      image_url: $.data[0].url
    # 保存图片（从URL下载）
    save:
      format: "image"
      image_field: "image_url"
      image_format: "png"
      path: "images/sunset_{group_id}.png"
```

### 示例 5：保存Base64编码的图片

```yaml
steps:
  - id: generate_sd_image
    model: stable-diffusion
    prompt: "beautiful landscape"
    outputs:
      image_base64: $.images[0]
    # 保存Base64图片
    save:
      format: "image"
      image_field: "image_base64"
      image_format: "png"
      path: "sd/landscape_{group_id}.png"
```

**支持的图片来源：**
- ✅ HTTP/HTTPS URL - 自动下载
- ✅ Base64 (Data URL) - 自动解码
- ✅ 纯Base64字符串 - 自动解码
- ✅ 本地文件路径 - 自动复制
- ✅ 二进制数据 (bytes) - 直接保存

**详细文档**: [docs/IMAGE_SAVE_FEATURE.md](docs/IMAGE_SAVE_FEATURE.md)

## 📁 文件和目录

### 新增文件

- `pipeline_executor.py` - 添加了 `_save_step_output()`, `_save_images()` 等方法
- `example_pipeline/simple_text_generation_with_save.yaml` - 完整保存示例
- `example_pipeline/image_generation_with_save.yaml` - 🆕 图片保存示例
- `example_save_usage.py` - 运行示例脚本
- `docs/SAVE_FEATURE.md` - 详细使用文档
- `docs/IMAGE_SAVE_FEATURE.md` - 🆕 图片保存功能文档

### 更新文件

- `example_pipeline/simple_text_generation.yaml` - 添加了保存配置示例

## 💡 最佳实践

1. **组织目录结构** - 使用步骤名作为子目录
   ```yaml
   path: "{step_id}/output_{group_id}.json"
   ```

2. **选择合适格式**
   - JSON：结构化数据、需要后续处理
   - Markdown：文章、报告、文档
   - TXT：简单文本、单字段

3. **只保存需要的字段**
   ```yaml
   fields: ["content"]  # 排除 tokens、model 等元数据
   ```

4. **使用时间戳** - 避免文件覆盖
   ```yaml
   path: "results/output_{timestamp}.json"
   ```

## 🔍 调试

### 查看保存日志

```bash
# 实时查看日志
tail -f logs/runtime.log | grep "已保存"
```

### 验证输出

```bash
# 检查目录
ls -lR outputs/

# 查看 JSON 格式
cat outputs/results/data_0.json | jq

# 查看 Markdown
cat outputs/articles/article_0.md
```

## ⚠️ 注意事项

1. **路径冲突** - 确保不同批次的路径不会相互覆盖
2. **磁盘空间** - 批量生成时注意磁盘空间
3. **权限问题** - 确保输出目录有写入权限
4. **编码** - 所有文件使用 UTF-8 编码

## 📚 更多资源

- **详细文档**: [docs/SAVE_FEATURE.md](docs/SAVE_FEATURE.md)
- **示例配置**: [example_pipeline/simple_text_generation_with_save.yaml](example_pipeline/simple_text_generation_with_save.yaml)
- **运行示例**: [example_save_usage.py](example_save_usage.py)
- **原始示例**: [example_pipeline/simple_text_generation.yaml](example_pipeline/simple_text_generation.yaml)

## 🎓 快速测试

```bash
# 1. 设置 API 密钥
export GEMINI_API_KEY="your-api-key"

# 2. 运行简单示例（只生成 2 个结果）
# 编辑 example_pipeline/simple_text_generation_with_save.yaml
# 将 num_groups 改为 2

# 3. 运行
python example_save_usage.py

# 4. 查看结果
ls -la outputs/articles/
cat outputs/articles/articles/article_0.md
```

---

**版本**: v2.1  
**更新日期**: 2025-01-04  
**作者**: API DAG Team

