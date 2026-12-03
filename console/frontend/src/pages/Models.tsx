import { useEffect, useState } from 'react'
import { Button, Empty, Form, Input, InputNumber, Modal, Popconfirm, Select, Space, Switch, Table, Tag, message } from 'antd'
import { PlusOutlined, EditOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Models() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [keyword, setKeyword] = useState('')
  const [backendFilter, setBackendFilter] = useState<string | undefined>()
  const [statusFilter, setStatusFilter] = useState<boolean | undefined>()
  const [loading, setLoading] = useState(false)
  const [form] = Form.useForm()

  const filtered = data.filter((m) => {
    if (keyword && !(m.name || '').toLowerCase().includes(keyword.toLowerCase())) return false
    if (backendFilter && m.backend !== backendFilter) return false
    if (statusFilter !== undefined && m.status !== statusFilter) return false
    return true
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/models')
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
        model_id: record.model_id,
        backend: record.backend,
        api_base: record.api_base,
        status: record.status,
        input_price: record.input_price,
        output_price: record.output_price,
      })
    } else {
      form.setFieldsValue({ backend: 'ollama_chat', status: true, input_price: 0, output_price: 0, api_base: 'http://localhost:11434' })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    if (editing) {
      await client.put(`/models/${editing.id}`, values)
      message.success(t('models.updateSuccess'))
    } else {
      await client.post('/models', values)
      message.success(t('models.addSuccess'))
    }
    setOpen(false)
    load()
  }

  const onTest = async (id: number) => {
    const { data } = await client.post(`/models/${id}/test`)
    if (data.ok) message.success(`${t('models.testPassed')}${data.reply}`)
    else message.error(`${t('models.testFailed')}${data.detail}`)
  }

  const onDelete = async (id: number) => {
    await client.delete(`/models/${id}`)
    message.success(t('models.deleteSuccess'))
    load()
  }

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('models.modelName'), dataIndex: 'name' },
    { title: t('models.backend'), dataIndex: 'backend' },
    { title: t('models.apiBase'), dataIndex: 'api_base' },
    {
      title: t('models.inputPrice') + '/' + t('models.outputPrice'),
      render: (_: any, r: any) => `${r.input_price ?? 0} / ${r.output_price ?? 0}`,
    },
    {
      title: t('common.status'),
      dataIndex: 'status',
      render: (s: boolean) => (
        <Tag color={s ? 'green' : 'red'}>{s ? t('common.enabled') : t('common.disabled')}</Tag>
      ),
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" onClick={() => onTest(r.id)}>{t('common.test')}</Button>
          <Button size="small" icon={<EditOutlined />} onClick={() => openModal(r)}>{t('common.edit')}</Button>
          <Popconfirm title={t('models.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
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
            placeholder={t('models.backend')}
            allowClear
            value={backendFilter}
            onChange={setBackendFilter}
            style={{ width: 180 }}
            options={[
              { value: 'ollama_chat', label: 'ollama_chat' },
              { value: 'openai_chat', label: 'openai_chat' },
              { value: 'litellm', label: 'litellm' },
              { value: 'saas', label: 'saas' },
              { value: 'vllm', label: 'vllm' },
            ]}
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
          {t('models.add')}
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
        title={editing ? t('models.editTitle') : t('models.addTitle')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('models.modelName')} rules={[{ required: true }]} extra={t('models.modelNameHint')}>
            <Input placeholder="qwen2.5:7b" />
          </Form.Item>
          <Form.Item name="model_id" label={t('models.modelId')} extra={t('models.modelIdHint')}>
            <Input placeholder={t('models.modelIdHint')} />
          </Form.Item>
          <Form.Item name="backend" label={t('models.backend')} initialValue="ollama_chat" extra={t('models.backendHint')}>
            <Select
              options={[
                { label: 'ollama_chat (本地原生)', value: 'ollama_chat' },
                { label: 'openai_chat (OpenAI 兼容)', value: 'openai_chat' },
                { label: 'litellm (LiteLLM 网关)', value: 'litellm' },
                { label: 'saas (SaaS 云服务)', value: 'saas' },
                { label: 'vllm (vLLM 部署)', value: 'vllm' },
              ]}
            />
          </Form.Item>
          <Form.Item name="api_base" label={t('models.apiBase')} rules={[{ required: true, message: t('models.apiBaseRequired') }]} extra={t('models.apiBaseHint')}>
            <Input placeholder="http://localhost:11434" />
          </Form.Item>
          <Form.Item name="input_price" label={`${t('models.inputPrice')} (${t('models.priceHint')})`}>
            <InputNumber min={0} step={0.01} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="output_price" label={`${t('models.outputPrice')} (${t('models.priceHint')})`}>
            <InputNumber min={0} step={0.01} style={{ width: '100%' }} />
          </Form.Item>
          <Form.Item name="status" label={t('common.status')} valuePropName="checked" initialValue={true}>
            <Switch />
          </Form.Item>
        </Form>
      </Modal>
    </div>
  )
}
