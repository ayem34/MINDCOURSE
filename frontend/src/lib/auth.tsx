import { useQuery, useQueryClient } from '@tanstack/react-query'
import { createContext, useCallback, useContext, useEffect, useMemo, type ReactNode } from 'react'

import { api, setSessionExpiredHandler, tokens } from './api'
import type { User } from './types'

type AuthContextValue = {
  user: User | null
  loading: boolean
  login: (email: string, password: string) => Promise<void>
  register: (email: string, fullName: string, password: string) => Promise<void>
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const me = useQuery({
    queryKey: ['me'],
    queryFn: api.me,
    enabled: tokens.access() !== null,
    retry: false,
  })

  const reset = useCallback(() => {
    tokens.clear()
    queryClient.clear()
    queryClient.setQueryData(['me'], null)
  }, [queryClient])

  useEffect(() => setSessionExpiredHandler(reset), [reset])

  const value = useMemo<AuthContextValue>(
    () => ({
      user: me.data ?? null,
      loading: me.isLoading,
      async login(email, password) {
        tokens.save(await api.login({ email, password }))
        await queryClient.fetchQuery({ queryKey: ['me'], queryFn: api.me })
      },
      async register(email, fullName, password) {
        tokens.save(await api.register({ email, full_name: fullName, password }))
        await queryClient.fetchQuery({ queryKey: ['me'], queryFn: api.me })
      },
      async logout() {
        const refresh = tokens.refresh()
        if (refresh) await api.logout(refresh).catch(() => undefined)
        reset()
      },
    }),
    [me.data, me.isLoading, queryClient, reset],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth doit être utilisé dans <AuthProvider>')
  return value
}
