#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试官方 Volcano Engine Seedream 4.0 SDK
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def test_sdk_import():
    """测试 SDK 导入"""
    print("\n" + "="*60)
    print("测试 1: SDK 导入")
    print("="*60)
    
    try:
        from volcenginesdkarkruntime import Ark
        print("✓ SDK 导入成功")
        return True
    except ImportError as e:
        print(f"✗ SDK 导入失败: {e}")
        return False


def test_client_initialization():
    """测试客户端初始化"""
    print("\n" + "="*60)
    print("测试 2: 客户端初始化")
    print("="*60)
    
    try:
        from volcenginesdkarkruntime import Ark
        
        api_key = os.environ.get("ARK_API_KEY")
        if not api_key:
            print("✗ 未设置 ARK_API_KEY 环境变量")
            print("  请在 .env 文件中配置: ARK_API_KEY=your_api_key")
            return False
        
        client = Ark(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=api_key
        )
        print("✓ 客户端初始化成功")
        print(f"  Base URL: https://ark.cn-beijing.volces.com/api/v3")
        print(f"  API Key: {api_key[:20]}...")
        return True
    except Exception as e:
        print(f"✗ 初始化失败: {e}")
        return False


def test_image_generation():
    """测试图片生成"""
    print("\n" + "="*60)
    print("测试 3: 图片生成请求")
    print("="*60)
    
    try:
        from volcenginesdkarkruntime import Ark
        
        api_key = os.environ.get("ARK_API_KEY")
        if not api_key:
            print("✗ 未设置 API 密钥")
            return False
        
        client = Ark(
            base_url="https://ark.cn-beijing.volces.com/api/v3",
            api_key=api_key
        )
        
        print("正在发送生成请求...")
        response = client.images.generate(
            model="doubao-seedream-4-0-250828",
            prompt="一只可爱的蓝色猫咪，坐在月光下，油画风格",
            size="2K",
            response_format="url",
            watermark=True
        )
        
        print("✓ 生成请求成功")
        print(f"  响应类型: {type(response)}")
        print(f"  响应内容: {response}")
        
        if hasattr(response, 'data') and response.data:
            print(f"  ✓ 返回数据: {response.data}")
        
        return True
    except Exception as e:
        print(f"✗ 生成失败: {e}")
        import traceback
        traceback.print_exc()
        return False


def main():
    """主测试函数"""
    print("\n" + "█"*60)
    print("█  官方 Volcano Engine Seedream 4.0 SDK 测试")
    print("█"*60)
    
    results = []
    
    # 测试 1: SDK 导入
    results.append(("SDK 导入", test_sdk_import()))
    
    if not results[-1][1]:
        print("\n✗ SDK 未安装，无法继续测试")
        return False
    
    # 测试 2: 客户端初始化
    results.append(("客户端初始化", test_client_initialization()))
    
    if not results[-1][1]:
        print("\n✗ 客户端初始化失败，无法继续测试")
        return False
    
    # 测试 3: 图片生成
    results.append(("图片生成", test_image_generation()))
    
    # 打印总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n测试结果: {passed}/{total} 通过\n")
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print("\n" + "█"*60)
    
    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
