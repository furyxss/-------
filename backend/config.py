#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
配置文件 - 管理所有 API 密钥和配置
"""

import os
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

class Config:
    """基础配置"""

    # Flask 配置
    DEBUG = True
    HOST = '0.0.0.0'
    PORT = 5000

    # 图片存储
    IMAGES_DIR = 'images'
    CACHE_FILE = 'ocr_cache.json'

    # 支持的图片格式
    SUPPORTED_FORMATS = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}


class VolcanoEngineConfig:
    """火山引擎配置"""

    # Seedream 4.0 API 配置
    SEEDREAM_API_KEY = os.getenv('VOLCANO_API_KEY', '')
    SEEDREAM_API_URL = 'https://api.volcengine.com/image_engine/v1/'

    # 文生图 API 端点
    IMAGE_GEN_ENDPOINT = 'create_image'
    IMAGE_QUERY_ENDPOINT = 'query_image'

    # 模型参数
    MODEL = 'seedream-4.0'

    # 生成参数
    DEFAULT_WIDTH = 1024
    DEFAULT_HEIGHT = 1024
    STEPS = 30
    GUIDANCE_SCALE = 7.5

    # 超时设置
    REQUEST_TIMEOUT = 60
    MAX_RETRIES = 3
    RETRY_DELAY = 2


class LaMaConfig:
    """LaMa 修复算法配置"""

    # LaMa 模型配置
    MODEL_NAME = 'lama'
    DEVICE = 'cpu'  # 'cpu' 或 'cuda'
    DISABLE_NSFW = True
    CPU_OFFLOAD = True

    # 修复参数
    DILATE_MASK_BY = 15
    MASK_BLUR = 5


class PaddleOCRConfig:
    """PaddleOCR 配置"""

    # OCR 模型语言
    LANGUAGE = 'ch'  # 中文
    DEVICE = 'cpu'   # 'cpu' 或 'gpu'

    # 识别参数
    USE_ANGLE_CLS = True  # 使用方向分类
    USE_GPU = False

    # 缓存
    CACHE_ENABLED = True
    CACHE_TTL = 86400  # 24 小时


# 导出配置
config = Config()
volcano_config = VolcanoEngineConfig()
lama_config = LaMaConfig()
ocr_config = PaddleOCRConfig()
