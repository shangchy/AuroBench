import React from 'react'
import ReactDOM from 'react-dom/client'
import { ConfigProvider, theme as antdTheme } from 'antd'
import zhCN from 'antd/locale/zh_CN'
import jaJP from 'antd/locale/ja_JP'
import enUS from 'antd/locale/en_US'
import App from './App'
import { I18nProvider, useI18n } from './i18n'
import { ThemeProvider, useTheme } from './theme'
import './index.css'

function Root() {
  const { locale } = useI18n()
  const { dark } = useTheme()
  const antdLocale = locale === 'ja' ? jaJP : locale === 'en' ? enUS : zhCN
  return (
    <ConfigProvider
      locale={antdLocale}
      theme={{
        token: { colorPrimary: '#4F46E5', colorInfo: '#4F46E5', borderRadius: 6 },
        algorithm: dark ? antdTheme.darkAlgorithm : antdTheme.defaultAlgorithm,
      }}
    >
      <App />
    </ConfigProvider>
  )
}

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <I18nProvider>
      <ThemeProvider>
        <Root />
      </ThemeProvider>
    </I18nProvider>
  </React.StrictMode>,
)
