import { useEffect, useRef, useState } from 'react'

type UseApiResourceOptions = {
  enabled?: boolean
  fallbackError?: string
  onError?: (err: unknown) => boolean | void
}

type ResourceResult<T> = {
  key: string
  nonce: number
  data: T | null
  error: string | null
}

export function useApiResource<T>(
  request: (signal: AbortSignal) => Promise<T>,
  deps: readonly unknown[],
  options: UseApiResourceOptions = {},
) {
  const { enabled = true, fallbackError = 'Request failed.', onError } = options
  const requestRef = useRef(request)
  const onErrorRef = useRef(onError)

  useEffect(() => {
    requestRef.current = request
    onErrorRef.current = onError
  })

  const depsKey = JSON.stringify(deps)
  const [nonce, setNonce] = useState(0)
  const [result, setResult] = useState<ResourceResult<T> | null>(null)

  useEffect(() => {
    if (!enabled) {
      return
    }

    const controller = new AbortController()
    const attemptNonce = nonce

    requestRef
      .current(controller.signal)
      .then((data) => {
        setResult({ key: depsKey, nonce: attemptNonce, data, error: null })
      })
      .catch((err: unknown) => {
        if (err instanceof DOMException && err.name === 'AbortError') {
          return
        }
        const handled = onErrorRef.current?.(err) === true
        setResult({
          key: depsKey,
          nonce: attemptNonce,
          data: null,
          error: handled
            ? null
            : err instanceof Error
              ? err.message
              : fallbackError,
        })
      })

    return () => controller.abort()
    // depsKey captures the serialized deps; nonce triggers manual reloads
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [depsKey, nonce, enabled])

  const isCurrent = enabled && result?.key === depsKey && result.nonce === nonce
  const loading = enabled && !isCurrent

  return {
    data: isCurrent ? result.data : null,
    error: isCurrent ? result.error : null,
    loading,
    reload: () => setNonce((current) => current + 1),
  }
}
