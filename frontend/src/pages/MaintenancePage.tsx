import { useMemo, useState } from 'react'
import { BrainCircuit, CalendarClock, Check, RefreshCw, ShieldAlert, Sparkles, Wrench } from 'lucide-react'
import { api } from '../api/client'
import type { MaintenancePrediction } from '../api/types'
import { useAsync } from '../hooks/useAsync'
import { formatDate, formatNumber, formatPercent, riskTone, titleCase } from '../utils/format'
import { Badge, PageHeader, ProgressBar, SimulationBadge, StatePanel, StatCard, StatusBadge } from '../components/ui'

const priorityFor = (prediction: MaintenancePrediction) => {
  const level = prediction.riskLevel?.toLowerCase()
  if (level === 'medium') return 'moderate'
  if (level && ['low', 'moderate', 'high', 'critical'].includes(level)) return level
  const score = prediction.riskScore ?? 0
  return score >= .85 ? 'critical' : score >= .65 ? 'high' : score >= .35 ? 'moderate' : 'low'
}

export function MaintenancePage() {
  const [busy, setBusy] = useState<string>(); const [actionError, setActionError] = useState<string>()
  const state = useAsync(async () => { const [predictions, requests] = await Promise.all([api.maintenancePredictions(), api.maintenanceRequests()]); return { predictions, requests } }, [])
  const scheduledPredictionIds = useMemo(() => new Set((state.data?.requests ?? []).map((item) => String(item.predictionId))), [state.data])
  const schedule = async (prediction: MaintenancePrediction) => {
    setBusy(String(prediction.id)); setActionError(undefined)
    try {
      await api.createMaintenanceRequest({ segment_id: prediction.segmentId, prediction_id: prediction.id, title: `Maintenance for segment ${prediction.segmentId}`, description: prediction.recommendedAction || `Review prediction ${prediction.id} and inspect the segment.`, priority: priorityFor(prediction) })
      await state.refetch()
    } catch (error) { setActionError(error instanceof Error ? error.message : 'Could not create maintenance work.') } finally { setBusy(undefined) }
  }
  const highRisk = state.data?.predictions.filter((item) => (item.riskScore ?? 0) >= .75).length
  const openWork = state.data?.requests.filter((item) => ['open', 'assigned', 'in_progress'].includes(item.status)).length
  const methods = [...new Set((state.data?.predictions ?? []).map((item) => item.method).filter(Boolean))]
  return <><PageHeader eyebrow="Decision support" title="Predictive maintenance" description="Predictions stay immutable. Scheduling creates a separate maintenance work request from the selected recommendation." actions={<button className="button button-secondary" onClick={() => state.refetch()}><RefreshCw size={16} /> Refresh</button>} /><StatePanel loading={state.loading} error={state.error} onRetry={state.refetch} />{state.data && <div className="dashboard-stack"><div className="stats-grid three"><StatCard label="High-risk predictions" value={formatNumber(highRisk)} detail="At or above 75% risk" icon={<ShieldAlert />} tone="orange" /><StatCard label="Open work requests" value={formatNumber(openWork)} detail="Created maintenance work" icon={<CalendarClock />} tone="blue" /><StatCard label="Prediction methods" value={formatNumber(methods.length)} detail={methods.map(titleCase).join(', ') || 'No predictions'} icon={<BrainCircuit />} /></div>{state.data.predictions.some((item) => item.simulated) && <div className="notice notice-purple"><SimulationBadge simulated /><span>Some predictions use simulated inputs. Review provenance before operational use.</span></div>}{actionError && <div className="form-error">{actionError}</div>}<section className="maintenance-grid">{state.data.predictions.map((item) => { const scheduled = scheduledPredictionIds.has(String(item.id)); return <article className="maintenance-card" key={item.id}><div className="maintenance-top"><div className={`risk-ring risk-${riskTone(item.riskScore)}`}><strong>{formatPercent(item.riskScore)}</strong><span>risk</span></div><div><div className="card-badges"><StatusBadge value={item.riskLevel || 'unclassified'} /><SimulationBadge simulated={item.simulated} /></div><h3>Segment {item.segmentId}</h3><span className="muted">Prediction #{item.id} · {formatDate(item.createdAt, true)}</span></div></div><div className="risk-bar"><ProgressBar value={item.riskScore} tone={riskTone(item.riskScore)} /></div><div className="recommendation"><Wrench /><div><span>Recommended action</span><strong>{item.recommendedAction || 'No action supplied'}</strong></div></div><dl><div><dt>Work priority</dt><dd>{titleCase(priorityFor(item))}</dd></div><div><dt>Method</dt><dd><Badge tone={item.method?.toLowerCase().includes('rule') ? 'blue' : 'purple'}>{item.method?.toLowerCase().includes('rule') ? <BrainCircuit /> : <Sparkles />}{titleCase(item.method)}</Badge></dd></div><div><dt>Model version</dt><dd>{item.modelVersion || 'Not provided'}</dd></div></dl><button className="button button-primary" disabled={busy === String(item.id) || scheduled} onClick={() => schedule(item)}><Check size={16} /> {scheduled ? 'Work request created' : busy === String(item.id) ? 'Creating…' : 'Create maintenance work'}</button></article> })}</section>{!state.data.predictions.length && <StatePanel empty emptyTitle="No maintenance predictions" emptyText="Predictions appear after the prediction endpoint is run." />}<section className="panel"><div className="panel-header"><div><span className="panel-kicker">Created work</span><h2>Maintenance requests</h2></div></div>{state.data.requests.length ? <div className="list-table">{state.data.requests.map((item) => <div className="list-row" key={item.id}><div className="list-main"><strong>{item.title}</strong><span>Request #{item.id} · Segment {item.segmentId} · Prediction {item.predictionId ?? 'none'}</span></div><Badge tone="blue">{titleCase(item.priority)}</Badge><StatusBadge value={item.status} /><span className="list-time">{formatDate(item.createdAt, true)}</span></div>)}</div> : <StatePanel empty emptyTitle="No maintenance work created" emptyText="Create work from a prediction above." />}</section></div>}</>
}
