import { useEffect, useState } from 'react'
import { Table, Tag } from 'antd'
import client from '../api/client'

export default function OperationLogs() {
  const [data, setData] = useState<any[]>([])

  useEffect(() => {
    client.get('/logs/operation').then((r) => setData(r.data))
  }, [])

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 70 },
    { title: '时间', dataIndex: 'ts' },
    { title: '用户', dataIndex: 'user_id' },
    {
      title: '操作',
      dataIndex: 'action',
      render: (a: string) => <Tag color="blue">{a}</Tag>,
    },
    { title: '资源', dataIndex: 'resource' },
    { title: '资源 ID', dataIndex: 'resource_id' },
    { title: '详情', dataIndex: 'detail' },
  ]

  return <Table rowKey="id" columns={columns} dataSource={data} />
}
