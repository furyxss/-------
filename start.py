#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
图片OCR检索与编辑工具 - 跨平台启动脚本
支持 Windows, macOS, Linux
"""

import os
import sys
import subprocess
import time
import signal
from pathlib import Path

class Colors:
    """ANSI 颜色代码"""
    CYAN = '\033[96m'
    GREEN = '\033[92m'
    YELLOW = '\033[93m'
    RED = '\033[91m'
    RESET = '\033[0m'
    BOLD = '\033[1m'

def print_header():
    """打印欢迎头"""
    print(f"\n{Colors.CYAN}{Colors.BOLD}")
    print("======================================")
    print("  图片OCR检索与编辑工具 - 启动脚本")
    print("======================================")
    print(f"{Colors.RESET}\n")

def check_command(cmd, name):
    """检查命令是否存在"""
    try:
        subprocess.run([cmd, "--version"], capture_output=True, check=True)
        version = subprocess.run([cmd, "--version"], capture_output=True, text=True).stdout.strip()
        print(f"{Colors.GREEN}✓ {name} 已安装: {version}{Colors.RESET}")
        return True
    except (subprocess.CalledProcessError, FileNotFoundError):
        print(f"{Colors.RED}❌ 错误: 未找到 {name}{Colors.RESET}")
        print(f"{Colors.YELLOW}请确保 {name} 已安装并添加到 PATH{Colors.RESET}")
        return False

def start_service(name, cwd, command, delay=2):
    """启动一个服务"""
    print(f"{Colors.YELLOW}[*] 正在启动 {name}...{Colors.RESET}")
    try:
        if sys.platform == "win32":
            # Windows: 在新窗口中启动
            subprocess.Popen(
                command,
                cwd=cwd,
                shell=True,
                creationflags=subprocess.CREATE_NEW_CONSOLE
            )
        else:
            # Linux/Mac: 在后台启动
            subprocess.Popen(
                command,
                cwd=cwd,
                shell=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL
            )
        time.sleep(delay)
        print(f"{Colors.GREEN}✓ {name} 已启动{Colors.RESET}")
        return True
    except Exception as e:
        print(f"{Colors.RED}❌ 启动 {name} 失败: {e}{Colors.RESET}")
        return False

def main():
    """主函数"""
    print_header()

    # 获取脚本所在目录
    script_dir = Path(__file__).parent.absolute()
    backend_dir = script_dir / "backend"
    frontend_dir = script_dir / "electron-app"

    # 检查必要的目录
    if not backend_dir.exists():
        print(f"{Colors.RED}❌ 错误: 找不到 backend 目录{Colors.RESET}")
        return False

    if not frontend_dir.exists():
        print(f"{Colors.RED}❌ 错误: 找不到 electron-app 目录{Colors.RESET}")
        return False

    # 检查必要的命令
    print("检查依赖...\n")
    if not check_command("python3", "Python3"):
        return False

    if not check_command("node", "Node.js"):
        return False

    print()

    # 启动服务
    print("开始启动服务...\n")

    services = [
        ("后端 Flask 服务", str(backend_dir), "python3 app.py", 3),
        ("前端 Vite 开发服务器", str(frontend_dir), "npm run dev", 2),
        ("Electron 客户端", str(frontend_dir), "npm run electron", 2),
    ]

    for i, (name, cwd, cmd, delay) in enumerate(services, 1):
        print(f"[{i}/{len(services)}] ", end="")
        if not start_service(name, cwd, cmd, delay):
            print(f"{Colors.YELLOW}继续启动下一个服务...{Colors.RESET}")

    # 打印启动完成信息
    print(f"\n{Colors.GREEN}{Colors.BOLD}✓ 所有服务已启动!{Colors.RESET}\n")
    print(f"{Colors.CYAN}后端服务: http://localhost:5000{Colors.RESET}")
    print(f"{Colors.CYAN}前端服务: http://localhost:5175{Colors.RESET}\n")

    print(f"{Colors.YELLOW}提示:{Colors.RESET}")
    if sys.platform == "win32":
        print("  • 关闭任意窗口会停止对应服务")
        print("  • 若要完全关闭，请关闭所有弹出的命令窗口")
    else:
        print("  • 要停止所有服务，按 Ctrl+C")
        print("  • 或在终端中执行: pkill -f 'python3 app.py|npm run dev|npm run electron'")

    print()
    return True

if __name__ == "__main__":
    try:
        success = main()
        if success:
            if sys.platform != "win32":
                print(f"{Colors.GRAY}脚本保持运行中... 按 Ctrl+C 停止{Colors.RESET}\n")
                signal.pause()
    except KeyboardInterrupt:
        print(f"\n{Colors.YELLOW}收到中断信号，正在关闭...{Colors.RESET}")
        sys.exit(0)
    except Exception as e:
        print(f"{Colors.RED}发生错误: {e}{Colors.RESET}")
        sys.exit(1)
