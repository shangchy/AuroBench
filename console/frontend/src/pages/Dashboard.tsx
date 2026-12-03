import { useEffect, useMemo, useState } from 'react'
import { Col, Empty, Row } from 'antd'
import {
  ApiOutlined,
  BarChartOutlined,
  DatabaseOutlined,
  TeamOutlined,
} from '@ant-design/icons'
import client from '../api/client'
import { useI18n } from '../i18n'
import { useTheme } from '../theme'
import EChart from '../components/EChart'
import CountUp from '../components/CountUp'

const PALETTE = ['#1677ff', '#52c41a', '#722ed1', '#fa8c16', '#13c2c2', '#eb2f96', '#fadb14', '#2f54eb']

const cardStyle: React.CSSProperties = {
  background: 'var(--bg-container)',
  borderRadius: 12,
  padding: 16,
  boxShadow: '0 2px 8px rgba(0,0,0,0.06)',
}

const cardTitleStyle: React.CSSProperties = {
  fontSize: 15,
  fontWeight: 600,
  marginBottom: 8,
  color: 'var(--text-primary)',
}

export default function Dashboard() {
  const { t } = useI18n()
  const { dark } = useTheme()
  const textColor = dark ? 'rgba(255,255,255,0.65)' : 'rgba(0,0,0,0.65)'
  const [counts, setCounts] = useState({ models: 0, datasets: 0, evaluations: 0, users: 0 })
  const [datasets, setDatasets] = useState<any[]>([])
  const [evaluations, setEvaluations] = useState<any[]>([])

  useEffect(() => {
    const fetchCount = (url: string, key: string) =>
      client
        .get(url)
        .then((r) => setCounts((c) => ({ ...c, [key]: Array.isArray(r.data) ? r.data.length : 0 })))
        .catch(() => {})
    fetchCount('/models', 'models')
    fetchCount('/datasets', 'datasets')
    fetchCount('/evaluations', 'evaluations')
    fetchCount('/users', 'users')
    client.get('/datasets').then((r) => setDatasets(r.data)).catch(() => {})
    client.get('/evaluations').then((r) => setEvaluations(r.data)).catch(() => {})
  }, [])

  const dimName = (code: string) => {
    const name = t(`dims.${code}`)
    return name.startsWith('dims.') ? code : name
  }

  const latest = useMemo(() => {
    const done = evaluations.filter((e) => e.status === 'completed' && e.result)
    return done.sort((a, b) => b.id - a.id)[0]
  }, [evaluations])

  const result = latest?.result

  const barOption = useMemo(() => {
    const ranking = result?.ranking || []
    return {
      tooltip: { trigger: 'axis' },
      grid: { left: 50, right: 20, top: 30, bottom: 50 },
      xAxis: {
        type: 'category',
        data: ranking.map((r: any) => r.model),
        axisLabel: { rotate: 25, interval: 0 },
      },
      yAxis: { type: 'value', min: 0, max: 100 },
      series: [
        {
          type: 'bar',
          data: ranking.map((r: any) => r.average),
          itemStyle: { color: '#1677ff', borderRadius: [4, 4, 0, 0] },
          label: { show: true, position: 'top' },
        },
      ],
    }
  }, [result])

  const pieOption = useMemo(() => {
    const counter: Record<string, number> = {}
    datasets.forEach((ds) =>
      (ds.questions || []).forEach((q: any) => {
        counter[q.dimension] = (counter[q.dimension] || 0) + 1
      }),
    )
    const data = Object.entries(counter).map(([k, v], i) => ({
      name: dimName(k),
      value: v,
      itemStyle: { color: PALETTE[i % PALETTE.length] },
    }))
    return {
      tooltip: { trigger: 'item', formatter: '{b}: {c} ({d}%)' },
      legend: { bottom: 0, type: 'scroll' },
      series: [
        {
          type: 'pie',
          radius: ['38%', '62%'],
          center: ['50%', '45%'],
          data,
          label: { formatter: '{b}\n{c}' },
          itemStyle: { borderRadius: 6, borderColor: '#fff', borderWidth: 2 },
        },
      ],
    }
  }, [datasets, t])

  const radarOption = useMemo(() => {
    const entries: [string, number][] = Object.entries(result?.dimensions || {})
    return {
      tooltip: {},
      radar: {
        indicator: entries.map(([k]) => ({ name: dimName(k), max: 100 })),
        radius: '65%',
      },
      series: [
        {
          type: 'radar',
          data: [
            {
              value: entries.map(([, v]) => v),
              name: t('dashboard.dimensionRadar'),
              areaStyle: { opacity: 0.25 },
              lineStyle: { color: '#722ed1' },
              itemStyle: { color: '#722ed1' },
            },
          ],
        },
      ],
    }
  }, [result, t])

  const scatterOption = useMemo(() => {
    const items = (result?.items || []).filter((i: any) => i.total != null && i.latency_ms != null)
    const modelSet = Array.from(new Set(items.map((i: any) => i.model))) as string[]
    return {
      tooltip: {
        trigger: 'item',
        formatter: (p: any) =>
          `${p.seriesName}<br/>${t('evaluations.avgLatency')}: ${p.value[0]}ms, ${t('dashboard.totalScore')}: ${p.value[1]}`,
      },
      legend: { bottom: 0, type: 'scroll' },
      grid: { left: 60, right: 20, top: 30, bottom: 50 },
      xAxis: { type: 'value', name: t('evaluations.avgLatency'), scale: true },
      yAxis: { type: 'value', name: t('dashboard.totalScore'), min: 0, max: 100 },
      series: modelSet.map((m, i) => ({
        name: m,
        type: 'scatter',
        symbolSize: 10,
        itemStyle: { color: PALETTE[i % PALETTE.length], opacity: 0.8 },
        data: items.filter((it: any) => it.model === m).map((it: any) => [it.latency_ms, it.total]),
      })),
    }
  }, [result, t])

  const statCards = [
    { title: t('dashboard.modelCount'), value: counts.models, icon: <ApiOutlined />, gradient: 'linear-gradient(135deg, #1677ff 0%, #69b1ff 100%)' },
    { title: t('dashboard.datasetCount'), value: counts.datasets, icon: <DatabaseOutlined />, gradient: 'linear-gradient(135deg, #52c41a 0%, #95de64 100%)' },
    { title: t('dashboard.evalCount'), value: counts.evaluations, icon: <BarChartOutlined />, gradient: 'linear-gradient(135deg, #722ed1 0%, #b37feb 100%)' },
    { title: t('dashboard.userCount'), value: counts.users, icon: <TeamOutlined />, gradient: 'linear-gradient(135deg, #13c2c2 0%, #5cdbd3 100%)' },
  ]

  return (
    <div>
      <Row gutter={[16, 16]}>
        {statCards.map((c) => (
          <Col xs={24} sm={12} lg={6} key={c.title}>
            <div
              className="stat-card"
              style={{
                borderRadius: 12,
                padding: '20px 24px',
                background: c.gradient,
                color: '#fff',
                display: 'flex',
                alignItems: 'center',
                gap: 16,
                boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
              }}
            >
              <div
                style={{
                  width: 48,
                  height: 48,
                  borderRadius: '50%',
                  background: 'rgba(255,255,255,0.22)',
                  display: 'flex',
                  alignItems: 'center',
                  justifyContent: 'center',
                  fontSize: 22,
                  flexShrink: 0,
                }}
              >
                {c.icon}
              </div>
              <div>
                <div style={{ fontSize: 30, fontWeight: 700, lineHeight: 1 }}><CountUp end={c.value} /></div>
                <div style={{ fontSize: 13, opacity: 0.92, marginTop: 6 }}>{c.title}</div>
              </div>
            </div>
          </Col>
        ))}
      </Row>

      <Row gutter={[16, 16]} style={{ marginTop: 16 }}>
        <Col xs={24} lg={12}>
          <div className="chart-card chart-enter" style={cardStyle}>
            <div style={cardTitleStyle}>{t('dashboard.modelScore')}</div>
            {barOption.series[0].data.length ? <EChart option={barOption} height={300} dark={dark} /> : <Empty description={t('dashboard.noData')} style={{ padding: 60 }} />}
          </div>
        </Col>
        <Col xs={24} lg={12}>
          <div className="chart-card chart-enter" style={cardStyle}>
            <div style={cardTitleStyle}>{t('dashboard.dimensionDist')}</div>
            {pieOption.series[0].data.length ? <EChart option={pieOption} height={300} dark={dark} /> : <Empty description={t('dashboard.noData')} style={{ padding: 60 }} />}
          </div>
        </Col>
        <Col xs={24} lg={12}>
          <div className="chart-card chart-enter" style={cardStyle}>
            <div style={cardTitleStyle}>{t('dashboard.dimensionRadar')}</div>
            {radarOption.radar.indicator.length ? <EChart option={radarOption} height={300} dark={dark} /> : <Empty description={t('dashboard.noData')} style={{ padding: 60 }} />}
          </div>
        </Col>
        <Col xs={24} lg={12}>
          <div className="chart-card chart-enter" style={cardStyle}>
            <div style={cardTitleStyle}>{t('dashboard.latencyScatter')}</div>
            {scatterOption.series.length ? <EChart option={scatterOption} height={300} dark={dark} /> : <Empty description={t('dashboard.noData')} style={{ padding: 60 }} />}
          </div>
        </Col>
      </Row>
    </div>
  )
}
