import { useEffect, useState } from 'react'
import { Button, Empty, Form, Input, InputNumber, Modal, Popconfirm, Select, Space, Table, Tag, message } from 'antd'
import { PlusOutlined, EditOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Access() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [createdKey, setCreatedKey] = useState<string | null>(null)
  const [keyword, setKeyword] = useState('')
  const [statusFilter, setStatusFilter] = useState<boolean | undefined>()
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const filtered = data.filter((k) => {
    if (keyword && !(k.name || '').toLowerCase().includes(keyword.toLowerCase())) return false
    if (statusFilter !== undefined && k.status !== statusFilter) return false
    return true
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/api-keys')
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
        name: record.name,
        rpm_limit: record.rpm_limit,
        tpm_limit: record.tpm_limit,
      })
    } else {
      form.setFieldsValue({ rpm_limit: 0, tpm_limit: 0 })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    if (editing) {
      await client.put(`/api-keys/${editing.id}`, values)
      message.success(t('access.updateSuccess'))
    } else {
      const { data } = await client.post('/api-keys', values)
      setCreatedKey(data.api_key)
    }
    setOpen(false)
    form.resetFields()
    load()
  }

  const onRevoke = async (id: number) => {
    await client.delete(`/api-keys/${id}`)
    message.success(t('access.revokedMsg'))
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('common.name'), dataIndex: 'name' },
    { title: t('access.rpmLimit'), dataIndex: 'rpm_limit' },
    { title: t('access.tpmLimit'), dataIndex: 'tpm_limit' },
    {
      title: t('common.status'),
      dataIndex: 'status',
      render: (s: boolean) => <Tag color={s ? 'green' : 'red'}>{s ? t('access.valid') : t('access.revoked')}</Tag>,
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => openModal(r)} disabled={!r.status}>
            {t('common.edit')}
          </Button>
          <Button size="small" danger onClick={() => onRevoke(r.id)} disabled={!r.status}>
            {t('access.revoke')}
          </Button>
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
            style={{ width: 130 }}
            options={[
              { value: true, label: t('access.valid') },
              { value: false, label: t('access.revoked') },
            ]}
          />
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
          {t('access.generate')}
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
        title={editing ? t('access.editTitle') : t('access.generate')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('common.name')} rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="rpm_limit" label={t('access.rpmLimit')} initialValue={0}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="tpm_limit" label={t('access.tpmLimit')} initialValue={0}>
            <InputNumber min={0} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>
      <Modal
        title={t('access.keyOnce')}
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
