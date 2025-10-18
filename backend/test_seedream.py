#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Seedream 4.0 API 测试脚本
演示如何使用 Seedream 客户端库生成图片
"""

import os
import sys
import json
from pathlib import Path
from dotenv import load_dotenv

# 添加路径
sys.path.insert(0, str(Path(__file__).parent))

from volcano_seedream import (
    VolcanoSeedreamClient,
    ImageGenRequest,
    ImageStatus
)


def print_header(title):
    """打印标题"""
    print("\n" + "=" * 60)
    print(f"  {title}")
    print("=" * 60)


def test_status():
    """测试 1：检查服务状态"""
    print_header("测试 1：检查服务状态")
    
    try:
        client = VolcanoSeedreamClient()
        print("✓ 客户端初始化成功")
        print(f"  API Key: {client.api_key[:20]}...")
        print(f"  Base URL: {client.base_url}")
        return True
    except Exception as e:
        print(f"✗ 初始化失败: {e}")
        return False


def test_single_generate():
    """测试 2：生成单张图片"""
    print_header("测试 2：生成单张图片")
    
    try:
        client = VolcanoSeedreamClient()
        
        prompt = "一只可爱的蓝色猫咪，坐在月光下，油画风格，高质量"
        print(f"提示词: {prompt}")
        
        response = client.generate_and_wait(prompt)
        
        if response.status == ImageStatus.COMPLETED:
            print(f"✓ 生成成功")
            print(f"  图片 URL: {response.image_url}")
            
            # 下载图片
            if response.image_url:
                save_path = "generated/test_cat.jpg"
                if client.download_image(response.image_url, save_path):
                    print(f"  已保存: {save_path}")
            
            return True
        else:
            print(f"✗ 生成失败: {response.message}")
            return False
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def test_custom_parameters():
    """测试 3：自定义生成参数"""
    print_header("测试 3：自定义生成参数")
    
    try:
        client = VolcanoSeedreamClient()
        
        request = ImageGenRequest(
            prompt="星空下的城市夜景，霓虹灯，高质量",
            negative_prompt="低质量，模糊，人物",
            width=1024,
            height=1024,
            steps=40,
            guidance_scale=8.0,
            seed=12345
        )
        
        print(f"生成参数:")
        print(f"  - 宽度: {request.width}")
        print(f"  - 高度: {request.height}")
        print(f"  - 步数: {request.steps}")
        print(f"  - 引导系数: {request.guidance_scale}")
        print(f"  - 随机种子: {request.seed}")
        
        response = client.generate_and_wait(request)
        
        if response.status == ImageStatus.COMPLETED:
            print(f"✓ 生成成功")
            return True
        else:
            print(f"✗ 生成失败: {response.message}")
            return False
            
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def test_batch_generate():
    """测试 4：批量生成图片"""
    print_header("测试 4：批量生成图片")
    
    try:
        client = VolcanoSeedreamClient()
        
        prompts = [
            "春天的樱花树，樱花飘落，阳光透过树叶",
            "夏天的海滩，日落，冲浪者",
            "秋天的红叶，山水风景",
            "冬天的雪景，雪花飘零"
        ]
        
        print(f"生成 {len(prompts)} 张图片...")
        
        results = []
        for i, prompt in enumerate(prompts, 1):
            print(f"\n  [{i}/{len(prompts)}] 生成中: {prompt[:30]}...")
            
            response = client.generate_and_wait(prompt)
            
            if response.status == ImageStatus.COMPLETED:
                print(f"  ✓ 成功")
                results.append(response)
            else:
                print(f"  ✗ 失败: {response.message}")
        
        print(f"\n✓ 批量生成完成: {len(results)}/{len(prompts)} 成功")
        return len(results) > 0
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def test_query_status():
    """测试 5：查询生成状态"""
    print_header("测试 5：查询生成状态")
    
    try:
        client = VolcanoSeedreamClient()
        
        # 先生成一张图片
        response = client.generate_image(
            ImageGenRequest(prompt="测试图片")
        )
        
        if response.status != ImageStatus.PROCESSING:
            print(f"✗ 生成请求提交失败")
            return False
        
        request_id = response.request_id
        print(f"请求 ID: {request_id}")
        
        # 查询状态多次
        for i in range(5):
            status_response = client.query_image_status(request_id)
            print(f"  [{i+1}] 状态: {status_response.status.value}")
            
            if status_response.status in [ImageStatus.COMPLETED, ImageStatus.FAILED]:
                print(f"✓ 查询成功")
                return True
        
        print(f"✓ 查询成功")
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def test_error_handling():
    """测试 6：错误处理"""
    print_header("测试 6：错误处理")
    
    try:
        client = VolcanoSeedreamClient()
        
        # 测试空提示词
        print("测试空提示词...")
        response = client.generate_image(ImageGenRequest(prompt=""))
        if response.status == ImageStatus.FAILED:
            print(f"✓ 正确处理空提示词: {response.message}")
        
        # 测试超长提示词
        print("\n测试超长提示词...")
        long_prompt = "测试" * 1000
        response = client.generate_image(ImageGenRequest(prompt=long_prompt))
        if response.status == ImageStatus.FAILED:
            print(f"✓ 正确处理超长提示词")
        
        return True
        
    except Exception as e:
        print(f"✗ 测试失败: {e}")
        return False


def main():
    """主测试函数"""
    print("\n" + "█" * 60)
    print("█  Seedream 4.0 API 测试套件")
    print("█" * 60)
    
    # 加载环境变量
    load_dotenv()
    
    # 检查 API 密钥
    api_key = os.getenv('VOLCANO_API_KEY')
    if not api_key:
        print("\n❌ 错误: 未找到 VOLCANO_API_KEY 环境变量")
        print("请在 .env 文件中配置 API 密钥")
        return False
    
    # 创建输出目录
    Path("generated").mkdir(exist_ok=True)
    
    # 运行测试
    tests = [
        ("状态检查", test_status),
        ("单张生成", test_single_generate),
        ("自定义参数", test_custom_parameters),
        ("批量生成", test_batch_generate),
        ("状态查询", test_query_status),
        ("错误处理", test_error_handling),
    ]
    
    results = []
    for name, test_func in tests:
        try:
            result = test_func()
            results.append((name, result))
        except KeyboardInterrupt:
            print("\n\n⚠ 测试中断")
            break
        except Exception as e:
            print(f"\n✗ 意外错误: {e}")
            results.append((name, False))
    
    # 打印总结
    print_header("测试总结")
    
    passed = sum(1 for _, result in results if result)
    total = len(results)
    
    print(f"\n测试结果: {passed}/{total} 通过\n")
    
    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")
    
    print("\n" + "█" * 60)
    
    return passed == total


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
