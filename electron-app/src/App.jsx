import React, { useState, useEffect } from 'react'
import { Layout, Button, Input, Progress, Card, Image, message, Modal, Spin, Tag, Space, Tabs } from 'antd'
import { FolderOpenOutlined, SearchOutlined, ScanOutlined, EditOutlined, BgColorsOutlined } from '@ant-design/icons'
import axios from 'axios'
import io from 'socket.io-client'
import ImageEditor from './components/ImageEditor'
import ImageGenerator from './components/ImageGenerator'
import './App.css'

const { Header, Content, Sider } = Layout
const { ipcRenderer } = window.require ? window.require('electron') : {}

const API_BASE = 'http://localhost:5000/api'
let socket = null

function App() {
  const [folderPath, setFolderPath] = useState('')
  const [searchKeywords, setSearchKeywords] = useState('')
  const [allImages, setAllImages] = useState([])
  const [searchResults, setSearchResults] = useState([])
  const [ocrProgress, setOcrProgress] = useState(0)
  const [ocrStatus, setOcrStatus] = useState('')
  const [isRecognizing, setIsRecognizing] = useState(false)
  const [stats, setStats] = useState({ total: 0, recognized: 0, unrecognized: 0 })
  const [selectedImage, setSelectedImage] = useState(null)
  const [showEditor, setShowEditor] = useState(false)
  const [activeTab, setActiveTab] = useState('search')
  const [showSeedreamModal, setShowSeedreamModal] = useState(false)
  const [seedreamImagePath, setSeedreamImagePath] = useState(null)
  const [seedreamPrompt, setSeedreamPrompt] = useState('')
  const [seedreamLoading, setSeedreamLoading] = useState(false)
  const [seedreamImageUrl, setSeedreamImageUrl] = useState(null)

  // 初始化 Socket.IO 连接
  useEffect(() => {
    socket = io('http://localhost:5000')

    socket.on('ocr_progress', (data) => {
      setOcrProgress(data.progress)
      setOcrStatus(`正在识别: ${data.current}/${data.total} (${data.progress}%)`)
    })

    socket.on('ocr_complete', (data) => {
      setIsRecognizing(false)
      setOcrProgress(100)
      setOcrStatus('识别完成！')
      message.success(data.message)
    })

    return () => {
      if (socket) socket.disconnect()
    }
  }, [])

  // 选择文件夹
  const selectFolder = async () => {
    if (!ipcRenderer) {
      message.error('请在 Electron 环境中运行')
      return
    }

    const folder = await ipcRenderer.invoke('select-folder')
    if (folder) {
      setFolderPath(folder)
      scanFolder(folder)
    }
  }

  // 扫描文件夹
  const scanFolder = async (folder) => {
    try {
      const response = await axios.post(`${API_BASE}/scan-folder`, {
        folder_path: folder
      })

      setStats({
        total: response.data.total,
        recognized: response.data.recognized,
        unrecognized: response.data.unrecognized
      })

      setAllImages(response.data.images)
      message.success(`找到 ${response.data.total} 张图片`)
    } catch (error) {
      message.error('扫描文件夹失败: ' + error.message)
    }
  }

  // 开始 OCR 识别
  const startOCR = async () => {
    if (stats.unrecognized === 0) {
      message.info('所有图片已识别完毕')
      return
    }

    setIsRecognizing(true)
    setOcrProgress(0)
    setOcrStatus('正在初始化...')

    try {
      await axios.post(`${API_BASE}/ocr-recognize`)
      message.info('OCR 识别已开始，请等待...')
    } catch (error) {
      message.error('启动 OCR 失败: ' + error.message)
      setIsRecognizing(false)
    }
  }

  // 搜索图片
  const searchImages = async () => {
    if (!searchKeywords.trim()) {
      message.warning('请输入搜索关键字')
      return
    }

    try {
      const response = await axios.post(`${API_BASE}/search`, {
        keywords: searchKeywords
      })

      setSearchResults(response.data.results)
      message.success(`找到 ${response.data.count} 张匹配的图片`)
    } catch (error) {
      message.error('搜索失败: ' + error.message)
    }
  }

  // 打开编辑器
  const openEditor = (imagePath) => {
    setSelectedImage(imagePath)
    setShowEditor(true)
  }

  // 打开 Seedream 修改对话框
  const openSeedreamModal = (imagePath) => {
    setSeedreamImagePath(imagePath)
    setSeedreamPrompt('')
    setSeedreamImageUrl(null)
    setShowSeedreamModal(true)
  }

  // 使用 Seedream 修改图片
  const handleSeedreamModify = async () => {
    if (!seedreamPrompt.trim()) {
      message.error('请输入修改提示词')
      return
    }

    if (!seedreamImagePath) {
      message.error('未找到图片路径')
      return
    }

    setSeedreamLoading(true)

    try {
      // 读取本地图片文件并转换为 Base64
      const imageUrl = `${API_BASE}/image/${encodeURIComponent(seedreamImagePath)}`

      // 下载图片
      const imageResponse = await axios.get(imageUrl, { responseType: 'blob' })
      const reader = new FileReader()

      reader.onload = async () => {
        try {
          const base64Image = reader.result

          const response = await axios.post(`${API_BASE}/seedream/generate`, {
            prompt: seedreamPrompt.trim(),
            image: base64Image, // 发送 Base64 编码的图片
            size: '2K',
            watermark: true,
            response_format: 'url'
          })

          if (response.data.status === 'completed' && response.data.image_url) {
            setSeedreamImageUrl(response.data.image_url)
            message.success('图片已生成！')
          } else {
            message.error('生成失败：' + response.data.message)
          }
          setSeedreamLoading(false)
        } catch (error) {
          message.error('修改失败: ' + error.message)
          setSeedreamLoading(false)
        }
      }

      reader.readAsDataURL(imageResponse.data)
    } catch (error) {
      message.error('修改失败: ' + error.message)
      setSeedreamLoading(false)
    }
  }

  // 下载生成的图片
  const handleDownloadSeedreamImage = async () => {
    if (!seedreamImageUrl) {
      message.error('未找到生成的图片')
      return
    }

    try {
      setSeedreamLoading(true)
      const fileName = `seedream_modified_${Date.now()}.jpg`

      const response = await axios.post(`${API_BASE}/seedream/download`, {
        image_url: seedreamImageUrl,
        save_path: fileName
      })

      message.success('图片已下载: ' + response.data.path)
      setShowSeedreamModal(false)
    } catch (error) {
      message.error('下载失败: ' + error.message)
    } finally {
      setSeedreamLoading(false)
    }
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Header style={{ background: '#001529', padding: '0 20px' }}>
        <h1 style={{ color: 'white', margin: 0, lineHeight: '64px' }}>
          图片 OCR 检索与编辑工具
        </h1>
      </Header>

      <Layout>
        <Sider width={300} style={{ background: '#fff', padding: '20px' }}>
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            {/* 文件夹选择 */}
            <Card title="图片文件夹" size="small">
              <Button
                type="primary"
                icon={<FolderOpenOutlined />}
                onClick={selectFolder}
                block
              >
                选择文件夹
              </Button>
              {folderPath && (
                <div style={{ marginTop: 10, fontSize: 12, color: '#666' }}>
                  {folderPath}
                </div>
              )}
            </Card>

            {/* 统计信息 */}
            {stats.total > 0 && (
              <Card title="统计信息" size="small">
                <div>
                  <Tag color="blue">总计: {stats.total}</Tag>
                  <Tag color="green">已识别: {stats.recognized}</Tag>
                  <Tag color="orange">未识别: {stats.unrecognized}</Tag>
                </div>
              </Card>
            )}

            {/* OCR 识别 */}
            <Card title="OCR 识别" size="small">
              <Button
                type="primary"
                icon={<ScanOutlined />}
                onClick={startOCR}
                disabled={isRecognizing || stats.total === 0}
                loading={isRecognizing}
                block
              >
                {isRecognizing ? '识别中...' : '识别图片文字'}
              </Button>

              {isRecognizing && (
                <div style={{ marginTop: 15 }}>
                  <Progress percent={ocrProgress} status="active" />
                  <div style={{ marginTop: 8, fontSize: 12, color: '#666' }}>
                    {ocrStatus}
                  </div>
                </div>
              )}
            </Card>

            {/* 搜索 */}
            <Card title="搜索图片" size="small">
              <Input.Search
                placeholder="输入关键字 (如: PETG 经济 黑色)"
                value={searchKeywords}
                onChange={(e) => setSearchKeywords(e.target.value)}
                onSearch={searchImages}
                enterButton={<SearchOutlined />}
              />
              <div style={{ marginTop: 8, fontSize: 12, color: '#999' }}>
                多个关键字用空格分隔
              </div>
            </Card>
          </Space>
        </Sider>

        <Content style={{ padding: '20px', background: '#f0f2f5' }}>
          <Tabs
            activeKey={activeTab}
            onChange={setActiveTab}
            items={[
              {
                key: 'search',
                label: (
                  <>
                    <SearchOutlined />
                    图片搜索与编辑
                  </>
                ),
                children: (
                  <>
                    {searchResults.length === 0 ? (
                      <div
                        style={{
                          textAlign: 'center',
                          padding: '100px 0',
                          color: '#999'
                        }}
                      >
                        <SearchOutlined style={{ fontSize: 64, marginBottom: 20 }} />
                        <div>请选择文件夹并搜索图片</div>
                      </div>
                    ) : (
                      <div
                        style={{
                          display: 'grid',
                          gridTemplateColumns: 'repeat(auto-fill, minmax(300px, 1fr))',
                          gap: '20px'
                        }}
                      >
                        {searchResults.map((item, index) => (
                          <Card
                            key={index}
                            hoverable
                            cover={
                              <Image
                                src={`${API_BASE}/image/${encodeURIComponent(item.path)}`}
                                alt={item.filename}
                                style={{ height: 250, objectFit: 'contain' }}
                              />
                            }
                            actions={[
                              <Button
                                type="primary"
                                icon={<EditOutlined />}
                                onClick={() => openEditor(item.path)}
                              >
                                编辑图片
                              </Button>,
                              <Button
                                type="default"
                                icon={<BgColorsOutlined />}
                                onClick={() => openSeedreamModal(item.path)}
                              >
                                Seedream 修改
                              </Button>
                            ]}
                          >
                            <Card.Meta
                              title={item.filename}
                              description={
                                <div
                                  style={{
                                    fontSize: 12,
                                    color: '#52c41a',
                                    maxHeight: 60,
                                    overflow: 'hidden'
                                  }}
                                >
                                  {item.text.substring(0, 100)}
                                  {item.text.length > 100 && '...'}
                                </div>
                              }
                            />
                          </Card>
                        ))}
                      </div>
                    )}
                  </>
                )
              },
              {
                key: 'generate',
                label: (
                  <>
                    <BgColorsOutlined />
                    图片生成
                  </>
                ),
                children: <ImageGenerator />
              }
            ]}
          />
        </Content>
      </Layout>

      {/* 图片编辑器 Modal */}
      <Modal
        title="编辑图片"
        open={showEditor}
        onCancel={() => setShowEditor(false)}
        width="90%"
        footer={null}
        destroyOnClose
      >
        {selectedImage && (
          <ImageEditor imagePath={selectedImage} onClose={() => setShowEditor(false)} />
        )}
      </Modal>

      {/* Seedream 修改 Modal */}
      <Modal
        title="使用 Seedream 修改图片"
        open={showSeedreamModal}
        onCancel={() => setShowSeedreamModal(false)}
        width="800px"
        footer={[
          <Button key="cancel" onClick={() => setShowSeedreamModal(false)}>
            关闭
          </Button>,
          <Button
            key="generate"
            type="primary"
            loading={seedreamLoading}
            onClick={handleSeedreamModify}
            disabled={!seedreamPrompt.trim()}
          >
            生成修改
          </Button>,
          seedreamImageUrl && (
            <Button
              key="download"
              type="primary"
              success
              loading={seedreamLoading}
              onClick={handleDownloadSeedreamImage}
            >
              下载生成的图片
            </Button>
          )
        ]}
        destroyOnClose
      >
        <Space direction="vertical" style={{ width: '100%' }} size="large">
          {/* 原始图片预览 */}
          <div>
            <div style={{ marginBottom: 8, fontWeight: 'bold' }}>原始图片：</div>
            <Image
              src={`${API_BASE}/image/${encodeURIComponent(seedreamImagePath || '')}`}
              style={{ maxHeight: 300, maxWidth: '100%' }}
              preview
            />
          </div>

          {/* 修改提示词输入 */}
          <div>
            <div style={{ marginBottom: 8, fontWeight: 'bold' }}>
              修改提示词 <span style={{ color: 'red' }}>*</span>
            </div>
            <Input.TextArea
              value={seedreamPrompt}
              onChange={(e) => setSeedreamPrompt(e.target.value)}
              placeholder="描述你想如何修改这张图片，例如：将PETG改为PLA，参数改为200-220°C"
              rows={4}
              disabled={seedreamLoading}
            />
          </div>

          {/* 生成结果预览 */}
          {seedreamImageUrl && (
            <div>
              <div style={{ marginBottom: 8, fontWeight: 'bold' }}>生成结果：</div>
              <Image
                src={seedreamImageUrl}
                style={{ maxHeight: 300, maxWidth: '100%' }}
                preview
              />
            </div>
          )}

          {seedreamLoading && (
            <div style={{ textAlign: 'center' }}>
              <Spin tip="正在生成中..." />
            </div>
          )}
        </Space>
      </Modal>
    </Layout>
  )
}

export default App
