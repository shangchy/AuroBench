import { useEffect, useState } from 'react'
import { Badge, Card, Col, Descriptions, Row, Table } from 'antd'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Mcp() {
  const { t } = useI18n()
  const [status, setStatus] = useState<any>(null)
  const [tools, setTools] = useState<any[]>([])

  useEffect(() => {
    client.get('/mcp/status').then((r) => setStatus(r.data)).catch(() => setStatus({ running: false }))
    client.get('/mcp/tools').then((r) => setTools(r.data))
  }, [])

  const columns = [
    { title: t('mcp.toolName'), dataIndex: 'name' },
    { title: t('mcp.description'), dataIndex: 'description' },
  ]

  return (
    <div>
      <Row gutter={16}>
        <Col span={8}>
          <Card title={t('mcp.serverStatus')}>
            <Descriptions column={1}>
              <Descriptions.Item label={t('mcp.runningStatus')}>
                <Badge
                  status={status?.running ? 'success' : 'error'}
                  text={status?.running ? t('mcp.running') : t('mcp.stopped')}
                />
              </Descriptions.Item>
              <Descriptions.Item label={t('mcp.endpoint')}>{status?.endpoint || '-'}</Descriptions.Item>
            </Descriptions>
          </Card>
        </Col>
        <Col span={16}>
          <Card title={t('mcp.tools')}>
            <Table rowKey="name" columns={columns} dataSource={tools} pagination={false} />
          </Card>
        </Col>
      </Row>
    </div>
  )
}
