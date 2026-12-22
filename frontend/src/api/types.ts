export type Id = string | number
export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'unknown'
export type Provenance = 'real' | 'simulated' | 'synthetic' | 'unknown'

export interface User { id: Id; username: string; fullName?: string; email?: string; role?: string }
export interface Device { id: Id; name: string; status: string; segmentId?: Id; lastSeen?: string; simulated: boolean }
export interface Segment { id: Id; name: string; roadName?: string; status: string; conditionScore?: number; latitude?: number; longitude?: number; coordinates?: [number, number][]; lastInspected?: string; simulated: boolean }
export interface Telemetry { id: Id; deviceId?: Id; segmentId?: Id; timestamp: string; anomalyScore?: number; acceleration?: number; gyro?: number; speed?: number; distance?: number; temperature?: number; vibration?: number; current?: number; rpm?: number; healthScore?: number; mode?: string; condition?: string; source?: string; payload?: Record<string, unknown>; simulated: boolean }
export interface Detection { id: Id; imageId?: Id; segmentId?: Id; createdAt: string; damageClass?: string; severity: Severity; confidence?: number; status: string; imageUrl?: string; annotatedImageUrl?: string; modelStatus?: string; simulated: boolean }
export interface MaintenancePrediction { id: Id; segmentId?: Id; riskScore?: number; riskLevel?: string; recommendedAction?: string; method?: string; modelVersion?: string; createdAt?: string; simulated: boolean }
export interface MaintenanceRequest { id: Id; segmentId?: Id; predictionId?: Id; title: string; description: string; priority: string; status: string; createdAt?: string; completedAt?: string; simulated: boolean }
export interface Repair { id: Id; maintenanceRequestId?: Id; beforeImageId?: Id; afterImageId?: Id; status: string; reason?: string; beforeScore?: number; afterScore?: number; absoluteReduction?: number; notes?: string; createdAt?: string; simulated: boolean }
export interface Alert { id: Id; title: string; message?: string; severity: Severity; status: string; createdAt: string; segmentId?: Id; deviceId?: Id; simulated: boolean }
export interface Report { id: Id; name: string; type?: string; format?: string; createdAt?: string; status: string; downloadUrl?: string; simulated: boolean }
export interface TimePoint { timestamp: string; value: number; label?: string; simulated?: boolean }
export interface CategoryPoint { name: string; value: number }
export interface Analytics {
  totalSegments?: number
  healthySegments?: number
  activeDevices?: number
  totalDevices?: number
  openAlerts?: number
  criticalAlerts?: number
  averageCondition?: number
  detectionsToday?: number
  repairsPending?: number
  telemetryObservations?: number
  detections?: number
  telemetryTrend: TimePoint[]
  conditionTrend: TimePoint[]
  damageDistribution: CategoryPoint[]
  severityDistribution: CategoryPoint[]
  simulated: boolean
}
export interface QueryParams { [key: string]: string | number | boolean | undefined | null }
export interface ApiErrorBody { detail?: string | { msg?: string }[]; message?: string; error?: string }
export interface UploadDetectionResult { uploadId?: Id; status: string; modelStatus?: string; detections: Detection[]; imageUrl?: string; annotatedImageUrl?: string; simulated: boolean }
