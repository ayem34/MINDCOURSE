// Point d'accès unique à l'API : toutes les requêtes passent par ici.

export type HealthResponse = {
  status: 'ok'
  app: string
  environment: string
  database: 'ok' | 'indisponible'
}

export class ApiError extends Error {
  readonly status: number

  constructor(status: number, message: string) {
    super(message)
    this.status = status
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`/api/v1${path}`, {
    headers: { 'Content-Type': 'application/json' },
    ...init,
  })
  if (!response.ok) {
    throw new ApiError(response.status, `Erreur ${response.status} sur ${path}`)
  }
  return response.json() as Promise<T>
}

export const api = {
  health: () => request<HealthResponse>('/health'),
}
