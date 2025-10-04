"""
API客户端模块 - 支持多种AI API提供商
"""
from .base import BaseAPIClient
from .openai_client import OpenAIClient
from .gemini_client import GeminiClient

# 为了向后兼容，提供默认的APIClient
# 可以根据配置自动选择合适的客户端
from typing import Dict, Any


def create_api_client(model_config: Dict[str, Any], retry_config: Dict[str, Any]) -> BaseAPIClient:
    """
    工厂方法：根据配置创建合适的API客户端
    
    Args:
        model_config: 模型配置，需包含 'provider' 字段
        retry_config: 重试配置
        
    Returns:
        对应的API客户端实例
    """
    provider = model_config.get("provider", "").lower()
    
    if provider == "openai":
        return OpenAIClient(model_config, retry_config)
    elif provider == "gemini" or provider == "google":
        return GeminiClient(model_config, retry_config)
    else:
        # 默认使用Gemini（向后兼容）
        return GeminiClient(model_config, retry_config)


# 导出所有客户端类
__all__ = [
    "BaseAPIClient",
    "OpenAIClient", 
    "GeminiClient",
    "create_api_client"
]

