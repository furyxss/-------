#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
测试OCR识别功能
"""

from paddleocr import PaddleOCR
import os

print("=" * 60)
print("开始测试 PaddleOCR 识别功能")
print("=" * 60)

# 初始化OCR
print("\n1. 初始化 PaddleOCR...")
try:
    ocr = PaddleOCR(lang='ch')
    print("✓ OCR引擎初始化成功")
except Exception as e:
    print(f"✗ OCR引擎初始化失败: {e}")
    exit(1)

# 测试图片路径
image_path = "image.png"

if not os.path.exists(image_path):
    print(f"\n✗ 图片文件不存在: {image_path}")
    exit(1)

print(f"\n2. 识别图片: {image_path}")
print("-" * 60)

try:
    # 执行OCR识别
    result = ocr.predict(image_path)

    print(f"\n3. 原始返回数据结构:")
    print("-" * 60)
    print(f"类型: {type(result)}")
    print(f"长度: {len(result) if result else 0}")
    if result and len(result) > 0:
        print(f"result[0] 类型: {type(result[0])}")
        print(f"result[0] 属性: {dir(result[0])}")

        # 尝试访问不同的属性
        ocr_result = result[0]
        if hasattr(ocr_result, 'json'):
            print(f"\nOCR结果JSON:\n{ocr_result.json}")
        if hasattr(ocr_result, 'texts'):
            print(f"\nOCR texts: {ocr_result.texts}")
        if hasattr(ocr_result, 'boxes'):
            print(f"\nOCR boxes 数量: {len(ocr_result.boxes) if ocr_result.boxes else 0}")
    print()

    print(f"\n4. 识别结果:")
    print("-" * 60)

    if result and len(result) > 0:
        ocr_result = result[0]

        # 从JSON中提取识别文字
        if hasattr(ocr_result, 'json') and 'res' in ocr_result.json:
            rec_texts = ocr_result.json['res'].get('rec_texts', [])
            rec_scores = ocr_result.json['res'].get('rec_scores', [])

            if rec_texts:
                print(f"✓ 成功识别到 {len(rec_texts)} 行文字\n")

                # 显示所有文字和置信度
                for idx, (text, score) in enumerate(zip(rec_texts, rec_scores), 1):
                    print(f"{idx:2d}. {text:30s} (置信度: {score:.2%})")

                # 汇总所有文字
                all_text = ' '.join(rec_texts)
                print("\n" + "=" * 60)
                print("完整识别文本:")
                print("=" * 60)
                print(all_text)
                print("=" * 60)
            else:
                print("✗ 未识别到任何文字")
        else:
            print("✗ 无法获取识别结果")
    else:
        print("✗ OCR返回结果为空")

except Exception as e:
    print(f"\n✗ OCR识别失败: {e}")
    import traceback
    traceback.print_exc()

print("\n测试完成！")
