import { useEffect, useState } from 'react'
import { Button, Empty, Form, Input, Modal, Popconfirm, Space, Table, Tag, message } from 'antd'
import { PlusOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Calibrations() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [keyword, setKeyword] = useState('')
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const filtered = data.filter((c) => (c.name || '').toLowerCase().includes(keyword.toLowerCase()))

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/calibrations')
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

  const onSubmit = async () => {
    const values = await form.validateFields()
    let items: any[]
    try {
      items = JSON.parse(values.items_json || '[]')
    } catch {
      message.error(t('datasets.jsonInvalid'))
      return
    }
    await client.post('/calibrations', { name: values.name, items })
    message.success(t('calibration.createSuccess'))
    setOpen(false)
    form.resetFields()
    load()
  }

  const onDelete = async (id: number) => {
    await client.delete(`/calibrations/${id}`)
    message.success(t('calibration.deleteSuccess'))
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('calibration.name'), dataIndex: 'name' },
    {
      title: t('calibration.kappa'),
      dataIndex: 'kappa',
      render: (v: number) => {
        const color = v >= 0.6 ? 'green' : v >= 0.4 ? 'orange' : 'red'
        return <Tag color={color}>{v?.toFixed(4)}</Tag>
      },
    },
    { title: t('calibration.agreement'), dataIndex: 'agreement', render: (v: number) => `${(v * 100).toFixed(1)}%` },
    { title: t('calibration.itemCount'), dataIndex: 'items', render: (items: any[]) => items?.length ?? 0 },
    {
      title: t('common.createdAt'),
      dataIndex: 'created_at',
      render: (v: string) => (v ? new Date(v).toLocaleString() : '-'),
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Popconfirm title={t('calibration.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
          <Button size="small" danger>{t('common.delete')}</Button>
        </Popconfirm>
      ),
    },
  ]

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 16 }}>
        <Input.Search
          placeholder={t('common.searchPlaceholder')}
          allowClear
          onSearch={setKeyword}
          onChange={(e) => setKeyword(e.target.value)}
          style={{ width: 260 }}
        />
        <Button type="primary" icon={<PlusOutlined />} onClick={() => setOpen(true)}>
          {t('calibration.add')}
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
        title={t('calibration.add')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
        width={720}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('calibration.name')} rules={[{ required: true }]}>
            <Input placeholder="判定校准 30 样例" />
          </Form.Item>
          <Form.Item name="items_json" label={t('calibration.itemsJson')} rules={[{ required: true }]}>
            <Input.TextArea rows={14} style={{ fontFamily: 'monospace' }} placeholder='[{"id":"1","prompt":"...","answer":"...","score_a":4,"score_b":5}]' />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
