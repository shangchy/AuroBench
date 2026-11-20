import { useEffect, useState } from 'react'
import { Card, Col, Form, Input, Row, Select, Table, Tag, message } from 'antd'
import client from '../api/client'

export default function Permissions() {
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
    message.success('已保存')
    load()
  }

  const modules = Array.from(new Set(permissions.map((p) => p.module)))

  return (
    <Row gutter={16}>
      <Col span={6}>
        <Card title="角色列表">
          <Table
            rowKey="id"
            size="small"
            pagination={false}
            dataSource={roles}
            columns={[
              { title: '角色', dataIndex: 'name' },
              { title: '编码', dataIndex: 'code', render: (c) => <Tag>{c}</Tag> },
            ]}
            onRow={(r) => ({ onClick: () => setSelected(r), style: { cursor: 'pointer' } })}
            rowClassName={(r) => (selected?.id === r.id ? 'ant-table-row-selected' : '')}
          />
        </Card>
      </Col>
      <Col span={18}>
        <Card title={selected ? `权限配置 — ${selected.name}` : '请选择角色'}>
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
              <Input type="hidden" />
              <button onClick={onSave} style={{ marginTop: 8 }}>保存</button>
            </>
          )}
        </Card>
      </Col>
    </Row>
  )
}
