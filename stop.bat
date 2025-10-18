@echo off
chcp 65001 >nul
echo.
echo ======================================
echo   关闭所有服务
echo ======================================
echo.

echo 正在关闭所有运行中的服务...
echo.

REM 关闭 Flask 后端
taskkill /F /IM python.exe /T >nul 2>&1
if errorlevel 0 (
    echo ✓ 后端 Flask 服务已关闭
)

REM 关闭 Node.js 进程（npm）
taskkill /F /IM node.exe /T >nul 2>&1
if errorlevel 0 (
    echo ✓ 前端服务已关闭
)

REM 关闭 Electron
taskkill /F /IM electron.exe /T >nul 2>&1
if errorlevel 0 (
    echo ✓ Electron 客户端已关闭
)

echo.
echo ✓ 所有服务已关闭
echo.
pause
