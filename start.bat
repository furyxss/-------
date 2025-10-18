@echo off
chcp 65001 >nul
echo.
echo ======================================
echo   图片OCR检索与编辑工具 - 启动脚本
echo ======================================
echo.

setlocal enabledelayedexpansion

REM 检查Python是否安装
python3 --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到Python3，请确保Python已安装并添加到PATH
    pause
    exit /b 1
)

REM 检查Node.js是否安装
node --version >nul 2>&1
if errorlevel 1 (
    echo ❌ 错误: 未找到Node.js，请确保Node.js已安装并添加到PATH
    pause
    exit /b 1
)

echo ✓ Python 已安装
echo ✓ Node.js 已安装
echo.

REM 启动后端服务
echo [1/3] 正在启动后端服务...
start "后端服务" cmd /k "cd backend && python3 app.py"
timeout /t 3 /nobreak

REM 启动Vite开发服务器
echo [2/3] 正在启动前端开发服务器...
start "前端开发服务器" cmd /k "cd electron-app && npm run dev"
timeout /t 2 /nobreak

REM 启动Electron客户端
echo [3/3] 正在启动Electron客户端...
start "Electron客户端" cmd /k "cd electron-app && npm run electron"

echo.
echo ✓ 所有服务已启动!
echo.
echo 后端服务: http://localhost:5000
echo 前端服务: http://localhost:5175
echo.
echo 提示: 关闭任意窗口会停止对应服务
echo 若要完全关闭，请关闭所有弹出的命令窗口
echo.
pause
