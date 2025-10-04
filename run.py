"""
API DAG - 高并发API调用工具
支持复杂的Pipeline定义，在速率限制下高效执行
"""
import asyncio
import logging
import sys
import os
from pathlib import Path

import yaml

from rate_limiter import RateLimiter
from pipeline_executor import PipelineExecutor


def setup_logging(config: dict):
    """配置日志系统"""
    runtime_config = config.get("runtime", {})
    log_config = runtime_config.get("logging", {})
    
    log_level = getattr(logging, log_config.get("level", "INFO"))
    log_file = log_config.get("file", "logs/runtime.log")
    
    # 确保日志目录存在
    Path(log_file).parent.mkdir(parents=True, exist_ok=True)
    
    # 配置日志
    logging.basicConfig(
        level=log_level,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.FileHandler(log_file, encoding='utf-8'),
            logging.StreamHandler(sys.stdout)
        ]
    )


async def main():
    """主函数"""
    
    # 1. 加载配置文件
    config_path = os.environ.get("CONFIG_PATH", "config.yaml")
    pipeline_path = os.environ.get("PIPELINE_PATH", "example_pipeline/comic_generation.yaml")
    
    print(f"📖 加载配置: {config_path}")
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    print(f"📖 加载Pipeline: {pipeline_path}")
    with open(pipeline_path, 'r', encoding='utf-8') as f:
        pipeline = yaml.safe_load(f)
    
    # 2. 初始化日志
    setup_logging(config)
    logger = logging.getLogger(__name__)
    
    logger.info("=" * 60)
    logger.info(f"开始执行Pipeline: {pipeline.get('name', 'unnamed')}")
    logger.info(f"描述: {pipeline.get('description', 'N/A')}")
    logger.info("=" * 60)
    
    # 3. 初始化速率限制器
    logger.info("初始化速率限制器...")
    limiters = {}
    for model_name, model_config in config["models"].items():
        limiters[model_name] = RateLimiter(
            rpm=model_config["rpm"],
            tpm=model_config["tpm"],
            rpd=model_config.get("rpd")
        )
    
    # 4. 初始化执行器
    logger.info("初始化Pipeline执行器...")
    executor = PipelineExecutor(
        pipeline_config=pipeline,
        model_configs=config["models"],
        limiters=limiters,
        retry_config=config["runtime"].get("retry", {})
    )
    
    # 5. 执行Pipeline
    try:
        logger.info("开始执行Pipeline...")
        results = await executor.run()
        
        logger.info("=" * 60)
        logger.info("Pipeline执行完成！")
        logger.info(f"总共处理: {len(results)} 组")
        logger.info("=" * 60)
        
        # 打印速率限制器状态
        for model_name, limiter in limiters.items():
            status = limiter.get_status()
            logger.info(f"{model_name} 使用情况:")
            logger.info(f"  RPM: {status['rpm_used']}/{status['rpm_limit']}")
            logger.info(f"  TPM: {status['tpm_used']}/{status['tpm_limit']}")
            if status['rpd_used'] is not None:
                logger.info(f"  RPD: {status['rpd_used']}/{status['rpd_limit']}")
        
        return results
        
    except Exception as e:
        logger.error(f"Pipeline执行失败: {str(e)}", exc_info=True)
        raise
    
    finally:
        # 清理资源
        await executor.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n⚠️  用户中断执行")
        sys.exit(0)
    except Exception as e:
        print(f"❌ 执行失败: {str(e)}")
        sys.exit(1)
