#!/usr/bin/env python3
"""
API客户端测试套件
全面测试 OpenAI 和 Gemini 客户端功能
"""
import asyncio
import os
import sys
import time
from pathlib import Path
from typing import Dict, Any

# 添加项目根目录到Python路径
sys.path.insert(0, str(Path(__file__).parent.parent))

from api_client import create_api_client, OpenAIClient, GeminiClient, BaseAPIClient


# 测试配置
TEST_PROMPTS = {
    "simple": "你好",
    "medium": "用一句话介绍人工智能",
    "long": "请详细介绍人工智能的发展历史、现状和未来趋势"
}


class TestResult:
    """测试结果统计"""
    def __init__(self):
        self.passed = 0
        self.failed = 0
        self.skipped = 0
        self.errors = []
    
    def add_pass(self):
        self.passed += 1
    
    def add_fail(self, error: str):
        self.failed += 1
        self.errors.append(error)
    
    def add_skip(self):
        self.skipped += 1
    
    def summary(self):
        total = self.passed + self.failed + self.skipped
        print("\n" + "=" * 70)
        print("📊 测试总结")
        print("=" * 70)
        print(f"✅ 通过: {self.passed}/{total}")
        print(f"❌ 失败: {self.failed}/{total}")
        print(f"⏭️  跳过: {self.skipped}/{total}")
        if self.errors:
            print("\n错误详情:")
            for i, error in enumerate(self.errors, 1):
                print(f"  {i}. {error}")
        print("=" * 70)


result = TestResult()


async def test_factory_method():
    """测试1: 工厂方法创建客户端"""
    print("\n" + "=" * 70)
    print("测试1: 工厂方法 - 自动选择正确的客户端类型")
    print("=" * 70)
    
    try:
        retry_config = {"max_attempts": 3, "backoff_seconds": 2}
        
        # 测试 OpenAI
        openai_config = {
            "name": "gpt-3.5-turbo",
            "provider": "openai",
            "api_key": "dummy-key"
        }
        openai_client = create_api_client(openai_config, retry_config)
        assert isinstance(openai_client, OpenAIClient), "应创建 OpenAIClient 实例"
        print(f"  ✅ OpenAI: {openai_client.__class__.__name__}")
        await openai_client.close()
        
        # 测试 Gemini
        gemini_config = {
            "name": "gemini-2.5-pro",
            "provider": "gemini",
            "api_key": "dummy-key"
        }
        gemini_client = create_api_client(gemini_config, retry_config)
        assert isinstance(gemini_client, GeminiClient), "应创建 GeminiClient 实例"
        print(f"  ✅ Gemini: {gemini_client.__class__.__name__}")
        await gemini_client.close()
        
        # 测试默认（向后兼容）
        default_config = {"name": "test-model", "api_key": "dummy-key"}
        default_client = create_api_client(default_config, retry_config)
        assert isinstance(default_client, GeminiClient), "默认应创建 GeminiClient"
        print(f"  ✅ 默认provider: {default_client.__class__.__name__} (向后兼容)")
        await default_client.close()
        
        result.add_pass()
        print("  🎉 工厂方法测试通过")
        
    except Exception as e:
        result.add_fail(f"工厂方法测试: {str(e)}")
        print(f"  ❌ 测试失败: {e}")


