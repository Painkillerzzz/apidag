"""
API客户端基类 - 定义通用接口和行为
"""
import asyncio
import logging
import os
from typing import Dict, Any, Optional
from abc import ABC, abstractmethod

logger = logging.getLogger(__name__)


class BaseAPIClient(ABC):
    """API客户端基类，定义通用接口"""
    
    def __init__(self, model_config: Dict[str, Any], retry_config: Dict[str, Any]):
        self.model_name = model_config.get("name", "unknown")
        self.model_type = model_config.get("type", "text")
        self.api_key = self._resolve_api_key(model_config.get("api_key", ""))
        
        self.max_attempts = retry_config.get("max_attempts", 3)
        self.backoff_seconds = retry_config.get("backoff_seconds", 2)
        
        # 用于存储最近一次API调用的token使用信息
        self.last_tokens_used: Optional[Dict[str, int]] = None
        
        logger.info(f"初始化 {self.__class__.__name__}: {self.model_name}")
    
    def _resolve_api_key(self, key_value: str) -> str:
        """解析API key，支持环境变量"""
        if key_value.startswith("${") and key_value.endswith("}"):
            env_var = key_value[2:-1]
            return os.environ.get(env_var, "")
        return key_value
    
    @abstractmethod
    async def call(self, prompt: str, image: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        """
        调用API（抽象方法，由子类实现）
        
        Args:
            prompt: 提示词
            image: 可选的图片数据，格式：
                   {
                       "data": bytes,  # 图片的二进制数据
                       "mime_type": str  # MIME类型，如 "image/png", "image/jpeg"
                   }
                   或者支持多张图片的列表格式
            **kwargs: 其他参数
            
        Returns:
            API响应结果，格式：
            {
                "content": "生成的内容",
                "tokens": {
                    "prompt_tokens": 100,
                    "completion_tokens": 50,
                    "total_tokens": 150
                }
            }
        """
        pass
    
    @abstractmethod
    async def close(self):
        """关闭客户端，释放资源（抽象方法，由子类实现）"""
        pass
    
    def estimate_tokens(self, text: str) -> int:
        """
        估算文本的token数量
        粗略估计：英文约4字符=1token，中文约1.5字符=1token
        
        注：子类可以覆盖此方法使用更精确的token计算
        """
        # 简单估算
        return max(len(text) // 3, 100)  # 最少100 tokens
    
    def get_last_tokens_used(self) -> Optional[Dict[str, int]]:
        """
        获取最近一次API调用的token使用信息
        
        Returns:
            包含 prompt_tokens, completion_tokens, total_tokens 的字典
        """
        return self.last_tokens_used
    
    async def _retry_wrapper(self, func, *args, **kwargs):
        """
        通用重试包装器
        
        Args:
            func: 要执行的异步函数
            *args, **kwargs: 传递给函数的参数
            
        Returns:
            函数执行结果
        """
        for attempt in range(self.max_attempts):
            try:
                logger.info(f"调用 {self.model_name} (尝试 {attempt + 1}/{self.max_attempts})")
                result = await func(*args, **kwargs)
                logger.info(f"{self.model_name} 调用成功")
                return result
            
            except asyncio.TimeoutError:
                logger.warning(f"{self.model_name} 请求超时")
                if attempt < self.max_attempts - 1:
                    await asyncio.sleep(self.backoff_seconds)
                    continue
                else:
                    raise
            
            except Exception as e:
                logger.error(f"{self.model_name} 调用出错: {str(e)}")
                if attempt < self.max_attempts - 1:
                    # 指数退避
                    wait_time = self.backoff_seconds * (2 ** attempt)
                    await asyncio.sleep(wait_time)
                    continue
                else:
                    raise
        
        raise Exception(f"API调用失败，已重试{self.max_attempts}次")

