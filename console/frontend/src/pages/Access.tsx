import { useEffect, useState } from 'react'
import { Button, Form, Input, InputNumber, Modal, Space, Table, Tag, message } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../api/client'

export default function Access() {
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [createdKey, setCreatedKey] = useState<string | null>(null)
  const [form] = Form.useForm()

  const load = async () => {
    const { data } = await client.get('/api-keys')
    setData(data)
  }

  useEffect(() => {
    load()
  }, [])

  const onCreate = async () => {
    const values = await form.validateFields()
    const { data } = await client.post('/api-keys', values)
    setCreatedKey(data.api_key)
    setOpen(false)
    form.resetFields()
    load()
  }

  const onRevoke = async (id: number) => {
    await client.delete(`/api-keys/${id}`)
    message.success('已撤销')
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: '名称', dataIndex: 'name' },
    { title: 'RPM 限制', dataIndex: 'rpm_limit' },
    { title: 'TPM 限制', dataIndex: 'tpm_limit' },
    {
      title: '状态',
      dataIndex: 'status',
      render: (s: boolean) => <Tag color={s ? 'green' : 'red'}>{s ? '有效' : '已撤销'}</Tag>,
    },
    {
      title: '操作',
      render: (_: any, r: any) => (
        <Button size="small" danger onClick={() => onRevoke(r.id)} disabled={!r.status}>
          撤销
        </Button>
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          生成 API Key
        </Button>
      </Space>
      <Table rowKey="id" columns={columns} dataSource={data} />
      <Modal title="生成 API Key" open={open} onOk={onCreate} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="name" label="名称" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="rpm_limit" label="RPM 限制" initialValue={0}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="tpm_limit" label="TPM 限制" initialValue={0}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>
      <Modal
        title="API Key（仅显示一次，请妥善保存）"
        open={!!createdKey}
        onOk={() => setCreatedKey(null)}
        onCancel={() => setCreatedKey(null)}
        footer={null}
      >
        <Input.TextArea value={createdKey || ''} readOnly autoSize />
      </Modal>
    </div>
  )
}
