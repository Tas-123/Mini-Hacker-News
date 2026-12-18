import { apiRequest } from './client'
import type { AuthResponse, UserPublic } from '../types/api'

const ADMIN_CREDENTIALS = { credentials: 'include' as const }

export function loginAdmin(
  identifier: string,
  password: string,
): Promise<AuthResponse> {
  return apiRequest<AuthResponse>('/api/v1/auth/login', {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
    body: { identifier, password },
  })
}

export function logoutAdmin(): Promise<void> {
  return apiRequest<void>('/api/v1/auth/logout', {
    ...ADMIN_CREDENTIALS,
    method: 'POST',
  })
}

export function fetchCurrentUser(signal?: AbortSignal): Promise<UserPublic> {
  return apiRequest<UserPublic>('/api/v1/auth/me', {
    ...ADMIN_CREDENTIALS,
    signal,
  })
}
