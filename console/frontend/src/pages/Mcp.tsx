import { useEffect, useState } from 'react'
import { Badge, Card, Col, Descriptions, Row, Table, Tag } from 'antd'
import client from '../api/client'

export default function Mcp() {
  const [status, setStatus] = useState<any>(null)
  const [tools, setTools] = useState<any[]>([])

  useEffect(() => {
    client.get('/mcp/status').then((r) => setStatus(r.data)).catch(() => setStatus({ running: false }))
    client.get('/mcp/tools').then((r) => setTools(r.data))
  }, [])

  const columns = [
    { title: '工具名', dataIndex: 'name' },
    { title: '说明', dataIndex: 'description' },
  ]

  return (
    <div>
      <Row gutter={16}>
        <Col span={8}>
          <Card title="MCP Server 状态">
            <Descriptions column={1}>
              <Descriptions.Item label="运行状态">
                <Badge status={status?.running ? 'success' : 'error'} text={status?.running ? '运行中' : '已停止'} />
              </Descriptions.Item>
              <Descriptions.Item label="端点">{status?.endpoint || '-'}</Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={16}>
          <Card title="MCP 工具">
            <Table rowKey="name" columns={columns} dataSource={tools} pagination={false} />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
