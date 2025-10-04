"""
速率限制器 - 支持RPM、TPM、RPD多维度限流
使用滑动窗口算法精确控制API调用速率
"""
import asyncio
import time
from collections import deque
from typing import Optional
import logging

logger = logging.getLogger(__name__)


class RateLimiter:
    """
    多维度速率限制器
    支持：
    - RPM (Requests Per Minute)
    - TPM (Tokens Per Minute)
    - RPD (Requests Per Day)
    """
    
    def __init__(self, rpm: int, tpm: int, rpd: Optional[int] = None):
        self.rpm = rpm
        self.tpm = tpm
        self.rpd = rpd
        
        # 滑动窗口：记录 (timestamp, token_count)
        self.request_window = deque()  # 1分钟窗口
        self.token_window = deque()    # 1分钟窗口
        self.daily_window = deque()    # 1天窗口
        
        # 用于同步的锁
        self._lock = asyncio.Lock()
        
        logger.info(f"初始化限流器: RPM={rpm}, TPM={tpm}, RPD={rpd}")
    
    async def acquire(self, estimated_tokens: int = 1000):
        """
        获取调用许可，会等待直到满足所有速率限制
        
        Args:
            estimated_tokens: 预估此次请求会消耗的token数量
        """
        async with self._lock:
            while True:
                now = time.time()
                
                # 清理过期的窗口数据
                self._clean_windows(now)
                
                # 检查各项限制
                can_proceed = True
                wait_time = 0
                
                # 检查 RPM
                if len(self.request_window) >= self.rpm:
                    oldest_request = self.request_window[0]
                    wait_time = max(wait_time, 60 - (now - oldest_request))
                    can_proceed = False
                
                # 检查 TPM
                current_tokens = sum(tokens for _, tokens in self.token_window)
                if current_tokens + estimated_tokens > self.tpm:
                    if self.token_window:
                        oldest_token_time = self.token_window[0][0]
                        wait_time = max(wait_time, 60 - (now - oldest_token_time))
                    can_proceed = False
                
                # 检查 RPD
                if self.rpd and len(self.daily_window) >= self.rpd:
                    oldest_daily = self.daily_window[0]
                    wait_time = max(wait_time, 86400 - (now - oldest_daily))
                    can_proceed = False
                
                if can_proceed:
                    # 记录本次请求
                    self.request_window.append(now)
                    self.token_window.append((now, estimated_tokens))
                    if self.rpd:
                        self.daily_window.append(now)
                    
                    logger.debug(
                        f"获得许可: 当前 RPM={len(self.request_window)}/{self.rpm}, "
                        f"TPM={current_tokens + estimated_tokens}/{self.tpm}, "
                        f"RPD={len(self.daily_window) if self.rpd else 'N/A'}/{self.rpd}"
                    )
                    return
                else:
                    # 需要等待
                    logger.debug(f"速率限制，等待 {wait_time:.2f} 秒")
                    await asyncio.sleep(min(wait_time, 1))  # 最多等1秒后重试
    
    def _clean_windows(self, now: float):
        """清理滑动窗口中过期的数据"""
        # 清理1分钟窗口
        while self.request_window and now - self.request_window[0] > 60:
            self.request_window.popleft()
        
        while self.token_window and now - self.token_window[0][0] > 60:
            self.token_window.popleft()
        
        # 清理1天窗口
        if self.rpd:
            while self.daily_window and now - self.daily_window[0] > 86400:
                self.daily_window.popleft()
    
    def get_status(self) -> dict:
        """获取当前限流器状态"""
        now = time.time()
        self._clean_windows(now)
        
        current_tokens = sum(tokens for _, tokens in self.token_window)
        
        return {
            "rpm_used": len(self.request_window),
            "rpm_limit": self.rpm,
            "tpm_used": current_tokens,
            "tpm_limit": self.tpm,
            "rpd_used": len(self.daily_window) if self.rpd else None,
            "rpd_limit": self.rpd
        }

