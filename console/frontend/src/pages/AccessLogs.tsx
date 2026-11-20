import { useEffect, useState } from 'react'
import { Table, Tag } from 'antd'
import client from '../api/client'

export default function AccessLogs() {
  const [data, setData] = useState<any[]>([])

  useEffect(() => {
    client.get('/logs/access').then((r) => setData(r.data))
  }, [])

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: '时间', dataIndex: 'ts' },
    { title: '用户', dataIndex: 'user_id' },
    { title: '模型', dataIndex: 'model' },
    { title: '输入 token', dataIndex: 'tokens_in' },
    { title: '输出 token', dataIndex: 'tokens_out' },
    {
      title: '状态码',
      dataIndex: 'status_code',
      render: (c: number) => <Tag color={c < 400 ? 'green' : 'red'}>{c}</Tag>,
    },
    { title: '耗时(ms)', dataIndex: 'latency_ms' },
  ]

  return <Table rowKey="id" columns={columns} dataSource={data} />
}
