import { useEffect, useMemo, useState } from 'react'
import {
  Alert,
  Button,
  Card,
  Col,
  Empty,
  Progress,
  Row,
  Select,
  Space,
  Statistic,
  Table,
  Tabs,
  Tag,
  Typography,
  message,
} from 'antd'
import { BarChartOutlined, ClockCircleOutlined, ReloadOutlined } from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'

const fmtNum = (v: any) => (v === null || v === undefined ? '—' : Number(v).toLocaleString())
const fmtPct = (v: any) => (v === null || v === undefined ? '—' : `${(Number(v) * 100).toFixed(1)}%`)
const fmtMs = (v: any) =>
  v === null || v === undefined ? '—' : `${Number(v).toLocaleString(undefined, { maximumFractionDigits: 1 })} ms`
const fmtSpeed = (v: any) => (v === null || v === undefined ? '—' : `${Number(v).toFixed(1)} トークン/秒`)

function CacheRate({ value }: { value: any }) {
  if (value === null || value === undefined) return <span>—</span>
  const pct = Math.round(Number(value) * 1000) / 10
  return (
    <Space size={6}>
      <Progress percent={pct} size="small" showInfo={false} style={{ width: 86, marginBottom: 0 }} />
      <span>{pct.toFixed(1)}%</span>
    </Space>
  )
}

const TYPE_KEY: Record<string, string> = {
  retrieval: 'typeRetrieval',
  extraction: 'typeExtraction',
  code: 'typeCode',
  tool: 'typeTool',
  translation: 'typeTranslation',
  safety: 'typeSafety',
  summary: 'typeSummary',
  reasoning: 'typeReasoning',
  knowledge: 'typeKnowledge',
  concurrency: 'typeConcurrency',
  bugfix: 'typeBugfix',
  new_feature: 'typeNewFeature',
  refactor: 'typeRefactor',
  unit_test: 'typeUnitTest',
  dependency: 'typeDependency',
  documentation: 'typeDocumentation',
}

