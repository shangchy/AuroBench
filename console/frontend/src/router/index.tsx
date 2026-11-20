import { Navigate, Route, Routes } from 'react-router-dom'
import MainLayout from '../layouts/MainLayout'
import Login from '../pages/Login'
import Dashboard from '../pages/Dashboard'
import Models from '../pages/Models'
import Mcp from '../pages/Mcp'
import Eval from '../pages/Eval'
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
        <Route path="users" element={<Users />} />
        <Route path="permissions" element={<Permissions />} />
        <Route path="access" element={<Access />} />
        <Route path="logs/access" element={<AccessLogs />} />
        <Route path="logs/operation" element={<OperationLogs />} />
      </Route>
    </Routes>
  )
}
