import React, { useState, useRef, useEffect } from 'react'
import { Button, Input, Select, Space, message, Spin, Card } from 'antd'
import axios from 'axios'

const API_BASE = 'http://localhost:5000/api'

function ImageEditor({ imagePath, onClose }) {
  const canvasRef = useRef(null)
  const [isSelecting, setIsSelecting] = useState(false)
  const [startPos, setStartPos] = useState({ x: 0, y: 0 })
  const [currentPos, setCurrentPos] = useState({ x: 0, y: 0 })
  const [selectedArea, setSelectedArea] = useState(null)
  const [recognizedText, setRecognizedText] = useState('')
  const [newText, setNewText] = useState('')
  const [textColor, setTextColor] = useState('#000000')
  const [loading, setLoading] = useState(false)
  const [imageObj, setImageObj] = useState(null)
  const [scale, setScale] = useState(1)

  // 加载图片
  useEffect(() => {
    const canvas = canvasRef.current
    if (!canvas) return

    const ctx = canvas.getContext('2d')
    const img = new Image()
    img.crossOrigin = 'anonymous'
    img.src = `${API_BASE}/image/${encodeURIComponent(imagePath)}`

    img.onload = () => {
      // 计算缩放比例以适应容器
      const maxWidth = window.innerWidth * 0.8
      const maxHeight = window.innerHeight * 0.6
      const scaleX = maxWidth / img.width
      const scaleY = maxHeight / img.height
      const newScale = Math.min(scaleX, scaleY, 1)

      setScale(newScale)
      canvas.width = img.width * newScale
      canvas.height = img.height * newScale

      ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
      setImageObj(img)
    }

    img.onerror = () => {
      message.error('图片加载失败')
    }
  }, [imagePath])

  // 鼠标按下开始选择
  const handleMouseDown = (e) => {
    const canvas = canvasRef.current
    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top

    setIsSelecting(true)
    setStartPos({ x, y })
    setCurrentPos({ x, y })
  }

  // 鼠标移动绘制选择框
  const handleMouseMove = (e) => {
    if (!isSelecting) return

    const canvas = canvasRef.current
    const rect = canvas.getBoundingClientRect()
    const x = e.clientX - rect.left
    const y = e.clientY - rect.top

    setCurrentPos({ x, y })

    // 重绘图片和选择框
    const ctx = canvas.getContext('2d')
    ctx.clearRect(0, 0, canvas.width, canvas.height)
    if (imageObj) {
      ctx.drawImage(imageObj, 0, 0, canvas.width, canvas.height)
    }

    // 绘制选择框
    ctx.strokeStyle = '#ff4d4f'
    ctx.lineWidth = 2
    ctx.strokeRect(startPos.x, startPos.y, x - startPos.x, y - startPos.y)
  }

  // 鼠标释放完成选择
  const handleMouseUp = (e) => {
    if (!isSelecting) return

    setIsSelecting(false)

    const width = Math.abs(currentPos.x - startPos.x)
    const height = Math.abs(currentPos.y - startPos.y)

    if (width < 10 || height < 10) {
      message.warning('选择区域太小')
      return
    }

    // 计算实际图片上的坐标（考虑缩放）
    const area = {
      x: Math.min(startPos.x, currentPos.x) / scale,
      y: Math.min(startPos.y, currentPos.y) / scale,
      width: width / scale,
      height: height / scale
    }

    setSelectedArea(area)
    message.success('区域已选择，点击"识别文字"进行OCR识别')
  }

  // OCR 识别选中区域
  const recognizeArea = async () => {
    if (!selectedArea) {
      message.warning('请先选择要识别的区域')
      return
    }

    setLoading(true)
    try {
      const response = await axios.post(`${API_BASE}/ocr-area`, {
        image_path: imagePath,
        area: selectedArea
      })

      const text = response.data.text
      setRecognizedText(text)
      setNewText(text)
      message.success('文字识别成功')
    } catch (error) {
      message.error('OCR识别失败: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  // 替换文字
  const replaceText = async () => {
    if (!selectedArea) {
      message.warning('请先选择区域')
      return
    }

    if (!newText.trim()) {
      message.warning('请输入新文字')
      return
    }

    setLoading(true)
    try {
      const response = await axios.post(`${API_BASE}/replace-text`, {
        image_path: imagePath,
        area: selectedArea,
        new_text: newText,
        text_color: textColor
      })

      // 重新加载编辑后的图片
      const canvas = canvasRef.current
      const ctx = canvas.getContext('2d')
      const img = new Image()
      img.crossOrigin = 'anonymous'
      img.src = `${API_BASE}/image/${encodeURIComponent(response.data.output_path)}?t=${Date.now()}`

      img.onload = () => {
        ctx.clearRect(0, 0, canvas.width, canvas.height)
        ctx.drawImage(img, 0, 0, canvas.width, canvas.height)
        setImageObj(img)
      }

      message.success('文字替换成功')
      setSelectedArea(null)
      setRecognizedText('')
      setNewText('')
    } catch (error) {
      message.error('文字替换失败: ' + error.message)
    } finally {
      setLoading(false)
    }
  }

  // 打印图片
  const printImage = async () => {
    try {
      const response = await axios.post(`${API_BASE}/print-image`, {
        image_path: imagePath
      })

      message.success(response.data.message)
    } catch (error) {
      message.error('打印失败: ' + error.message)
    }
  }

  return (
    <Spin spinning={loading}>
      <div style={{ padding: '20px' }}>
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 工具栏 */}
          <Card size="small">
            <Space wrap>
              <span>使用鼠标拖动选择区域</span>
              <Button type="primary" onClick={recognizeArea} disabled={!selectedArea}>
                识别文字
              </Button>
              <Button type="primary" onClick={replaceText} disabled={!selectedArea || !newText}>
                替换文字
              </Button>
              <Button onClick={printImage}>打印图片</Button>
            </Space>
          </Card>

          {/* 画布 */}
          <div style={{ textAlign: 'center', background: '#f0f0f0', padding: '20px' }}>
            <canvas
              ref={canvasRef}
              onMouseDown={handleMouseDown}
              onMouseMove={handleMouseMove}
              onMouseUp={handleMouseUp}
              style={{
                border: '1px solid #d9d9d9',
                cursor: 'crosshair',
                maxWidth: '100%'
              }}
            />
          </div>

          {/* 文字编辑区 */}
          {recognizedText && (
            <Card title="文字编辑" size="small">
              <Space direction="vertical" style={{ width: '100%' }}>
                <div>
                  <div style={{ marginBottom: 8 }}>识别的文字：</div>
                  <Input.TextArea
                    value={recognizedText}
                    disabled
                    rows={3}
                    style={{ background: '#f5f5f5' }}
                  />
                </div>

                <div>
                  <div style={{ marginBottom: 8 }}>新文字：</div>
                  <Input.TextArea
                    value={newText}
                    onChange={(e) => setNewText(e.target.value)}
                    rows={3}
                    placeholder="输入要替换的新文字"
                  />
                </div>

                <div>
                  <span style={{ marginRight: '10px' }}>文字颜色：</span>
                  <Input
                    type="color"
                    value={textColor}
                    onChange={(e) => setTextColor(e.target.value)}
                    style={{ width: 60, height: 32 }}
                  />
                  <span style={{ marginLeft: '10px', color: '#666', fontSize: '12px' }}>
                    （字体大小会根据选择区域自动调整）
                  </span>
                </div>
              </Space>
            </Card>
          )}
        </Space>
      </div>
    </Spin>
  )
}

export default ImageEditor