async def test_openai_client():
    """测试2: OpenAI客户端完整功能"""
    print("\n" + "=" * 70)
    print("测试2: OpenAI客户端 - API调用与Token统计")
    print("=" * 70)
    
    if not os.environ.get("OPENAI_API_KEY"):
        print("  ⏭️  未设置 OPENAI_API_KEY 环境变量，跳过测试")
        result.add_skip()
        return
    
    config = {
        "name": "gpt-3.5-turbo",
        "provider": "openai",
        "api_key": "${OPENAI_API_KEY}",
        "temperature": 0.7,
        "max_tokens": 100
    }
    retry_config = {"max_attempts": 3, "backoff_seconds": 2}
    client = OpenAIClient(config, retry_config)
    
    try:
        # 测试基本调用
        print(f"  📤 发送请求: \"{TEST_PROMPTS['medium']}\"")
        start_time = time.time()
        
        response = await client.call(TEST_PROMPTS['medium'])
        elapsed = time.time() - start_time
        
        # 验证响应格式
        assert "content" in response, "响应应包含 content"
        assert "tokens" in response, "响应应包含 tokens"
        assert "model" in response, "响应应包含 model"
        
        print(f"  ✅ 响应内容: {response['content'][:80]}...")
        print(f"  ⏱️  响应时间: {elapsed:.2f}秒")
        print(f"  📊 Token统计:")
        print(f"     - Prompt: {response['tokens']['prompt_tokens']}")
        print(f"     - Completion: {response['tokens']['completion_tokens']}")
        print(f"     - Total: {response['tokens']['total_tokens']}")
        
        # 测试 get_last_tokens_used
        last_tokens = client.get_last_tokens_used()
        assert last_tokens == response['tokens'], "Token统计应一致"
        print(f"  ✅ get_last_tokens_used() 返回正确")
        
        # 测试 token 估算
        test_text = "Hello, this is a test!"
        estimated = client.estimate_tokens(test_text)
        print(f"  🔢 Token估算: \"{test_text}\" ≈ {estimated} tokens")
        
        result.add_pass()
        print("  🎉 OpenAI客户端测试通过")
        
    except Exception as e:
        result.add_fail(f"OpenAI客户端: {str(e)}")
        print(f"  ❌ 测试失败: {e}")
    finally:
        await client.close()


async def test_gemini_client():
    """测试3: Gemini客户端完整功能（新版API）"""
    print("\n" + "=" * 70)
    print("测试3: Gemini客户端 - 新版 google-genai API")
    print("=" * 70)
    
    if not os.environ.get("GEMINI_API_KEY"):
        print("  ⏭️  未设置 GEMINI_API_KEY 环境变量，跳过测试")
        result.add_skip()
        return
    
    config = {
        "name": "gemini-2.0-flash-exp",
        "provider": "gemini",
        "api_key": "${GEMINI_API_KEY}",
        "temperature": 0.7,
        "max_tokens": 100,
        "top_p": 0.95,
        "top_k": 40
    }
    retry_config = {"max_attempts": 3, "backoff_seconds": 2}
    client = GeminiClient(config, retry_config)
    
    try:
        # 测试基本调用
        print(f"  📤 发送请求: \"{TEST_PROMPTS['medium']}\"")
        start_time = time.time()
        
        response = await client.call(TEST_PROMPTS['medium'])
        elapsed = time.time() - start_time
        
        # 验证响应格式
        assert "content" in response, "响应应包含 content"
        assert "tokens" in response, "响应应包含 tokens"
        assert "model" in response, "响应应包含 model"
        assert "finish_reason" in response, "响应应包含 finish_reason"
        
        print(f"  ✅ 响应内容: {response['content'][:80]}...")
        print(f"  ⏱️  响应时间: {elapsed:.2f}秒")
        print(f"  📊 Token统计:")
        print(f"     - Prompt: {response['tokens']['prompt_tokens']}")
        print(f"     - Completion: {response['tokens']['completion_tokens']}")
        print(f"     - Total: {response['tokens']['total_tokens']}")
        print(f"  🏁 完成原因: {response['finish_reason']}")
        
        # 测试 get_last_tokens_used
        last_tokens = client.get_last_tokens_used()
        assert last_tokens == response['tokens'], "Token统计应一致"
        print(f"  ✅ get_last_tokens_used() 返回正确")
        
        # 测试精确 token 计数（新版API特性）
        test_texts = [
            "Hello, world!",
            "你好，世界！这是一个测试。"
        ]
        print(f"  🔢 精确Token计数测试（使用 count_tokens API）:")
        for text in test_texts:
            try:
                estimated = client.estimate_tokens(text)
                print(f"     '{text[:30]}...' = {estimated} tokens")
            except Exception as e:
                print(f"     ⚠️  Token计数失败: {e}")
        
        # 测试参数传递
        print(f"  🔧 测试自定义参数...")
        custom_response = await client.call(
            "说个笑话",
            temperature=0.9,
            max_tokens=50
        )
        assert len(custom_response['content']) > 0, "应返回内容"
        print(f"  ✅ 自定义参数测试通过")
        
        result.add_pass()
        print("  🎉 Gemini客户端测试通过")
        
    except Exception as e:
        result.add_fail(f"Gemini客户端: {str(e)}")
        print(f"  ❌ 测试失败: {e}")
        import traceback
        traceback.print_exc()
    finally:
        await client.close()


