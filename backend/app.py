#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Flask 后端 API 服务
提供 OCR 识别、图片搜索、图片编辑等功能
使用 LaMa 算法实现最高质量的图片修复和文字替换
"""

# 加载环境变量
from dotenv import load_dotenv
load_dotenv()

from flask import Flask, request, jsonify, send_file
from flask_cors import CORS
from flask_socketio import SocketIO, emit
import os
import json
from pathlib import Path
from paddleocr import PaddleOCR
from PIL import Image, ImageDraw, ImageFont
import threading
import time
import cv2
import numpy as np

# 导入 LaMa inpainting
try:
    from lama_cleaner.model_manager import ModelManager
    from lama_cleaner.const import DEFAULT_MODEL_DIR
    LAMA_AVAILABLE = True
    print("✓ LaMa 模型库已加载")
except Exception as e:
    LAMA_AVAILABLE = False
    print(f"⚠ LaMa 加载失败: {e}")

app = Flask(__name__)
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# 全局变量
ocr_engine = None
lama_model = None
ocr_cache = {}
cache_file = "ocr_cache.json"
all_images = []
supported_formats = {'.jpg', '.jpeg', '.png', '.gif', '.bmp', '.tiff', '.webp'}


def init_lama():
    """初始化 LaMa 模型"""
    global lama_model
    if lama_model is None and LAMA_AVAILABLE:
        try:
            lama_model = ModelManager(
                name="lama",
                device="cpu",
                disable_nsfw=True,
                cpu_offload=True
            )
            print("✓ LaMa 模型初始化成功")
        except Exception as e:
            print(f"✗ LaMa 模型初始化失败: {e}")
    return lama_model


def init_ocr():
    """初始化 OCR 引擎"""
    global ocr_engine
    if ocr_engine is None:
        try:
            ocr_engine = PaddleOCR(lang='ch')
            print("✓ OCR引擎初始化成功")
        except Exception as e:
            print(f"✗ OCR引擎初始化失败: {e}")
    return ocr_engine


def load_cache():
    """加载 OCR 缓存"""
    global ocr_cache
    if os.path.exists(cache_file):
        try:
            with open(cache_file, 'r', encoding='utf-8') as f:
                ocr_cache = json.load(f)
            print(f"✓ 已加载缓存: {len(ocr_cache)} 条记录")
        except Exception as e:
            print(f"✗ 加载缓存失败: {e}")
            ocr_cache = {}


def save_cache():
    """保存 OCR 缓存"""
    try:
        with open(cache_file, 'w', encoding='utf-8') as f:
            json.dump(ocr_cache, f, ensure_ascii=False, indent=2)
        print(f"✓ 已保存缓存: {len(ocr_cache)} 条记录")
    except Exception as e:
        print(f"✗ 保存缓存失败: {e}")


def ocr_recognize_image(img_path):
    """OCR 识别单张图片"""
    try:
        result = ocr_engine.predict(img_path)

        # 从新版API的返回格式中提取文字
        if result and len(result) > 0:
            ocr_result = result[0]
            if hasattr(ocr_result, 'json') and 'res' in ocr_result.json:
                rec_texts = ocr_result.json['res'].get('rec_texts', [])
                if rec_texts:
                    return ' '.join(rec_texts)
        return ""
    except Exception as e:
        print(f"OCR识别失败 {img_path}: {e}")
        return ""


@app.route('/api/health', methods=['GET'])
def health_check():
    """健康检查"""
    return jsonify({"status": "ok", "message": "Backend is running"})


@app.route('/api/scan-folder', methods=['POST'])
def scan_folder():
    """扫描文件夹中的图片"""
    global all_images
    data = request.json
    folder_path = data.get('folder_path')

    if not folder_path or not os.path.exists(folder_path):
        return jsonify({"error": "Invalid folder path"}), 400

    all_images = []

    try:
        # 遍历文件夹
        for root, dirs, files in os.walk(folder_path):
            for file in files:
                file_path = Path(root) / file
                if file_path.suffix.lower() in supported_formats:
                    all_images.append(str(file_path))

        # 统计已识别的图片数量
        recognized_count = sum(1 for img in all_images if img in ocr_cache)

        return jsonify({
            "total": len(all_images),
            "recognized": recognized_count,
            "unrecognized": len(all_images) - recognized_count,
            "images": all_images
        })

    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/ocr-recognize', methods=['POST'])
def ocr_recognize():
    """开始 OCR 识别（异步）"""
    if not ocr_engine:
        init_ocr()

    # 在后台线程中执行OCR
    thread = threading.Thread(target=ocr_recognize_all_async, daemon=True)
    thread.start()

    return jsonify({"message": "OCR recognition started"})


def ocr_recognize_all_async():
    """异步 OCR 识别所有图片"""
    global ocr_cache

    print(">>> 开始OCR识别任务", flush=True)

    # 过滤出未识别的图片
    unrecognized_images = [img for img in all_images if img not in ocr_cache]

    print(f">>> 未识别图片数量: {len(unrecognized_images)}", flush=True)
    print(f">>> 全部图片数量: {len(all_images)}", flush=True)

    if not unrecognized_images:
        print(">>> 所有图片已识别，发送完成消息", flush=True)
        socketio.emit('ocr_complete', {"message": "所有图片已识别完毕"}, namespace='/')
        return

    total = len(unrecognized_images)
    print(f">>> 开始识别 {total} 张图片", flush=True)

    for idx, img_path in enumerate(unrecognized_images):
        try:
            print(f">>> 正在识别第 {idx+1}/{total} 张: {img_path}", flush=True)

            # OCR识别
            text = ocr_recognize_image(img_path)
            ocr_cache[img_path] = text

            print(f">>> 识别结果: {text[:50] if text else '(空)'}...", flush=True)

            # 发送进度更新
            progress = int((idx + 1) / total * 100)
            print(f">>> 发送进度更新: {progress}%", flush=True)

            socketio.emit('ocr_progress', {
                "current": idx + 1,
                "total": total,
                "progress": progress,
                "image": img_path
            }, namespace='/')

            # 每识别10张图片保存一次缓存
            if (idx + 1) % 10 == 0:
                save_cache()

        except Exception as e:
            print(f">>> 识别图片 {img_path} 失败: {e}", flush=True)
            ocr_cache[img_path] = ""

    # 最终保存缓存
    print(">>> 保存缓存", flush=True)
    save_cache()

    # 发送完成通知
    print(">>> 发送完成通知", flush=True)
    socketio.emit('ocr_complete', {
        "message": f"OCR识别完成！成功识别 {total} 张图片"
    }, namespace='/')
    print(">>> OCR识别任务完成", flush=True)


@app.route('/api/search', methods=['POST'])
def search_images():
    """搜索图片"""
    data = request.json
    keywords = data.get('keywords', '').strip()

    if not keywords:
        return jsonify({"error": "Keywords required"}), 400

    # 分割关键字
    keyword_list = [k.strip().lower() for k in keywords.split() if k.strip()]

    # 搜索匹配的图片
    results = []
    for img_path in all_images:
        # 获取OCR识别的文字
        ocr_text = ocr_cache.get(img_path, "").lower()

        # 检查是否所有关键字都在OCR文字中
        if all(keyword in ocr_text for keyword in keyword_list):
            results.append({
                "path": img_path,
                "text": ocr_cache.get(img_path, ""),
                "filename": os.path.basename(img_path)
            })

    return jsonify({
        "results": results,
        "count": len(results),
        "total": len(all_images)
    })


@app.route('/api/image/<path:image_path>', methods=['GET'])
def get_image(image_path):
    """获取图片"""
    if os.path.exists(image_path):
        return send_file(image_path)
    return jsonify({"error": "Image not found"}), 404


@app.route('/api/ocr-area', methods=['POST'])
def ocr_area():
    """OCR 识别图片指定区域"""
    data = request.json
    image_path = data.get('image_path')
    area = data.get('area')

    if not image_path or not os.path.exists(image_path):
        return jsonify({"error": "Invalid image path"}), 400

    if not area:
        return jsonify({"error": "Area required"}), 400

    try:
        # 从 area 对象中提取坐标
        x = int(area['x'])
        y = int(area['y'])
        width = int(area['width'])
        height = int(area['height'])

        # 计算裁剪坐标
        x1, y1, x2, y2 = x, y, x + width, y + height

        # 裁剪区域
        img = Image.open(image_path)
        cropped = img.crop((x1, y1, x2, y2))

        # 保存临时图片
        temp_path = "temp_crop.png"
        cropped.save(temp_path)

        # OCR识别
        if not ocr_engine:
            init_ocr()

        result = ocr_engine.predict(temp_path)

        # 提取文字
        text = ""
        if result and len(result) > 0:
            ocr_result = result[0]
            if hasattr(ocr_result, 'json') and 'res' in ocr_result.json:
                rec_texts = ocr_result.json['res'].get('rec_texts', [])
                text = '\n'.join(rec_texts)

        # 删除临时文件
        if os.path.exists(temp_path):
            os.remove(temp_path)

        return jsonify({"text": text})

    except Exception as e:
        print(f">>> OCR识别区域失败: {e}", flush=True)
        return jsonify({"error": str(e)}), 500


@app.route('/api/replace-text', methods=['POST'])
def replace_text():
    """替换图片中的文字 - 使用 LaMa 算法实现最高质量修复"""
    data = request.json
    image_path = data.get('image_path')
    area = data.get('area')
    new_text = data.get('new_text')
    text_color = data.get('text_color', '#000000')

    if not image_path or not os.path.exists(image_path):
        return jsonify({"error": "Invalid image path"}), 400

    if not area:
        return jsonify({"error": "Area required"}), 400

    try:
        # 从 area 对象中提取坐标
        x = int(area['x'])
        y = int(area['y'])
        width = int(area['width'])
        height = int(area['height'])

        # 计算裁剪坐标
        x1, y1, x2, y2 = x, y, x + width, y + height

        print(f">>> 开始 LaMa 算法替换文字", flush=True)
        print(f">>> 修复区域: ({x1}, {y1}) -> ({x2}, {y2})", flush=True)

        # === 步骤 1: 加载原始图片 ===
        img_pil = Image.open(image_path).convert('RGB')
        img_cv = cv2.imread(image_path)
        if img_cv is None:
            return jsonify({"error": "Failed to load image"}), 400

        img_height, img_width = img_cv.shape[:2]

        # === 步骤 2: 使用 LaMa 修复（如果可用） ===
        if LAMA_AVAILABLE:
            try:
                init_lama()
                if lama_model is not None:
                    print(f">>> 使用 LaMa 模型进行修复...", flush=True)

                    # 创建mask
                    mask = np.zeros((img_height, img_width), dtype=np.uint8)
                    mask[y1:y2, x1:x2] = 255

                    # 使用 LaMa 修复
                    inpainted_cv = lama_model(img_cv, mask)
                    print(f">>> LaMa 修复完成", flush=True)
                else:
                    print(f">>> LaMa 模型未初始化，使用备用方案", flush=True)
                    inpainted_cv = img_cv.copy()
            except Exception as e:
                print(f">>> LaMa 修复失败: {e}，使用备用方案", flush=True)
                inpainted_cv = img_cv.copy()
        else:
            print(f">>> LaMa 不可用，使用 OpenCV inpaint 备用方案", flush=True)
            mask = np.zeros((img_height, img_width), dtype=np.uint8)
            mask[y1:y2, x1:x2] = 255
            inpainted_cv = cv2.inpaint(img_cv, mask, 5, cv2.INPAINT_NS)

        # === 步骤 3: 转换为 PIL ===
        result_pil = Image.fromarray(cv2.cvtColor(inpainted_cv, cv2.COLOR_BGR2RGB))
        draw = ImageDraw.Draw(result_pil)

        # === 步骤 4: 采样背景色 ===
        margin = 5
        bg_samples = []
        if y1 > margin:
            bg_samples.extend(result_pil.crop((x1, y1-margin, x2, y1)).getdata())
        if y2 + margin < img_height:
            bg_samples.extend(result_pil.crop((x1, y2, x2, y2+margin)).getdata())
        if x1 > margin:
            bg_samples.extend(result_pil.crop((x1-margin, y1, x1, y2)).getdata())
        if x2 + margin < img_width:
            bg_samples.extend(result_pil.crop((x2, y1, x2+margin, y2)).getdata())

        if bg_samples:
            bg_r = int(np.median([c[0] for c in bg_samples]))
            bg_g = int(np.median([c[1] for c in bg_samples]))
            bg_b = int(np.median([c[2] for c in bg_samples]))
            bg_color = (bg_r, bg_g, bg_b)
        else:
            bg_color = (255, 255, 255)

        print(f">>> 检测到背景色: RGB{bg_color}", flush=True)

        # === 步骤 5: 处理文字颜色 ===
        if text_color == '#000000':
            text_rgb = (0, 0, 0)
        else:
            text_rgb = tuple(int(text_color.lstrip('#')[i:i+2], 16) for i in (0, 2, 4))

        # === 步骤 6: 计算字体大小并加载字体 ===
        region_height = y2 - y1
        region_width = x2 - x1
        optimal_font_size = max(8, int(region_height * 0.75))

        font_obj = None
        for font_path in ["C:\\Windows\\Fonts\\msyh.ttc", "C:\\Windows\\Fonts\\simsun.ttc", "msyh.ttc"]:
            try:
                font_obj = ImageFont.truetype(font_path, optimal_font_size)
                print(f">>> 使用字体: {font_path}", flush=True)
                break
            except:
                pass

        if not font_obj:
            font_obj = ImageFont.load_default()

        # === 步骤 7: 绘制文字（精确居中） ===
        bbox = draw.textbbox((0, 0), new_text, font=font_obj)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        text_x = x1 + (region_width - text_width) // 2
        text_y = y1 + (region_height - text_height) // 2

        draw.text((text_x, text_y), new_text, fill=text_rgb, font=font_obj)
        print(f">>> 文字绘制完成: 位置({text_x}, {text_y})", flush=True)

        # === 步骤 8: 保存结果 ===
        base_name = os.path.basename(image_path)
        name, ext = os.path.splitext(base_name)
        output_dir = os.path.dirname(image_path)
        output_path = os.path.join(output_dir, f"{name}_edited{ext}")

        result_pil.save(output_path, quality=98)
        print(f">>> 图片已保存: {output_path}", flush=True)

        method_name = "LaMa_inpainting" if LAMA_AVAILABLE else "OpenCV_inpaint"
        return jsonify({
            "output_path": output_path,
            "method": method_name,
            "status": "success",
            "bg_color": f"rgb{bg_color}",
            "text_color": f"rgb{text_rgb}",
            "font_size": optimal_font_size
        })

    except Exception as e:
        print(f">>> 替换文字失败: {e}", flush=True)
        import traceback
        traceback.print_exc()
        return jsonify({"error": str(e)}), 500


@app.route('/api/print-image', methods=['POST'])
def print_image():
    """打印图片"""
    data = request.json
    image_path = data.get('image_path')

    if not image_path or not os.path.exists(image_path):
        return jsonify({"error": "Invalid image path"}), 400

    try:
        # Windows 打印（简单实现）
        import subprocess
        subprocess.run(['mspaint', '/pt', image_path], check=True)
        return jsonify({"message": "打印任务已发送"})
    except Exception as e:
        return jsonify({"error": str(e)}), 500


@app.route('/api/edit-image', methods=['POST'])
def edit_image():
    """编辑图片（应用文字）"""
    data = request.json
    image_path = data.get('image_path')
    x1, y1, x2, y2 = data.get('x1'), data.get('y1'), data.get('x2'), data.get('y2')
    new_text = data.get('text')
    font_size = data.get('font_size', 24)
    color = data.get('color', 'black')

    try:
        img = Image.open(image_path)
        draw = ImageDraw.Draw(img)

        # 用白色填充选中区域
        draw.rectangle([x1, y1, x2, y2], fill='white')

        # 准备字体
        try:
            font_obj = ImageFont.truetype("msyh.ttc", font_size)
        except:
            try:
                font_obj = ImageFont.truetype("simsun.ttc", font_size)
            except:
                font_obj = ImageFont.load_default()

        # 计算文字位置（居中）
        bbox = draw.textbbox((0, 0), new_text, font=font_obj)
        text_width = bbox[2] - bbox[0]
        text_height = bbox[3] - bbox[1]

        text_x = x1 + (x2 - x1 - text_width) // 2
        text_y = y1 + (y2 - y1 - text_height) // 2

        # 绘制新文字
        draw.text((text_x, text_y), new_text, fill=color, font=font_obj)

        # 保存编辑后的图片
        base_name = os.path.basename(image_path)
        name, ext = os.path.splitext(base_name)
        save_path = os.path.join(
            os.path.dirname(image_path),
            f"{name}_edited{ext}"
        )

        img.save(save_path)

        return jsonify({"saved_path": save_path})

    except Exception as e:
        return jsonify({"error": str(e)}), 500


# 导入并注册 Seedream 路由
try:
    from api_seedream import register_seedream_routes
    register_seedream_routes(app)
    print("✓ Seedream 4.0 API 已注册")
except Exception as e:
    print(f"⚠ Seedream 集成失败: {e}")


if __name__ == '__main__':
    # 加载缓存
    load_cache()

    # 初始化OCR
    print("正在初始化 OCR 引擎...")
    init_ocr()

    # 初始化 LaMa 模型
    if LAMA_AVAILABLE:
        print("正在初始化 LaMa 模型...")
        init_lama()

    # 启动服务器
    print("✓ Flask 服务器启动在 http://localhost:5000")
    socketio.run(app, host='0.0.0.0', port=5000, debug=True)
