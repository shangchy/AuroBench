import { useEffect, useState } from 'react'
import {
  Button,
  Empty,
  Form,
  Input,
  Modal,
  Popconfirm,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import { PlusOutlined, EditOutlined, EyeOutlined, FolderOpenOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Datasets() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [viewing, setViewing] = useState<any>(null)
  const [keyword, setKeyword] = useState('')
  const [typeFilter, setTypeFilter] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  const [fileBrowserOpen, setFileBrowserOpen] = useState(false)
  const [fileList, setFileList] = useState<any[]>([])
  const [fileKeyword, setFileKeyword] = useState('')
  const [fileContent, setFileContent] = useState<{ path: string; content: string } | null>(null)
  const [form] = Form.useForm()
  const dsType = Form.useWatch('type', form)

  const filtered = data.filter((d) => {
    if (keyword && !(d.name || '').toLowerCase().includes(keyword.toLowerCase())) return false
    if (typeFilter && (d.type || 'question') !== typeFilter) return false
    return true
  })

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/datasets')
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
        type: record.type || 'question',
        questions_json: JSON.stringify(record.questions || [], null, 2),
        tasks_json: JSON.stringify(record.tasks || [], null, 2),
      })
    } else {
      form.setFieldsValue({ type: 'question', questions_json: '[]', tasks_json: '[]' })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    const type = values.type || 'question'
    const jsonText = type === 'task' ? values.tasks_json : values.questions_json
    let items: any[]
    try {
      items = JSON.parse(jsonText || '[]')
    } catch {
      message.error(t('datasets.jsonInvalid'))
      return
    }
    const payload: any = { name: values.name, description: values.description, type }
    if (type === 'task') payload.tasks = items
    else payload.questions = items
    if (editing) {
      await client.put(`/datasets/${editing.id}`, payload)
      message.success(t('datasets.updateSuccess'))
    } else {
      await client.post('/datasets', payload)
      message.success(t('datasets.createSuccess'))
    }
    setOpen(false)
    load()
  }

  const onDelete = async (id: number) => {
    await client.delete(`/datasets/${id}`)
    message.success(t('datasets.deleteSuccess'))
    load()
  }

  const openFileBrowser = async () => {
    setFileBrowserOpen(true)
    setFileList([])
    setFileContent(null)
    setFileKeyword('')
    try {
      const { data } = await client.get('/datasets/files')
      setFileList(data.files || [])
    } catch {
      message.error(t('common.loadError'))
    }
  }

  const previewFile = async (path: string) => {
    try {
      const { data } = await client.get('/datasets/files/content', { params: { path } })
      setFileContent(data)
    } catch {
      message.error(t('common.loadError'))
    }
  }

  const filteredFiles = fileList.filter((f) => {
    if (fileKeyword && !(f.path || '').toLowerCase().includes(fileKeyword.toLowerCase())) return false
    return true
  })

  const typeTag = (type: string) =>
    type === 'task' ? <Tag color="orange">{t('datasets.typeTask')}</Tag> : <Tag color="blue">{t('datasets.typeQuestion')}</Tag>

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('common.name'), dataIndex: 'name' },
    {
      title: t('datasets.type'),
      dataIndex: 'type',
      render: (v: string) => typeTag(v || 'question'),
    },
    { title: t('common.description'), dataIndex: 'description', ellipsis: true },
    {
      title: t('datasets.questionCount') + '/' + t('datasets.taskCount'),
      render: (_: any, r: any) => (
        <Tag>{r.type === 'task' ? r.tasks?.length ?? 0 : r.questions?.length ?? 0}</Tag>
      ),
    },
    {
      title: t('common.createdAt'),
      dataIndex: 'created_at',
      render: (v: string) => (v ? new Date(v).toLocaleString() : '-'),
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button size="small" icon={<EyeOutlined />} onClick={() => setViewing(r)}>
            {t('common.view')}
          </Button>
          <Button size="small" icon={<EditOutlined />} onClick={() => openModal(r)}>
            {t('common.edit')}
          </Button>
          <Popconfirm title={t('datasets.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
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
            placeholder={t('datasets.type')}
            allowClear
            value={typeFilter}
            onChange={setTypeFilter}
            style={{ width: 140 }}
            options={[
              { value: 'question', label: t('datasets.typeQuestion') },
              { value: 'task', label: t('datasets.typeTask') },
            ]}
          />
        </Space>
        <Space>
          <Button icon={<FolderOpenOutlined />} onClick={openFileBrowser}>
            {t('datasets.browseFiles')}
          </Button>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
            {t('datasets.add')}
          </Button>
        </Space>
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
        title={editing ? t('datasets.editTitle') : t('datasets.addTitle')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
        width={760}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('common.name')} rules={[{ required: true }]}>
            <Input placeholder={t('datasets.addTitle')} />
          </Form.Item>
          <Form.Item name="type" label={t('datasets.type')} initialValue="question">
            <Select
              options={[
                { label: t('datasets.typeQuestion'), value: 'question' },
                { label: t('datasets.typeTask'), value: 'task' },
              ]}
            />
          </Form.Item>
          <Form.Item name="description" label={t('common.description')}>
            <Input.TextArea rows={2} />
          </Form.Item>
          {dsType === 'task' ? (
            <Form.Item name="tasks_json" label={t('datasets.tasksJson')}>
              <Input.TextArea rows={14} style={{ fontFamily: 'monospace' }} />
            </Form.Item>
          ) : (
            <Form.Item name="questions_json" label={t('datasets.questionsJson')}>
              <Input.TextArea rows={14} style={{ fontFamily: 'monospace' }} />
            </Form.Item>
          )}
        </Form>
      </Modal>

      <Modal
        title={viewing ? `${t('datasets.questionList')} — ${viewing.name}` : t('datasets.questionList')}
        open={!!viewing}
        onCancel={() => setViewing(null)}
        footer={null}
        width={860}
      >
        {viewing && viewing.type === 'task' && (
          <Table
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={viewing.tasks || []}
            columns={[
              { title: 'ID', dataIndex: 'id', width: 120 },
              { title: t('datasets.type'), dataIndex: 'type', width: 120 },
              { title: t('datasets.dimension'), dataIndex: 'difficulty', width: 100 },
              { title: t('datasets.prompt'), dataIndex: 'prompt', ellipsis: true },
              {
                title: 'expected',
                dataIndex: 'expected',
                render: (h: string[]) => (h || []).map((x) => <Tag key={x}>{x}</Tag>),
              },
              {
                title: t('datasets.files'),
                dataIndex: 'files',
                render: (f: string[]) => (f && f.length ? f.map((x) => <Tag key={x}>{x}</Tag>) : '-'),
              },
            ]}
          />
        )}
        {viewing && viewing.type !== 'task' && (
          <Table
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={viewing.questions || []}
            columns={[
              { title: 'ID', dataIndex: 'id', width: 130 },
              { title: t('datasets.dimension'), dataIndex: 'dimension', width: 110 },
              { title: t('datasets.prompt'), dataIndex: 'prompt', ellipsis: true },
              {
                title: t('datasets.hints'),
                dataIndex: 'hints',
                render: (h: string[]) => (h || []).map((x) => <Tag key={x}>{x}</Tag>),
              },
            ]}
            expandable={{
              expandedRowRender: (q: any) => (
                <Typography.Paragraph style={{ margin: 0, whiteSpace: 'pre-wrap' }}>
                  {q.prompt}
                </Typography.Paragraph>
              ),
            }}
          />
        )}
      </Modal>

      <Modal
        title={t('datasets.browseFiles')}
        open={fileBrowserOpen}
        onCancel={() => setFileBrowserOpen(false)}
        footer={null}
        width={860}
      >
        <Input.Search
          placeholder={t('common.searchPlaceholder')}
          allowClear
          onSearch={setFileKeyword}
          onChange={(e) => setFileKeyword(e.target.value)}
          style={{ marginBottom: 12 }}
        />
        <Table
          rowKey="path"
          size="small"
          dataSource={filteredFiles}
          pagination={{ pageSize: 8 }}
          locale={{ emptyText: <Empty description={t('datasets.noFiles')} /> }}
          columns={[
            {
              title: t('datasets.filePath'),
              dataIndex: 'path',
              render: (p: string) => (
                <Typography.Text copyable={{ text: p }} style={{ fontFamily: 'monospace' }}>
                  {p}
                </Typography.Text>
              ),
            },
            {
              title: t('datasets.fileSize'),
              dataIndex: 'size',
              width: 110,
              render: (s: number) => (s > 1024 ? `${(s / 1024).toFixed(1)} KB` : `${s} B`),
            },
            {
              title: t('common.actions'),
              width: 110,
              render: (_: any, r: any) => (
                <Button size="small" icon={<EyeOutlined />} onClick={() => previewFile(r.path)}>
                  {t('datasets.filePreview')}
                </Button>
              ),
            },
          ]}
        />
        {fileContent && (
          <div style={{ marginTop: 16 }}>
            <Typography.Text strong style={{ fontFamily: 'monospace' }}>
              {fileContent.path}
            </Typography.Text>
            <pre
              style={{
                maxHeight: 320,
                overflow: 'auto',
                background: '#f6f6f6',
                padding: 12,
                fontSize: 12,
                whiteSpace: 'pre-wrap',
              }}
            >
              {fileContent.content}
            </pre>
          </div>
        )}
      </Modal>
    </div>
  )
}
