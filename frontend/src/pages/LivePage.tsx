import { useCallback, useEffect, useState } from 'react'
import { Activity, BellRing, Gauge, Radio, RefreshCw, Thermometer, Waves, Wifi } from 'lucide-react'
import { api } from '../api/client'
import type { Device, Telemetry } from '../api/types'
import { PageHeader, StatusBadge } from '../components/ui'
import { formatDate, timeAgo } from '../utils/format'

type Data = { devices: Device[]; telemetry: Telemetry[] }
export function LivePage() {
  const [data, setData] = useState<Data>({ devices: [], telemetry: [] })
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [lastCheck, setLastCheck] = useState<Date | null>(null)
  const refresh = useCallback(async () => {
    try { const [devices, telemetry] = await Promise.all([api.devices(), api.telemetry({ limit: 50 })]); setData({ devices, telemetry }); setError(''); setLastCheck(new Date()) }
    catch (e) { setError(e instanceof Error ? e.message : 'Could not reach Django API') }
    finally { setLoading(false) }
  }, [])
  useEffect(() => { void refresh(); const timer = window.setInterval(() => void refresh(), 2000); return () => window.clearInterval(timer) }, [refresh])
  const latest = data.telemetry[0]
  const ageMs = latest ? Date.now() - new Date(latest.timestamp).getTime() : Infinity
  const connected = !!latest && ageMs < 20000
  const payload = latest?.payload ?? {}
  const score = latest?.healthScore ?? Math.round((latest?.anomalyScore ?? 0) * 100)
  const condition = latest?.condition ?? (score >= 75 ? 'CRITICAL' : score >= 40 ? 'WARNING' : 'NORMAL')
  const mode = latest?.mode ?? String(payload.mode ?? '—')
  const value = (key: string, fallback = '—') => { const v = payload[key]; return v === undefined || v === null ? fallback : String(v) }
  return <>
    <PageHeader eyebrow="Wokwi · Django · TiDB" title="RoadSense Live Dashboard" description="A simple live view of the Raspberry Pi Pico W simulation. New Wokwi readings appear automatically." actions={<button className="button button-secondary" onClick={() => void refresh()}><RefreshCw size={16}/> Refresh now</button>} />
    <section className={`connection-banner ${connected ? 'is-connected' : 'is-disconnected'}`}><span className="connection-dot"/><div><strong>{connected ? 'Wokwi is connected' : 'Waiting for Wokwi data'}</strong><p>{connected ? `Latest packet received ${timeAgo(latest!.timestamp)} · ${latest!.source || 'Wokwi'} source` : 'Start the Wokwi simulation and check its Serial Monitor for “Sent: 201”.'}</p></div><span className="connection-meta">{lastCheck ? `Checked ${lastCheck.toLocaleTimeString()}` : loading ? 'Connecting…' : 'Not connected'}</span></section>
    {error && <div className="notice notice-warning"><strong>Backend connection issue:</strong> {error} <span>Make sure Django is running and the dashboard API URL is correct.</span></div>}
    <div className="stats-grid live-stats">
      <article className="stat-card"><div className="stat-icon"><Waves/></div><span>Vibration input</span><strong>{latest?.vibration ?? '—'}<small> / 100</small></strong><p>Wokwi potentiometer</p></article>
      <article className="stat-card"><div className="stat-icon"><Gauge/></div><span>Damage severity score</span><strong>{latest ? `${score}/100` : '—'}</strong><p>Calculated on Pico W</p></article>
      <article className="stat-card"><div className="stat-icon"><Thermometer/></div><span>Temperature</span><strong>{latest?.temperature ?? value('temperature')}<small> °C</small></strong><p>Sensor profile value</p></article>
      <article className="stat-card"><div className="stat-icon"><Activity/></div><span>Motor current</span><strong>{latest?.current ?? value('current')}<small> A</small></strong><p>Simulation profile value</p></article>
    </div>
    <div className="content-grid two-thirds live-bottom">
      <section className="panel"><div className="panel-header"><div><span className="panel-kicker">Current simulation output</span><h2>Road condition</h2></div><StatusBadge value={condition}/></div>
        <div className="live-condition"><div className={`condition-light ${condition.toLowerCase()}`}/><div><strong>{condition}</strong><p>{condition === 'CRITICAL' ? 'Critical road vibration detected. Red LED and buzzer should be ON.' : condition === 'WARNING' ? 'Elevated vibration detected. Yellow LED should be ON.' : 'Road vibration is within the normal range. Green LED should be ON.'}</p></div></div>
        <div className="demo-output live-output"><div><span>Operating mode</span><b>{mode}</b></div><div><span>Green LED</span><b>{condition === 'NORMAL' ? 'ON' : 'OFF'}</b></div><div><span>Yellow LED</span><b>{condition === 'WARNING' ? 'ON' : 'OFF'}</b></div><div><span>Red LED / buzzer</span><b>{condition === 'CRITICAL' ? 'ON' : 'OFF'}</b></div><div><span>Motor RPM</span><b>{latest?.rpm ?? value('rpm')}</b></div><div><span>Source node</span><b>{String(latest?.deviceId ?? 'NODE_001')}</b></div></div>
      </section>
      <section className="panel"><div className="panel-header"><div><span className="panel-kicker">Connection details</span><h2>Wokwi device</h2></div><Radio size={19}/></div><div className="device-summary"><div><div className="device-icon"><Wifi/></div><div><strong>Raspberry Pi Pico W</strong><span>NODE_001 · Wokwi simulator</span></div><StatusBadge value={connected ? 'online' : 'offline'}/></div></div><p className="connection-help">{latest ? `Last packet: ${formatDate(latest.timestamp, true)} (${timeAgo(latest.timestamp)}).` : 'No telemetry has arrived yet.'}</p><p className="connection-help">The dashboard refreshes every 2 seconds. Wokwi sends a new packet every 5 seconds.</p><div className="device-summary"><div><div className="device-icon"><BellRing/></div><div><strong>Recent packets</strong><span>{data.telemetry.length} readings loaded</span></div></div></div>
      </section>
    </div>
    <section className="panel"><div className="panel-header"><div><span className="panel-kicker">Latest data</span><h2>Recent Wokwi readings</h2></div><span className="connection-meta">Auto-refresh: 2 seconds</span></div>{data.telemetry.length ? <div className="table-scroll"><table><thead><tr><th>Received</th><th>Mode</th><th>Vibration</th><th>Health score</th><th>Condition</th><th>Source</th></tr></thead><tbody>{data.telemetry.slice(0, 10).map(row => <tr key={row.id}><td>{timeAgo(row.timestamp)}</td><td>{row.mode || '—'}</td><td>{row.vibration ?? '—'}</td><td>{row.healthScore ?? (row.anomalyScore !== undefined ? Math.round(row.anomalyScore * 100) : '—')}</td><td><StatusBadge value={row.condition || 'unknown'}/></td><td>{row.source || 'Wokwi'}</td></tr>)}</tbody></table></div> : <div className="empty-state"><strong>{loading ? 'Connecting to Django…' : 'No Wokwi readings yet'}</strong><p>Run the simulator and confirm the API URL in wokwi/main.py points to your active public tunnel.</p></div>}</section>
  </>
}
