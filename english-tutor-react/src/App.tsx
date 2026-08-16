import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuthContext } from './context/AuthContext'
import LoginScreen from './screens/LoginScreen'
import DashboardScreen from './screens/DashboardScreen'
import PracticeRouter from './screens/practice/PracticeRouter'
import VocabBrowser from './screens/VocabBrowser'

function AppRoutes() {
  const { user, isLoading } = useAuthContext()
  if (isLoading)
    return (
      <div
        style={{
          display: 'flex',
          justifyContent: 'center',
          alignItems: 'center',
          height: '100vh',
          color: 'white',
          fontSize: '2rem',
        }}
      >
        🌟
      </div>
    )
  return (
    <Routes>
      <Route path="/login" element={user ? <Navigate to="/dashboard" /> : <LoginScreen />} />
      <Route path="/dashboard" element={user ? <DashboardScreen /> : <Navigate to="/login" />} />
      <Route path="/vocabulary" element={user ? <VocabBrowser /> : <Navigate to="/login" />} />
      <Route
        path="/practice/:level"
        element={user ? <PracticeRouter /> : <Navigate to="/login" />}
      />
      <Route path="*" element={<Navigate to={user ? '/dashboard' : '/login'} />} />
    </Routes>
  )
}

export default function App() {
  return (
    <AuthProvider>
      <BrowserRouter>
        <AppRoutes />
      </BrowserRouter>
    </AuthProvider>
  )
}
