# Pipeline 保存功能使用指南

## 📝 功能概述

Pipeline执行器现在支持自动保存步骤的输出结果到文件，支持多种格式和灵活的配置选项。

## 🎯 使用场景

- 保存AI生成的文章、代码、图片描述等
- 保存中间结果用于调试或后续处理
- 批量生成内容并自动归档
- 生成报告并按时间戳保存

## ⚙️ 配置说明

### 全局配置

在pipeline YAML的顶层配置输出目录：

```yaml
name: my_pipeline
output_dir: "outputs/my_results"  # 所有输出都保存在此目录下
```

如果不指定，默认为 `outputs/`。

### 步骤级配置

在任何步骤中添加 `save` 配置块：

```yaml
steps:
  - id: my_step
    model: gemini-2.0-flash-exp
    prompt: "生成内容..."
    save:
      enabled: true                    # 是否启用保存（默认true）
      path: "results/step_{group_id}.json"  # 文件路径（支持变量）
      format: "json"                   # 文件格式：json/txt/markdown/md
      fields: ["content", "summary"]   # 要保存的字段（可选）
```

## 📋 配置参数详解

### 1. `enabled` (可选)

**类型**: `boolean`  
**默认值**: `true`  
**说明**: 是否启用保存功能

```yaml
save:
  enabled: false  # 临时禁用保存
```

### 2. `path` (可选)

**类型**: `string`  
**默认值**: `{step_id}/{step_id}_{group_id}.{format}`  
**说明**: 保存文件的路径，支持以下变量：

- `{step_id}` - 步骤ID
- `{group_id}` - 批次ID（0, 1, 2...）
- `{timestamp}` - 当前时间戳（格式：YYYYMMDD_HHMMSS）

**示例**:
```yaml
# 按步骤分目录
path: "{step_id}/output_{group_id}.txt"
# 结果：generate_article/output_0.txt

# 使用时间戳
path: "articles/article_{timestamp}.md"
# 结果：articles/article_20250104_153045.md

# 扁平结构
path: "{step_id}_{group_id}.json"
# 结果：generate_outline_0.json
```

### 3. `format` (可选)

**类型**: `string`  
**默认值**: `"json"`  
**可选值**: `json` | `txt` | `markdown` | `md` | `image`

#### JSON 格式
```yaml
format: "json"
```
- 适合：结构化数据、多字段输出
- 输出：格式化的JSON文件（带缩进）

#### TXT 格式
```yaml
format: "txt"
```
- 适合：纯文本内容
- 输出：
  - 字典：每个字段用 `=== field_name ===` 分隔
  - 列表：每个项用 `=== Item N ===` 分隔
  - 字符串：直接输出

#### Markdown 格式
```yaml
format: "markdown"  # 或 "md"
```
- 适合：文章、报告、文档
- 输出：
  - 自动添加标题和时间戳
  - 字段作为二级标题

#### Image 格式 🖼️ **新功能**
```yaml
format: "image"
image_field: "image_url"     # 图片数据字段名
image_format: "png"          # 图片文件格式
```
- 适合：AI生成的图片
- 支持：URL下载、Base64解码、本地文件复制
- 详细文档：[图片保存功能](IMAGE_SAVE_FEATURE.md)

### 4. `fields` (可选)

**类型**: `list[string]`  
**默认值**: `null` (保存全部)  
**说明**: 指定要保存的字段名

```yaml
# 只保存特定字段
save:
  fields: ["article", "title"]
  
# 保存全部输出
save:
  fields: null  # 或者不写这个参数
```

**注意**：
- 如果步骤输出是字典，从字典中提取指定字段
- 如果步骤输出是列表（并行执行），从每个列表项中提取字段

## 📚 完整示例

### 示例 1: 基础文章生成

```yaml
name: article_generator
output_dir: "outputs/articles"

params:
  num_groups: 10
  topic: "人工智能"

steps:
  - id: generate_article
    model: gemini-2.0-flash-exp
    prompt: "写一篇关于{topic}的文章"
    inputs:
      topic: "{topic}"
    outputs:
      content: $.content
    # 保存为Markdown
    save:
      path: "article_{group_id}.md"
      format: "markdown"
      fields: ["content"]
```

**输出文件**:
```
outputs/articles/article_0.md
outputs/articles/article_1.md
...
outputs/articles/article_9.md
```

### 示例 2: 多步骤保存

