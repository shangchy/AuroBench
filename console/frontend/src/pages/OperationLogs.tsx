import { useEffect, useState } from 'react'
import { Empty, Input, Table, Tag } from 'antd'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function OperationLogs() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [keyword, setKeyword] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    client.get('/logs/operation').then((r) => setData(r.data)).finally(() => setLoading(false))
  }, [])

  const filtered = data.filter((l) =>
    [l.action, l.resource, String(l.user_id), l.detail].some((v) => (v || '').toLowerCase().includes(keyword.toLowerCase())),
  )

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: t('logs.time'), dataIndex: 'ts' },
    { title: t('logs.user'), dataIndex: 'user_id' },
    {
      title: t('logs.action'),
      dataIndex: 'action',
      render: (a: string) => <Tag color="blue">{a}</Tag>,
    },
    { title: t('logs.resource'), dataIndex: 'resource' },
    { title: t('logs.resourceId'), dataIndex: 'resource_id' },
    { title: t('logs.detail'), dataIndex: 'detail' },
  ]

  return (
    <div>
      <Input.Search
        placeholder={t('common.searchPlaceholder')}
        allowClear
        onSearch={setKeyword}
        onChange={(e) => setKeyword(e.target.value)}
        style={{ width: 260, marginBottom: 16 }}
      />
      <Table
        rowKey="id"
        columns={columns}
        dataSource={filtered}
        loading={loading}
        locale={{ emptyText: <Empty description={t('common.noData')} /> }}
        pagination={{ pageSize: 15, showSizeChanger: true, showTotal: (total) => `${total}` }}
      />
    </div>
  )
}
