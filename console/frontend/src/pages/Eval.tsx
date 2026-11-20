import { useEffect, useState } from 'react'
import { Button, Modal, Space, Table, Tag, message } from 'antd'
import { PlayCircleOutlined, PlusOutlined } from '@ant-design/icons'
import client from '../api/client'

export default function Eval() {
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)

  const load = async () => {
    const { data } = await client.get('/eval/tasks')
    setData(data)
  }

  useEffect(() => {
    load()
  }, [])

  const onCreate = async () => {
    await client.post('/eval/tasks', { type: 'scripts-eval' })
    message.success('任务已创建')
    setOpen(false)
    load()
  }

  const onRun = async (id: number) => {
    message.loading('任务执行中，耗时较长…', 0)
    await client.post(`/eval/tasks/${id}/run`)
    message.destroy()
    message.success('任务执行完成')
    load()
  }

  const statusColor: Record<string, string> = {
    pending: 'default',
    running: 'processing',
    completed: 'success',
    failed: 'error',
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: '类型', dataIndex: 'type' },
    {
      title: '状态',
      dataIndex: 'status',
      render: (s: string) => <Tag color={statusColor[s]}>{s}</Tag>,
    },
    { title: '进度', dataIndex: 'progress', render: (p: number) => `${p}%` },
    { title: '结果路径', dataIndex: 'result_path' },
    {
      title: '操作',
      render: (_: any, r: any) => (
        <Button size="small" icon={<PlayCircleOutlined />} onClick={() => onRun(r.id)}>
          运行
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          新建任务
        </Button>
      </Space>
      <Table rowKey="id" columns={columns} dataSource={data} />
      <Modal title="新建评测任务" open={open} onOk={onCreate} onCancel={() => setOpen(false)}>
        将创建 scripts-eval 类型的评测任务，运行后触发本地 8 模型评测。
      </Modal>
    </div>
  )
}
