# 图片 OCR 检索与编辑工具

这是一个基于 Electron + React + Flask 的桌面应用，用于图片 OCR 识别、关键词搜索和图片编辑。

## 功能特性

1. **OCR 识别**：使用 PaddleOCR 识别图片中的文字内容
2. **关键词搜索**：根据图片内容中的文字进行搜索（支持多关键词）
3. **图片编辑**：框选区域识别文字，编辑并替换图片中的文字
4. **高质量修复** ⭐：集成 LaMa 神经网络，实现 Photoshop 级别的文字替换效果
5. **打印功能**：支持打印编辑后的图片
6. **异步处理**：OCR 识别不会阻塞 UI，实时显示识别进度
7. **智能缓存**：本地 JSON 缓存 OCR 结果，加速后续搜索

## 技术栈

### 前端
- **Electron**：桌面应用框架
- **React**：UI 框架
- **Ant Design**：UI 组件库
- **Vite**：构建工具
- **Socket.IO**：WebSocket 实时通信

### 后端
- **Flask**：Python Web 框架
- **PaddleOCR**：中文 OCR 引擎（精度高，支持中英文混合）
- **LaMa**：神经网络修复算法（高质量文字替换）
- **OpenCV**：传统图像处理（备用方案）
- **Flask-SocketIO**：WebSocket 支持（实时进度反馈）
- **Pillow**：图片处理

## 项目结构

```
图片打印修改/
├── electron-app/           # Electron + React 前端
│   ├── src/
│   │   ├── components/     # React 组件
│   │   │   └── ImageEditor.jsx  # 图片编辑组件
│   │   ├── App.jsx         # 主应用组件
│   │   ├── main.jsx        # React 入口
│   │   ├── App.css         # 应用样式
│   │   └── index.css       # 全局样式
│   ├── main.js             # Electron 主进程
│   ├── index.html          # HTML 模板
│   ├── package.json        # 项目配置
│   └── vite.config.js      # Vite 配置
│
└── backend/                # Flask 后端
    ├── app.py              # Flask 应用主文件
    └── requirements.txt    # Python 依赖
```

## 安装步骤

### 1. 安装 Node.js 依赖

```bash
cd electron-app
npm install
```

### 2. 安装 Python 依赖

```bash
cd backend
python3 -m pip install -r requirements.txt
```

## 运行应用

### 🎯 方式一：一键启动（推荐）

#### Windows 用户
双击运行 `start.bat`：
```
start.bat
```

#### 所有平台
```bash
python3 start.py
```

#### macOS/Linux
```bash
bash start_all.sh
```

### 方式二：分别启动（用于开发调试）

**终端 1 - 启动后端服务：**
```bash
cd backend
python3 app.py
```

**终端 2 - 启动 Vite 开发服务器：**
```bash
cd electron-app
npm run dev
```

**终端 3 - 启动 Electron：**
```bash
cd electron-app
npm run electron
```

### 环境检查

运行以下命令检查环境是否正确配置：
```bash
python3 init_env.py
```

### 关闭服务

Windows 用户：双击 `stop.bat`

其他用户：在启动窗口按 `Ctrl+C`

## 使用说明

### 1. 扫描图片文件夹

1. 点击左侧边栏的"选择文件夹"按钮
2. 选择包含图片的文件夹
3. 系统会自动扫描文件夹中的所有图片

### 2. OCR 识别

1. 扫描文件夹后，点击"识别图片文字"按钮
2. 系统会在后台进行 OCR 识别，不会阻塞 UI
3. 进度条会实时显示识别进度
4. 识别结果会缓存到 `ocr_cache.json`，避免重复识别

### 3. 搜索图片

1. 在搜索框中输入关键词（支持多个关键词，用空格分隔）
2. 例如：`PETG 经济 黑色`
3. 点击搜索按钮或按回车
4. 系统会显示所有包含这些关键词的图片

### 4. 编辑图片

1. 在搜索结果中点击"编辑图片"按钮
2. 使用鼠标拖动选择要编辑的区域
3. 点击"识别文字"识别选中区域的文字
4. 在文本框中修改文字内容
5. 调整字体大小和颜色（可选）
6. 点击"替换文字"应用修改

### 5. 打印图片

在图片编辑器中点击"打印图片"按钮即可打印当前图片。

## API 端点

### 后端 API (http://localhost:5000/api)

- `POST /api/scan-folder` - 扫描文件夹获取图片列表
- `POST /api/ocr-recognize` - 启动 OCR 识别（异步）
- `POST /api/search` - 搜索图片
- `POST /api/ocr-area` - 识别图片中的指定区域
- `POST /api/replace-text` - 替换图片中的文字
- `POST /api/print-image` - 打印图片
- `GET /api/image/<path>` - 获取图片文件

### WebSocket 事件

- `ocr_progress` - OCR 识别进度更新
- `ocr_complete` - OCR 识别完成

## 注意事项

1. **首次运行**：PaddleOCR 会自动下载模型文件，可能需要较长时间
2. **缓存管理**：OCR 结果缓存在 `backend/ocr_cache.json`，如需重新识别可删除此文件
3. **图片格式**：支持 jpg, jpeg, png, bmp, gif 等常见图片格式
4. **中文支持**：PaddleOCR 对中英文混合文字有良好的识别效果

## 故障排除

### 问题：Electron 窗口显示空白

**解决方案**：
1. 确保 Vite 开发服务器正在运行（http://localhost:5173）
2. 确保后端服务正在运行（http://localhost:5000）
3. 检查浏览器控制台的错误信息

### 问题：OCR 识别失败

**解决方案**：
1. 检查 PaddleOCR 是否正确安装
2. 删除缓存文件 `ocr_cache.json` 重试
3. 查看后端控制台的错误日志

### 问题：无法选择文件夹

**解决方案**：
1. 确保在 Electron 环境中运行（不是浏览器）
2. 检查 Electron 主进程的 IPC 通信是否正常

## 开发说明

### 修改前端代码

前端代码位于 `electron-app/src/`，修改后 Vite 会自动热更新。

### 修改后端代码

后端代码位于 `backend/app.py`，修改后需要重启 Flask 服务。

### 构建生产版本

```bash
cd electron-app
npm run build
npm run electron
```

## 许可证

MIT License
