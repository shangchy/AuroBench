import { useEffect, useState } from 'react'
import type { ReactNode } from 'react'
import { Layout, Menu, Dropdown, Space, Typography, Button } from 'antd'
import {
  ApiFilled,
  CheckCircleFilled,
  DashboardFilled,
  DatabaseFilled,
  ExperimentFilled,
  FileTextFilled,
  FundFilled,
  BarChartOutlined,
  LogoutOutlined,
  MenuFoldOutlined,
  MenuUnfoldOutlined,
  MoonOutlined,
  PlayCircleFilled,
  SettingFilled,
  SunOutlined,
  UserOutlined,
} from '@ant-design/icons'
import { Outlet, useLocation, useNavigate } from 'react-router-dom'
import { useAuthStore } from '../store/auth'
import { useI18n } from '../i18n'
import { useTheme } from '../theme'
import LanguageSwitcher from '../components/LanguageSwitcher'

const { Sider, Header, Content } = Layout

const SYSTEM_PATHS = ['/users', '/permissions', '/access', '/logs']

function IconTile({ gradient, children }: { gradient: string; children: ReactNode }) {
  return (
    <span
      style={{
        display: 'inline-flex',
        alignItems: 'center',
        justifyContent: 'center',
        width: 36,
        height: 36,
        borderRadius: 8,
        background: gradient,
        color: '#fff',
        fontSize: 16,
        boxShadow: '0 2px 6px rgba(0,0,0,0.18)',
        flexShrink: 0,
      }}
    >
      {children}
    </span>
  )
}

export default function MainLayout() {
  const navigate = useNavigate()
  const location = useLocation()
  const { user, logout } = useAuthStore()
  const { t } = useI18n()
  const { dark, toggle } = useTheme()
  const [collapsed, setCollapsed] = useState(false)
  const [openKeys, setOpenKeys] = useState<string[]>(['system'])

  const isSystemPage = SYSTEM_PATHS.some((p) => location.pathname.startsWith(p))

  useEffect(() => {
    if (isSystemPage && !collapsed) {
      setOpenKeys((k) => (k.includes('system') ? k : [...k, 'system']))
    }
  }, [isSystemPage, collapsed])

  const menuItems = [
    { key: '/', icon: <IconTile gradient="linear-gradient(135deg, #4F46E5, #818CF8)"><DashboardFilled /></IconTile>, label: t('menu.dashboard') },
    { key: '/models', icon: <IconTile gradient="linear-gradient(135deg, #10B981, #34D399)"><ApiFilled /></IconTile>, label: t('menu.models') },
    { key: '/mcp', icon: <IconTile gradient="linear-gradient(135deg, #06B6D4, #22D3EE)"><ExperimentFilled /></IconTile>, label: t('menu.mcp') },
    { key: '/eval', icon: <IconTile gradient="linear-gradient(135deg, #8B5CF6, #A78BFA)"><PlayCircleFilled /></IconTile>, label: t('menu.eval') },
    { key: '/evaluations', icon: <IconTile gradient="linear-gradient(135deg, #F59E0B, #FBBF24)"><FundFilled /></IconTile>, label: t('menu.evaluations') },
    { key: '/context-insights', icon: <IconTile gradient="linear-gradient(135deg, #0EA5E9, #38BDF8)"><BarChartOutlined /></IconTile>, label: t('menu.contextInsights') },
    { key: '/datasets', icon: <IconTile gradient="linear-gradient(135deg, #3B82F6, #60A5FA)"><DatabaseFilled /></IconTile>, label: t('menu.datasets') },
    { key: '/criteria', icon: <IconTile gradient="linear-gradient(135deg, #EC4899, #F472B6)"><FileTextFilled /></IconTile>, label: t('menu.criteria') },
    { key: '/calibrations', icon: <IconTile gradient="linear-gradient(135deg, #14B8A6, #2DD4BF)"><CheckCircleFilled /></IconTile>, label: t('menu.calibration') },
    {
      key: 'system',
      icon: <IconTile gradient="linear-gradient(135deg, #F97316, #FB923C)"><SettingFilled /></IconTile>,
      label: t('menu.system'),
      children: [
        { key: '/users', label: t('menu.users') },
        { key: '/permissions', label: t('menu.permissions') },
        { key: '/access', label: t('menu.access') },
        { key: '/logs/access', label: t('menu.accessLogs') },
        { key: '/logs/operation', label: t('menu.operationLogs') },
      ],
    },
  ]

  const allKeys = menuItems
    .flatMap((m: any) => (m.children ? m.children.map((c: any) => c.key) : [m.key]))
    .sort((a, b) => b.length - a.length)
  const selectedKey = allKeys.find((k) => k !== '/' && location.pathname.startsWith(k)) || '/'

  return (
    <Layout style={{ minHeight: '100vh', background: 'var(--bg-body)' }}>
      <Sider
        className="aurbench-sider"
        width={220}
        collapsedWidth={80}
        collapsed={collapsed}
        trigger={null}
        theme="dark"
      >
        <div
          style={{
            padding: '16px',
            display: 'flex',
            alignItems: 'center',
            justifyContent: collapsed ? 'center' : 'flex-start',
            gap: collapsed ? 0 : 10,
            height: 68,
            transition: 'all 0.25s ease',
          }}
        >
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: 36,
              height: 36,
              borderRadius: 8,
              background: '#fff',
              flexShrink: 0,
            }}
          >
            <img src="/logo.png" alt="logo" style={{ height: 26, width: 'auto' }} />
          </span>
          <div
            className="sider-logo-text"
            style={{
              color: '#fff',
              fontSize: 16,
              fontWeight: 600,
              maxWidth: collapsed ? 0 : 140,
              opacity: collapsed ? 0 : 1,
            }}
          >
            AuraBench
          </div>
        </div>
        <Menu
          theme="dark"
          mode="inline"
          inlineCollapsed={collapsed}
          selectedKeys={[selectedKey]}
          openKeys={collapsed ? undefined : openKeys}
          onOpenChange={(keys) => setOpenKeys(keys as string[])}
          items={menuItems}
          onClick={(e) => navigate(e.key)}
          style={{ borderInlineEnd: 'none' }}
        />
      </Sider>
      <Layout>
        <Header
          style={{
            background: 'var(--bg-header)',
            padding: '0 24px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            gap: 16,
            boxShadow: '0 1px 4px rgba(0,0,0,0.06)',
          }}
        >
          <Button
            type="text"
            icon={collapsed ? <MenuUnfoldOutlined /> : <MenuFoldOutlined />}
            onClick={() => setCollapsed(!collapsed)}
            style={{ fontSize: 16 }}
          />
          <Space align="center" size={16}>
            <Button
              type="text"
              icon={dark ? <SunOutlined /> : <MoonOutlined />}
              onClick={toggle}
            />
            <LanguageSwitcher />
            <Dropdown
              menu={{
                items: [
                  {
                    key: 'logout',
                    icon: <LogoutOutlined />,
                    label: t('menu.logout'),
                    onClick: () => {
                      logout()
                      navigate('/login')
                    },
                  },
                ],
              }}
            >
              <Space style={{ cursor: 'pointer' }}>
                <UserOutlined />
                <Typography.Text>{user?.username || t('common.user')}</Typography.Text>
              </Space>
            </Dropdown>
          </Space>
        </Header>
        <Content style={{ margin: 16 }}>
          <div key={location.pathname} className="page-fade">
            <Outlet />
          </div>
        </Content>
      </Layout>
    </Layout>
  )
}
