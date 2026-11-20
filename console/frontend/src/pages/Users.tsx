import { useEffect, useState } from 'react'
import { Button, Form, Input, Modal, Space, Table, Tag, message } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../api/client'

export default function Users() {
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [form] = Form.useForm()

  const load = async () => {
    const { data } = await client.get('/users')
    setData(data)
  }

  useEffect(() => {
    load()
  }, [])

  const onAdd = async () => {
    const values = await form.validateFields()
    const roleCodes = values.role_codes ? values.role_codes.split(',').map((s: string) => s.trim()) : []
    await client.post('/users', { ...values, role_codes: roleCodes })
    message.success('创建成功')
    setOpen(false)
    form.resetFields()
    load()
  }

  const onDelete = async (id: number) => {
    await client.delete(`/users/${id}`)
    message.success('删除成功')
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: '用户名', dataIndex: 'username' },
    { title: '邮箱', dataIndex: 'email' },
    {
      title: '状态',
      dataIndex: 'status',
      render: (s: boolean) => <Tag color={s ? 'green' : 'red'}>{s ? '启用' : '禁用'}</Tag>,
    },
    {
      title: '角色',
      dataIndex: 'roles',
      render: (roles: string[]) => roles.map((r) => <Tag key={r} color="blue">{r}</Tag>),
    },
    {
      title: '操作',
      render: (_: any, r: any) => (
        <Button size="small" danger onClick={() => onDelete(r.id)}>删除</Button>
      ),
    },
  ]

  return (
    <div>
      <Space style={{ marginBottom: 16 }}>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          添加用户
        </Button>
      </Space>
      <Table rowKey="id" columns={columns} dataSource={data} />
      <Modal title="添加用户" open={open} onOk={onAdd} onCancel={() => setOpen(false)}>
        <Form form={form} layout="vertical">
          <Form.Item name="username" label="用户名" rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="password" label="密码" rules={[{ required: true }]}>
            <Input.Password />
          </Form.Item>
          <Form.Item name="email" label="邮箱">
            <Input />
          </Form.Item>
          <Form.Item name="role_codes" label="角色（逗号分隔）" initialValue="viewer">
            <Input placeholder="admin / evaluator / viewer" />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
