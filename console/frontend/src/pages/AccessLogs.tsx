import { useEffect, useState } from 'react'
import { Empty, Input, Table, Tag } from 'antd'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function AccessLogs() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [keyword, setKeyword] = useState('')
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    setLoading(true)
    client.get('/logs/access').then((r) => setData(r.data)).finally(() => setLoading(false))
  }, [])

  const filtered = data.filter((l) =>
    [l.model, String(l.user_id), String(l.status_code)].some((v) => (v || '').toLowerCase().includes(keyword.toLowerCase())),
  )

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: t('logs.time'), dataIndex: 'ts' },
    { title: t('logs.user'), dataIndex: 'user_id' },
    { title: t('logs.model'), dataIndex: 'model' },
    { title: t('logs.tokensIn'), dataIndex: 'tokens_in' },
    { title: t('logs.tokensOut'), dataIndex: 'tokens_out' },
    {
      title: t('logs.statusCode'),
      dataIndex: 'status_code',
      render: (c: number) => <Tag color={c < 400 ? 'green' : 'red'}>{c}</Tag>,
    },
    { title: t('logs.latency'), dataIndex: 'latency_ms' },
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
