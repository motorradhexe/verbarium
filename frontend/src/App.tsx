import { createBrowserRouter, Navigate, Route, RouterProvider, Routes } from 'react-router'

import { SessionProvider, useSession } from './auth/SessionContext'
import { Layout } from './components/Layout'
import { Loading } from './components/Feedback'
import { SessionExpired } from './components/SessionExpired'
import { UnsavedGuard } from './components/UnsavedGuard'
import { LocaleProvider } from './i18n'
import { CheckText } from './pages/CheckText'
import { ConceptDetail } from './pages/ConceptDetail'
import { ImportCsv } from './pages/ImportCsv'
import { Login } from './pages/Login'
import { NewConcept } from './pages/NewConcept'
import { Account } from './pages/Account'
import { Admin } from './pages/Admin'
import { ReviewQueue } from './pages/ReviewQueue'
import { Setup } from './pages/Setup'
import { TermList } from './pages/TermList'

/** Decides what the app shows before any route matches.
 *
 *  Three states, in order: still asking the backend, an instance with no
 *  accounts at all, and nobody signed in. Only past those does the router
 *  take over.
 */
function Gate() {
  const { user, loading, needsSetup, expired } = useSession()

  if (loading) {
    return (
      <Layout>
        <Loading />
      </Layout>
    )
  }

  if (needsSetup) return <Layout><Setup /></Layout>
  if (!user) return <Layout><Login /></Layout>

  return (
    <>
      <UnsavedGuard />
      {expired && <SessionExpired />}
      {/* Keyed by account: if somebody else signs in after the session
          expired, they do not inherit the pages of the person before. */}
      <Routes key={user.id}>
        <Route element={<Layout />}>
          <Route index element={<TermList />} />
          <Route path="concepts/new" element={<NewConcept />} />
          <Route path="concepts/:id" element={<ConceptDetail />} />
          <Route path="check" element={<CheckText />} />
          <Route path="import" element={<ImportCsv />} />
          <Route path="queue" element={<ReviewQueue />} />
          <Route path="admin" element={<Admin />} />
          <Route path="account" element={<Account />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Route>
      </Routes>
    </>
  )
}

/** One catch-all route: the pages are matched in `Gate`, which decides first
 *  whether there are any. A data router rather than `BrowserRouter`, because
 *  only that lets `UnsavedGuard` hold back a navigation. */
const router = createBrowserRouter([
  {
    path: '*',
    element: (
      <SessionProvider>
        <Gate />
      </SessionProvider>
    ),
  },
])

export default function App() {
  return (
    <LocaleProvider>
      <RouterProvider router={router} />
    </LocaleProvider>
  )
}
