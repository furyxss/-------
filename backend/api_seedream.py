#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
火山引擎 Seedream 4.0 API 路由
支持官方 SDK 和自定义 REST 客户端
"""

from flask import Blueprint, request, jsonify
from flask_socketio import emit
import os
import threading
from datetime import datetime
from config import config

# 尝试导入官方 SDK
try:
    from volcenginesdkarkruntime import Ark
    OFFICIAL_SDK_AVAILABLE = True
except ImportError:
    OFFICIAL_SDK_AVAILABLE = False
    print("⚠ 官方 SDK 未安装: pip install 'volcengine-python-sdk[ark]'")

# 备用：导入自定义客户端
try:
    from volcano_seedream import (
        VolcanoSeedreamClient,
        ImageGenRequest,
        ImageStatus
    )
    CUSTOM_CLIENT_AVAILABLE = True
except ImportError:
    CUSTOM_CLIENT_AVAILABLE = False
    print("⚠ 自定义 Seedream 客户端导入失败")

# 创建蓝图
seedream_bp = Blueprint('seedream', __name__, url_prefix='/api/seedream')

# 全局客户端
seedream_client = None
use_official_sdk = False
generation_tasks = {}  # 记录生成任务

def init_seedream():
    """初始化 Seedream 客户端 - 优先使用官方 SDK"""
    global seedream_client, use_official_sdk

    api_key = os.getenv('ARK_API_KEY') or os.getenv('VOLCANO_API_KEY')
    if not api_key:
        print("⚠ 未配置 ARK_API_KEY 或 VOLCANO_API_KEY，Seedream 功能不可用")
        return False

    # 优先尝试官方 SDK
    if OFFICIAL_SDK_AVAILABLE:
        try:
            seedream_client = Ark(
                base_url="https://ark.cn-beijing.volces.com/api/v3",
                api_key=api_key
            )
            use_official_sdk = True
            print("✓ Seedream 4.0 官方 SDK 已初始化")
            return True
        except Exception as e:
            print(f"⚠ 官方 SDK 初始化失败: {e}")
            use_official_sdk = False

    # 备用：自定义客户端
    if CUSTOM_CLIENT_AVAILABLE:
        try:
            seedream_client = VolcanoSeedreamClient(api_key)
            use_official_sdk = False
            print("✓ Seedream 4.0 自定义客户端已初始化（备用）")
            return True
        except Exception as e:
            print(f"⚠ 自定义客户端初始化失败: {e}")

    return False


@seedream_bp.route('/status', methods=['GET'])
def get_status():
    """获取 Seedream 服务状态"""
    return jsonify({
        'available': seedream_client is not None,
        'message': 'Seedream 4.0 服务正常运行' if seedream_client else 'Seedream 服务未初始化'
    })


@seedream_bp.route('/generate', methods=['POST'])
def generate_image():
    """生成图片 - 支持文本生图和图文生图

    请求体 (文本生图):
    {
        "prompt": "提示词",
        "size": "2K",
        "response_format": "url",
        "watermark": true
    }

    请求体 (图文生图):
    {
        "prompt": "提示词",
        "image": "https://图片URL或本地路径",
        "size": "2K",
        "response_format": "url",
        "watermark": true
    }
    """
    try:
        if not seedream_client:
            return jsonify({'error': 'Seedream 服务未初始化'}), 503

        data = request.json or {}
        prompt = data.get('prompt', '').strip()
        image_url = data.get('image', '').strip()  # 图文生图的参考图片

        if not prompt:
            return jsonify({'error': '提示词不能为空'}), 400

        if use_official_sdk:
            # 使用官方 SDK
            try:
                # 构建生成参数
                generate_params = {
                    'model': 'doubao-seedream-4-0-250828',
                    'prompt': prompt,
                    'size': data.get('size', '2K'),
                    'response_format': data.get('response_format', 'url'),
                    'watermark': data.get('watermark', True),
                }

                # 如果提供了参考图片，则进行图文生图
                if image_url:
                    generate_params['image'] = image_url
                    print(f">>> 图文生图模式: {prompt[:50]}...")
                else:
                    print(f">>> 文本生图模式: {prompt[:50]}...")

                # 添加可选参数
                if data.get('seed'):
                    generate_params['seed'] = data.get('seed')
                if data.get('negative_prompt'):
                    generate_params['negative_prompt'] = data.get('negative_prompt')

                response = seedream_client.images.generate(**generate_params)

                # 提取 request_id（从响应对象中）
                request_id = getattr(response, 'request_id', str(hash(prompt))[:16])

                # 提取生成的图片 URL
                image_url_result = None
                image_base64_result = None
                if hasattr(response, 'data') and response.data:
                    first_image = response.data[0]
                    image_url_result = getattr(first_image, 'url', None)
                    image_base64_result = getattr(first_image, 'b64_json', None)

                generation_tasks[request_id] = {
                    'prompt': prompt,
                    'status': 'completed',
                    'created_at': datetime.now().isoformat(),
                    'image_url': image_url_result,
                    'image_base64': image_base64_result,
                    'mode': '图文生图' if image_url else '文本生图'
                }

                print(f"✓ {generation_tasks[request_id]['mode']} 成功")

                return jsonify({
                    'request_id': request_id,
                    'status': 'completed',
                    'image_url': image_url_result,
                    'image_base64': image_base64_result,
                    'mode': generation_tasks[request_id]['mode'],
                    'message': f"{generation_tasks[request_id]['mode']}成功"
                })
            except Exception as e:
                print(f"❌ 官方 SDK 生成失败: {e}")
                raise

        else:
            # 使用自定义客户端
            gen_request = ImageGenRequest(
                prompt=prompt,
                negative_prompt=data.get('negative_prompt', ''),
                width=data.get('width', 1024),
                height=data.get('height', 1024),
                steps=data.get('steps', 30),
                guidance_scale=data.get('guidance_scale', 7.5),
                seed=data.get('seed'),
                num_images=data.get('num_images', 1)
            )

            # 发送生成请求
            response = seedream_client.generate_image(gen_request)

            generation_tasks[response.request_id] = {
                'prompt': prompt,
                'status': response.status.value,
                'created_at': datetime.now().isoformat(),
                'image_url': None,
                'image_base64': None,
                'mode': '图文生图' if image_url else '文本生图'
            }

            return jsonify({
                'request_id': response.request_id,
                'status': response.status.value,
                'mode': generation_tasks[response.request_id]['mode'],
                'message': response.message
            })

    except Exception as e:
        print(f"❌ 图片生成失败: {e}")
        return jsonify({'error': str(e)}), 500


@seedream_bp.route('/query/<request_id>', methods=['GET'])
def query_status(request_id):
    """查询图片生成状态"""
    try:
        if not seedream_client:
            return jsonify({'error': 'Seedream 服务未初始化'}), 503

        response = seedream_client.query_image_status(request_id)

        return jsonify({
            'request_id': request_id,
            'status': response.status.value,
            'image_url': response.image_url,
            'message': response.message
        })

    except Exception as e:
        print(f"❌ 查询失败: {e}")
        return jsonify({'error': str(e)}), 500


@seedream_bp.route('/wait/<request_id>', methods=['GET'])
def wait_completion(request_id):
    """等待图片生成完成"""
    try:
        if not seedream_client:
            return jsonify({'error': 'Seedream 服务未初始化'}), 503

        max_wait = request.args.get('max_wait', 600, type=int)
        response = seedream_client.wait_for_completion(request_id, max_wait)

        return jsonify({
            'request_id': request_id,
            'status': response.status.value,
            'image_url': response.image_url,
            'message': response.message
        })

    except Exception as e:
        print(f"❌ 等待失败: {e}")
        return jsonify({'error': str(e)}), 500


@seedream_bp.route('/download', methods=['POST'])
def download_image():
    """下载生成的图片

    请求体:
    {
        "image_url": "图片 URL",
        "save_path": "保存路径（相对于 images 目录）"
    }
    """
    try:
        if not seedream_client:
            return jsonify({'error': 'Seedream 服务未初始化'}), 503

        data = request.json or {}
        image_url = data.get('image_url', '').strip()
        save_path = data.get('save_path', 'seedream_generated.png').strip()

        if not image_url:
            return jsonify({'error': '图片 URL 不能为空'}), 400

        # 构建完整路径
        full_path = os.path.join(config.IMAGES_DIR, save_path)

        # 下载图片
        success = seedream_client.download_image(image_url, full_path)

        if success:
            return jsonify({
                'success': True,
                'message': f'图片已保存: {full_path}',
                'path': full_path
            })
        else:
            return jsonify({'error': '下载失败'}), 500

    except Exception as e:
        print(f"❌ 下载失败: {e}")
        return jsonify({'error': str(e)}), 500


@seedream_bp.route('/tasks', methods=['GET'])
def list_tasks():
    """列出所有生成任务"""
    return jsonify(generation_tasks)


@seedream_bp.route('/tasks/<request_id>', methods=['DELETE'])
def delete_task(request_id):
    """删除任务记录"""
    if request_id in generation_tasks:
        del generation_tasks[request_id]
        return jsonify({'success': True, 'message': '任务已删除'})
    else:
        return jsonify({'error': '任务不存在'}), 404


@seedream_bp.route('/batch-generate', methods=['POST'])
def batch_generate():
    """批量生成图片（异步）

    请求体:
    {
        "prompts": ["提示词1", "提示词2", ...],
        "width": 1024,
        "height": 1024
    }
    """
    try:
        if not seedream_client:
            return jsonify({'error': 'Seedream 服务未初始化'}), 503

        data = request.json or {}
        prompts = data.get('prompts', [])

        if not prompts or not isinstance(prompts, list):
            return jsonify({'error': '提示词列表不能为空'}), 400

        # 异步批量生成
        def batch_task():
            results = []
            for prompt in prompts:
                try:
                    response = seedream_client.generate_image(
                        ImageGenRequest(
                            prompt=prompt,
                            width=data.get('width', 1024),
                            height=data.get('height', 1024)
                        )
                    )
                    results.append({
                        'prompt': prompt,
                        'request_id': response.request_id,
                        'status': response.status.value
                    })
                except Exception as e:
                    results.append({
                        'prompt': prompt,
                        'error': str(e)
                    })

            print(f"✓ 批量生成完成: {len(results)} 个任务")

        thread = threading.Thread(target=batch_task)
        thread.daemon = True
        thread.start()

        return jsonify({
            'success': True,
            'message': f'已提交 {len(prompts)} 个生成任务'
        })

    except Exception as e:
        print(f"❌ 批量生成失败: {e}")
        return jsonify({'error': str(e)}), 500


# 注册蓝图到主应用
def register_seedream_routes(app):
    """注册 Seedream 路由到主应用"""
    app.register_blueprint(seedream_bp)
    init_seedream()
