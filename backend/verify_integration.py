#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
验证 Seedream 4.0 官方 SDK 集成完整性
"""

import os
import sys
from pathlib import Path
from dotenv import load_dotenv

# 加载环境变量
load_dotenv()

def check_sdk_installed():
    """检查官方 SDK 是否已安装"""
    print("\n" + "="*60)
    print("检查 1: 官方 SDK 安装状态")
    print("="*60)

    try:
        from volcenginesdkarkruntime import Ark
        print("✓ 官方 SDK (volcengine-python-sdk[ark]) 已安装")
        return True
    except ImportError as e:
        print(f"✗ 官方 SDK 未安装: {e}")
        print("  执行以下命令安装:")
        print("  pip install 'volcengine-python-sdk[ark]'")
        return False


def check_custom_client():
    """检查自定义客户端是否可用"""
    print("\n" + "="*60)
    print("检查 2: 自定义客户端可用性")
    print("="*60)

    try:
        from volcano_seedream import VolcanoSeedreamClient, ImageGenRequest, ImageStatus
        print("✓ 自定义客户端 (volcano_seedream.py) 可用")
        return True
    except ImportError as e:
        print(f"⚠ 自定义客户端导入失败: {e}")
        return False


def check_api_routes():
    """检查 API 路由文件"""
    print("\n" + "="*60)
    print("检查 3: API 路由文件")
    print("="*60)

    try:
        # 检查文件是否存在
        api_file = Path(__file__).parent / 'api_seedream.py'
        if not api_file.exists():
            print(f"✗ API 路由文件不存在: {api_file}")
            return False

        # 验证文件内容
        with open(api_file, 'r', encoding='utf-8') as f:
            content = f.read()

        checks = {
            '官方 SDK 导入': 'from volcenginesdkarkruntime import Ark' in content,
            '自定义客户端导入': 'from volcano_seedream import' in content,
            '双客户端支持': 'use_official_sdk' in content,
            '8 个 API 端点': content.count('@seedream_bp.route') == 8,
        }

        all_passed = True
        for check_name, passed in checks.items():
            status = "✓" if passed else "✗"
            print(f"  {status} {check_name}")
            if not passed:
                all_passed = False

        if all_passed:
            print("✓ API 路由文件完整")
            return True
        else:
            print("⚠ API 路由文件可能需要更新")
            return False

    except Exception as e:
        print(f"✗ 检查 API 路由文件失败: {e}")
        return False


def check_environment():
    """检查环境变量配置"""
    print("\n" + "="*60)
    print("检查 4: 环境变量配置")
    print("="*60)

    api_key = os.getenv('ARK_API_KEY') or os.getenv('VOLCANO_API_KEY')

    if api_key:
        print(f"✓ API 密钥已配置")
        print(f"  使用密钥: {api_key[:20]}...")
        return True
    else:
        print("✗ API 密钥未配置")
        print("  请在 .env 文件中设置:")
        print("  ARK_API_KEY=your_api_key")
        print("  或")
        print("  VOLCANO_API_KEY=your_api_key")
        return False


def check_frontend():
    """检查前端组件"""
    print("\n" + "="*60)
    print("检查 5: 前端组件")
    print("="*60)

    try:
        # 检查文件是否存在
        generator_file = Path(__file__).parent.parent / 'electron-app' / 'src' / 'components' / 'ImageGenerator.jsx'
        css_file = Path(__file__).parent.parent / 'electron-app' / 'src' / 'components' / 'ImageGenerator.css'

        generator_exists = generator_file.exists()
        css_exists = css_file.exists()

        print(f"  {'✓' if generator_exists else '✗'} ImageGenerator.jsx")
        print(f"  {'✓' if css_exists else '✗'} ImageGenerator.css")

        # 检查 App.jsx 是否包含 ImageGenerator
        app_file = Path(__file__).parent.parent / 'electron-app' / 'src' / 'App.jsx'
        if app_file.exists():
            with open(app_file, 'r', encoding='utf-8') as f:
                app_content = f.read()

            has_import = 'import ImageGenerator' in app_content
            has_tab = '"图片生成"' in app_content or 'GenerationOutlined' in app_content

            print(f"  {'✓' if has_import else '✗'} App.jsx 导入 ImageGenerator")
            print(f"  {'✓' if has_tab else '✗'} App.jsx 包含生成标签页")

            return generator_exists and css_exists and has_import and has_tab

        return generator_exists and css_exists

    except Exception as e:
        print(f"✗ 检查前端组件失败: {e}")
        return False


def check_requirements():
    """检查依赖文件"""
    print("\n" + "="*60)
    print("检查 6: 依赖配置 (requirements.txt)")
    print("="*60)

    try:
        req_file = Path(__file__).parent / 'requirements.txt'
        if not req_file.exists():
            print(f"✗ requirements.txt 不存在")
            return False

        with open(req_file, 'r', encoding='utf-8') as f:
            content = f.read()

        checks = {
            'volcengine-python-sdk': 'volcengine-python-sdk' in content,
            'Flask': 'Flask' in content,
            'Flask-CORS': 'Flask-CORS' in content,
            'PaddleOCR': 'paddleocr' in content,
            'OpenCV': 'opencv-python' in content,
            'NumPy': 'numpy' in content,
        }

        all_present = True
        for pkg, present in checks.items():
            status = "✓" if present else "✗"
            print(f"  {status} {pkg}")
            if not present:
                all_present = False

        if all_present:
            print("✓ 所有关键依赖已配置")
            return True
        else:
            print("⚠ 某些依赖可能缺失")
            return False

    except Exception as e:
        print(f"✗ 检查依赖文件失败: {e}")
        return False


def main():
    """主检查函数"""
    print("\n" + "█"*60)
    print("█  Seedream 4.0 官方 SDK 集成完整性检查")
    print("█"*60)

    checks = [
        ("SDK 安装", check_sdk_installed),
        ("自定义客户端", check_custom_client),
        ("API 路由", check_api_routes),
        ("环境配置", check_environment),
        ("前端组件", check_frontend),
        ("依赖配置", check_requirements),
    ]

    results = []
    for name, check_func in checks:
        try:
            result = check_func()
            results.append((name, result))
        except Exception as e:
            print(f"\n✗ {name} 检查异常: {e}")
            results.append((name, False))

    # 打印总结
    print("\n" + "="*60)
    print("检查总结")
    print("="*60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    print(f"\n检查结果: {passed}/{total} 项通过\n")

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"  {status}: {name}")

    print("\n" + "█"*60)

    if passed == total:
        print("█  ✓ 集成检查全部通过，系统已准备好！")
        print("█"*60)
        print("\n下一步:")
        print("1. 启动服务: python3 start.py")
        print("2. 打开应用并切换到'图片生成'标签页")
        print("3. 输入提示词并点击'生成图片'")
        return True
    else:
        print("█  ✗ 部分检查未通过，请修复问题后重试")
        print("█"*60)
        return False


if __name__ == '__main__':
    success = main()
    sys.exit(0 if success else 1)
