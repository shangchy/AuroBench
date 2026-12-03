import { useEffect, useState } from 'react'
import { Button, Modal, Space, Table, Tag, message } from 'antd'
import { PlayCircleOutlined, PlusOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Eval() {
  const { t } = useI18n()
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
    message.success(t('common.success'))
    setOpen(false)
    load()
  }

  const onRun = async (id: number) => {
    message.loading(t('evalStatus.running'), 0)
    await client.post(`/eval/tasks/${id}/run`)
    message.destroy()
    message.success(t('evalStatus.completed'))
    load()
  }

  const statusColor: Record<string, string> = {
    pending: 'default',
    running: 'processing',
    completed: 'success',
    failed: 'error',
  }

  const statusLabel = (s: string) => {
    const key = `evalStatus.${s}`
    const v = t(key)
    return v === key ? s : v
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('common.actions') + ' type', dataIndex: 'type' },
    {
      title: t('common.status'),
      dataIndex: 'status',
      render: (s: string) => <Tag color={statusColor[s]}>{statusLabel(s)}</Tag>,
    },
    { title: 'Progress', dataIndex: 'progress', render: (p: number) => `${p}%` },
    { title: 'Result', dataIndex: 'result_path' },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Button size="small" icon={<PlayCircleOutlined />} onClick={() => onRun(r.id)}>
          {t('common.run')}
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          {t('common.create')}
        </Button>
      </Space>
      <Table rowKey="id" columns={columns} dataSource={data} />
      <Modal title={t('common.create')} open={open} onOk={onCreate} onCancel={() => setOpen(false)}>
        scripts-eval
      </Modal>
    </div>
  )
}
