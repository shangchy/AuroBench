import { useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Space, Table, Tag, message } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../api/client'

export default function Models() {
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [form] = Form.useForm()

  const load = async () => {
    const { data } = await client.get('/models')
    setData(data)
  }

  useEffect(() => {
    load()
  }, [])

  const onAdd = async () => {
    const values = await form.validateFields()
    await client.post('/models', values)
    message.success('添加成功')
    setOpen(false)
    form.resetFields()
    load()
  }

  const onTest = async (id: number) => {
    const { data } = await client.post(`/models/${id}/test`)
    if (data.ok) message.success(`测试通过：${data.reply}`)
    else message.error(`测试失败：${data.detail}`)
  }

  const onDelete = async (id: number) => {
    await client.delete(`/models/${id}`)
    message.success('删除成功')
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: '模型名', dataIndex: 'name' },
    { title: '后端', dataIndex: 'backend' },
    { title: 'api_base', dataIndex: 'api_base' },
    {
      title: '状态',
      dataIndex: 'status',
      render: (s: boolean) => <Tag color={s ? 'green' : 'red'}>{s ? '启用' : '禁用'}</Tag>,
    },
    {
      title: '操作',
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" onClick={() => onTest(r.id)}>测试</Button>
          <Button size="small" danger onClick={() => onDelete(r.id)}>删除</Button>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          添加模型
        </Button>
      </Space>
      <Table rowKey="id" columns={columns} dataSource={data} />
      <Modal title="添加模型" open={open} onOk={onAdd} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="模型名" rules={[{ required: true }]}>
            <Input placeholder="如 qwen2.5:7b" />
          </Form.Item>
          <Form.Item name="backend" label="后端" initialValue="ollama_chat">
            <Input />
          </Form.Item>
          <Form.Item name="api_base" label="api_base">
            <Input placeholder="http://localhost:11434" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
