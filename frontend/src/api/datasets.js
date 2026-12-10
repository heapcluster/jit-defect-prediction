import http from './http'

export const listDatasets = (params) => http.get('/datasets', { params })

export const getDataset = (id, params) => http.get(`/datasets/${id}`, { params })

export const saveDataset = (jobId, name) => http.post('/datasets', { job_id: jobId, name })

export const deleteDataset = (id) => http.delete(`/datasets/${id}`)

export const predictionDetail = (datasetId, commitHash) =>
  http.get(`/datasets/${datasetId}/predictions/${commitHash}`)

export const predictionExplain = (datasetId, commitHash, technique) =>
  http.post(`/datasets/${datasetId}/predictions/${commitHash}/explain`, null, { params: { technique } })

export const predictionLocalize = (datasetId, commitHash) =>
  http.get(`/datasets/${datasetId}/predictions/${commitHash}/localize`)
