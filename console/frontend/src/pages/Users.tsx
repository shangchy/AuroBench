import { useEffect, useState } from 'react'
import { Button, Empty, Form, Input, Modal, Popconfirm, Select, Space, Switch, Table, Tag, message } from 'antd'
import { PlusOutlined, EditOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Users() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [keyword, setKeyword] = useState('')
  const [statusFilter, setStatusFilter] = useState<boolean | undefined>()
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const filtered = data.filter((u) => {
    if (keyword && !(u.username || '').toLowerCase().includes(keyword.toLowerCase())) return false
    if (statusFilter !== undefined && u.status !== statusFilter) return false
    return true
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/users')
      setData(data)
    } catch {
      message.error(t('common.loadError'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    load()
  }, [])

  const openModal = (record?: any) => {
    setEditing(record || null)
    form.resetFields()
    if (record) {
      form.setFieldsValue({
        email: record.email,
        status: record.status,
        role_codes: (record.roles || []).join(', '),
      })
    } else {
      form.setFieldsValue({ role_codes: 'viewer', status: true })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    const roleCodes = values.role_codes
      ? values.role_codes.split(',').map((s: string) => s.trim()).filter(Boolean)
      : []
    if (editing) {
      await client.put(`/users/${editing.id}`, {
        email: values.email,
        status: values.status,
        role_codes: roleCodes,
      })
      message.success(t('users.updateSuccess'))
    } else {
      await client.post('/users', { ...values, role_codes: roleCodes })
      message.success(t('users.createSuccess'))
    }
    setOpen(false)
    load()
  }

  const onDelete = async (id: number) => {
    await client.delete(`/users/${id}`)
    message.success(t('users.deleteSuccess'))
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('users.username'), dataIndex: 'username' },
    { title: t('users.email'), dataIndex: 'email' },
    {
      title: t('common.status'),
      dataIndex: 'status',
      render: (s: boolean) => (
        <Tag color={s ? 'green' : 'red'}>{s ? t('common.enabled') : t('common.disabled')}</Tag>
      ),
    },
    {
      title: t('users.roles'),
      dataIndex: 'roles',
      render: (roles: string[]) => roles.map((r) => <Tag key={r} color="blue">{r}</Tag>),
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => openModal(r)}>{t('common.edit')}</Button>
          <Popconfirm title={t('users.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
            <Button size="small" danger>{t('common.delete')}</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Space wrap>
          <Input.Search
            placeholder={t('common.searchPlaceholder')}
            allowClear
            onSearch={setKeyword}
            onChange={(e) => setKeyword(e.target.value)}
            style={{ width: 220 }}
          />
          <Select
            placeholder={t('common.status')}
            allowClear
            value={statusFilter}
            onChange={setStatusFilter}
            style={{ width: 120 }}
            options={[
              { value: true, label: t('common.enabled') },
              { value: false, label: t('common.disabled') },
            ]}
          />
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
          {t('users.add')}
        </Button>
      </div>
      <Table
        rowKey="id"
        columns={columns}
        dataSource={filtered}
        loading={loading}
        locale={{ emptyText: <Empty description={t('common.noData')} /> }}
        pagination={{ pageSize: 10, showSizeChanger: true, showTotal: (total) => `${total}` }}
      />
      <Modal
        title={editing ? t('users.editTitle') : t('users.addTitle')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
      >
        <Form form={form} layout="vertical">
          {!editing && (
            <>
              <Form.Item name="username" label={t('users.username')} rules={[{ required: true }]}>
                <Input />
              </Form.Item>
              <Form.Item name="password" label={t('users.password')} rules={[{ required: true }]}>
                <Input.Password />
              </Form.Item>
            </>
          )}
          <Form.Item name="email" label={t('users.email')}>
            <Input />
          </Form.Item>
          <Form.Item name="role_codes" label={t('users.roles')} initialValue="viewer">
            <Input placeholder={t('users.rolesPlaceholder')} />
          </Form.Item>
          <Form.Item name="status" label={t('common.status')} valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
