import { lazy, Suspense, type ComponentType, type ReactNode } from 'react'
import { Navigate, Route, Routes } from 'react-router-dom'
import { Layout } from './components/Layout'

const page = <T extends Record<string, ComponentType>>(loader: () => Promise<T>, name: keyof T) => lazy(async () => ({ default: (await loader())[name] }))
const LivePage = page(() => import('./pages/LivePage'), 'LivePage')
const Demo3DPage = page(() => import('./pages/Demo3DPage'), 'Demo3DPage')

function AppLoading({ message = 'Loading workspace…' }: { message?: string }) {
  return <div className="app-loader"><div className="brand-mark"><span /></div><p>{message}</p></div>
}
function ProtectedLayout() {
  return <Layout />
}
const route = (element: ReactNode) => <Suspense fallback={<AppLoading />}>{element}</Suspense>
export default function App() {
  return <Routes>
    <Route path="/login" element={<Navigate to="/live" replace />} />
    <Route element={<ProtectedLayout />}>
      <Route index element={<Navigate to="/live" replace />} />
      <Route path="live" element={route(<LivePage />)} />
      <Route path="3d-demo" element={route(<Demo3DPage />)} />
    </Route>
    <Route path="*" element={<Navigate to="/live" replace />} />
  </Routes>
}
