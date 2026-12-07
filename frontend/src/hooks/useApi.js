import { useState, useEffect } from 'react'
import * as api from '../api'

function useFetch(fetcher, deps = []) {
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let cancelled = false
    setLoading(true)
    setError(null)
    fetcher()
      .then(d => { if (!cancelled) { setData(d); setLoading(false) } })
      .catch(e => { if (!cancelled) { setError(e.message || 'Error'); setLoading(false) } })
    return () => { cancelled = true }
  // eslint-disable-next-line react-hooks/exhaustive-deps
  }, deps)

  return { data, loading, error }
}

export function useCompanies() {
  return useFetch(() => api.getCompanies(), [])
}

export function useCompany(id) {
  return useFetch(() => api.getCompany(id), [id])
}

export function useCompanyYear(id, fy) {
  return useFetch(() => api.getCompanyYear(id, fy), [id, fy])
}

export function useScores(id) {
  return useFetch(() => api.getScores(id), [id])
}

export function useCaseStudies() {
  return useFetch(() => api.getCaseStudies(), [])
}

export function useHealth() {
  return useFetch(() => api.getHealth(), [])
}

export function useBacktest() {
  return useFetch(() => api.getBacktest(), [])
}
