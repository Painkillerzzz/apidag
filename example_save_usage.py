#!/usr/bin/env python3
"""
Pipeline保存功能使用示例
演示如何使用自动保存功能
"""
import asyncio
import logging
import sys
from pathlib import Path

import yaml

from rate_limiter import RateLimiter
from pipeline_executor import PipelineExecutor


def setup_logging():
    """配置日志"""
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout)
        ]
    )


async def run_pipeline_with_save():
    """运行带保存功能的pipeline"""
    
    # 加载配置
    with open("config.yaml", "r", encoding="utf-8") as f:
        config = yaml.safe_load(f)
    
    # 加载pipeline（使用带保存功能的示例）
    pipeline_path = "example_pipeline/simple_text_generation_with_save.yaml"
    with open(pipeline_path, "r", encoding="utf-8") as f:
        pipeline_config = yaml.safe_load(f)
    
    print("=" * 70)
    print("🚀 Pipeline保存功能演示")
    print("=" * 70)
    print(f"Pipeline: {pipeline_config['name']}")
    print(f"描述: {pipeline_config['description']}")
    print(f"输出目录: {pipeline_config.get('output_dir', 'outputs')}")
    print(f"批次数量: {pipeline_config['params']['num_groups']}")
    print("=" * 70)
    
    # 检查保存配置
    print("\n📁 保存配置:")
    for step in pipeline_config['steps']:
        if 'save' in step:
            save_config = step['save']
            print(f"  • {step['id']}:")
            print(f"    - 格式: {save_config.get('format', 'json')}")
            print(f"    - 路径: {save_config.get('path', 'default')}")
            if 'fields' in save_config:
                print(f"    - 字段: {save_config['fields']}")
    
    print("\n" + "=" * 70)
    
    # 创建速率限制器
    model_configs = config.get("models", {})
    limiters = {}
    for model_name, model_config in model_configs.items():
        limiters[model_name] = RateLimiter(
            rpm=model_config.get("rpm", 60),
            tpm=model_config.get("tpm", 1000000),
            rpd=model_config.get("rpd", 1000)
        )
    
    # 创建执行器
    retry_config = config.get("runtime", {}).get("retry", {})
    executor = PipelineExecutor(
        pipeline_config=pipeline_config,
        model_configs=model_configs,
        limiters=limiters,
        retry_config=retry_config
    )
    
    try:
        # 运行pipeline
        print("\n⏳ 开始执行...\n")
        results = await executor.run()
        
        # 显示结果
        print("\n" + "=" * 70)
        print("✅ 执行完成！")
        print("=" * 70)
        
        successful = sum(1 for r in results if not isinstance(r, Exception))
        failed = len(results) - successful
        
        print(f"成功: {successful}/{len(results)}")
        print(f"失败: {failed}/{len(results)}")
        
        # 显示保存的文件
        output_dir = Path(pipeline_config.get('output_dir', 'outputs'))
        if output_dir.exists():
            print(f"\n📂 保存的文件 ({output_dir}):")
            for file_path in sorted(output_dir.rglob("*")):
                if file_path.is_file():
                    size = file_path.stat().st_size
                    print(f"  • {file_path.relative_to(output_dir)} ({size:,} bytes)")
        
    finally:
        await executor.close()
        print("\n🔚 Pipeline执行器已关闭")


async def main():
    """主函数"""
    setup_logging()
    
    try:
        await run_pipeline_with_save()
    except FileNotFoundError as e:
        print(f"\n❌ 文件未找到: {e}")
        print("请确保在项目根目录运行此脚本")
    except KeyboardInterrupt:
        print("\n\n⚠️  用户中断")
    except Exception as e:
        print(f"\n❌ 错误: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    print("""
╔══════════════════════════════════════════════════════════════════════╗
║                  Pipeline 保存功能演示                                ║
║                                                                        ║
║  此示例展示如何使用Pipeline的自动保存功能:                             ║
║  • 自动保存步骤输出到文件                                              ║
║  • 支持多种格式 (JSON, TXT, Markdown)                                 ║
║  • 灵活的路径配置和字段选择                                            ║
║  • 批量生成内容并自动归档                                              ║
╚══════════════════════════════════════════════════════════════════════╝
    """)
    
    asyncio.run(main())

