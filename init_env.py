#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
环境初始化和检查脚本
用于验证所有依赖是否正确安装
"""

import sys
import subprocess
from pathlib import Path

class Colors:
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    CYAN = '\033[96m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header():
    print(f"\n{Colors.CYAN}{Colors.BOLD}环境检查和初始化{Colors.RESET}\n")

def check_python_modules():
    """检查 Python 模块"""
    print(f"{Colors.CYAN}[1] 检查 Python 依赖...{Colors.RESET}\n")

    backend_dir = Path("backend")
    requirements_file = backend_dir / "requirements.txt"

    if not requirements_file.exists():
        print(f"{Colors.RED}❌ 找不到 requirements.txt{Colors.RESET}")
        return False

    try:
        # 尝试导入关键模块
        modules_to_check = [
            ("Flask", "flask"),
            ("PaddleOCR", "paddleocr"),
            ("OpenCV", "cv2"),
            ("NumPy", "numpy"),
            ("Pillow", "PIL"),
            ("PyTorch", "torch"),
        ]

        missing_modules = []

        for display_name, import_name in modules_to_check:
            try:
                __import__(import_name)
                print(f"{Colors.GREEN}✓{Colors.RESET} {display_name} 已安装")
            except ImportError:
                print(f"{Colors.RED}❌{Colors.RESET} {display_name} 未安装")
                missing_modules.append(display_name)

        if missing_modules:
            print(f"\n{Colors.YELLOW}缺少以下模块: {', '.join(missing_modules)}{Colors.RESET}")
            print(f"{Colors.YELLOW}正在安装...{Colors.RESET}\n")

            result = subprocess.run(
                [sys.executable, "-m", "pip", "install", "-r", str(requirements_file)],
                cwd=str(backend_dir.parent)
            )

            if result.returncode != 0:
                print(f"{Colors.RED}❌ 安装失败{Colors.RESET}")
                return False

        print(f"\n{Colors.GREEN}✓ Python 依赖检查完成{Colors.RESET}\n")
        return True

    except Exception as e:
        print(f"{Colors.RED}❌ 检查过程出错: {e}{Colors.RESET}")
        return False

def check_nodejs():
    """检查 Node.js 依赖"""
    print(f"{Colors.CYAN}[2] 检查 Node.js 依赖...{Colors.RESET}\n")

    frontend_dir = Path("electron-app")

    if not frontend_dir.exists():
        print(f"{Colors.RED}❌ 找不到 electron-app 目录{Colors.RESET}")
        return False

    node_modules = frontend_dir / "node_modules"
    package_json = frontend_dir / "package.json"

    if not package_json.exists():
        print(f"{Colors.RED}❌ 找不到 package.json{Colors.RESET}")
        return False

    if not node_modules.exists():
        print(f"{Colors.YELLOW}node_modules 不存在，正在安装...{Colors.RESET}\n")

        result = subprocess.run(
            ["npm", "install"],
            cwd=str(frontend_dir)
        )

        if result.returncode != 0:
            print(f"\n{Colors.RED}❌ npm install 失败{Colors.RESET}")
            return False
    else:
        print(f"{Colors.GREEN}✓{Colors.RESET} node_modules 已存在")

    print(f"\n{Colors.GREEN}✓ Node.js 依赖检查完成{Colors.RESET}\n")
    return True

def check_directories():
    """检查必要的目录"""
    print(f"{Colors.CYAN}[3] 检查目录结构...{Colors.RESET}\n")

    required_dirs = [
        ("backend", "后端代码"),
        ("electron-app", "前端代码"),
        ("images", "图片存储目录"),
    ]

    all_exist = True

    for dir_name, description in required_dirs:
        dir_path = Path(dir_name)

        if dir_path.exists():
            print(f"{Colors.GREEN}✓{Colors.RESET} {description} ({dir_name})")
        else:
            if dir_name == "images":
                # 自动创建 images 目录
                dir_path.mkdir(parents=True, exist_ok=True)
                print(f"{Colors.GREEN}✓{Colors.RESET} {description} ({dir_name}) 已创建")
            else:
                print(f"{Colors.RED}❌{Colors.RESET} 找不到 {description} ({dir_name})")
                all_exist = False

    print(f"\n{Colors.GREEN}✓ 目录检查完成{Colors.RESET}\n")
    return all_exist

def print_summary(python_ok, nodejs_ok, dirs_ok):
    """打印总结"""
    print(f"{Colors.CYAN}{'='*40}{Colors.RESET}")
    print(f"{Colors.CYAN}检查结果{Colors.RESET}")
    print(f"{Colors.CYAN}{'='*40}{Colors.RESET}\n")

    status = [
        ("Python 依赖", python_ok),
        ("Node.js 依赖", nodejs_ok),
        ("目录结构", dirs_ok),
    ]

    all_ok = all(ok for _, ok in status)

    for name, ok in status:
        status_str = f"{Colors.GREEN}✓ 正常{Colors.RESET}" if ok else f"{Colors.RED}❌ 有问题{Colors.RESET}"
        print(f"{name}: {status_str}")

    print()

    if all_ok:
        print(f"{Colors.GREEN}{Colors.BOLD}✓ 环境检查完成，可以启动应用!{Colors.RESET}")
        print(f"{Colors.CYAN}执行: python3 start.py{Colors.RESET}")
        print(f"{Colors.CYAN}或执行: start.bat (Windows){Colors.RESET}\n")
    else:
        print(f"{Colors.RED}{Colors.BOLD}❌ 环境检查发现问题，请解决后再启动{Colors.RESET}\n")

    return all_ok

def main():
    print_header()

    try:
        python_ok = check_python_modules()
        nodejs_ok = check_nodejs()
        dirs_ok = check_directories()

        all_ok = print_summary(python_ok, nodejs_ok, dirs_ok)

        return 0 if all_ok else 1

    except Exception as e:
        print(f"\n{Colors.RED}❌ 发生错误: {e}{Colors.RESET}\n")
        return 1

if __name__ == "__main__":
    sys.exit(main())
