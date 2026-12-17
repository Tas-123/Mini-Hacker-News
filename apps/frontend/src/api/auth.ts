import { ApiError } from './news'
import type { AuthResponse, UserPublic } from '../types/api'

async function parseError(response: Response): Promise<never> {
  let message = `Request failed (${response.status})`
  try {
    const payload = (await response.json()) as { detail?: string }
    if (payload.detail) {
      message = payload.detail
    }
  } catch {
    // Keep default message when body is not JSON
  }
  throw new ApiError(response.status, message)
}

export async function loginAdmin(
  identifier: string,
  password: string,
): Promise<AuthResponse> {
  const response = await fetch('/api/v1/auth/login', {
    method: 'POST',
    credentials: 'include',
    headers: {
      'Content-Type': 'application/json',
      Accept: 'application/json',
    },
    body: JSON.stringify({ identifier, password }),
  })

  if (!response.ok) {
    await parseError(response)
  }

  return (await response.json()) as AuthResponse
}

export async function logoutAdmin(): Promise<void> {
  const response = await fetch('/api/v1/auth/logout', {
    method: 'POST',
    credentials: 'include',
    headers: { Accept: 'application/json' },
  })

  if (!response.ok) {
    await parseError(response)
  }
}

export async function fetchCurrentUser(signal?: AbortSignal): Promise<UserPublic> {
  const response = await fetch('/api/v1/auth/me', {
    method: 'GET',
    credentials: 'include',
    headers: { Accept: 'application/json' },
    signal,
  })

  if (!response.ok) {
    await parseError(response)
  }

  return (await response.json()) as UserPublic
}

