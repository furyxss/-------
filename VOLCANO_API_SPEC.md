# 🌋 火山引擎 Seedream 4.0 API 规范

官方文档参考：https://www.volcengine.com/docs/82379/1541523

## 认证方式

### Authorization Header
火山引擎 API 使用 Bearer Token 认证：

```
Authorization: Bearer YOUR_API_KEY
```

### 请求示例

```bash
curl -X POST https://api.volcengine.com/image_engine/v1/create_image \
  -H "Authorization: Bearer YOUR_API_KEY" \
  -H "Content-Type: application/json" \
  -d '{...}'
```

---

## 请求格式

### 通用请求结构

```json
{
  "prompt": "图片描述文本",
  "negative_prompt": "不想要的元素（可选）",
  "width": 1024,
  "height": 1024,
  "steps": 30,
  "guidance_scale": 7.5,
  "seed": null,
  "num_images": 1,
  "style": "default"
}
```

### 参数详解

| 参数 | 类型 | 必需 | 范围 | 说明 |
|------|------|------|------|------|
| prompt | string | ✅ | - | 生成图片的文本描述 |
| negative_prompt | string | ❌ | - | 反面提示，描述不想要的内容 |
| width | int | ❌ | 512, 1024 | 图片宽度（像素） |
| height | int | ❌ | 512, 1024 | 图片高度（像素） |
| steps | int | ❌ | 20-50 | 推理步数（越高质量越好，越慢） |
| guidance_scale | float | ❌ | 3.0-15.0 | 引导系数（越高越符合提示词） |
| seed | int/null | ❌ | 0-2^32-1 | 随机种子（相同种子生成相同图片） |
| num_images | int | ❌ | 1-4 | 同时生成的图片数量 |
| style | string | ❌ | default | 艺术风格（预留参数） |

---

## 响应格式

### 成功响应 (code = 0)

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_abc123def456",
  "data": {
    "request_id": "req_abc123def456",
    "status": "processing",
    "task_id": "task_xyz789",
    "progress": 0,
    "image_urls": null,
    "images": null
  }
}
```

### 生成完成响应

```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_abc123def456",
  "data": {
    "request_id": "req_abc123def456",
    "status": "completed",
    "task_id": "task_xyz789",
    "image_urls": [
      "https://cdn.example.com/image1.jpg",
      "https://cdn.example.com/image2.jpg"
    ],
    "images": [
      {
        "url": "https://cdn.example.com/image1.jpg",
        "base64": "iVBORw0KGgoAAAA...",
        "format": "jpeg",
        "width": 1024,
        "height": 1024
      }
    ]
  }
}
```

### 错误响应 (code != 0)

```json
{
  "code": 400,
  "message": "Invalid prompt: text too long",
  "request_id": "req_abc123def456"
}
```

---

## API 端点

### 1. 创建生成任务

**POST** `/image_engine/v1/create_image`

创建一个新的图片生成任务。

**请求体：**
```json
{
  "prompt": "一只蓝色眼睛的猫咪，坐在月光下，油画风格",
  "negative_prompt": "低质量，模糊，人类",
  "width": 1024,
  "height": 1024,
  "steps": 30,
  "guidance_scale": 7.5
}
```

**响应：**
```json
{
  "code": 0,
  "message": "success",
  "request_id": "req_abc123",
  "data": {
    "request_id": "req_abc123",
    "status": "processing",
    "task_id": "task_xyz789"
  }
}
```

---

### 2. 查询生成状态

**GET** `/image_engine/v1/query_image?request_id=req_abc123`

查询指定请求的生成状态和结果。

**查询参数：**
```
request_id: 创建任务时返回的 request_id
task_id: 任务 ID（可选）
```

**响应：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "request_id": "req_abc123",
    "status": "completed",
    "image_urls": ["https://..."],
    "progress": 100
  }
}
```

---

### 3. 获取任务列表

**GET** `/image_engine/v1/list_tasks?limit=10&offset=0`

获取用户的任务列表。

**查询参数：**
```
limit: 返回数量（默认 10，最大 100）
offset: 分页偏移（默认 0）
status: 筛选状态（processing, completed, failed）
```

**响应：**
```json
{
  "code": 0,
  "message": "success",
  "data": {
    "total": 25,
    "tasks": [
      {
        "request_id": "req_abc123",
        "status": "completed",
        "created_at": "2025-10-18T10:00:00Z",
        "image_urls": ["https://..."]
      }
    ]
  }
}
```

---

## 状态转移

```
创建任务
    ↓
pending (等待处理)
    ↓
processing (处理中)
    ↓
completed ✓ (成功完成)
    ↗
failed ✗ (生成失败)
```

---

## 错误码

