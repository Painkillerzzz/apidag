# API DAG - 高并发API调用工具

一个强大的高并发API调用工具，支持复杂的Pipeline定义，在多维度速率限制下高效执行任务。

## ✨ 特性

- 🚀 **高并发执行** - 支持异步并发调用，充分利用API速率限制
- 📊 **多维度限流** - 支持RPM、TPM、RPD（Requests/Tokens/Requests Per Minute/Day）
- 🔄 **复杂Pipeline** - 通过YAML定义复杂的任务流程，支持依赖关系和并行执行
- 🎯 **智能调度** - 自动解析依赖关系（DAG），优化执行顺序
- 📝 **灵活配置** - API配置和Pipeline定义完全分离，易于维护
- 🔁 **自动重试** - 内置重试机制和指数退避策略
- 📈 **实时监控** - 详细的日志记录和速率使用统计

## 🏗️ 架构设计

```
┌─────────────────┐
│  Pipeline YAML  │  定义任务流程
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│ PipelineExecutor│  解析DAG、调度执行
└────────┬────────┘
         │
         ▼
    ┌────┴────┐
    ▼         ▼
┌────────┐ ┌────────┐
│ Step 1 │ │ Step 2 │  并行执行
└───┬────┘ └───┬────┘
    │          │
    ▼          ▼
┌─────────────────┐
│  RateLimiter    │  多维度限流
└────────┬────────┘
         │
         ▼
┌─────────────────┐
│   APIClient     │  实际API调用
└─────────────────┘
```

## 📦 安装

```bash
# 克隆项目
git clone <repository-url>
cd apidag

# 安装依赖
pip install -r requirements.txt

# 配置环境变量（API密钥）
export GEMINI_PRO_KEY="your-api-key-here"
export GEMINI_FLASH_KEY="your-api-key-here"
```

## 🚀 快速开始

### 1. 配置API（config.yaml）

```yaml
models:
  gemini-2.5-pro:
    type: text
    rpm: 1000              # 每分钟请求数
    tpm: 5000000           # 每分钟token数
    rpd: 50000             # 每天请求数
    batch_tokens: 500000000
    endpoint: https://api.google.com/v1/gemini-2.5-pro
    api_key: ${GEMINI_PRO_KEY}

runtime:
  max_concurrency: 100
  retry:
    max_attempts: 3
    backoff_seconds: 2
  logging:
    level: INFO
    file: logs/runtime.log
```

### 2. 定义Pipeline（example_pipeline/comic_generation.yaml）

```yaml
name: comic_generation
description: 批量生成n格漫画

params:
  num_frames: 4
  num_groups: 10

steps:
  # 步骤1：生成剧情
  - id: generate_script
    model: gemini-2.5-pro
    prompt: |
      请为一个{num_frames}格漫画生成剧情...
    outputs:
      frames: $.frames
      style: $.style

  # 步骤2：生成角色肖像
  - id: generate_character_portraits
    model: gemini-2.5-flash-image
    depends_on: [generate_script]  # 依赖步骤1
    inputs_from:
      style: generate_script.style
    outputs:
      character_images: $.images

  # 步骤3：并行生成每格漫画
  - id: generate_frames
    model: gemini-2.5-flash-image
    depends_on: [generate_script, generate_character_portraits]
    parallel_for: generate_script.frames  # 并行执行
    inputs_from:
      style: generate_script.style
      character_images: generate_character_portraits.character_images
```

### 3. 运行

```bash
python run.py
```

指定自定义配置：

```bash
export CONFIG_PATH="config.yaml"
export PIPELINE_PATH="example_pipeline/comic_generation.yaml"
python run.py
```

## 📖 Pipeline语法详解

### 基本结构

```yaml
name: pipeline_name          # Pipeline名称
description: 描述            # 描述

params:                      # 全局参数
  param1: value1
  param2: value2

steps:                       # 步骤列表
  - id: step1                # 步骤ID（唯一）
    model: model_name        # 使用的模型
    description: 描述        # 步骤描述（可选）
    prompt: |                # Prompt模板
      使用{param1}参数...
    inputs:                  # 静态输入
      key: value
    inputs_from:             # 从其他步骤获取输入
      key: other_step.output
    outputs:                 # 输出映射
      output_key: $.response_field
    depends_on:              # 依赖的步骤（可选）
      - step_id1
      - step_id2
    parallel_for: step.output  # 并行执行（可选）
```

### 依赖关系

使用`depends_on`声明步骤间的依赖：

```yaml
steps:
  - id: step1
    # ...

  - id: step2
    depends_on: [step1]  # step2必须在step1之后执行
    # ...
```

### 并行执行

使用`parallel_for`对列表数据并行执行：