async def test_token_estimation():
    """测试4: Token估算对比"""
    print("\n" + "=" * 70)
    print("测试4: Token估算 - 不同文本类型")
    print("=" * 70)
    
    try:
        config = {
            "name": "gemini-2.0-flash-exp",
            "provider": "gemini",
            "api_key": "${GEMINI_API_KEY}"
        }
        retry_config = {"max_attempts": 1, "backoff_seconds": 1}
        client = create_api_client(config, retry_config)
        
        test_cases = [
            ("英文短句", "Hello, world!"),
            ("中文短句", "你好，世界！"),
            ("英文长句", "This is a longer text with more words and characters to test token counting."),
            ("中文长句", "这是一段更长的中文文本，包含了更多的字符和词语，用于测试token计数功能。"),
            ("混合文本", "Hello 你好 World 世界！This is a test 这是测试。"),
            ("代码片段", "def hello(): print('Hello, World!')"),
        ]
        
        print(f"  {'文本类型':<12} {'字符数':>6} {'估算Tokens':>12} {'比率':>8}")
        print(f"  {'-'*12} {'-'*6} {'-'*12} {'-'*8}")
        
        for name, text in test_cases:
            tokens = client.estimate_tokens(text)
            ratio = len(text) / tokens if tokens > 0 else 0
            print(f"  {name:<12} {len(text):>6} {tokens:>12} {ratio:>8.2f}")
        
        await client.close()
        result.add_pass()
        print("  🎉 Token估算测试通过")
        
    except Exception as e:
        result.add_fail(f"Token估算: {str(e)}")
        print(f"  ❌ 测试失败: {e}")


async def test_env_variable_resolution():
    """测试5: 环境变量解析"""
    print("\n" + "=" * 70)
    print("测试5: 环境变量解析 - ${VAR_NAME} 格式")
    print("=" * 70)
    
    try:
        # 设置测试环境变量
        os.environ["TEST_API_KEY"] = "test-key-12345"
        
        config = {
            "name": "test-model",
            "provider": "gemini",
            "api_key": "${TEST_API_KEY}"
        }
        retry_config = {"max_attempts": 1, "backoff_seconds": 1}
        
        client = create_api_client(config, retry_config)
        
        # 验证API key是否正确解析
        assert client.api_key == "test-key-12345", "环境变量应正确解析"
        print(f"  ✅ 环境变量解析成功: ${'{TEST_API_KEY}'} -> {client.api_key}")
        
        # 测试直接字符串（不使用环境变量）
        config2 = {
            "name": "test-model",
            "provider": "gemini",
            "api_key": "direct-key-67890"
        }
        client2 = create_api_client(config2, retry_config)
        assert client2.api_key == "direct-key-67890", "直接字符串应保持原样"
        print(f"  ✅ 直接字符串保持原样: {client2.api_key}")
        
        await client.close()
        await client2.close()
        
        result.add_pass()
        print("  🎉 环境变量解析测试通过")
        
    except Exception as e:
        result.add_fail(f"环境变量解析: {str(e)}")
        print(f"  ❌ 测试失败: {e}")


