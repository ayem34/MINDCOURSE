import { useState, type FormEvent } from 'react'
import { Link, Navigate } from 'react-router'

import { Button, ErrorBox, Field, Input } from '../components/ui'
import { useAuth } from '../lib/auth'

export default function AuthPage({ mode }: { mode: 'login' | 'register' }) {
  const { user, login, register } = useAuth()
  const [fullName, setFullName] = useState('')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<unknown>(null)
  const [pending, setPending] = useState(false)

  if (user) return <Navigate to="/" replace />

  async function submit(event: FormEvent) {
    event.preventDefault()
    setError(null)
    setPending(true)
    try {
      if (mode === 'login') await login(email, password)
      else await register(email, fullName, password)
    } catch (err) {
      setError(err)
    } finally {
      setPending(false)
    }
  }

  const isLogin = mode === 'login'
  return (
    <main className="flex min-h-screen items-center justify-center bg-slate-50 px-4">
      <div className="w-full max-w-sm">
        <h1 className="text-3xl font-semibold text-indigo-800">MindCourse</h1>
        <p className="mt-1 text-slate-600">Ne perds plus le fil de tes cours.</p>

        <form onSubmit={submit} className="mt-8 space-y-4 rounded-xl border border-slate-200 bg-white p-6">
          <h2 className="text-lg font-semibold text-slate-900">{isLogin ? 'Connexion' : 'Créer un compte'}</h2>
          {!isLogin && (
            <Field label="Nom complet">
              <Input value={fullName} onChange={(e) => setFullName(e.target.value)} required minLength={2} autoComplete="name" />
            </Field>
          )}
          <Field label="Email">
            <Input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </Field>
          <Field label="Mot de passe" hint={isLogin ? undefined : '8 caractères minimum'}>
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              minLength={isLogin ? 1 : 8}
              autoComplete={isLogin ? 'current-password' : 'new-password'}
            />
          </Field>
          {error !== null && <ErrorBox error={error} />}
          <Button type="submit" disabled={pending} className="w-full">
            {pending ? 'Un instant…' : isLogin ? 'Se connecter' : 'Créer mon compte'}
          </Button>
        </form>

        <p className="mt-4 text-center text-sm text-slate-600">
          {isLogin ? 'Pas encore de compte ? ' : 'Déjà un compte ? '}
          <Link to={isLogin ? '/inscription' : '/connexion'} className="font-medium text-indigo-700 hover:underline">
            {isLogin ? 'Créer un compte' : 'Se connecter'}
          </Link>
        </p>
      </div>
    </main>
  )
}
