# 图片OCR检索与编辑工具 - 启动脚本 (PowerShell)

Write-Host "`n======================================" -ForegroundColor Cyan
Write-Host "  图片OCR检索与编辑工具 - 启动脚本" -ForegroundColor Cyan
Write-Host "======================================`n" -ForegroundColor Cyan

# 检查Python
try {
    $pythonVersion = python3 --version 2>&1
    Write-Host "✓ Python 已安装: $pythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 错误: 未找到Python3" -ForegroundColor Red
    Write-Host "请确保Python已安装并添加到PATH" -ForegroundColor Yellow
    pause
    exit 1
}

# 检查Node.js
try {
    $nodeVersion = node --version 2>&1
    Write-Host "✓ Node.js 已安装: $nodeVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ 错误: 未找到Node.js" -ForegroundColor Red
    Write-Host "请确保Node.js已安装并添加到PATH" -ForegroundColor Yellow
    pause
    exit 1
}

Write-Host "`n开始启动服务...`n" -ForegroundColor Cyan

# 启动后端服务
Write-Host "[1/3] 正在启动后端 Flask 服务..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit -Command `"cd '$PSScriptRoot\backend'; python3 app.py`"" -WindowStyle Normal
Start-Sleep -Seconds 3

# 启动Vite开发服务器
Write-Host "[2/3] 正在启动前端 Vite 开发服务器..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit -Command `"cd '$PSScriptRoot\electron-app'; npm run dev`"" -WindowStyle Normal
Start-Sleep -Seconds 2

# 启动Electron客户端
Write-Host "[3/3] 正在启动 Electron 客户端..." -ForegroundColor Yellow
Start-Process powershell -ArgumentList "-NoExit -Command `"cd '$PSScriptRoot\electron-app'; npm run electron`"" -WindowStyle Normal

Write-Host "`n✓ 所有服务已启动!`n" -ForegroundColor Green
Write-Host "后端服务: http://localhost:5000" -ForegroundColor Cyan
Write-Host "前端服务: http://localhost:5175" -ForegroundColor Cyan
Write-Host "`n提示: 关闭任意窗口会停止对应服务" -ForegroundColor Gray
Write-Host "若要完全关闭，请关闭所有弹出的PowerShell窗口`n" -ForegroundColor Gray

pause
