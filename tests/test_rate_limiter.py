"""
RateLimiter单元测试
"""
import asyncio
import time
import pytest

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from rate_limiter import RateLimiter


@pytest.mark.asyncio
async def test_rpm_limit():
    """测试RPM限制"""
    limiter = RateLimiter(rpm=10, tpm=1000000)
    
    # 快速发送10个请求（应该都能通过）
    start = time.time()
    for _ in range(10):
        await limiter.acquire(100)
    elapsed = time.time() - start
    
    # 应该很快完成
    assert elapsed < 1.0
    
    # 第11个请求应该被限流
    start = time.time()
    await limiter.acquire(100)
    elapsed = time.time() - start
    
    # 应该等待了一段时间
    assert elapsed > 0.5  # 至少等待0.5秒


@pytest.mark.asyncio
async def test_tpm_limit():
    """测试TPM限制"""
    limiter = RateLimiter(rpm=1000, tpm=5000)
    
    # 发送接近上限的tokens
    await limiter.acquire(4000)
    
    # 再发送超过上限的应该被限流
    start = time.time()
    await limiter.acquire(2000)  # 总共6000，超过5000
    elapsed = time.time() - start
    
    # 应该等待了一段时间
    assert elapsed > 0.5


@pytest.mark.asyncio
async def test_status():
    """测试状态查询"""
    limiter = RateLimiter(rpm=100, tpm=10000)
    
    # 发送一些请求
    await limiter.acquire(1000)
    await limiter.acquire(2000)
    
    # 查询状态
    status = limiter.get_status()
    
    assert status['rpm_used'] == 2
    assert status['rpm_limit'] == 100
    assert status['tpm_used'] == 3000
    assert status['tpm_limit'] == 10000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])