```yaml
- id: generate_images
  parallel_for: previous_step.items  # items是一个列表
  prompt: |
    处理项目：{item}         # 自动变量：item（当前项）
    索引：{index}            # 自动变量：index（索引）
```

### 数据传递

#### 引用其他步骤的输出

```yaml
inputs_from:
  my_input: other_step.output_key
  nested: other_step.nested.field
```

#### Prompt模板变量

在prompt中使用`{variable}`引用输入：

```yaml
prompt: |
  使用参数：{my_input}
  全局参数：{global_param}
```

## 🎯 使用场景

### 场景1：批量内容生成

```yaml
# 批量生成文章
- id: generate_outline
  model: gemini-2.5-pro
  # 生成大纲...

- id: generate_article
  depends_on: [generate_outline]
  # 根据大纲生成文章...
```

### 场景2：多模态内容创作

```yaml
# 文生图Pipeline
- id: generate_description
  model: gemini-2.5-pro
  # 生成图片描述...

- id: generate_images
  model: gemini-2.5-flash-image
  depends_on: [generate_description]
  parallel_for: generate_description.descriptions
  # 并行生成多张图片...
```

### 场景3：复杂的n格漫画生成

见`example_pipeline/comic_generation.yaml`：

1. **gemini-2.5-pro** 生成剧情（串行）
2. **gemini-2.5-flash-image** 生成角色肖像（依赖步骤1）
3. **gemini-2.5-flash-image** 并行生成每格图片（依赖步骤1和2）

不同组之间可以交替并行执行，充分利用速率限制！

## 🔧 核心组件

### RateLimiter - 速率限制器

使用滑动窗口算法精确控制API调用速率：

- **RPM** (Requests Per Minute) - 每分钟请求数
- **TPM** (Tokens Per Minute) - 每分钟token数
- **RPD** (Requests Per Day) - 每天请求数

```python
limiter = RateLimiter(rpm=1000, tpm=5000000, rpd=50000)
await limiter.acquire(estimated_tokens=1500)  # 自动等待直到满足限制
```

### PipelineExecutor - 执行引擎

- 解析Pipeline YAML定义
- 构建依赖关系图（DAG）
- 拓扑排序优化执行顺序
- 支持并行执行独立任务
- 自动数据传递和变量替换

### APIClient - API客户端

- 异步HTTP调用
- 自动重试和指数退避
- 支持环境变量配置
- Token数量估算

## 📊 性能优化

### 并发策略

1. **步骤级并发** - 无依赖的步骤并行执行
2. **数据级并发** - parallel_for中的项并行执行
3. **批次级并发** - 不同组的任务交替执行

### 速率限制优化

- 使用滑动窗口精确计算剩余配额
- 智能等待策略，避免请求被拒绝
- 多维度限制同时满足

### 示例：漫画生成的并发模式

假设生成10组4格漫画：

```
Group0: [剧情] → [肖像] → [格1 格2 格3 格4 并行]
Group1: [剧情] → [肖像] → [格1 格2 格3 格4 并行]
...

实际执行（充分利用并发）：
时间轴: G0剧情 → G0肖像 + G1剧情 → G0格子们 + G1肖像 + G2剧情 → ...
```

## 📝 日志和监控

运行时会输出详细日志：

```
2024-01-01 10:00:00 - INFO - 初始化限流器: RPM=1000, TPM=5000000
2024-01-01 10:00:01 - INFO - 开始执行Pipeline: comic_generation
2024-01-01 10:00:02 - INFO - Group 0 - 执行步骤: generate_script
2024-01-01 10:00:05 - INFO - 获得许可: 当前 RPM=10/1000, TPM=15000/5000000
...
```

执行完成后显示速率使用统计：

```
gemini-2.5-pro 使用情况:
  RPM: 250/1000
  TPM: 1250000/5000000
  RPD: 250/50000
```

## 🧪 测试

```bash
# 运行测试
pytest tests/

# 运行异步测试
pytest tests/ -v
```

## 📂 项目结构

```
apidag/
├── config.yaml                  # API配置文件
├── run.py                       # 主程序入口
├── rate_limiter.py              # 速率限制器
├── pipeline_executor.py         # Pipeline执行引擎
├── api_client.py                # API客户端
├── requirements.txt             # 依赖包
├── example_pipeline/            # Pipeline示例
│   ├── comic_generation.yaml    # 漫画生成示例
│   └── simple_text_generation.yaml
├── logs/                        # 日志目录
└── README.md                    # 本文档
```

## 🤝 贡献

欢迎提交Issue和Pull Request！

## 📄 许可

MIT License

## 🙏 致谢

感谢使用API DAG工具！如有问题或建议，请提Issue讨论。

---

**Happy Coding! 🎉**

