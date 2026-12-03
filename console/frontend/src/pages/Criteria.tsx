import { useEffect, useState } from 'react'
import {
  Button,
  Empty,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Select,
  Space,
  Switch,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import { PlusOutlined, EditOutlined, DeleteOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Criteria() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [keyword, setKeyword] = useState('')
  const [defaultFilter, setDefaultFilter] = useState<boolean | undefined>()
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const filtered = data.filter((c) => {
    if (keyword && !(c.name || '').toLowerCase().includes(keyword.toLowerCase())) return false
    if (defaultFilter !== undefined && c.is_default !== defaultFilter) return false
    return true
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/criteria')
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
        description: record.description,
        is_default: record.is_default,
        template: record.template,
        dimensions: record.dimensions || [],
      })
    } else {
      form.setFieldsValue({
        is_default: false,
        template:
          '你是一名严格的评测裁判。请根据题目要求和参考答案要点，从以下维度评估模型回答的质量。\n\n【题目】\n{prompt}\n\n【参考答案要点】\n{hints}\n\n【模型回答】\n{answer}\n\n【评分维度】\n{criteria}\n\n请对每个维度给出 1 到 5 的整数评分（5=完全正确且优质，4=基本正确，3=部分正确，2=大部分错误，1=完全错误），并附一句简短理由。\n请严格按以下格式输出，不要输出其他内容：\n{dim_output}\n理由：<一句话>',
        dimensions: [
          { code: 'correctness', name: '正确性', weight: 0.4, description: '回答是否准确命中答案要点' },
          { code: 'completeness', name: '完整性', weight: 0.3, description: '是否完整覆盖所有要点' },
          { code: 'fluency', name: '流畅性', weight: 0.15, description: '表达是否自然流畅、通顺' },
          { code: 'format', name: '格式遵循', weight: 0.15, description: '是否遵循题目要求的输出格式' },
        ],
      })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    const dims = values.dimensions || []
    const total = dims.reduce((s: number, d: any) => s + (Number(d.weight) || 0), 0)
    if (dims.length && Math.abs(total - 1) > 0.001) {
      message.error(`${t('criteria.weightSumError')} ${total.toFixed(3)}`)
      return
    }
    const payload = {
      name: values.name,
      description: values.description,
      is_default: values.is_default,
      template: values.template,
      dimensions: dims,
    }
    try {
      if (editing) {
        await client.put(`/criteria/${editing.id}`, payload)
        message.success(t('criteria.updateSuccess'))
      } else {
        await client.post('/criteria', payload)
        message.success(t('criteria.createSuccess'))
      }
    } catch (e: any) {
      message.error(e.response?.data?.detail || t('login.loginFailed'))
      return
    }
    setOpen(false)
    load()
  }

  const onDelete = async (id: number) => {
    await client.delete(`/criteria/${id}`)
    message.success(t('criteria.deleteSuccess'))
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('criteria.name'), dataIndex: 'name' },
    { title: t('criteria.description'), dataIndex: 'description', ellipsis: true },
    {
      title: t('criteria.dimensions'),
      dataIndex: 'dimensions',
      render: (d: any[]) => (
        <Space size={4} wrap>
          {(d || []).map((x) => <Tag key={x.code}>{x.name}({x.weight})</Tag>)}
        </Space>
      ),
    },
    {
      title: t('criteria.default'),
      dataIndex: 'is_default',
      render: (v: boolean) => (v ? <Tag color="green">{t('common.yes')}</Tag> : null),
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" icon={<EditOutlined />} onClick={() => openModal(r)}>
            {t('common.edit')}
          </Button>
          <Popconfirm title={t('criteria.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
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
            placeholder={t('criteria.default')}
            allowClear
            value={defaultFilter}
            onChange={setDefaultFilter}
            style={{ width: 130 }}
            options={[
              { value: true, label: t('common.yes') },
              { value: false, label: t('common.no') },
            ]}
          />
        </Space>
        <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
          {t('criteria.add')}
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
        title={editing ? t('criteria.editTitle') : t('criteria.addTitle')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
        width={760}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('criteria.name')} rules={[{ required: true }]}>
            <Input />
          </Form.Item>
          <Form.Item name="description" label={t('criteria.description')}>
            <Input />
          </Form.Item>
          <Form.Item name="is_default" label={t('criteria.isDefault')} valuePropName="checked">
            <Switch />
          </Form.Item>

          <Typography.Text strong>{t('criteria.dimensions')}</Typography.Text>
          <Form.List name="dimensions">
            {(fields, { add, remove }) => (
              <>
                {fields.map((field) => (
                  <Space key={field.key} align="baseline" style={{ display: 'flex', marginTop: 8 }}>
                    <Form.Item name={[field.name, 'code']} rules={[{ required: true }]}>
                      <Input placeholder={t('criteria.dimensionCode')} style={{ width: 130 }} />
                    </Form.Item>
                    <Form.Item name={[field.name, 'name']} rules={[{ required: true }]}>
                      <Input placeholder={t('criteria.dimensionName')} style={{ width: 130 }} />
                    </Form.Item>
                    <Form.Item name={[field.name, 'weight']} rules={[{ required: true }]}>
                      <InputNumber placeholder={t('criteria.weight')} min={0} max={1} step={0.05} style={{ width: 100 }} />
                    </Form.Item>
                    <Form.Item name={[field.name, 'description']}>
                      <Input placeholder={t('criteria.dimensionDesc')} style={{ width: 240 }} />
                    </Form.Item>
                    <DeleteOutlined onClick={() => remove(field.name)} style={{ color: '#f5222d' }} />
                  </Space>
                ))}
                <Button type="dashed" onClick={() => add({ code: '', name: '', weight: 0, description: '' })} style={{ marginTop: 8 }} block>
                  {t('criteria.addDimension')}
                </Button>
              </>
            )}
          </Form.List>

          <Form.Item name="template" label={t('criteria.template')} style={{ marginTop: 16 }}>
            <Input.TextArea rows={14} style={{ fontFamily: 'monospace' }} />
          </Form.Item>
          <Typography.Text type="secondary">{t('criteria.templateHint')}</Typography.Text>
        </Form>
      </Modal>
    </div>
  )
}
