import { Dropdown, Button } from 'antd'
import { GlobalOutlined } from '@ant-design/icons'
import { useI18n, localeNames } from '../i18n'
import type { Locale } from '../i18n'

export default function LanguageSwitcher({ light = false }: { light?: boolean }) {
  const { locale, setLocale } = useI18n()

  const items = (Object.keys(localeNames) as Locale[]).map((key) => ({
    key,
    label: localeNames[key],
  }))

  return (
    <Dropdown
      menu={{
        items,
        selectable: true,
        selectedKeys: [locale],
        onClick: ({ key }) => setLocale(key as Locale),
      }}
    >
      <Button type="text" icon={<GlobalOutlined />} style={{ color: light ? 'rgba(255,255,255,0.9)' : 'var(--text-primary)' }}>
        {localeNames[locale]}
      </Button>
    </Dropdown>
  )
}
