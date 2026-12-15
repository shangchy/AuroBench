import { Navigate, Route, Routes } from 'react-router-dom'
import MainLayout from '../layouts/MainLayout'
import Login from '../pages/Login'
import Dashboard from '../pages/Dashboard'
import Models from '../pages/Models'
import Mcp from '../pages/Mcp'
import Eval from '../pages/Eval'
import Datasets from '../pages/Datasets'
import Evaluations from '../pages/Evaluations'
import ContextInsights from '../pages/ContextInsights'
import Criteria from '../pages/Criteria'
import Calibrations from '../pages/Calibrations'
import Users from '../pages/Users'
import Permissions from '../pages/Permissions'
import Access from '../pages/Access'
import AccessLogs from '../pages/AccessLogs'
import OperationLogs from '../pages/OperationLogs'

function RequireAuth() {
  const token = localStorage.getItem('access_token')
  if (!token) return <Navigate to="/login" replace />
  return <MainLayout />
}

export default function AppRouter() {
  return (
    <Routes>
      <Route path="/login" element={<Login />} />
      <Route path="/" element={<RequireAuth />}>
        <Route index element={<Dashboard />} />
        <Route path="models" element={<Models />} />
        <Route path="mcp" element={<Mcp />} />
        <Route path="eval" element={<Eval />} />
        <Route path="datasets" element={<Datasets />} />
        <Route path="criteria" element={<Criteria />} />
        <Route path="calibrations" element={<Calibrations />} />
        <Route path="evaluations" element={<Evaluations />} />
        <Route path="context-insights" element={<ContextInsights />} />
        <Route path="users" element={<Users />} />
        <Route path="permissions" element={<Permissions />} />
        <Route path="access" element={<Access />} />
        <Route path="logs/access" element={<AccessLogs />} />
        <Route path="logs/operation" element={<OperationLogs />} />
      </Route>
    </Routes>
  )
}
