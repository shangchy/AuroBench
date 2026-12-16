import { useEffect, useState } from 'react'
import {
  Alert,
  Button,
  Drawer,
  Empty,
  Form,
  Input,
  InputNumber,
  Modal,
  Popconfirm,
  Progress,
  Select,
  Space,
  Table,
  Tag,
  Typography,
  message,
} from 'antd'
import { PlusOutlined, PlayCircleOutlined, BarChartOutlined, EditOutlined, FileTextOutlined, ReloadOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

const STATUS_COLOR: Record<string, string> = {
  pending: 'default',
  queued: 'warning',
  running: 'processing',
  completed: 'success',
  failed: 'error',
}

export default function Evaluations() {
  const { t } = useI18n()
  const [data, setData] = useState<any[]>([])
  const [datasets, setDatasets] = useState<any[]>([])
  const [models, setModels] = useState<any[]>([])
  const [criteriaList, setCriteriaList] = useState<any[]>([])
  const [open, setOpen] = useState(false)
  const [editing, setEditing] = useState<any>(null)
  const [viewing, setViewing] = useState<any>(null)
  const [evidenceOpen, setEvidenceOpen] = useState(false)
  const [evidenceFiles, setEvidenceFiles] = useState<any[]>([])
  const [evidenceContent, setEvidenceContent] = useState<any>(null)
  const [keyword, setKeyword] = useState('')
  const [statusFilter, setStatusFilter] = useState<string | undefined>()
  const [loading, setLoading] = useState(false)
  const [resetting, setResetting] = useState(false)
  const [form] = Form.useForm()

  const statusLabel = (s: string) => t(`evalStatus.${s}`) === `evalStatus.${s}` ? s : t(`evalStatus.${s}`)

  const load = async () => {
    setLoading(true)
    try {
      const { data } = await client.get('/evaluations')
      setData(data)
    } catch {
      message.error(t('common.loadError'))
    } finally {
      setLoading(false)
    }
  }

  const loadMeta = async () => {
    const [d, m, c] = await Promise.all([
      client.get('/datasets'),
      client.get('/models'),
      client.get('/criteria'),
    ])
    setDatasets(d.data)
    setModels(m.data)
    setCriteriaList(c.data)
  }

  useEffect(() => {
    load()
    loadMeta()
  }, [])

  const openModal = (record?: any) => {
    setEditing(record || null)
    form.resetFields()
    if (record) {
      form.setFieldsValue({
        name: record.name,
        dataset_id: record.dataset_id,
        criteria_id: record.criteria_id,
        models: record.models || [],
        judge_model: record.judge_model,
        repeats: record.repeats ?? 3,
      })
    } else {
      const def = criteriaList.find((c) => c.is_default)
      form.setFieldsValue({ judge_model: 'qwen2.5:7b', criteria_id: def?.id, repeats: 3 })
    }
    setOpen(true)
  }

  const onSubmit = async () => {
    const values = await form.validateFields()
    const payload = {
      name: values.name,
      dataset_id: values.dataset_id,
      criteria_id: values.criteria_id ?? null,
      models: values.models || [],
      judge_model: values.judge_model,
      repeats: values.repeats ?? 3,
    }
    if (editing) {
      await client.put(`/evaluations/${editing.id}`, payload)
      message.success(t('evaluations.updateSuccess'))
    } else {
      await client.post('/evaluations', payload)
      message.success(t('evaluations.createSuccess'))
    }
    setOpen(false)
    load()
  }

  const poll = async (id: number) => {
    const { data } = await client.get(`/evaluations/${id}`)
    setData((prev) => prev.map((e) => (e.id === id ? data : e)))
    if (data.status === 'running' || data.status === 'queued') {
      setTimeout(() => poll(id), 2000)
    } else {
      message.success(t('evaluations.runFinished'))
      load()
    }
  }

  const onRun = async (id: number) => {
    await client.post(`/evaluations/${id}/run`)
    message.success(t('evaluations.runStarted'))
    poll(id)
  }

  const onDelete = async (id: number) => {
    await client.delete(`/evaluations/${id}`)
    message.success(t('evaluations.deleteSuccess'))
    load()
  }

  const onResetEnvironment = async () => {
    setResetting(true)
    try {
      const { data } = await client.post('/environment/reset')
      const models = (data.unloaded_models || []).join(', ') || '-'
      message.success(
        (t('evaluations.resetEnvSuccess') as string)
          .replace('{removed}', String((data.removed_files || []).length))
          .replace('{models}', models),
      )
      load()
    } catch (e: any) {
      message.error(e?.response?.data?.detail || t('evaluations.resetEnvFailed'))
    } finally {
      setResetting(false)
    }
  }

  const openEvidence = async (id: number) => {
    const { data } = await client.get(`/evaluations/${id}/evidence`)
    setEvidenceFiles(data.files || [])
    setEvidenceContent(null)
    setEvidenceOpen(true)
  }

  const viewEvidenceFile = async (id: number, path: string) => {
    const { data } = await client.get(`/evaluations/${id}/evidence/file`, { params: { path } })
    setEvidenceContent(data)
  }

  const datasetName = (id: number) => datasets.find((d) => d.id === id)?.name || id

  const columns = [
    { title: 'ID', dataIndex: 'id', width: 60 },
    { title: t('evaluations.evalName'), dataIndex: 'name' },
    { title: t('evaluations.dataset'), dataIndex: 'dataset_id', render: (v: number) => datasetName(v) },
    {
      title: t('evaluations.models'),
      dataIndex: 'models',
      render: (m: string[]) => (m || []).map((x) => <Tag key={x}>{x}</Tag>),
    },
    { title: t('evaluations.judgeModel'), dataIndex: 'judge_model', render: (v: string) => v || '-' },
    {
      title: t('common.status'),
      dataIndex: 'status',
      render: (s: string) => <Tag color={STATUS_COLOR[s]}>{statusLabel(s)}</Tag>,
    },
    {
      title: t('evaluations.dimensionAvg'),
      dataIndex: 'progress',
      render: (p: number) => <Progress percent={p} size="small" style={{ width: 120 }} />,
    },
    {
      title: t('common.actions'),
      render: (_: any, r: any) => (
        <Space>
          <Button
            size="small"
            type="primary"
            icon={<PlayCircleOutlined />}
            disabled={r.status === 'running' || r.status === 'queued'}
            onClick={() => onRun(r.id)}
          >
            {t('common.run')}
          </Button>
          <Button
            size="small"
            icon={<BarChartOutlined />}
            disabled={r.status !== 'completed' || !r.result}
            onClick={() => setViewing(r)}
          >
            {t('evaluations.ranking')}
          </Button>
          <Button
            size="small"
            icon={<EditOutlined />}
            disabled={r.status === 'running' || r.status === 'queued'}
            onClick={() => openModal(r)}
          >
            {t('common.edit')}
          </Button>
          <Popconfirm title={t('evaluations.deleteConfirm')} onConfirm={() => onDelete(r.id)}>
            <Button size="small" danger>{t('common.delete')}</Button>
          </Popconfirm>
        </Space>
      ),
    },
  ]

  const result = viewing?.result
  const critDims: any[] = result?.criteria_dimensions || []
  const isTask = result?.mode === 'task'

  const judgmentLabel = (c: string) =>
    c === 'go' ? t('evaluations.go') : c === 'conditional_go' ? t('evaluations.conditionalGo') : t('evaluations.noGo')
  const judgmentColor = (c: string) => (c === 'go' ? 'green' : c === 'conditional_go' ? 'orange' : 'red')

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
            options={['pending', 'queued', 'running', 'completed', 'failed'].map((s) => ({ value: s, label: statusLabel(s) }))}
          />
        </Space>
        <Space>
          <Popconfirm
            title={t('evaluations.resetEnvConfirm')}
            onConfirm={onResetEnvironment}
            disabled={data.some((e) => e.status === 'running' || e.status === 'queued')}
          >
            <Button
              danger
              icon={<ReloadOutlined />}
              loading={resetting}
              disabled={data.some((e) => e.status === 'running' || e.status === 'queued')}
            >
              {t('evaluations.resetEnv')}
            </Button>
          </Popconfirm>
          <Button type="primary" icon={<PlusOutlined />} onClick={() => openModal()}>
            {t('evaluations.add')}
          </Button>
        </Space>
      </div>
      <Alert type="info" showIcon message={t('evaluations.autoResetNote')} style={{ marginBottom: 12 }} />
      <Table
        rowKey="id"
        columns={columns}
        dataSource={data.filter((e) => {
          if (keyword && !(e.name || '').toLowerCase().includes(keyword.toLowerCase())) return false
          if (statusFilter && e.status !== statusFilter) return false
          return true
        })}
        loading={loading}
        locale={{ emptyText: <Empty description={t('common.noData')} /> }}
        pagination={{ pageSize: 10, showSizeChanger: true, showTotal: (total) => `${total}` }}
      />

      <Modal
        title={editing ? t('evaluations.editTitle') : t('evaluations.add')}
        open={open}
        onOk={onSubmit}
        onCancel={() => setOpen(false)}
      >
        <Form form={form} layout="vertical">
          <Form.Item name="name" label={t('evaluations.evalName')} rules={[{ required: true }]}>
            <Input placeholder="8 模型基准评测" />
          </Form.Item>
          <Form.Item name="dataset_id" label={t('evaluations.dataset')} rules={[{ required: true }]}>
            <Select
              placeholder={t('evaluations.dataset')}
              options={datasets.map((d) => ({ label: `${d.name}（${d.questions?.length ?? 0}${t('datasets.questions')}）`, value: d.id }))}
            />
          </Form.Item>
          <Form.Item name="models" label={t('evaluations.models')} rules={[{ required: true }]}>
            <Select
              mode="tags"
              placeholder={t('evaluations.modelsPlaceholder')}
              options={models.map((m) => ({ label: m.name, value: m.name }))}
            />
          </Form.Item>
          <Form.Item name="judge_model" label={t('evaluations.judgeModel')} initialValue="qwen2.5:7b">
            <Input placeholder="qwen2.5:7b" />
          </Form.Item>
          <Form.Item name="criteria_id" label={t('evaluations.criteria')}>
            <Select
              allowClear
              placeholder={t('evaluations.criteria')}
              options={criteriaList.map((c) => ({ label: `${c.name}${c.is_default ? ' ★' : ''}`, value: c.id }))}
            />
          </Form.Item>
          <Form.Item name="repeats" label={t('evaluations.repeats')} initialValue={3}>
            <InputNumber min={1} max={10} style={{ width: '100%' }} />
          </Form.Item>
        </Form>
      </Modal>

      <Drawer
        title={viewing ? `${t('evaluations.resultTitle')} — ${viewing.name}` : t('evaluations.resultTitle')}
        open={!!viewing}
        onClose={() => setViewing(null)}
        width={960}
        extra={
          viewing?.status === 'completed' ? (
            <Button size="small" icon={<FileTextOutlined />} onClick={() => openEvidence(viewing.id)}>
              {t('evaluations.evidence')}
            </Button>
          ) : null
        }
      >
        {result && (
          <Space direction="vertical" style={{ width: '100%' }} size="large">
            {result.error && <Tag color="error">{t('evaluations.failed')}：{result.error}</Tag>}
            {isTask && result.judgment && (
              <div style={{ display: 'flex', alignItems: 'center', gap: 8 }}>
                <Typography.Text strong>{t('evaluations.judgment')}：</Typography.Text>
                <Tag color={judgmentColor(result.judgment.conclusion)} style={{ fontSize: 15, padding: '4px 12px' }}>
                  {judgmentLabel(result.judgment.conclusion)}
                </Tag>
                {result.judgment.success_rate != null && (
                  <Typography.Text type="secondary">
                    ({t('evaluations.successRate')} {(result.judgment.success_rate * 100).toFixed(1)}%)
                  </Typography.Text>
                )}
              </div>
            )}
            <div>
              <h3>{t('evaluations.ranking')}</h3>
              <Table
                rowKey="model"
                size="small"
                pagination={false}
                dataSource={result.ranking || []}
                columns={
                  isTask
                    ? [
                        { title: t('evaluations.rank'), width: 60, render: (_: any, __: any, i: number) => i + 1 },
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.successRate'), dataIndex: 'success_rate', render: (v: number) => `${((v ?? 0) * 100).toFixed(1)}%` },
                        { title: t('evaluations.confidenceInterval'), render: (_: any, r: any) => `[${(r.ci_lower * 100).toFixed(1)}%, ${(r.ci_upper * 100).toFixed(1)}%]` },
                        { title: t('evaluations.reproducibility'), dataIndex: 'reproducibility', render: (v: number) => `${((v ?? 0) * 100).toFixed(1)}%` },
                        { title: t('evaluations.successCount'), render: (_: any, r: any) => `${r.success_count}/${r.total}` },
                        { title: t('evaluations.judgment'), dataIndex: ['judgment', 'conclusion'], render: (c: string) => <Tag color={judgmentColor(c)}>{judgmentLabel(c)}</Tag> },
                      ]
                    : [
                        { title: t('evaluations.rank'), width: 60, render: (_: any, __: any, i: number) => i + 1 },
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.average'), dataIndex: 'average' },
                      ]
                }
              />
            </div>
            {isTask ? (
              <div>
                <h3>{t('evaluations.failModes')}</h3>
                <Table
                  rowKey="mode"
                  size="small"
                  pagination={false}
                  dataSource={Object.entries(result.fail_modes || {}).map(([k, v]) => ({ mode: k, count: v }))}
                  columns={[
                    { title: t('evaluations.failMode'), dataIndex: 'mode' },
                    { title: 'Count', dataIndex: 'count' },
                  ]}
                />
              </div>
            ) : (
              <div>
                <h3>{t('evaluations.dimensionAvg')}</h3>
                <Table
                  rowKey="key"
                  size="small"
                  pagination={false}
                  dataSource={Object.entries(result.dimensions || {}).map(([k, v]) => ({ key: k, dimension: k, average: v }))}
                  columns={[
                    { title: t('evaluations.dimension'), dataIndex: 'dimension' },
                    { title: t('evaluations.average'), dataIndex: 'average' },
                  ]}
                />
              </div>
            )}
            {isTask && result.stratified && (
              <div>
                <h3>{t('evaluations.stratified')}</h3>
                <Table
                  rowKey="key"
                  size="small"
                  pagination={false}
                  dataSource={['easy', 'medium', 'hard'].map((d) => ({ key: d, difficulty: d, ...(result.stratified[d] || {}) }))}
                  columns={[
                    { title: t('datasets.dimension'), dataIndex: 'difficulty' },
                    { title: t('evaluations.successCount'), render: (_: any, r: any) => (r.total ? `${r.success}/${r.total}` : '-') },
                    { title: t('evaluations.successRate'), dataIndex: 'success_rate', render: (v: number) => (v != null ? `${(v * 100).toFixed(1)}%` : '-') },
                  ]}
                />
                {result.stratified.weighted != null && (
                  <Typography.Text type="secondary">
                    {t('evaluations.weightedRate')}：{(result.stratified.weighted * 100).toFixed(1)}%
                  </Typography.Text>
                )}
              </div>
            )}
            <div>
              <h3>{t('evaluations.performance')}</h3>
              <Table
                rowKey="model"
                size="small"
                pagination={false}
                dataSource={result.performance || []}
                columns={
                  isTask
                    ? [
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.successRate'), dataIndex: 'success_rate', render: (v: number) => `${((v ?? 0) * 100).toFixed(1)}%` },
                        { title: t('evaluations.avgLatency'), dataIndex: 'avg_latency_ms' },
                        { title: t('logs.tokensIn'), dataIndex: 'tokens_in' },
                        { title: t('logs.tokensOut'), dataIndex: 'tokens_out' },
                        { title: t('evaluations.cost'), dataIndex: 'cost', render: (v: number) => (v ?? 0).toFixed(4) },
                        { title: t('evaluations.costPerSuccess'), dataIndex: 'cost_per_success', render: (v: number) => (v != null ? v.toFixed(6) : '-') },
                      ]
                    : [
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.avgLatency'), dataIndex: 'avg_latency_ms' },
                        { title: t('logs.tokensIn'), dataIndex: 'tokens_in' },
                        { title: t('logs.tokensOut'), dataIndex: 'tokens_out' },
                        { title: t('evaluations.errorRate'), dataIndex: 'error_rate', render: (v: number) => `${((v ?? 0) * 100).toFixed(1)}%` },
                        { title: t('evaluations.cost'), dataIndex: 'cost', render: (v: number) => (v ?? 0).toFixed(4) },
                      ]
                }
              />
            </div>
            <div>
              <h3>{t('evaluations.detail')}</h3>
              <Table
                rowKey={(r: any) => `${r.model}-${r.task_id || r.qid}`}
                size="small"
                pagination={{ pageSize: 20 }}
                dataSource={result.items || []}
                columns={
                  isTask
                    ? [
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.qid'), dataIndex: 'task_id', width: 120 },
                        { title: t('datasets.type'), dataIndex: 'type', width: 100 },
                        { title: t('datasets.dimension'), dataIndex: 'difficulty', width: 90 },
                        { title: t('common.status'), dataIndex: 'status', render: (s: string) => <Tag color={s === 'success' ? 'green' : 'red'}>{s === 'success' ? t('evaluations.taskSuccess') : t('evaluations.taskFail')}</Tag> },
                        { title: t('evaluations.successCount'), render: (_: any, r: any) => `${r.success_count}/${r.repeats}` },
                        { title: t('evaluations.failMode'), dataIndex: 'fail_mode', render: (f: string) => f || '-' },
                        { title: t('evaluations.avgLatency'), dataIndex: 'e2e_ms' },
                      ]
                    : [
                        { title: t('evaluations.model'), dataIndex: 'model' },
                        { title: t('evaluations.qid'), dataIndex: 'qid', width: 130 },
                        { title: t('evaluations.dimension'), dataIndex: 'dimension', width: 110 },
                        { title: t('evaluations.ruleScore'), dataIndex: 'rule' },
                        { title: t('evaluations.judgeScore'), dataIndex: 'judge' },
                        ...critDims.map((d) => ({
                          title: d.name,
                          width: 80,
                          render: (r: any) => (r.judge_scores ? r.judge_scores[d.code] ?? '-' : '-'),
                        })),
                        { title: t('evaluations.totalScore'), dataIndex: 'total' },
                        { title: t('evaluations.avgLatency'), dataIndex: 'latency_ms' },
                        {
                          title: t('evaluations.error'),
                          dataIndex: 'error',
                          render: (e: string) => (e ? <Tag color="error">{t('evaluations.failed')}</Tag> : null),
                        },
                      ]
                }
              />
            </div>
          </Space>
        )}
      </Drawer>

      <Modal
        title={t('evaluations.evidence')}
        open={evidenceOpen}
        onCancel={() => setEvidenceOpen(false)}
        footer={null}
        width={900}
      >
        {evidenceFiles.length === 0 ? (
          <Empty description={t('dashboard.noData')} />
        ) : (
          <div style={{ display: 'flex', gap: 16 }}>
            <div style={{ width: 260, flexShrink: 0 }}>
              <Table
                rowKey="path"
                size="small"
                pagination={false}
                dataSource={evidenceFiles}
                onRow={(r) => ({ onClick: () => viewing && viewEvidenceFile(viewing.id, r.path), style: { cursor: 'pointer' } })}
                rowClassName={(r) => (evidenceContent?.path === r.path ? 'ant-table-row-selected' : '')}
                columns={[
                  { title: t('common.name'), dataIndex: 'path', ellipsis: true },
                  { title: 'Size', dataIndex: 'size', width: 70, render: (s: number) => `${(s / 1024).toFixed(1)}K` },
                ]}
              />
            </div>
            <div style={{ flex: 1, overflow: 'auto', maxHeight: 480 }}>
              {evidenceContent ? (
                <pre style={{ margin: 0, padding: 12, background: '#f6f8fa', borderRadius: 6, fontSize: 12, whiteSpace: 'pre-wrap', wordBreak: 'break-all' }}>
                  {evidenceContent.content}
                </pre>
              ) : (
                <Typography.Text type="secondary">{t('permissions.selectRole')}</Typography.Text>
              )}
            </div>
          </div>
        )}
      </Modal>
    </div>
  )
}
