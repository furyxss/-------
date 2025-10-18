#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
火山引擎 Seedream 4.0 集成模块
用于图片生成、修复和增强
"""

import json
import time
import requests
from typing import Dict, Optional, List, Tuple
from enum import Enum
from dataclasses import dataclass, asdict
from pathlib import Path
import base64
from config import volcano_config

class ImageStatus(Enum):
    """图片生成状态"""
    PENDING = 'pending'
    PROCESSING = 'processing'
    COMPLETED = 'completed'
    FAILED = 'failed'


@dataclass
class ImageGenRequest:
    """图片生成请求数据"""
    prompt: str
    negative_prompt: str = ""
    width: int = volcano_config.DEFAULT_WIDTH
    height: int = volcano_config.DEFAULT_HEIGHT
    steps: int = volcano_config.STEPS
    guidance_scale: float = volcano_config.GUIDANCE_SCALE
    seed: Optional[int] = None
    model: str = volcano_config.MODEL
    num_images: int = 1

    def to_dict(self) -> Dict:
        """转换为字典"""
        return {k: v for k, v in asdict(self).items() if v is not None}


@dataclass
class ImageGenResponse:
    """图片生成响应数据"""
    request_id: str
    status: ImageStatus
    image_url: Optional[str] = None
    image_base64: Optional[str] = None
    message: Optional[str] = None
    timestamp: Optional[str] = None


class VolcanoSeedreamClient:
    """火山引擎 Seedream 4.0 客户端"""

    def __init__(self, api_key: str = None):
        """
        初始化客户端

        Args:
            api_key: 火山引擎 API 密钥
        """
        self.api_key = api_key or volcano_config.SEEDREAM_API_KEY
        self.base_url = volcano_config.SEEDREAM_API_URL
        self.timeout = volcano_config.REQUEST_TIMEOUT
        self.max_retries = volcano_config.MAX_RETRIES
        self.retry_delay = volcano_config.RETRY_DELAY

        if not self.api_key:
            raise ValueError("未配置火山引擎 API 密钥，请设置 VOLCANO_API_KEY 环境变量")

        self.session = requests.Session()
        self._setup_session()

    def _setup_session(self):
        """设置 HTTP 会话"""
        self.session.headers.update({
            'Authorization': f'Bearer {self.api_key}',
            'Content-Type': 'application/json',
            'User-Agent': 'VolcanoSeedreamClient/1.0'
        })

    def _make_request(self, method: str, endpoint: str, data: Dict = None,
                     params: Dict = None, retry: int = 0) -> Dict:
        """
        发送 HTTP 请求

        Args:
            method: HTTP 方法
            endpoint: API 端点
            data: 请求体
            params: 查询参数
            retry: 重试次数

        Returns:
            响应 JSON
        """
        url = f"{self.base_url}{endpoint}"

        try:
            if method.upper() == 'GET':
                response = self.session.get(url, params=params, timeout=self.timeout)
            elif method.upper() == 'POST':
                response = self.session.post(url, json=data, params=params, timeout=self.timeout)
            else:
                raise ValueError(f"不支持的 HTTP 方法: {method}")

            response.raise_for_status()
            result = response.json()

            # 处理火山引擎的响应格式
            if result.get('code') != 0:
                error_msg = result.get('message', '未知错误')
                print(f"⚠ API 返回错误: {error_msg} (code: {result.get('code')})")

            return result

        except requests.exceptions.Timeout:
            if retry < self.max_retries:
                print(f"请求超时，{self.retry_delay} 秒后重试... (第 {retry + 1}/{self.max_retries} 次)")
                time.sleep(self.retry_delay)
                return self._make_request(method, endpoint, data, params, retry + 1)
            else:
                print(f"❌ 请求超时: {url}")
                raise
        except requests.exceptions.ConnectionError as e:
            if retry < self.max_retries:
                print(f"连接失败，{self.retry_delay} 秒后重试... (第 {retry + 1}/{self.max_retries} 次)")
                time.sleep(self.retry_delay)
                return self._make_request(method, endpoint, data, params, retry + 1)
            else:
                print(f"❌ 连接失败: {e}")
                raise
        except requests.exceptions.RequestException as e:
            print(f"❌ 请求失败: {e}")
            raise

    def generate_image(self, request: ImageGenRequest) -> ImageGenResponse:
        """
        生成图片

        Args:
            request: 图片生成请求

        Returns:
            生成响应
        """
        try:
            print(f">>> 正在生成图片: {request.prompt}")

            response = self._make_request(
                'POST',
                volcano_config.IMAGE_GEN_ENDPOINT,
                data=request.to_dict()
            )

            if response.get('code') == 0:
                print("✓ 图片生成请求已提交")
                return ImageGenResponse(
                    request_id=response.get('data', {}).get('request_id'),
                    status=ImageStatus.PROCESSING,
                    message='图片生成中...'
                )
            else:
                error_msg = response.get('message', '未知错误')
                print(f"❌ 生成失败: {error_msg}")
                return ImageGenResponse(
                    request_id='',
                    status=ImageStatus.FAILED,
                    message=error_msg
                )

        except Exception as e:
            print(f"❌ 生成异常: {e}")
            return ImageGenResponse(
                request_id='',
                status=ImageStatus.FAILED,
                message=str(e)
            )

    def query_image_status(self, request_id: str) -> ImageGenResponse:
        """
        查询图片生成状态

        Args:
            request_id: 请求 ID

        Returns:
            生成状态响应
        """
        try:
            response = self._make_request(
                'GET',
                volcano_config.IMAGE_QUERY_ENDPOINT,
                params={'request_id': request_id}
            )

            if response.get('code') == 0:
                data = response.get('data', {})
                status_str = data.get('status', 'unknown').lower()

                # 映射状态
                status_map = {
                    'pending': ImageStatus.PENDING,
                    'processing': ImageStatus.PROCESSING,
                    'completed': ImageStatus.COMPLETED,
                    'success': ImageStatus.COMPLETED,
                    'failed': ImageStatus.FAILED,
                }
                status = status_map.get(status_str, ImageStatus.PENDING)

                return ImageGenResponse(
                    request_id=request_id,
                    status=status,
                    image_url=data.get('image_url'),
                    image_base64=data.get('image_base64'),
                    message=data.get('message')
                )
            else:
                return ImageGenResponse(
                    request_id=request_id,
                    status=ImageStatus.FAILED,
                    message=response.get('message')
                )

        except Exception as e:
            print(f"❌ 查询状态失败: {e}")
            return ImageGenResponse(
                request_id=request_id,
                status=ImageStatus.FAILED,
                message=str(e)
            )

    def wait_for_completion(self, request_id: str, max_wait: int = 600) -> ImageGenResponse:
        """
        等待图片生成完成

        Args:
            request_id: 请求 ID
            max_wait: 最大等待时间（秒）

        Returns:
            完成后的响应
        """
        start_time = time.time()
        check_interval = 2

        while time.time() - start_time < max_wait:
            response = self.query_image_status(request_id)

            if response.status == ImageStatus.COMPLETED:
                print("✓ 图片生成完成")
                return response
            elif response.status == ImageStatus.FAILED:
                print(f"❌ 图片生成失败: {response.message}")
                return response

            elapsed = int(time.time() - start_time)
            print(f"... 仍在处理中 ({elapsed}秒)")
            time.sleep(check_interval)

        return ImageGenResponse(
            request_id=request_id,
            status=ImageStatus.FAILED,
            message='生成超时'
        )

    def generate_and_wait(self, prompt: str, **kwargs) -> ImageGenResponse:
        """
        生成图片并等待完成（便捷方法）

        Args:
            prompt: 提示词
            **kwargs: 其他参数

        Returns:
            完成后的响应
        """
        request = ImageGenRequest(prompt=prompt, **kwargs)
        response = self.generate_image(request)

        if response.status == ImageStatus.PROCESSING:
            return self.wait_for_completion(response.request_id)

        return response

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
            print(f">>> 正在下载图片: {image_url}")
            response = requests.get(image_url, timeout=30)
            response.raise_for_status()

            Path(save_path).parent.mkdir(parents=True, exist_ok=True)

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

            image_data = base64.b64decode(base64_str)
            Path(save_path).parent.mkdir(parents=True, exist_ok=True)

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
        client = VolcanoSeedreamClient()

        # 生成图片
        prompt = "一只蓝色眼睛的猫咪，坐在山顶上看日落，油画风格，高质量"
        response = client.generate_and_wait(prompt)

        if response.status == ImageStatus.COMPLETED:
            if response.image_url:
                client.download_image(response.image_url, 'generated_image.jpg')
            elif response.image_base64:
                client.save_base64_image(response.image_base64, 'generated_image.jpg')
        else:
            print(f"生成失败: {response.message}")

    except Exception as e:
        print(f"错误: {e}")
