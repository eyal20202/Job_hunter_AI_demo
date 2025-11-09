import { useEffect, useRef } from 'react'

const DEFAULT_OPTIONS = {
  withCredentials: true,
}

export function useEventSource(url, { onMessage, onError, onOpen }, options = {}) {
  const eventSourceRef = useRef(null)

  useEffect(() => {
    if (!url) {
      return
    }

    const eventSource = new EventSource(url, { ...DEFAULT_OPTIONS, ...options })
    eventSourceRef.current = eventSource

    if (onOpen) {
      eventSource.onopen = (event) => onOpen(event)
    }

    if (onMessage) {
      eventSource.onmessage = (event) => {
        try {
          const data = event.data ? JSON.parse(event.data) : null
          onMessage({ ...event, parsedData: data })
        } catch (error) {
          onMessage({ ...event, parsedData: null })
        }
      }
    }

    if (onError) {
      eventSource.onerror = (event) => onError(event)
    }

    return () => {
      eventSource.close()
      eventSourceRef.current = null
    }
  }, [url])

  return eventSourceRef
}