export default function ContextInsights() {
  const { t } = useI18n()
  const [evals, setEvals] = useState<any[]>([])
  const [evalId, setEvalId] = useState<number | undefined>()
  const [data, setData] = useState<any>(null)
  const [loading, setLoading] = useState(false)
  const [loadingEvals, setLoadingEvals] = useState(false)

  const loadEvals = async () => {
    setLoadingEvals(true)
    try {
      const { data: rows } = await client.get('/evaluations')
      const completed = (rows || []).filter((e: any) => e.status === 'completed')
      setEvals(completed)
      if (!evalId && completed.length) {
        setEvalId(completed[0].id)
      }
    } catch {
      message.error(t('contextInsights.loadError'))
    } finally {
      setLoadingEvals(false)
    }
  }

  const loadInsights = async (id: number) => {
    setLoading(true)
    try {
      const { data: res } = await client.get(`/evaluations/${id}/context-insights`)
      setData(res)
    } catch (e: any) {
      setData(null)
      message.error(e?.response?.data?.detail || t('contextInsights.loadError'))
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadEvals()
  }, [])

  useEffect(() => {
    if (evalId) loadInsights(evalId)
  }, [evalId])

  const summary = data?.summary || {}
  const byModel: any[] = data?.by_model || []
  const rows: any[] = data?.rows || []
  const evalInfo = data?.evaluation || {}

  const evalOptions = useMemo(
    () =>
      evals.map((e) => ({
        value: e.id,
        label: `#${e.id} ${e.name} [${(e.models || []).join(', ')}]`,
      })),
    [evals],
  )

  const statusText = (s: string) => {
    if (s === 'success') return t('contextInsights.statusSuccess')
    if (s === 'fail') return t('contextInsights.statusFail')
    if (s === 'needs_review') return t('contextInsights.statusReview')
    return s || '-'
  }
  const typeText = (s: string) => {
    const key = TYPE_KEY[s]
    if (!key) return s || '-'
    const val = t(`contextInsights.${key}`)
    return val === `contextInsights.${key}` ? s : val
  }

  const tokenByModelCols = [
    { title: t('contextInsights.model'), dataIndex: 'model', fixed: 'left' as const },
    { title: t('contextInsights.tasks'), dataIndex: 'tasks', render: fmtNum },
    { title: t('contextInsights.successCount'), dataIndex: 'success', render: fmtNum },
    { title: t('contextInsights.promptTokens'), dataIndex: 'prompt_tokens', render: fmtNum },
    { title: t('contextInsights.completionTokens'), dataIndex: 'completion_tokens', render: fmtNum },
    { title: t('contextInsights.reasoningTokens'), dataIndex: 'reasoning_tokens', render: fmtNum },
    { title: t('contextInsights.cacheHitTokens'), dataIndex: 'cache_hit_tokens', render: fmtNum },
    { title: t('contextInsights.cacheMissTokens'), dataIndex: 'cache_miss_tokens', render: fmtNum },
    { title: t('contextInsights.cacheWriteTokens'), dataIndex: 'cache_write_tokens', render: fmtNum },
    { title: t('contextInsights.totalTokens'), dataIndex: 'total_tokens', render: fmtNum },
    { title: t('contextInsights.cacheHitRate'), dataIndex: 'cache_hit_rate', render: (v: any) => <CacheRate value={v} /> },
    {
      title: t('contextInsights.cacheCoverage'),
      dataIndex: 'cache_coverage',
      render: (v: any, r: any) => `${fmtPct(v)} (${r.cache_available_tasks}/${r.tasks})`,
    },
  ]

  const tokenRowsCols = [
    { title: t('contextInsights.model'), dataIndex: 'model', width: 150, fixed: 'left' as const },
    { title: t('contextInsights.taskId'), dataIndex: 'task_id', width: 150 },
    { title: t('contextInsights.type'), dataIndex: 'type', width: 110, render: (s: string) => typeText(s) },
    {
      title: t('contextInsights.status'),
      dataIndex: 'status',
      width: 90,
      render: (s: string) => (
        <Tag color={s === 'success' ? 'success' : s === 'fail' ? 'error' : 'default'}>{statusText(s)}</Tag>
      ),
    },
    { title: t('contextInsights.promptTokens'), dataIndex: 'prompt_tokens', render: fmtNum },
    { title: t('contextInsights.completionTokens'), dataIndex: 'completion_tokens', render: fmtNum },
    { title: t('contextInsights.reasoningTokens'), dataIndex: 'reasoning_tokens', render: fmtNum },
    { title: t('contextInsights.cacheHitTokens'), dataIndex: 'cache_hit_tokens', render: fmtNum },
    { title: t('contextInsights.cacheMissTokens'), dataIndex: 'cache_miss_tokens', render: fmtNum },
    { title: t('contextInsights.cacheWriteTokens'), dataIndex: 'cache_write_tokens', render: fmtNum },
    { title: t('contextInsights.totalTokens'), dataIndex: 'total_tokens', render: fmtNum },
    { title: t('contextInsights.cacheHitRate'), dataIndex: 'cache_hit_rate', render: (v: any) => <CacheRate value={v} /> },
  ]

  const durationByModelCols = [
    { title: t('contextInsights.model'), dataIndex: 'model', fixed: 'left' as const },
    { title: t('contextInsights.tasks'), dataIndex: 'tasks', render: fmtNum },
    { title: t('contextInsights.avgTotalMs'), dataIndex: 'avg_total_ms', render: fmtMs },
    { title: t('contextInsights.avgModelMs'), dataIndex: 'avg_model_ms', render: fmtMs },
    { title: t('contextInsights.avgToolMs'), dataIndex: 'avg_tool_ms', render: fmtMs },
    { title: t('contextInsights.p95TotalMs'), dataIndex: 'p95_total_ms', render: fmtMs },
    { title: t('contextInsights.avgFirstTokenMs'), dataIndex: 'avg_first_token_ms', render: fmtMs },
    { title: t('contextInsights.avgOutputSpeed'), dataIndex: 'avg_output_speed', render: fmtSpeed },
  ]

  const durationRowsCols = [
    { title: t('contextInsights.model'), dataIndex: 'model', width: 150, fixed: 'left' as const },
    { title: t('contextInsights.taskId'), dataIndex: 'task_id', width: 150 },
    { title: t('contextInsights.type'), dataIndex: 'type', width: 110, render: (s: string) => typeText(s) },
    {
      title: t('contextInsights.status'),
      dataIndex: 'status',
      width: 90,
      render: (s: string) => (
        <Tag color={s === 'success' ? 'success' : s === 'fail' ? 'error' : 'default'}>{statusText(s)}</Tag>
      ),
    },
    { title: t('contextInsights.totalMs'), dataIndex: 'total_ms', render: fmtMs },
    { title: t('contextInsights.modelMs'), dataIndex: 'model_ms', render: fmtMs },
    { title: t('contextInsights.toolMs'), dataIndex: 'tool_ms', render: fmtMs },
    { title: t('contextInsights.firstTokenMs'), dataIndex: 'first_token_ms', render: fmtMs },
    { title: t('contextInsights.outputSpeed'), dataIndex: 'output_speed', render: fmtSpeed },
    { title: t('contextInsights.completionTokens'), dataIndex: 'completion_tokens', render: fmtNum },
  ]

  const tokenTab = (
    <Space direction="vertical" style={{ width: '100%' }} size="middle">
      <Row gutter={[12, 12]}>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.totalTokens')} value={summary.total_tokens ?? 0} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.promptTokens')} value={summary.prompt_tokens ?? 0} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.completionTokens')} value={summary.completion_tokens ?? 0} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.reasoningTokens')} value={summary.reasoning_tokens ?? 0} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.cacheHitTokens')} value={fmtNum(summary.cache_hit_tokens)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small">
            <Statistic title={t('contextInsights.cacheHitRate')} value={fmtPct(summary.cache_hit_rate)} />
            <Typography.Text type="secondary">
              {t('contextInsights.cacheCoverage')}: {fmtPct(summary.cache_coverage)} ({summary.cache_tasks_with_data ?? 0}/{summary.tasks ?? 0})
            </Typography.Text>
          </Card>
        </Col>
      </Row>
      <Alert type="info" showIcon message={t('contextInsights.cacheNote')} />
      <Card size="small" title={t('contextInsights.byModel')}>
        <Table
          rowKey="model"
          size="small"
          pagination={false}
          columns={tokenByModelCols}
          dataSource={byModel}
          scroll={{ x: 1300 }}
        />
      </Card>
      <Card size="small" title={t('contextInsights.byTask')}>
        <Table
          rowKey={(r: any) => `${r.model}-${r.task_id}`}
          size="small"
          columns={tokenRowsCols}
          dataSource={rows}
          pagination={{ pageSize: 10, showSizeChanger: true, showTotal: (n) => `${n}` }}
          scroll={{ x: 1550 }}
        />
      </Card>
    </Space>
  )

  const durationTab = (
    <Space direction="vertical" style={{ width: '100%' }} size="middle">
      <Row gutter={[12, 12]}>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.avgTotalMs')} value={fmtMs(summary.avg_total_ms)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.avgModelMs')} value={fmtMs(summary.avg_model_ms)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.avgToolMs')} value={fmtMs(summary.avg_tool_ms)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.p95TotalMs')} value={fmtMs(summary.p95_total_ms)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.avgFirstTokenMs')} value={fmtMs(summary.avg_first_token_ms)} /></Card>
        </Col>
        <Col xs={12} md={6} xl={4}>
          <Card size="small"><Statistic title={t('contextInsights.avgOutputSpeed')} value={fmtSpeed(summary.avg_output_speed)} /></Card>
        </Col>
      </Row>
      <Alert type="info" showIcon message={t('contextInsights.durationNote')} />
      <Card size="small" title={t('contextInsights.byModel')}>
        <Table
          rowKey="model"
          size="small"
          pagination={false}
          columns={durationByModelCols}
          dataSource={byModel}
          scroll={{ x: 1100 }}
        />
      </Card>
      <Card size="small" title={t('contextInsights.byTask')}>
        <Table
          rowKey={(r: any) => `${r.model}-${r.task_id}`}
          size="small"
          columns={durationRowsCols}
          dataSource={rows}
          pagination={{ pageSize: 10, showSizeChanger: true, showTotal: (n) => `${n}` }}
          scroll={{ x: 1300 }}
        />
      </Card>
    </Space>
  )

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: 16, gap: 16, flexWrap: 'wrap' }}>
        <div>
          <Typography.Title level={3} style={{ marginBottom: 4 }}>
            {t('contextInsights.title')}
          </Typography.Title>
          <Typography.Text type="secondary">{t('contextInsights.subtitle')}</Typography.Text>
        </div>
        <Space wrap>
          <Select
            showSearch
            optionFilterProp="label"
            loading={loadingEvals}
            style={{ width: 520, maxWidth: '70vw' }}
            placeholder={t('contextInsights.selectEval')}
            value={evalId}
            options={evalOptions}
            onChange={(v) => setEvalId(v)}
          />
          <Button icon={<ReloadOutlined />} loading={loading} onClick={() => (evalId ? loadInsights(evalId) : loadEvals())}>
            {t('contextInsights.refresh')}
          </Button>
        </Space>
      </div>

      {!data && !loading && <Empty description={t('contextInsights.noData')} />}
      {data && (
        <>
          <Card size="small" style={{ marginBottom: 16 }}>
            <Space wrap size={16}>
              <Tag color="blue">#{evalInfo.id}</Tag>
              <Typography.Text strong>{evalInfo.name}</Typography.Text>
              <Typography.Text type="secondary">
                {t('contextInsights.models')}: {fmtNum(summary.models)}
              </Typography.Text>
              <Typography.Text type="secondary">
                {t('contextInsights.tasks')}: {fmtNum(summary.tasks)}
              </Typography.Text>
              <Typography.Text type="secondary">
                {t('contextInsights.successCount')}: {fmtNum(summary.success_tasks)}
              </Typography.Text>
              <Typography.Text type="secondary">
                {t('contextInsights.judgeModel')}: {evalInfo.judge_model || '-'}
              </Typography.Text>
            </Space>
          </Card>
          <Tabs
            defaultActiveKey="tokens"
            items={[
              {
                key: 'tokens',
                label: (
                  <span>
                    <BarChartOutlined /> {t('contextInsights.tokenTab')}
                  </span>
                ),
                children: tokenTab,
              },
              {
                key: 'duration',
                label: (
                  <span>
                    <ClockCircleOutlined /> {t('contextInsights.durationTab')}
                  </span>
                ),
                children: durationTab,
              },
            ]}
          />
        </>
      )}
    </div>
  )
}
