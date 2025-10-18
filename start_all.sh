#!/bin/bash
# 图片OCR检索与编辑工具 - Linux/Mac 启动脚本

echo ""
echo "======================================"
echo "  图片OCR检索与编辑工具 - 启动脚本"
echo "======================================"
echo ""

# 获取脚本所在目录
SCRIPT_DIR="$( cd "$( dirname "${BASH_SOURCE[0]}" )" && pwd )"

# 检查Python
if ! command -v python3 &> /dev/null; then
    echo "❌ 错误: 未找到Python3"
    echo "请确保Python已安装"
    exit 1
fi

# 检查Node.js
if ! command -v node &> /dev/null; then
    echo "❌ 错误: 未找到Node.js"
    echo "请确保Node.js已安装"
    exit 1
fi

echo "✓ Python 已安装: $(python3 --version)"
echo "✓ Node.js 已安装: $(node --version)"
echo ""
echo "开始启动服务..."
echo ""

# 启动后端服务
echo "[1/3] 正在启动后端 Flask 服务..."
cd "$SCRIPT_DIR/backend"
python3 app.py &
BACKEND_PID=$!
sleep 3

# 启动Vite开发服务器
echo "[2/3] 正在启动前端 Vite 开发服务器..."
cd "$SCRIPT_DIR/electron-app"
npm run dev &
VITE_PID=$!
sleep 2

# 启动Electron客户端
echo "[3/3] 正在启动 Electron 客户端..."
npm run electron &
ELECTRON_PID=$!

echo ""
echo "✓ 所有服务已启动!"
echo ""
echo "后端服务: http://localhost:5000"
echo "前端服务: http://localhost:5175"
echo ""
echo "进程ID:"
echo "  后端: $BACKEND_PID"
echo "  Vite: $VITE_PID"
echo "  Electron: $ELECTRON_PID"
echo ""
echo "要停止所有服务，请执行:"
echo "  kill $BACKEND_PID $VITE_PID $ELECTRON_PID"
echo ""

# 等待所有进程
wait
