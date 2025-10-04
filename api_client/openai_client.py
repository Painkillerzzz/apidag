"""
OpenAI API客户端
"""
import asyncio
import logging
from typing import Dict, Any, Optional

try:
    from openai import AsyncOpenAI
except ImportError:
    raise ImportError(
        "OpenAI客户端需要安装 openai 包。\n"
        "请运行: pip install openai>=1.0.0"
    )

from .base import BaseAPIClient

logger = logging.getLogger(__name__)


class OpenAIClient(BaseAPIClient):
    """OpenAI API客户端实现"""
    
    def __init__(self, model_config: Dict[str, Any], retry_config: Dict[str, Any]):
        super().__init__(model_config, retry_config)
        
        # 初始化OpenAI客户端
        self.client = AsyncOpenAI(api_key=self.api_key)
        
        # OpenAI特定配置
        self.temperature = model_config.get("temperature", 0.7)
        self.max_tokens = model_config.get("max_tokens", 1000)
    
    async def call(self, prompt: str, image: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        """
        调用OpenAI API
        
        Args:
            prompt: 提示词
            image: 可选的图片数据（OpenAI vision models支持）
            **kwargs: 其他参数（如temperature, max_tokens等）
            
        Returns:
            API响应结果
        """
        async def _make_request():
            # 合并默认配置和传入参数
            temperature = kwargs.get("temperature", self.temperature)
            max_tokens = kwargs.get("max_tokens", self.max_tokens)
            
            # 构建消息内容
            if image:
                # 支持图片输入（Vision API）
                import base64
                image_data = image.get("data")
                mime_type = image.get("mime_type", "image/png")
                
                # 转换为 base64
                if isinstance(image_data, bytes):
                    base64_image = base64.b64encode(image_data).decode('utf-8')
                else:
                    base64_image = image_data
                
                message_content = [
                    {"type": "text", "text": prompt},
                    {
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{mime_type};base64,{base64_image}"
                        }
                    }
                ]
            else:
                message_content = prompt
            
            # 调用OpenAI API
            response = await self.client.chat.completions.create(
                model=self.model_name,
                messages=[
                    {"role": "user", "content": message_content}
                ],
                temperature=temperature,
                max_tokens=max_tokens,
                **{k: v for k, v in kwargs.items() 
                   if k not in ["temperature", "max_tokens"]}
            )
            
            # 提取结果和token信息
            content = response.choices[0].message.content
            
            # 存储token使用信息
            if response.usage:
                self.last_tokens_used = {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens
                }
            else:
                # 如果API没有返回token信息，使用估算
                prompt_tokens = self.estimate_tokens(prompt)
                completion_tokens = self.estimate_tokens(content)
                self.last_tokens_used = {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens
                }
            
            return {
                "content": content,
                "tokens": self.last_tokens_used,
                "model": self.model_name,
                "finish_reason": response.choices[0].finish_reason
            }
        
        # 使用基类的重试机制
        return await self._retry_wrapper(_make_request)
    
    async def close(self):
        """关闭OpenAI客户端"""
        if hasattr(self.client, 'close'):
            await self.client.close()
        logger.info(f"{self.model_name} 客户端已关闭")
    
    def estimate_tokens(self, text: str) -> int:
        """
        估算OpenAI模型的token数量
        使用tiktoken库可以更精确，但这里使用简单估算
        英文约4字符=1token
        """
        # 简单估算，可以使用tiktoken进行精确计算
        return max(len(text) // 4, 1)
