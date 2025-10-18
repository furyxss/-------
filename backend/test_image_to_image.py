#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试图文生图功能
"""

import requests
import json
from dotenv import load_dotenv
import os

# 加载环境变量
load_dotenv()

API_BASE = 'http://localhost:5000/api/seedream'

def test_image_to_image():
    """测试图文生图功能"""
    print("\n" + "="*60)
    print("测试图文生图功能")
    print("="*60)
    
    # 检查后端服务
    try:
        status_response = requests.get(f'{API_BASE}/status')
        status_data = status_response.json()
        
        if not status_data.get('available'):
            print("❌ Seedream 服务未初始化")
            return False
        
        print("✓ Seedream 服务已就绪")
    except Exception as e:
        print(f"❌ 无法连接到后端服务: {e}")
        return False
    
    # 测试图文生图
    print("\n测试场景：修改产品标签")
    print("-" * 60)
    
    # 使用一个公开的参考图片 URL（这里用一个简单的示例）
    # 在实际使用中，你需要提供真实的图片 URL
    reference_image_url = "https://ark-project.tos-cn-beijing.volces.com/doc_image/seedream4_imageToimage.png"
    
    request_data = {
        "prompt": "将材料信息改为 PLA 黑色，喷嘴温度 200-220°C，热床温度 50-60°C",
        "image": reference_image_url,
        "size": "2K",
        "watermark": True
    }
    
    print(f"请求数据：")
    print(f"  生成模式: 图文生图")
    print(f"  参考图片: {reference_image_url[:50]}...")
    print(f"  提示词: {request_data['prompt']}")
    print(f"  图片尺寸: {request_data['size']}")
    
    print("\n正在发送请求...")
    
    try:
        response = requests.post(
            f'{API_BASE}/generate',
            json=request_data,
            timeout=60
        )
        
        result = response.json()
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        if result.get('status') == 'completed':
            print(f"\n✓ 图文生图成功！")
            if result.get('image_url'):
                print(f"  生成的图片 URL: {result['image_url']}")
            if result.get('mode'):
                print(f"  生成模式: {result['mode']}")
            return True
        else:
            print(f"\n⚠ 生成状态: {result.get('status')}")
            print(f"  消息: {result.get('message')}")
            return False
    
    except Exception as e:
        print(f"\n❌ 请求失败: {e}")
        return False


def test_text_to_image():
    """测试文本生图功能"""
    print("\n" + "="*60)
    print("测试文本生图功能")
    print("="*60)
    
    request_data = {
        "prompt": "一个专业的3D打印机耗材标签，黑色背景，白色文字，包含参数信息",
        "size": "2K",
        "watermark": True
    }
    
    print(f"请求数据：")
    print(f"  生成模式: 文本生图")
    print(f"  提示词: {request_data['prompt']}")
    
    print("\n正在发送请求...")
    
    try:
        response = requests.post(
            f'{API_BASE}/generate',
            json=request_data,
            timeout=60
        )
        
        result = response.json()
        
        print(f"\n响应状态码: {response.status_code}")
        print(f"响应内容:")
        print(json.dumps(result, indent=2, ensure_ascii=False))
        
        if result.get('status') == 'completed':
            print(f"\n✓ 文本生图成功！")
            if result.get('image_url'):
                print(f"  生成的图片 URL: {result['image_url']}")
            if result.get('mode'):
                print(f"  生成模式: {result['mode']}")
            return True
        else:
            print(f"\n⚠ 生成状态: {result.get('status')}")
            return False
    
    except Exception as e:
        print(f"\n❌ 请求失败: {e}")
        return False


def main():
    """主测试函数"""
    print("\n" + "█"*60)
    print("█  Seedream 4.0 图文生图 + 文本生图测试")
    print("█"*60)
    
    # 测试文本生图
    text_result = test_text_to_image()
    
    # 测试图文生图
    image_result = test_image_to_image()
    
    # 总结
    print("\n" + "="*60)
    print("测试总结")
    print("="*60)
    
    print(f"\n文本生图: {'✓ 通过' if text_result else '✗ 失败'}")
    print(f"图文生图: {'✓ 通过' if image_result else '✗ 失败'}")
    
    if text_result and image_result:
        print("\n✅ 所有功能测试通过！")
    else:
        print("\n⚠️ 部分功能测试失败，请检查日志")


if __name__ == '__main__':
    main()
