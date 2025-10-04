# Pipeline编写指南

本指南将详细介绍如何编写自定义Pipeline。

## 目录

1. [基础概念](#基础概念)
2. [Pipeline结构](#pipeline结构)
3. [步骤定义](#步骤定义)
4. [依赖关系](#依赖关系)
5. [并行执行](#并行执行)
6. [数据传递](#数据传递)
7. [最佳实践](#最佳实践)
8. [完整示例](#完整示例)

## 基础概念

### 什么是Pipeline？

Pipeline是一系列有序的API调用步骤，每个步骤可以：
- 调用不同的AI模型
- 使用前面步骤的输出
- 并行处理多个数据项
- 通过依赖关系控制执行顺序

### DAG（有向无环图）

Pipeline的执行顺序由步骤间的依赖关系决定，形成一个DAG：

```
generate_script
    │
    ├──────────┐
    ▼          ▼
generate_portrait  (其他任务可并行)
    │
    ▼
generate_frames (并行执行)
```

## Pipeline结构

```yaml
name: pipeline_name           # Pipeline名称（必需）
description: 描述文本         # 描述（可选）

params:                       # 全局参数（可选）
  param1: value1
  param2: value2
  num_groups: 10             # 批量执行数量

steps:                        # 步骤列表（必需）
  - id: step1
    # 步骤配置...
  - id: step2
    # 步骤配置...
```

## 步骤定义

### 基本步骤

```yaml
- id: my_step                 # 步骤ID（必需，唯一）
  model: gemini-2.5-pro       # 使用的模型（必需）
  description: 步骤描述       # 描述（可选）
  
  prompt: |                   # Prompt模板（必需）
    请生成{topic}相关的内容
    要求：{requirements}
  
  inputs:                     # 静态输入（可选）
    topic: "人工智能"
    requirements: "简洁明了"
  
  outputs:                    # 输出映射（可选）
    result: $.content
    metadata: $.meta
```

### Prompt模板

在prompt中使用`{variable}`引用输入变量：

```yaml
prompt: |
  主题：{topic}
  风格：{style}
  长度：{length}字
  
  请生成符合要求的文章。
```

变量来源：
1. `inputs` - 静态输入
2. `inputs_from` - 其他步骤的输出
3. `params` - 全局参数
4. 并行执行时的`item`和`index`

### 输出映射

使用JSONPath语法提取API响应：

```yaml
outputs:
  title: $.title              # 提取响应中的title字段
  content: $.content          # 提取content字段
  tags: $.metadata.tags       # 提取嵌套字段
```

如果API返回：
```json
{
  "title": "文章标题",
  "content": "文章内容...",
  "metadata": {
    "tags": ["AI", "技术"]
  }
}
```

则输出为：
```python
{
  "title": "文章标题",
  "content": "文章内容...",
  "tags": ["AI", "技术"]
}
```

## 依赖关系

### 串行执行

使用`depends_on`声明步骤必须等待其他步骤完成：

```yaml
steps:
  - id: step1
    # ...
  
  - id: step2
    depends_on: [step1]       # step2必须在step1完成后执行
    # ...
  
  - id: step3
    depends_on: [step1, step2] # step3必须在step1和step2都完成后执行
    # ...
```

### 并行执行

没有依赖关系的步骤会自动并行执行：

```yaml
steps:
  - id: task_a
    # 无依赖
  
  - id: task_b
    # 无依赖，会与task_a并行执行
  
  - id: task_c
    depends_on: [task_a, task_b]  # 等待a和b都完成
```

执行顺序：`task_a || task_b → task_c`

## 并行执行

### parallel_for

对列表数据进行并行处理：

```yaml
- id: generate_images
  model: gemini-2.5-flash-image
  depends_on: [generate_descriptions]
  parallel_for: generate_descriptions.items  # items是一个列表
  
  prompt: |
    生成图片：
    描述：{item}          # 自动变量：当前项
    序号：{index}         # 自动变量：索引（从0开始）
  
  outputs:
    image: $.url
```

如果`generate_descriptions.items`是：
```python
["描述1", "描述2", "描述3"]
```

则会并行执行3次，每次处理一个描述。

### 多层并行

```yaml
# 步骤1：生成多个主题
- id: generate_topics
  outputs:
    topics: $.topics  # 返回 ["主题1", "主题2", ...]

# 步骤2：为每个主题并行生成文章
- id: generate_articles
  parallel_for: generate_topics.topics
  prompt: |
    主题：{item}
    生成一篇文章...
```

## 数据传递

### 引用其他步骤的输出

```yaml
- id: step1
  outputs:
    result: $.data
    info: $.metadata

- id: step2
  depends_on: [step1]
  inputs_from:
    my_data: step1.result       # 引用step1的result输出
    my_info: step1.info         # 引用step1的info输出
  
  prompt: |
    使用数据：{my_data}
    信息：{my_info}
```

### 引用嵌套字段

```yaml
- id: step1
  outputs:
    config: $.config  # {"style": "modern", "color": "blue"}

- id: step2
  inputs_from:
    style: step1.config.style   # 引用嵌套的style字段
```

### 引用列表

```yaml
- id: step1
  outputs:
    items: $.items  # ["item1", "item2", "item3"]

- id: step2
  parallel_for: step1.items  # 并行处理列表
  # 或
  inputs_from:
    all_items: step1.items   # 传递整个列表
```

## 最佳实践

### 1. 合理设计依赖关系

✅ 好的设计：
```yaml
- id: generate_outline      # 独立任务
- id: generate_images       # 独立任务，可与outline并行
- id: combine               # 依赖前两个
  depends_on: [generate_outline, generate_images]
```

❌ 不必要的串行：
```yaml
- id: task1
- id: task2
  depends_on: [task1]       # 如果task2不需要task1的输出，不应该声明依赖
```

### 2. 充分利用并行

对于独立的任务，使用`parallel_for`：

```yaml
# ✅ 并行生成10张图片
- id: generate_images
  parallel_for: descriptions.list
  # ...

# ❌ 串行生成（慢）
- id: generate_image_1
- id: generate_image_2
# ...
```

### 3. 合理的批次大小

在`params`中设置合理的批次大小：

```yaml
params:
  num_groups: 10    # 批量生成10组
  # 太大：可能超过RPD限制
  # 太小：无法充分利用并发
```

### 4. 清晰的步骤命名

```yaml
# ✅ 清晰的名称
- id: generate_character_portraits
- id: generate_scene_backgrounds

# ❌ 模糊的名称
- id: step1
- id: do_something
```

### 5. 详细的Prompt

```yaml
prompt: |
  请生成{topic}相关的文章。
  
  要求：
  - 长度：{word_count}字
  - 风格：{style}
  - 目标受众：{audience}
  
  输出格式：JSON
  {{
    "title": "标题",
    "content": "内容"
  }}
```

## 完整示例

### 示例1：博客文章生成

```yaml
name: blog_generation
description: 批量生成博客文章

params:
  num_groups: 5
  topics: ["AI", "区块链", "量子计算"]

steps:
  # 步骤1：为每个主题生成大纲
  - id: generate_outlines
    model: gemini-2.5-pro
    parallel_for: params.topics
    prompt: |
      主题：{item}
      生成博客文章大纲，包含3-5个章节。
      
      输出JSON：
      {{"title": "标题", "sections": ["章节1", ...]}}
    outputs:
      outline: $.outline

  # 步骤2：为每个大纲生成配图描述
  - id: generate_image_descriptions
    model: gemini-2.5-pro
    depends_on: [generate_outlines]
    parallel_for: generate_outlines.outline
    prompt: |
      大纲：{item}
      为每个章节设计配图描述。
      
      输出JSON数组：["图片1描述", "图片2描述", ...]
    outputs:
      descriptions: $.images

  # 步骤3：生成文章内容
  - id: generate_content
    model: gemini-2.5-pro
    depends_on: [generate_outlines]
    parallel_for: generate_outlines.outline
    prompt: |
      根据大纲撰写完整文章：
      {item}
      
      要求：每章节800字，专业且易懂。
    outputs:
      article: $.content

  # 步骤4：生成配图（与步骤3并行）
  - id: generate_images
    model: gemini-2.5-flash-image
    depends_on: [generate_image_descriptions]
    parallel_for: generate_image_descriptions.descriptions
    prompt: |
      生成图片：{item}
    outputs:
      image_url: $.url
```

### 示例2：产品介绍视频脚本

```yaml
name: product_video_script
description: 生成产品介绍视频脚本和分镜

params:
  num_groups: 1
  product_name: "智能手表"
  features: ["健康监测", "长续航", "防水"]

steps:
  # 步骤1：生成视频脚本
  - id: generate_script
    model: gemini-2.5-pro
    prompt: |
      产品：{product_name}
      特性：{features}
      
      生成30秒产品介绍视频脚本。
      
      输出JSON：
      {{
        "script": "完整脚本",
        "scenes": [
          {{"time": "0-5s", "description": "场景描述", "narration": "旁白"}},
          ...
        ]
      }}
    inputs:
      product_name: "{product_name}"
      features: "{features}"
    outputs:
      script: $.script
      scenes: $.scenes

  # 步骤2：为每个场景生成分镜图
  - id: generate_storyboard
    model: gemini-2.5-flash-image
    depends_on: [generate_script]
    parallel_for: generate_script.scenes
    prompt: |
      场景时间：{item.time}
      场景描述：{item.description}
      
      生成分镜图，展示该场景的关键画面。
    outputs:
      storyboard_image: $.image

  # 步骤3：生成背景音乐建议
  - id: suggest_music
    model: gemini-2.5-pro
    depends_on: [generate_script]
    prompt: |
      视频脚本：{script}
      
      推荐适合的背景音乐类型和情绪。
    inputs_from:
      script: generate_script.script
    outputs:
      music_suggestion: $.suggestion
```

## 调试技巧

### 1. 使用小批次测试

```yaml
params:
  num_groups: 1  # 先用1组测试，确认无误后再增加
```

### 2. 检查日志

日志会显示每个步骤的执行情况：
```
INFO - Group 0 - 执行步骤: generate_script
INFO - 获得许可: 当前 RPM=10/1000
```

### 3. 验证输出格式

确保prompt要求的输出格式与`outputs`映射一致：

```yaml
prompt: |
  输出JSON格式：{"title": "...", "content": "..."}

outputs:
  title: $.title      # 对应JSON中的title
  content: $.content  # 对应JSON中的content
```

## 总结

编写Pipeline的关键要点：

1. **明确目标** - 清楚Pipeline要完成什么任务
2. **设计DAG** - 画出步骤间的依赖关系图
3. **合理分解** - 将大任务分解为小步骤
4. **充分并行** - 利用`parallel_for`和独立步骤并行
5. **清晰传递** - 使用`inputs_from`明确数据流向
6. **测试验证** - 小批次测试后再大规模运行

Happy Pipeline Building! 🚀

