import { useEffect, useState } from 'react'
import { Button, Card, Col, Form, Row, Select, Table, Tag, message } from 'antd'
import client from '../api/client'
import { useI18n } from '../i18n'

export default function Permissions() {
  const { t } = useI18n()
  const [roles, setRoles] = useState<any[]>([])
  const [permissions, setPermissions] = useState<any[]>([])
  const [selected, setSelected] = useState<any>(null)

  const load = async () => {
    const [r, p] = await Promise.all([client.get('/roles'), client.get('/permissions')])
    setRoles(r.data)
    setPermissions(p.data)
  }

  useEffect(() => {
    load()
  }, [])

  const onSave = async () => {
    if (!selected) return
    await client.put(`/roles/${selected.id}/permissions`, {
      name: selected.name,
      code: selected.code,
      permission_codes: selected.permissions,
    })
    message.success(t('permissions.saved'))
    load()
  }

  const modules = Array.from(new Set(permissions.map((p) => p.module)))

  return (
    <Row gutter={16}>
      <Col span={6}>
        <Card title={t('permissions.roleList')}>
          <Table
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={roles}
            columns={[
              { title: t('permissions.role'), dataIndex: 'name' },
              { title: t('permissions.code'), dataIndex: 'code', render: (c) => <Tag>{c}</Tag> },
            ]}
            onRow={(r) => ({ onClick: () => setSelected(r), style: { cursor: 'pointer' } })}
            rowClassName={(r) => (selected?.id === r.id ? 'ant-table-row-selected' : '')}
          />
        </Card>
      </Col>
      <Col span={18}>
        <Card title={selected ? `${t('permissions.configTitle')} — ${selected.name}` : t('permissions.selectRole')}>
          {selected && (
            <>
              {modules.map((m) => (
                <Form.Item key={m} label={m}>
                  <Select
                    mode="multiple"
                    style={{ width: '100%' }}
                    value={selected.permissions.filter((c: string) => permissions.find((p) => p.code === c)?.module === m)}
                    options={permissions.filter((p) => p.module === m).map((p) => ({ label: `${p.name}(${p.code})`, value: p.code }))}
                    onChange={(vals) => {
                      const others = selected.permissions.filter(
                        (c: string) => permissions.find((p) => p.code === c)?.module !== m,
                      )
                      setSelected({ ...selected, permissions: [...others, ...vals] })
                    }}
                  />
                </Form.Item>
              ))}
              <Button type="primary" onClick={onSave} style={{ marginTop: 8 }}>
                {t('common.save')}
              </Button>
            </>
          )}
        </Card>
      </Col>
    </Row>
  )
}
