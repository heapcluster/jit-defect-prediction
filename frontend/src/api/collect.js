import http from './http'

export const getBranches = (repoUrl) => http.get('/collect/branches', { params: { repo_url: repoUrl } })

export const getCommitRange = (repoUrl, branch) =>
  http.get('/collect/commit-range', { params: { repo_url: repoUrl, branch } })

export const precheck = (repoUrl, branch, mode = 'expert', since = null, until = null) =>
  http.post('/collect/precheck', { repo_url: repoUrl, branch, mode, since: since || null, until: until || null })

export const run = (payload) => http.post('/collect/run', payload)

export const getRows = (jobId, params) => http.get(`/collect/results/${jobId}/rows`, { params })

export const exportResult = (jobId, params) =>
  http.get(`/collect/results/${jobId}/export`, { params, responseType: 'blob' })
