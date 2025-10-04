"""
Google Gemini API客户端 (使用新版 google-genai)
"""
import asyncio
import logging
from typing import Dict, Any, Optional

try:
    from google import genai
    from google.genai import types
except ImportError:
    raise ImportError(
        "Gemini客户端需要安装 google-genai 包。\n"
        "请运行: pip install google-genai"
    )

from .base import BaseAPIClient

logger = logging.getLogger(__name__)


class GeminiClient(BaseAPIClient):
    """Google Gemini API客户端实现"""
    
    def __init__(self, model_config: Dict[str, Any], retry_config: Dict[str, Any]):
        super().__init__(model_config, retry_config)
        
        # 创建Gemini客户端（新版API）
        self.client = genai.Client(api_key=self.api_key)
        
        # Gemini特定配置（不设置默认值）
        self.temperature = model_config.get("temperature")
        self.max_output_tokens = model_config.get("max_tokens")
        self.top_p = model_config.get("top_p")
        self.top_k = model_config.get("top_k")
    
    async def call(self, prompt: str, image: Optional[Dict[str, Any]] = None, **kwargs) -> Dict[str, Any]:
        """
        调用Gemini API（支持文本和图片生成、图片输入）
        
        Args:
            prompt: 提示词
            image: 可选的图片数据，格式：
                   {
                       "data": bytes,  # 图片的二进制数据
                       "mime_type": str  # MIME类型，如 "image/png", "image/jpeg"
                   }
            **kwargs: 其他参数（如temperature, max_tokens等）
            
        Returns:
            API响应结果，可能包含文本和/或图片（inline_data）
        """
        async def _make_request():
            # 配置生成参数（新版API）- 只设置明确提供的参数
            config_params = {}
            
            # 从 kwargs 或实例配置中获取参数，只设置非 None 的值
            temperature = kwargs.get("temperature", self.temperature)
            if temperature is not None:
                config_params["temperature"] = temperature
            
            max_output_tokens = kwargs.get("max_tokens", self.max_output_tokens)
            if max_output_tokens is not None:
                config_params["max_output_tokens"] = max_output_tokens
            
            top_p = kwargs.get("top_p", self.top_p)
            if top_p is not None:
                config_params["top_p"] = top_p
            
            top_k = kwargs.get("top_k", self.top_k)
            if top_k is not None:
                config_params["top_k"] = top_k
            
            # 只在有参数时创建配置，否则使用 None
            config = types.GenerateContentConfig(**config_params) if config_params else None
            
            # 构建 contents（支持图片输入）
            if image:
                # 如果提供了图片，构建多部分内容
                image_data = image.get("data")
                mime_type = image.get("mime_type", "image/png")
                
                # 创建图片部分
                image_part = types.Part.from_bytes(
                    data=image_data,
                    mime_type=mime_type
                )
                
                # 创建文本部分
                text_part = types.Part.from_text(text=prompt)
                
                # 图片在前，文本在后
                contents = [image_part, text_part]
            else:
                # 只有文本
                contents = prompt
            
            # 调用Gemini API（新版异步）
            response = await self.client.aio.models.generate_content(
                    model=self.model_name,
                    contents=contents,
                    config=config
                )
            
            # 提取结果（支持文本和图片）
            content = ""
            images = []  # 存储图片的二进制数据
            
            # 调试日志
            logger.debug(f"Response type: {type(response)}")
            logger.debug(f"Has candidates: {hasattr(response, 'candidates')}")
            if hasattr(response, 'candidates'):
                logger.debug(f"Candidates count: {len(response.candidates) if response.candidates else 0}")
            
            # 处理响应的每个部分（添加防御性检查）
            if response.candidates and len(response.candidates) > 0:
                candidate = response.candidates[0]
                if candidate.content is not None and hasattr(candidate.content, 'parts'):
                    parts = candidate.content.parts
                    if parts is not None:
                        for part in parts:
                            if part.text is not None:
                                content += part.text
                            elif hasattr(part, 'inline_data') and part.inline_data is not None:
                                # 图片数据（二进制 bytes）
                                images.append(part.inline_data.data)
            
            # 如果没有文本但有响应，尝试获取文本
            if not content:
                try:
                    content = response.text if hasattr(response, 'text') and response.text else ""
                except:
                    content = ""
            
            # 提取token使用信息（新版API）
            if hasattr(response, 'usage_metadata') and response.usage_metadata:
                usage = response.usage_metadata
                self.last_tokens_used = {
                    "prompt_tokens": usage.prompt_token_count,
                    "completion_tokens": usage.candidates_token_count,
                    "total_tokens": usage.total_token_count
                }
            else:
                # 如果API没有返回token信息，使用估算
                prompt_tokens = self.estimate_tokens(prompt)
                completion_tokens = self.estimate_tokens(content) if content else 0
                self.last_tokens_used = {
                    "prompt_tokens": prompt_tokens,
                    "completion_tokens": completion_tokens,
                    "total_tokens": prompt_tokens + completion_tokens
                }
            
            # 获取完成原因
            finish_reason = "unknown"
            if response.candidates and len(response.candidates) > 0:
                if hasattr(response.candidates[0], 'finish_reason'):
                    finish_reason = str(response.candidates[0].finish_reason)
            
            # 构建返回结果
            result = {
                "content": content,
                "tokens": self.last_tokens_used,
                "model": self.model_name,
                "finish_reason": finish_reason
            }
            
            # 如果有图片，添加到结果中
            if images:
                if len(images) == 1:
                    result["image"] = images[0]  # 单张图片
                else:
                    result["images"] = images  # 多张图片
            
            return result
        
        # 使用基类的重试机制
        return await self._retry_wrapper(_make_request)
    
    async def close(self):
        """关闭Gemini客户端"""
        # 新版API客户端关闭
        if self.client is not None and hasattr(self.client, 'close'):
            try:
                close_method = getattr(self.client, 'close')
                if asyncio.iscoroutinefunction(close_method):
                    await close_method()
                elif callable(close_method):
                    close_method()
            except Exception as e:
                logger.debug(f"关闭客户端时出现警告: {e}")
            finally:
                self.client = None
        logger.info(f"{self.model_name} 客户端已关闭")

    
    def estimate_tokens(self, text: str) -> int:
        """
        估算Gemini模型的token数量
        新版API可以使用 count_tokens 方法进行精确计算
        """
        try:
            # 使用Gemini的精确token计数（新版API）
            count_result = self.client.models.count_tokens(
                model=self.model_name,
                contents=text
            )
            return count_result.total_tokens
        except Exception as e:
            logger.warning(f"无法精确计算tokens，使用估算: {e}")
            # 降级到简单估算
            return max(len(text) // 3, 1)
