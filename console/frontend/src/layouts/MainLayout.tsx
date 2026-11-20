import { Layout, Menu, Dropdown, Space, Typography } from 'antd'
import {
  ApiOutlined,
  AuditOutlined,
  DashboardOutlined,
  FileSearchOutlined,
  KeyOutlined,
  LinkOutlined,
  LogoutOutlined,
  PlayCircleOutlined,
  SafetyOutlined,
  TeamOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'

const { Sider, Header, Content } = Layout

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: '仪表盘' },
  { key: '/models', icon: <ApiOutlined />, label: '模型接入' },
  { key: '/mcp', icon: <LinkOutlined />, label: 'MCP 接入' },
  { key: '/eval', icon: <PlayCircleOutlined />, label: '脚本执行' },
  { key: '/users', icon: <TeamOutlined />, label: '用户信息' },
  { key: '/permissions', icon: <SafetyOutlined />, label: '权限配置' },
  { key: '/access', icon: <KeyOutlined />, label: '访问控制' },
  { key: '/logs/access', icon: <FileSearchOutlined />, label: '访问日志' },
  { key: '/logs/operation', icon: <AuditOutlined />, label: '操作日志' },
]

export default function MainLayout() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuthStore()

  const selectedKey =
    menuItems.find((m) => m.key !== '/' && location.pathname.startsWith(m.key))?.key || '/'

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={220} theme="dark">
        <div style={{ color: '#fff', fontSize: 18, fontWeight: 600, padding: 20, textAlign: 'center' }}>
          AuroBench Console
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[selectedKey]}
          items={menuItems}
          onClick={(e) => navigate(e.key)}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', display: 'flex', justifyContent: 'flex-end' }}>
          <Dropdown
            menu={{
              items: [
                { key: 'logout', icon: <LogoutOutlined />, label: '退出登录', onClick: () => { logout(); navigate('/login') } },
              ],
            }}
          >
            <Space style={{ cursor: 'pointer' }}>
              <UserOutlined />
              <Typography.Text>{user?.username || '用户'}</Typography.Text>
            </Space>
          </Dropdown>
        </Header>
        <Content style={{ margin: 16 }}>
          <Outlet />
        </Content>
      </Layout>
    </Layout>
  )
}
