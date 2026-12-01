import { Navigate, Outlet, RouterProvider, createBrowserRouter } from 'react-router'

import Layout from './components/Layout'
import { Spinner } from './components/ui'
import { useAuth } from './lib/auth'
import AssistantPage from './pages/AssistantPage'
import AuthPage from './pages/AuthPage'
import LecturePage from './pages/LecturePage'
import RecordPage from './pages/RecordPage'
import RevisionPage from './pages/RevisionPage'
import SubjectPage from './pages/SubjectPage'
import SubjectsPage from './pages/SubjectsPage'
import TasksPage from './pages/TasksPage'
import TimetablePage from './pages/TimetablePage'
import TodayPage from './pages/TodayPage'

function RequireAuth() {
  const { user, loading } = useAuth()
  if (loading) return <Spinner />
  if (!user) return <Navigate to="/connexion" replace />
  return <Outlet />
}

const router = createBrowserRouter([
  { path: '/connexion', element: <AuthPage mode="login" /> },
  { path: '/inscription', element: <AuthPage mode="register" /> },
  {
    element: <RequireAuth />,
    children: [
      {
        element: <Layout />,
        children: [
          { index: true, element: <TodayPage /> },
          { path: '/taches', element: <TasksPage /> },
          { path: '/revision', element: <RevisionPage /> },
          { path: '/emploi-du-temps', element: <TimetablePage /> },
          { path: '/matieres', element: <SubjectsPage /> },
          { path: '/assistant', element: <AssistantPage /> },
          { path: '/matieres/:subjectId', element: <SubjectPage /> },
          { path: '/seances/:lectureId', element: <LecturePage /> },
          { path: '/seances/:lectureId/enregistrer', element: <RecordPage /> },
          { path: '*', element: <Navigate to="/" replace /> },
        ],
      },
    ],
  },
])

export default function App() {
  return <RouterProvider router={router} />
}