```yaml
name: content_pipeline
output_dir: "outputs/content"

params:
  num_groups: 5

steps:
  # 步骤1：生成大纲
  - id: outline
    model: gemini-2.0-flash-exp
    prompt: "生成文章大纲"
    save:
      path: "01_outlines/outline_{group_id}.json"
      format: "json"
  
  # 步骤2：生成正文
  - id: article
    model: gemini-2.0-flash-exp
    depends_on: [outline]
    prompt: "根据大纲写文章"
    save:
      path: "02_articles/article_{group_id}.md"
      format: "markdown"
      fields: ["content"]
  
  # 步骤3：生成摘要
  - id: summary
    model: gemini-2.0-flash-exp
    depends_on: [article]
    prompt: "生成摘要"
    save:
      path: "03_summaries/summary_{group_id}.txt"
      format: "txt"
```

**输出目录结构**:
```
outputs/content/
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

### 示例 3: 使用时间戳

```yaml
steps:
  - id: daily_report
    model: gemini-2.0-flash-exp
    prompt: "生成每日报告"
    save:
      path: "reports/report_{timestamp}.md"
      format: "markdown"
```

**输出**:
```
outputs/reports/report_20250104_153045.md
outputs/reports/report_20250104_153046.md
```

### 示例 4: 并行执行保存

```yaml
steps:
  - id: generate_panels
    model: gemini-2.0-flash-exp
    parallel_for: "generate_script.frames[*]"
    prompt: "为第{index}格生成描述"
    save:
      path: "panels/panel_{group_id}_frame_{index}.json"
      format: "json"
```

## 🎨 输出格式示例

### JSON 格式输出
```json
{
  "title": "人工智能的未来",
  "content": "人工智能正在...",
  "word_count": 1500
}
```

### TXT 格式输出
```
=== title ===
人工智能的未来

=== content ===
人工智能正在...

=== word_count ===
1500
```

### Markdown 格式输出
```markdown
# generate_article - Group 0

生成时间: 2025-01-04 15:30:45

## title

人工智能的未来

## content

人工智能正在...

## word_count

1500
```

## 💡 最佳实践

### 1. 目录组织
```yaml
# 推荐：按步骤分目录
save:
  path: "{step_id}/result_{group_id}.json"

# 推荐：按类型分目录
save:
  path: "articles/article_{group_id}.md"  # 文章
  path: "summaries/summary_{group_id}.txt"  # 摘要
```

### 2. 格式选择
- **JSON**: 结构化数据、需要后续处理
- **Markdown**: 文章、报告、文档
- **TXT**: 简单文本、摘要、单字段

### 3. 字段过滤
```yaml
# ✅ 推荐：只保存需要的字段
save:
  fields: ["article"]  # 不保存tokens、model等元数据

# ❌ 避免：保存全部可能包含不需要的信息
save:
  fields: null
```

### 4. 命名规范
```yaml
# ✅ 清晰的命名
path: "articles/ai_article_{group_id}.md"

# ❌ 模糊的命名
path: "output_{group_id}.txt"
```

## 🔍 调试和验证

### 查看保存日志
```bash
# 运行pipeline后查看日志
tail -f logs/runtime.log | grep "已保存"
```

输出示例：
```
2025-01-04 15:30:45 - INFO - 已保存步骤 generate_article (Group 0) 的输出到: outputs/articles/article_0.md
```

### 验证输出文件
```bash
# 检查输出目录
ls -la outputs/

# 查看文件内容
cat outputs/articles/article_0.md
```

## ⚠️ 注意事项

1. **路径冲突**: 确保不同步骤的路径不会相互覆盖
2. **目录权限**: 确保有写入权限
3. **磁盘空间**: 批量生成时注意磁盘空间
4. **文件编码**: 所有文件使用UTF-8编码

## 🚀 高级用法

### 条件保存

```yaml
# 只保存特定批次
save:
  enabled: true  # 可以在运行时通过参数控制
```

### 自定义格式

如果需要其他格式（如CSV、HTML），可以：
1. 使用JSON格式保存
2. 编写后处理脚本转换

```bash
# 后处理脚本示例
python scripts/convert_json_to_csv.py outputs/results/*.json
```

## 📞 FAQ

**Q: 保存失败会影响Pipeline执行吗？**  
A: 不会。保存失败只会记录错误日志，不会中断Pipeline。

**Q: 可以保存到远程存储吗？**  
A: 当前版本只支持本地文件系统。可以使用后处理脚本同步到云存储。

**Q: 如何只保存成功的结果？**  
A: 保存功能只在步骤成功完成后执行。

**Q: 支持追加模式吗？**  
A: 当前版本每次都会创建新文件。如需追加，建议使用不同的文件名。

---

更多信息请参考：
- [Pipeline 配置文档](../README.md)
- [示例配置](../example_pipeline/)

