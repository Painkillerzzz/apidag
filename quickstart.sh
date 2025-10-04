#!/bin/bash

# API DAG 快速开始脚本

echo "🚀 API DAG 快速开始"
echo "=================="
echo ""

# 1. 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 未找到Python 3，请先安装Python"
    exit 1
fi

echo "✅ Python版本: $(python3 --version)"

# 2. 创建虚拟环境（如果不存在）
if [ ! -d "api_dag" ]; then
    echo "📦 创建虚拟环境..."
    source activate
    conda create -n api_dag python=3.10
fi

# 3. 激活虚拟环境
echo "🔧 激活虚拟环境..."
# source venv/bin/activate
conda activate api_dag

# 4. 安装依赖
echo "📥 安装依赖包..."
pip install -q -r requirements.txt

# 5. 创建日志目录
mkdir -p logs

# 6. 检查环境变量
echo ""
echo "⚙️  环境配置检查："
if [ -z "$GEMINI_PRO_KEY" ]; then
    echo "⚠️  环境变量 GEMINI_PRO_KEY 未设置"
    echo "   请运行: export GEMINI_PRO_KEY='your-api-key'"
else
    echo "✅ GEMINI_PRO_KEY 已配置"
fi

if [ -z "$GEMINI_FLASH_KEY" ]; then
    echo "⚠️  环境变量 GEMINI_FLASH_KEY 未设置"
    echo "   请运行: export GEMINI_FLASH_KEY='your-api-key'"
else
    echo "✅ GEMINI_FLASH_KEY 已配置"
fi

echo ""
echo "📚 可用的Pipeline示例："
echo "   1. example_pipeline/comic_generation.yaml - 漫画生成"
echo "   2. example_pipeline/simple_text_generation.yaml - 文本生成"

echo ""
echo "🎯 运行示例："
echo "   python run.py"
echo ""
echo "   或指定Pipeline:"
echo "   PIPELINE_PATH=example_pipeline/simple_text_generation.yaml python run.py"

echo ""
echo "✨ 准备完成！"

