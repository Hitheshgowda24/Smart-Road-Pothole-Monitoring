import { alertAdapter, analyticsAdapter, collection, detectionAdapter, deviceAdapter, maintenancePredictionAdapter, maintenanceRequestAdapter, repairAdapter, segmentAdapter, telemetryAdapter, uploadAdapter, userAdapter } from './adapters'
import type { Alert, Analytics, Detection, Device, MaintenancePrediction, MaintenanceRequest, QueryParams, Repair, Segment, Telemetry, UploadDetectionResult, User } from './types'

export const API_BASE_URL = (import.meta.env.VITE_API_BASE_URL || 'http://localhost:8000/api/v1').replace(/\/$/, '')
const TOKEN_KEY = 'roadsense_access_token'
export const tokenStore = { get: () => localStorage.getItem(TOKEN_KEY), set: (token: string) => localStorage.setItem(TOKEN_KEY, token), clear: () => localStorage.removeItem(TOKEN_KEY) }

export class ApiError extends Error { constructor(message: string, public status: number, public body?: unknown) { super(message); this.name = 'ApiError' } }
const query = (params?: QueryParams) => { const search = new URLSearchParams(); Object.entries(params ?? {}).forEach(([key, value]) => { if (value !== undefined && value !== null && value !== '') search.set(key, String(value)) }); return search.size ? `?${search}` : '' }
const errorMessage = (body: unknown, status: number) => { if (body && typeof body === 'object') { const b = body as Record<string, unknown>; if (typeof b.detail === 'string') return b.detail; if (typeof b.message === 'string') return b.message; if (Array.isArray(b.detail)) return b.detail.map((d) => typeof d === 'object' && d && 'msg' in d ? String((d as { msg: unknown }).msg) : String(d)).join(', ') } return `Request failed (${status})` }
async function request<T>(path: string, options: RequestInit = {}, params?: QueryParams): Promise<T> {
  const headers = new Headers(options.headers); const token = tokenStore.get(); if (token) headers.set('Authorization', `Bearer ${token}`); if (options.body && !(options.body instanceof FormData) && !(options.body instanceof URLSearchParams)) headers.set('Content-Type', 'application/json')
  let response: Response
  try { response = await fetch(`${API_BASE_URL}${path}${query(params)}`, { ...options, headers }) } catch { throw new ApiError(`Cannot reach the API at ${API_BASE_URL}. Check that the backend is running and CORS is configured.`, 0) }
  if (response.status === 401) { tokenStore.clear(); window.dispatchEvent(new Event('auth:unauthorized')) }
  if (!response.ok) { let body: unknown; try { body = await response.json() } catch { body = await response.text() } throw new ApiError(errorMessage(body, response.status), response.status, body) }
  if (response.status === 204) return undefined as T
  const contentType = response.headers.get('content-type') || ''; return (contentType.includes('json') ? response.json() : response.text()) as Promise<T>
}
async function download(path: string, fallback: string) {
  const target = new URL(`${API_BASE_URL}${path}`, window.location.href)
  const token = tokenStore.get()
  const response = await fetch(target, { headers: token ? { Authorization: `Bearer ${token}` } : undefined })
  if (!response.ok) throw new ApiError(`Download failed (${response.status})`, response.status)
  const blob = await response.blob()
  const disposition = response.headers.get('content-disposition')
  const match = disposition?.match(/filename\*?=(?:UTF-8'')?["']?([^"';]+)/i)
  const filename = match ? decodeURIComponent(match[1]) : fallback
  const href = URL.createObjectURL(blob)
  const anchor = document.createElement('a')
  anchor.href = href; anchor.download = filename; anchor.click(); URL.revokeObjectURL(href)
}

export const api = {
  async login(username: string, password: string) { const body = new URLSearchParams({ username, password }); const raw = await request<unknown>('/auth/token', { method: 'POST', body, headers: { 'Content-Type': 'application/x-www-form-urlencoded' } }); const data = raw as Record<string, unknown>; const token = String(data.access_token ?? data.token ?? ''); if (!token) throw new ApiError('The API did not return an access token.', 500, raw); tokenStore.set(token); return token },
  me: async (): Promise<User> => userAdapter(await request('/auth/me')),
  devices: async (params?: QueryParams): Promise<Device[]> => collection(await request('/devices', {}, params)).map(deviceAdapter),
  segments: async (params?: QueryParams): Promise<Segment[]> => collection(await request('/segments', {}, params)).map(segmentAdapter),
  telemetry: async (params?: QueryParams): Promise<Telemetry[]> => collection(await request('/telemetry', {}, params)).map(telemetryAdapter),
  detections: async (params?: QueryParams): Promise<Detection[]> => collection(await request('/detections', {}, params)).map(detectionAdapter),
  uploadDetection: async (file: File, segmentId?: string): Promise<UploadDetectionResult> => { const body = new FormData(); body.append('image', file); if (segmentId) body.append('segment_id', segmentId); return uploadAdapter(await request('/detections/upload', { method: 'POST', body })) },
  maintenancePredictions: async (params?: QueryParams): Promise<MaintenancePrediction[]> => collection(await request('/maintenance/predictions', {}, params)).map(maintenancePredictionAdapter),
  maintenanceRequests: async (params?: QueryParams): Promise<MaintenanceRequest[]> => collection(await request('/maintenance/requests', {}, params)).map(maintenanceRequestAdapter),
  createMaintenanceRequest: async (data: Record<string, unknown>): Promise<MaintenanceRequest> => maintenanceRequestAdapter(await request('/maintenance/requests', { method: 'POST', body: JSON.stringify(data) })),
  updateMaintenanceRequest: async (id: string | number, status: string): Promise<MaintenanceRequest> => maintenanceRequestAdapter(await request(`/maintenance/requests/${id}`, { method: 'PATCH', body: JSON.stringify({ status }) })),
  repairs: async (): Promise<Repair[]> => collection(await request('/repairs')).map(repairAdapter),
  createRepair: async (data: Record<string, unknown>): Promise<Repair> => repairAdapter(await request('/repairs', { method: 'POST', body: JSON.stringify(data) })),
  alerts: async (params?: QueryParams): Promise<Alert[]> => collection(await request('/alerts', {}, params)).map(alertAdapter),
  acknowledgeAlert: async (id: string | number): Promise<Alert> => alertAdapter(await request(`/alerts/${id}/acknowledge`, { method: 'POST' })),
  analytics: async (params?: QueryParams): Promise<Analytics> => analyticsAdapter(await request('/analytics/summary', {}, params)),
  downloadTelemetryReport: () => download('/reports/telemetry.csv', 'telemetry.csv'),
  downloadSummaryReport: () => download('/reports/summary.pdf', 'smart-road-summary.pdf'),
}