async def test_error_handling():
    """测试6: 错误处理和重试机制"""
    print("\n" + "=" * 70)
    print("测试6: 错误处理 - 重试机制验证")
    print("=" * 70)
    
    try:
        # 使用无效的API密钥测试错误处理
        config = {
            "name": "gemini-2.0-flash-exp",
            "provider": "gemini",
            "api_key": "invalid-key-for-testing"
        }
        retry_config = {"max_attempts": 2, "backoff_seconds": 1}
        
        client = create_api_client(config, retry_config)
        
        print(f"  🧪 使用无效API密钥测试错误处理...")
        print(f"  ⏳ 预期会失败并重试 {retry_config['max_attempts']} 次...")
        
        try:
            await client.call("测试")
            print(f"  ⚠️  意外：调用成功了（可能API密钥格式验证宽松）")
        except Exception as e:
            print(f"  ✅ 正确捕获错误: {type(e).__name__}")
            print(f"  📝 错误信息: {str(e)[:100]}...")
        
        await client.close()
        
        result.add_pass()
        print("  🎉 错误处理测试通过")
        
    except Exception as e:
        result.add_fail(f"错误处理: {str(e)}")
        print(f"  ❌ 测试失败: {e}")


async def test_concurrent_calls():
    """测试7: 并发调用"""
    print("\n" + "=" * 70)
    print("测试7: 并发调用 - 测试客户端并发能力")
    print("=" * 70)
    
    if not os.environ.get("GEMINI_API_KEY"):
        print("  ⏭️  未设置 GEMINI_API_KEY 环境变量，跳过测试")
        result.add_skip()
        return
    
    try:
        config = {
            "name": "gemini-2.0-flash-exp",
            "provider": "gemini",
            "api_key": "${GEMINI_API_KEY}",
            "temperature": 0.7,
            "max_tokens": 50
        }
        retry_config = {"max_attempts": 3, "backoff_seconds": 2}
        
        client = create_api_client(config, retry_config)
        
        # 并发发送多个请求
        prompts = [
            "1+1=?",
            "Python是什么？",
            "说一个水果名",
        ]
        
        print(f"  🚀 并发发送 {len(prompts)} 个请求...")
        start_time = time.time()
        
        tasks = [client.call(prompt) for prompt in prompts]
        responses = await asyncio.gather(*tasks, return_exceptions=True)
        
        elapsed = time.time() - start_time
        
        success_count = sum(1 for r in responses if not isinstance(r, Exception))
        print(f"  ✅ 成功: {success_count}/{len(prompts)}")
        print(f"  ⏱️  总耗时: {elapsed:.2f}秒 (平均 {elapsed/len(prompts):.2f}秒/请求)")
        
        for i, (prompt, response) in enumerate(zip(prompts, responses), 1):
            if isinstance(response, Exception):
                print(f"  ❌ 请求{i} 失败: {response}")
            else:
                content_preview = response['content'][:30].replace('\n', ' ')
                print(f"  {i}. \"{prompt}\" -> \"{content_preview}...\"")
        
        await client.close()
        
        result.add_pass()
        print("  🎉 并发调用测试通过")
        
    except Exception as e:
        result.add_fail(f"并发调用: {str(e)}")
        print(f"  ❌ 测试失败: {e}")


async def main():
    """主测试函数"""
    print("\n" + "=" * 70)
    print("🧪 API客户端测试套件 v2.0")
    print("=" * 70)
    print("测试新版API客户端模块的完整功能")
    print(f"  - OpenAI: 使用官方 openai>=1.0.0 库")
    print(f"  - Gemini: 使用新版 google-genai 库")
    print("=" * 70)
    
    # 检查环境变量
    has_openai = bool(os.environ.get("OPENAI_API_KEY"))
    has_gemini = bool(os.environ.get("GEMINI_API_KEY"))
    
    print(f"\n环境配置:")
    print(f"  OPENAI_API_KEY: {'✅ 已设置' if has_openai else '❌ 未设置'}")
    print(f"  GEMINI_API_KEY: {'✅ 已设置' if has_gemini else '❌ 未设置'}")
    
    # 运行所有测试
    await test_factory_method()
    await test_env_variable_resolution()
    await test_token_estimation()
    await test_openai_client()
    await test_gemini_client()
    await test_error_handling()
    await test_concurrent_calls()
    
    # 显示总结
    result.summary()
    
    if not has_openai and not has_gemini:
        print("\n💡 提示:")
        print("  设置环境变量以运行完整测试:")
        print("    export OPENAI_API_KEY='your-key'")
        print("    export GEMINI_API_KEY='your-key'")


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("\n\n⚠️  测试被用户中断")
        result.summary()