| 错误码 | 含义 | 解决方案 |
|--------|------|---------|
| 400 | Bad Request | 检查请求参数格式 |
| 401 | Unauthorized | 检查 API 密钥 |
| 403 | Forbidden | 账户权限不足 |
| 404 | Not Found | 请求 ID 不存在 |
| 429 | Too Many Requests | 请求过于频繁，需要限流 |
| 500 | Server Error | 服务器错误，稍后重试 |
| 503 | Service Unavailable | 服务暂时不可用 |

---

## 限流规则

| 类型 | 限制 | 说明 |
|------|------|------|
| 请求频率 | 10 req/sec | 每秒最多 10 个请求 |
| 并发任务 | 5 个 | 同时最多 5 个生成任务 |
| 月度配额 | 取决于套餐 | 具体见账户设置 |

---

## 最佳实践

### 1. 提示词优化

✅ **好的提示词：**
```
一只可爱的蓝色猫咪，坐在月光下，油画风格，高质量，细节丰富，masterpiece
```

❌ **不好的提示词：**
```
猫咪
```

### 2. 参数配置

```python
# 高速模式
{
    "width": 512,
    "height": 512,
    "steps": 20,
    "guidance_scale": 7.0
}

# 平衡模式（推荐）
{
    "width": 1024,
    "height": 1024,
    "steps": 30,
    "guidance_scale": 7.5
}

# 高质量模式
{
    "width": 1024,
    "height": 1024,
    "steps": 50,
    "guidance_scale": 8.5
}
```

### 3. 错误处理

```python
try:
    response = client.generate_image(request)
    
    if response.status == ImageStatus.PROCESSING:
        # 异步等待
        final_response = client.wait_for_completion(response.request_id)
    
    if response.status == ImageStatus.FAILED:
        # 记录错误并重试
        logger.error(f"生成失败: {response.message}")
        # 实现重试逻辑
        
except requests.exceptions.Timeout:
    # 处理超时
    print("请求超时，请稍后重试")
except requests.exceptions.RequestException as e:
    # 处理网络错误
    print(f"网络错误: {e}")
```

### 4. 性能优化

```python
# 使用连接池
session = requests.Session()
adapter = requests.adapters.HTTPAdapter(
    pool_connections=10,
    pool_maxsize=10
)
session.mount('http://', adapter)
session.mount('https://', adapter)

# 设置合理的超时
timeout = (5, 60)  # (连接超时, 读取超时)
```

### 5. 批量处理

```python
# 异步批量生成
def batch_generate(prompts):
    tasks = []
    
    for prompt in prompts:
        response = client.generate_image(ImageGenRequest(prompt=prompt))
        tasks.append(response.request_id)
    
    # 并行等待所有任务完成
    results = []
    for task_id in tasks:
        result = client.wait_for_completion(task_id)
        results.append(result)
    
    return results
```

---

## 计费说明

### 按使用量计费

| 操作 | 单价 | 说明 |
|------|------|------|
| 创建生成任务 | 根据模型 | 1024x1024 高质量 |
| 查询状态 | 免费 | 无限制查询 |
| 获取任务列表 | 免费 | 无限制查询 |

### 优化成本

```python
# ❌ 成本高：频繁调用高质量模式
for i in range(100):
    client.generate_and_wait(prompt, steps=50)

# ✅ 成本低：合理使用参数
results = []
for prompt in prompts:
    response = client.generate_image(
        ImageGenRequest(prompt, steps=30)  # 平衡模式
    )
    results.append(response)
```

---

## 故障排除

### 问题 1：401 Unauthorized

**原因：** API 密钥无效或过期

**解决：**
```bash
# 检查 .env 文件
cat .env

# 验证 API 密钥格式
# 应该是 Bearer Token 格式
```

### 问题 2：429 Too Many Requests

**原因：** 请求过于频繁

**解决：**
```python
import time
from ratelimit import limits, sleep_and_retry

@sleep_and_retry
@limits(calls=10, period=1)
def rate_limited_generate(client, prompt):
    return client.generate_image(prompt)
```

### 问题 3：生成超时

**原因：** 网络较慢或服务负载高

**解决：**
```python
# 增加超时时间
response = client.wait_for_completion(
    request_id,
    max_wait=900  # 15 分钟
)
```

---

## 完整工作流程

```
1. 初始化客户端
   ↓
2. 创建生成请求
   ↓
3. 提交任务
   ↓
4. 轮询查询状态
   ↓
5. 获取结果
   ↓
6. 下载图片
   ↓
7. 本地处理
```

---

## 参考资源

- 官方文档：https://www.volcengine.com/docs/82379/1541523
- 控制台：https://console.volcengine.com/
- API 地址：https://api.volcengine.com/

---

**更新时间：** 2025-10-18

**版本：** 1.0 (Seedream 4.0)
