/**
 * api.js — Veritas API client
 * All calls go through /api (proxied to FastAPI at :8000)
 */
const BASE = '/api'

async function get(path) {
  const res = await fetch(BASE + path)
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err.detail || `HTTP ${res.status}`)
  }
  return res.json()
}

export const getHealth = () => get('/health')
export const getCompanies = () => get('/companies')
export const getCompany = (id) => get(`/companies/${id}`)
export const getCompanyYear = (id, fy) => get(`/companies/${id}/years/${fy}`)
export const getScores = (id, model) => get(`/scores/${id}${model ? `?model_name=${model}` : ''}`)
export const getCaseStudies = () => get('/case-studies')
export const getBacktest = () => get('/backtest')

export const api = {
  health: getHealth,
  companies: getCompanies,
  company: getCompany,
  companyYear: getCompanyYear,
  scores: getScores,
  caseStudies: getCaseStudies,
  backtest: getBacktest,
}
