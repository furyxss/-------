#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
火山引擎 Seedream 4.0 官方 SDK 客户端
使用官方的 volcengine-python-sdk
"""

import os
from typing import Optional, List
from enum import Enum
from pathlib import Path
import base64

try:
    from volcenginesdkarkruntime import Ark
    OFFICIAL_SDK_AVAILABLE = True
except ImportError:
    OFFICIAL_SDK_AVAILABLE = False
    print("⚠ 官方 SDK 未安装: pip install 'volcengine-python-sdk[ark]'")


class ImageSize(Enum):
    """图片尺寸"""
    LARGE = "1440"
    HD = "2K"
    STANDARD = "1024"


class ResponseFormat(Enum):
    """响应格式"""
    URL = "url"
    BASE64 = "base64"


class VolcanoSeedreamSDKClient:
    """火山引擎 Seedream 4.0 官方 SDK 客户端"""

    def __init__(self, api_key: Optional[str] = None, base_url: Optional[str] = None):
        """
        初始化官方 SDK 客户端

        Args:
            api_key: API 密钥（默认从环境变量读取）
            base_url: 基础 URL（默认为北京地域）
        """
        if not OFFICIAL_SDK_AVAILABLE:
            raise RuntimeError("官方 SDK 未安装")

        self.api_key = api_key or os.environ.get("ARK_API_KEY")
        if not self.api_key:
            raise ValueError("未配置 ARK_API_KEY 环境变量")

        self.base_url = base_url or "https://ark.cn-beijing.volces.com/api/v3"
        self.model = "doubao-seedream-4-0-250828"

        # 初始化官方客户端
        self.client = Ark(
            base_url=self.base_url,
            api_key=self.api_key
        )

        print("✓ 火山引擎 Seedream 4.0 官方 SDK 已初始化")
        print(f"  Model: {self.model}")
        print(f"  Base URL: {self.base_url}")

    def generate_image(
        self,
        prompt: str,
        size: str = "2K",
        response_format: str = "url",
        watermark: bool = True,
        image_url: Optional[str] = None
    ) -> dict:
        """
        生成图片

        Args:
            prompt: 提示词
            size: 图片尺寸 (1440, 2K, 1024)
            response_format: 响应格式 (url, base64)
            watermark: 是否添加水印
            image_url: 参考图片 URL（可选，用于图片优化）

        Returns:
            生成结果字典
        """
        try:
            print(f">>> 正在生成图片: {prompt}")

            # 构建请求参数
            params = {
                "model": self.model,
                "prompt": prompt,
                "size": size,
                "response_format": response_format,
                "watermark": watermark
            }

            # 如果提供了参考图片
            if image_url:
                params["image"] = image_url

            # 调用官方 API
            response = self.client.images.generate(**params)

            print("✓ 图片生成成功")

            # 提取结果
            if response.data:
                result = {
                    "success": True,
                    "url": response.data[0].url if hasattr(response.data[0], 'url') else None,
                    "base64": response.data[0].b64_json if hasattr(response.data[0], 'b64_json') else None,
                    "created": response.created if hasattr(response, 'created') else None,
                    "raw_response": response
                }
                return result
            else:
                return {
                    "success": False,
                    "error": "No data returned"
                }

        except Exception as e:
            print(f"❌ 生成失败: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def generate_with_image(
        self,
        prompt: str,
        image_url: str,
        size: str = "2K"
    ) -> dict:
        """
        基于参考图片生成图片（图片优化）

        Args:
            prompt: 提示词
            image_url: 参考图片 URL
            size: 输出尺寸

        Returns:
            生成结果
        """
        return self.generate_image(
            prompt=prompt,
            image_url=image_url,
            size=size,
            response_format="url",
            watermark=True
        )

    def download_image(self, image_url: str, save_path: str) -> bool:
        """
        下载生成的图片

        Args:
            image_url: 图片 URL
            save_path: 保存路径

        Returns:
            是否成功
        """
        try:
            import requests

            print(f">>> 正在下载图片: {image_url}")

            response = requests.get(image_url, timeout=30)
            response.raise_for_status()

            # 创建目录
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)

            # 保存图片
            with open(save_path, 'wb') as f:
                f.write(response.content)

            print(f"✓ 图片已保存: {save_path}")
            return True

        except Exception as e:
            print(f"❌ 下载失败: {e}")
            return False

    def save_base64_image(self, base64_str: str, save_path: str) -> bool:
        """
        保存 Base64 编码的图片

        Args:
            base64_str: Base64 字符串
            save_path: 保存路径

        Returns:
            是否成功
        """
        try:
            print(f">>> 正在保存图片: {save_path}")

            # 处理 Base64 前缀
            if ',' in base64_str:
                base64_str = base64_str.split(',')[1]

            # 解码
            image_data = base64.b64decode(base64_str)

            # 创建目录
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)

            # 保存文件
            with open(save_path, 'wb') as f:
                f.write(image_data)

            print(f"✓ 图片已保存: {save_path}")
            return True

        except Exception as e:
            print(f"❌ 保存失败: {e}")
            return False


# 使用示例
if __name__ == '__main__':
    try:
        # 初始化客户端
        client = VolcanoSeedreamSDKClient()

        # 生成图片
        result = client.generate_image(
            prompt="生成狗狗趴在草地上的近景画面",
            size="2K",
            response_format="url"
        )

        if result['success']:
            print(f"\n✓ 生成成功!")
            print(f"  URL: {result['url']}")

            # 下载图片
            if result['url']:
                client.download_image(result['url'], 'generated/dog.jpg')
        else:
            print(f"\n✗ 生成失败: {result['error']}")

    except Exception as e:
        print(f"错误: {e}")
