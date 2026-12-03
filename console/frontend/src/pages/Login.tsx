import { useState } from 'react'
import { Button, Card, Form, Input, message, Typography } from 'antd'
import { LockOutlined, UserOutlined } from '@ant-design/icons'
import { useNavigate } from 'react-router-dom'
import client from '../api/client'
import { useAuthStore } from '../store/auth'
import { useI18n } from '../i18n'
import LanguageSwitcher from '../components/LanguageSwitcher'

export default function Login() {
  const navigate = useNavigate()
  const login = useAuthStore((s) => s.login)
  const { t } = useI18n()
  const [loading, setLoading] = useState(false)

  const onFinish = async (values: { username: string; password: string }) => {
    setLoading(true)
    try {
      const { data } = await client.post('/auth/login', values)
      const me = await client.get('/auth/me', {
        headers: { Authorization: `Bearer ${data.access_token}` },
      })
      login(data.access_token, me.data)
      message.success(t('login.loginSuccess'))
      navigate('/')
    } catch (e: any) {
      message.error(e.response?.data?.detail || t('login.loginFailed'))
    } finally {
      setLoading(false)
    }
  }

  return (
    <div
      style={{
        display: 'flex',
        justifyContent: 'center',
        alignItems: 'center',
        height: '100vh',
        background: 'linear-gradient(135deg, #4F46E5 0%, #7C3AED 48%, #EC4899 100%)',
        position: 'relative',
        overflow: 'hidden',
      }}
    >
      <div className="login-blob" style={{ width: 400, height: 400, top: -100, left: -80, background: 'rgba(255,255,255,0.16)' }} />
      <div className="login-blob" style={{ width: 340, height: 340, bottom: -80, right: -60, background: 'rgba(255,255,255,0.12)' }} />

      <div style={{ position: 'absolute', top: 24, right: 28 }}>
        <LanguageSwitcher light />
      </div>

      <Card
        className="login-card"
        style={{
          width: 400,
          borderRadius: 16,
          boxShadow: '0 24px 64px rgba(0, 0, 0, 0.28)',
          background: 'var(--bg-container)',
          border: 'none',
        }}
        styles={{ body: { padding: 40 } }}
      >
        <div style={{ textAlign: 'center', marginBottom: 28 }}>
          <span
            style={{
              display: 'inline-flex',
              alignItems: 'center',
              justifyContent: 'center',
              width: 60,
              height: 60,
              borderRadius: 16,
              background: 'linear-gradient(135deg, #4F46E5, #EC4899)',
              boxShadow: '0 8px 20px rgba(124, 58, 237, 0.35)',
            }}
          >
            <img src="/logo.png" alt="logo" style={{ height: 34, width: 'auto' }} />
          </span>
          <Typography.Title level={3} style={{ marginTop: 16, marginBottom: 4 }}>
            AuroBench
          </Typography.Title>
          <Typography.Text type="secondary">{t('login.subtitle')}</Typography.Text>
        </div>

        <Form onFinish={onFinish} size="large">
          <Form.Item name="username" rules={[{ required: true, message: t('login.usernameRequired') }]}>
            <Input prefix={<UserOutlined />} placeholder={t('login.username')} style={{ borderRadius: 10 }} />
          </Form.Item>
          <Form.Item name="password" rules={[{ required: true, message: t('login.passwordRequired') }]}>
            <Input.Password prefix={<LockOutlined />} placeholder={t('login.password')} style={{ borderRadius: 10 }} />
          </Form.Item>
          <Button
            type="primary"
            htmlType="submit"
            block
            size="large"
            loading={loading}
            style={{
              height: 48,
              borderRadius: 10,
              fontSize: 16,
              fontWeight: 600,
              background: 'linear-gradient(135deg, #4F46E5, #7C3AED)',
              border: 'none',
              boxShadow: '0 8px 20px rgba(79, 70, 229, 0.35)',
            }}
          >
            {t('login.submit')}
          </Button>
        </Form>
      </Card>
    </div>
  )
}
