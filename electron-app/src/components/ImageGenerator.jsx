import React, { useState, useEffect } from 'react'
import {
  Card,
  Button,
  Input,
  Form,
  Spin,
  message,
  Space,
  Row,
  Col,
  Select,
  Slider,
  InputNumber,
  Tag,
  Divider,
  Empty,
  Image,
  Modal,
  Tooltip
} from 'antd'
import {
  BgColorsOutlined,
  StopOutlined,
  DownloadOutlined,
  CopyOutlined,
  DeleteOutlined
} from '@ant-design/icons'
import axios from 'axios'
import './ImageGenerator.css'

const API_BASE = 'http://localhost:5000/api'

function ImageGenerator() {
  const [form] = Form.useForm()
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [prompt, setPrompt] = useState('')
  const [referenceImage, setReferenceImage] = useState(null)  // 图文生图的参考图片
  const [referenceImageUrl, setReferenceImageUrl] = useState('')  // 参考图片 URL
  const [size, setSize] = useState('2K')
  const [responseFormat, setResponseFormat] = useState('url')
  const [watermark, setWatermark] = useState(true)
  const [generatedImages, setGeneratedImages] = useState([])
  const [currentRequestId, setCurrentRequestId] = useState(null)
  const [tasks, setTasks] = useState({})
  const [mode, setMode] = useState('text')  // 'text' 或 'image-to-image'

  // 初始化：获取服务状态
  useEffect(() => {
    checkServiceStatus()
  }, [])

  // 检查 Seedream 服务状态
  const checkServiceStatus = async () => {
    try {
      const response = await axios.get(`${API_BASE}/seedream/status`)
      if (!response.data.available) {
        message.warning('Seedream 服务未初始化，图片生成功能不可用')
      }
    } catch (error) {
      console.warn('无法连接到 Seedream 服务:', error.message)
    }
  }

  // 生成图片
  const handleGenerate = async () => {
    if (!prompt.trim()) {
      message.error('请输入提示词')
      return
    }

    if (mode === 'image-to-image' && !referenceImageUrl.trim()) {
      message.error('请输入或选择参考图片 URL')
      return
    }

    setGenerating(true)
    setLoading(true)

    try {
      const requestData = {
        prompt: prompt.trim(),
        size,
        response_format: responseFormat,
        watermark
      }

      // 如果是图文生图模式，添加参考图片
      if (mode === 'image-to-image' && referenceImageUrl) {
        requestData.image = referenceImageUrl
      }

      const response = await axios.post(`${API_BASE}/seedream/generate`, requestData)

      const { request_id, status, image_url, mode: response_mode, message: msg } = response.data

      setCurrentRequestId(request_id)

      // 记录任务
      setTasks(prev => ({
        ...prev,
        [request_id]: {
          prompt: prompt.trim(),
          status,
          image_url,
          created_at: new Date().toISOString(),
          size
        }
      }))

      message.success('图片生成请求已提交')

      // 如果是官方 SDK（同步返回），直接添加到已生成列表
      if (status === 'completed' && image_url) {
        setGeneratedImages(prev => [...prev, {
          id: request_id,
          prompt: prompt.trim(),
          url: image_url,
          size,
          generatedAt: new Date().toLocaleString()
        }])
      } else if (status === 'processing') {
        // 自定义客户端（异步），需要轮询查询
        pollGenerationStatus(request_id)
      }

      // 清空表单
      setPrompt('')
    } catch (error) {
      message.error('生成失败: ' + error.response?.data?.error || error.message)
    } finally {
      setGenerating(false)
      setLoading(false)
    }
  }

  // 轮询查询生成状态
  const pollGenerationStatus = async (requestId) => {
    let attempts = 0
    const maxAttempts = 30 // 最多查询 30 次（~5 分钟）
    const pollInterval = 10000 // 每 10 秒查询一次

    const poll = async () => {
      if (attempts >= maxAttempts) {
        message.warning('生成超时，请稍后刷新查看结果')
        return
      }

      try {
        const response = await axios.get(`${API_BASE}/seedream/query/${requestId}`)
        const { status, image_url, message: msg } = response.data

        // 更新任务状态
        setTasks(prev => ({
          ...prev,
          [requestId]: {
            ...prev[requestId],
            status,
            image_url
          }
        }))

        if (status === 'completed' && image_url) {
          // 生成完成，添加到已生成列表
          setGeneratedImages(prev => [...prev, {
            id: requestId,
            prompt: tasks[requestId]?.prompt,
            url: image_url,
            size: tasks[requestId]?.size,
            generatedAt: new Date().toLocaleString()
          }])
          message.success('图片生成完成！')
          return
        } else if (status === 'failed') {
          message.error('图片生成失败: ' + msg)
          return
        }

        // 继续轮询
        attempts++
        setTimeout(poll, pollInterval)
      } catch (error) {
        console.error('查询状态失败:', error.message)
        attempts++
        setTimeout(poll, pollInterval)
      }
    }

    poll()
  }

  // 下载图片
  const handleDownload = async (imageUrl, prompt) => {
    try {
      setLoading(true)
      const fileName = `seedream_${new Date().getTime()}.jpg`

      const response = await axios.post(`${API_BASE}/seedream/download`, {
        image_url: imageUrl,
        save_path: fileName
      })

      message.success('图片已下载: ' + response.data.path)
    } catch (error) {
      message.error('下载失败: ' + error.response?.data?.error || error.message)
    } finally {
      setLoading(false)
    }
  }

  // 复制提示词
  const handleCopyPrompt = (text) => {
    navigator.clipboard.writeText(text)
    message.success('已复制到剪贴板')
  }

  // 删除已生成的图片记录
  const handleDelete = (id) => {
    setGeneratedImages(prev => prev.filter(img => img.id !== id))
    message.success('已删除')
  }

  // 预设提示词
  const presetPrompts = [
    '一只可爱的蓝色猫咪，坐在月光下，油画风格，高质量',
    '星空下的城市夜景，霓虹灯，赛博朋克风格，细节丰富',
    '春天的樱花树，樱花飘落，阳光透过树叶，唯美',
    '古老的城堡，神秘雾气，哥特风格，黄昏',
    '宇航员在太空中，地球在远方，科幻风格，高清'
  ]

  return (
    <div className="image-generator-container">
      <Row gutter={[16, 16]}>
        {/* 左侧：生成面板 */}
        <Col xs={24} md={12}>
          <Card
            title="图片生成器"
            extra={<Tag color="blue">Seedream 4.0</Tag>}
            className="generator-card"
          >
            {/* 生成模式选择 */}
            <Form layout="vertical">
              <Form.Item label="生成模式" required>
                <Select
                  value={mode}
                  onChange={setMode}
                  disabled={generating}
                >
                  <Select.Option value="text">📝 文本生图</Select.Option>
                  <Select.Option value="image-to-image">🖼️  图文生图（参考图片优化）</Select.Option>
                </Select>
              </Form.Item>

              {/* 参考图片输入（仅在图文生图模式显示） */}
              {mode === 'image-to-image' && (
                <Form.Item label="参考图片 URL" required>
                  <Input
                    value={referenceImageUrl}
                    onChange={(e) => setReferenceImageUrl(e.target.value)}
                    placeholder="输入参考图片 URL（例如：https://...image.jpg）"
                    disabled={generating}
                  />
                  <div style={{ fontSize: 12, color: '#999', marginTop: 8 }}>
                    参考图片将作为基础，AI 会根据提示词进行风格转换和优化
                  </div>
                </Form.Item>
              )}

              {/* 提示词输入 */}
              <Form.Item label="提示词" required>
                <Input.TextArea
                  value={prompt}
                  onChange={(e) => setPrompt(e.target.value)}
                  placeholder={mode === 'text' ? '描述你想生成的图片...' : '描述你想如何优化参考图片...'}
                  rows={4}
                  disabled={generating}
                />
              </Form.Item>

              {/* 预设提示词 */}
              <Form.Item label="预设提示词">
                <div className="preset-prompts">
                  {presetPrompts.map((p, idx) => (
                    <Button
                      key={idx}
                      type="default"
                      size="small"
                      onClick={() => setPrompt(p)}
                      style={{ marginBottom: 8, marginRight: 8 }}
                      disabled={generating}
                    >
                      {p.substring(0, 20)}...
                    </Button>
                  ))}
                </div>
              </Form.Item>

              <Divider />

              {/* 图片尺寸 */}
              <Form.Item label="图片尺寸">
                <Select
                  value={size}
                  onChange={setSize}
                  disabled={generating}
                >
                  <Select.Option value="1024">1024x1024</Select.Option>
                  <Select.Option value="2K">2K (2048x2048)</Select.Option>
                </Select>
              </Form.Item>

              {/* 响应格式 */}
              <Form.Item label="响应格式">
                <Select
                  value={responseFormat}
                  onChange={setResponseFormat}
                  disabled={generating}
                >
                  <Select.Option value="url">图片 URL</Select.Option>
                  <Select.Option value="base64">Base64 编码</Select.Option>
                </Select>
              </Form.Item>

              {/* 水印 */}
              <Form.Item>
                <Space>
                  <span>添加水印:</span>
                  <Select
                    value={watermark}
                    onChange={setWatermark}
                    disabled={generating}
                    style={{ width: 100 }}
                  >
                    <Select.Option value={true}>是</Select.Option>
                    <Select.Option value={false}>否</Select.Option>
                  </Select>
                </Space>
              </Form.Item>

              <Divider />

              {/* 生成按钮 */}
              <Form.Item>
                <Button
                  type="primary"
                  block
                  size="large"
                  icon={<BgColorsOutlined />}
                  onClick={handleGenerate}
                  loading={generating}
                  disabled={generating || !prompt.trim()}
                >
                  {generating ? '生成中...' : '生成图片'}
                </Button>
              </Form.Item>

              {/* 状态信息 */}
              {currentRequestId && (
                <Card size="small" style={{ marginTop: 16 }}>
                  <div style={{ fontSize: 12 }}>
                    <div>
                      <strong>请求 ID:</strong>{' '}
                      <code style={{ wordBreak: 'break-all' }}>
                        {currentRequestId}
                      </code>
                    </div>
                    <div style={{ marginTop: 8 }}>
                      <strong>任务状态:</strong>{' '}
                      {tasks[currentRequestId]?.status === 'completed' ? (
                        <Tag color="green">已完成</Tag>
                      ) : tasks[currentRequestId]?.status === 'processing' ? (
                        <Tag color="blue">处理中</Tag>
                      ) : (
                        <Tag>{tasks[currentRequestId]?.status || '未知'}</Tag>
                      )}
                    </div>
                  </div>
                </Card>
              )}
            </Form>
          </Card>
        </Col>

        {/* 右侧：已生成的图片 */}
        <Col xs={24} md={12}>
          <Card
            title="已生成的图片"
            extra={<Tag color="green">{generatedImages.length}</Tag>}
            className="generated-images-card"
          >
            {generatedImages.length === 0 ? (
              <Empty description="还没有生成任何图片" />
            ) : (
              <Spin spinning={loading}>
                <div className="images-grid">
                  {generatedImages.map((img) => (
                    <Card
                      key={img.id}
                      size="small"
                      className="image-card"
                      cover={
                        <Image
                          src={img.url}
                          alt={img.prompt}
                          style={{ height: 200, objectFit: 'cover' }}
                          preview
                        />
                      }
                    >
                      <div style={{ fontSize: 12 }}>
                        <Tooltip title={img.prompt}>
                          <div className="prompt-text">
                            {img.prompt.substring(0, 40)}...
                          </div>
                        </Tooltip>
                        <div style={{ marginTop: 8, color: '#999' }}>
                          {img.generatedAt}
                        </div>
                      </div>

                      <Space style={{ marginTop: 12, width: '100%' }} size="small">
                        <Tooltip title="复制提示词">
                          <Button
                            type="text"
                            size="small"
                            icon={<CopyOutlined />}
                            onClick={() => handleCopyPrompt(img.prompt)}
                          />
                        </Tooltip>

                        <Tooltip title="下载">
                          <Button
                            type="text"
                            size="small"
                            icon={<DownloadOutlined />}
                            onClick={() => handleDownload(img.url, img.prompt)}
                          />
                        </Tooltip>

                        <Tooltip title="删除">
                          <Button
                            type="text"
                            danger
                            size="small"
                            icon={<DeleteOutlined />}
                            onClick={() => handleDelete(img.id)}
                          />
                        </Tooltip>
                      </Space>
                    </Card>
                  ))}
                </div>
              </Spin>
            )}
          </Card>
        </Col>
      </Row>
    </div>
  )
}

export default ImageGenerator
