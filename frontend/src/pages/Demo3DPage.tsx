import { useCallback, useEffect, useState } from 'react'
import { Activity, RefreshCw, Volume2, Wifi } from 'lucide-react'
import { api } from '../api/client'
import type { Telemetry } from '../api/types'
import { Badge, PageHeader, StatusBadge } from '../components/ui'
import { timeAgo } from '../utils/format'

export function Demo3DPage() {
  const [latest, setLatest] = useState<Telemetry | undefined>()
  const [error, setError] = useState('')
  const refresh = useCallback(async () => { try { const rows = await api.telemetry({ limit: 1 }); setLatest(rows[0]); setError('') } catch (e) { setError(e instanceof Error ? e.message : 'Cannot connect to Django') } }, [])
  useEffect(() => { void refresh(); const timer = window.setInterval(() => void refresh(), 2000); return () => window.clearInterval(timer) }, [refresh])
  const score = latest?.healthScore ?? Math.round((latest?.anomalyScore ?? 0) * 100)
  const status = latest?.condition ?? (score >= 75 ? 'CRITICAL' : score >= 40 ? 'WARNING' : 'NORMAL')
  const connected = !!latest && Date.now() - new Date(latest.timestamp).getTime() < 20000
  const vibration = latest?.vibration ?? 0
  return <>
    <PageHeader eyebrow="Live digital twin" title="3D Road Condition Model" description="This virtual road changes its condition from the actual sensor packet received from your Wokwi Raspberry Pi Pico W." actions={<button className="button button-secondary" onClick={() => void refresh()}><RefreshCw size={16}/> Refresh</button>} />
    <div className={`connection-banner ${connected ? 'is-connected' : 'is-disconnected'}`}><span className="connection-dot"/><div><strong>{connected ? 'Showing live Wokwi data' : 'Waiting for Wokwi telemetry'}</strong><p>{latest ? `Last update ${timeAgo(latest.timestamp)} · ${latest.mode || 'AUTO'} mode` : 'Start Wokwi and verify the active tunnel URL in wokwi/main.py.'}</p></div></div>
    {error && <div className="notice notice-warning">{error}</div>}
    <div className="demo-intro"><div><span className="demo-pulse"/> LIVE DIGITAL TWIN · NOT A SECOND SIMULATOR</div><p>Use the potentiometer and AUTO/MANUAL button in Wokwi. The same readings update this model automatically; this page does not generate fake sensor values.</p></div>
    <div className="demo-layout"><section className="panel demo-scene-panel"><div className="panel-header"><div><span className="panel-kicker">Virtual 3D road</span><h2>Road surface and Pico W sensor node</h2></div><Badge tone={connected ? 'teal' : 'orange'}>{connected ? 'Live' : 'Offline'}</Badge></div>
      <div className={`road-scene ${status.toLowerCase()}`}><div className="scene-sky"><span className="scene-cloud cloud-one"/><span className="scene-cloud cloud-two"/><span className="scene-horizon"/></div><div className="scene-road"><div className="road-edge"/><div className="road-lane lane-one"/><div className="road-lane lane-two"/><div className="road-crack"/><div className="road-pothole"><i/></div><div className="scene-car"><div className="car-top"/><div className="car-body"/><i className="wheel wheel-a"/><i className="wheel wheel-b"/></div><div className="sensor-post"><div className="sensor-board"><b>PICO W</b><span>〰</span></div><div className="sensor-stem"/><div className="sensor-base"/><div className="sensor-wave wave-a"/><div className="sensor-wave wave-b"/></div><div className="sensor-label">Vibration sensor</div><div className="road-label">ROAD SURFACE</div></div><div className="scene-caption">RoadSense · Raspberry Pi Pico W · Wokwi simulation</div></div>
      <div className="scene-legend"><span><i className="legend-normal"/> Normal road</span><span><i className="legend-damage"/> Damage zone</span><span><i className="legend-sensor"/> Pico W sensor</span></div>
    </section>
    <aside className="demo-controls"><section className="panel"><div className="panel-header"><div><span className="panel-kicker">Live sensor values</span><h2>Wokwi output</h2></div><StatusBadge value={status}/></div><div className="demo-metrics"><div><span>Severity score</span><strong>{latest ? score : '—'}<small>/100</small></strong></div><div><span>Vibration</span><strong>{latest ? vibration : '—'}<small>%</small></strong></div><div><span>Temperature</span><strong>{latest?.temperature ?? '—'}<small>°C</small></strong></div><div><span>Current</span><strong>{latest?.current ?? '—'}<small>A</small></strong></div></div><div className="demo-output"><div><span className={`led led-${status.toLowerCase()}`}/><span>LED indicator</span><b>{status === 'NORMAL' ? 'Green' : status === 'WARNING' ? 'Yellow' : status === 'CRITICAL' ? 'Red' : '—'}</b></div><div><Volume2 size={16}/><span>Buzzer</span><b>{status === 'CRITICAL' ? 'ON' : latest ? 'OFF' : '—'}</b></div><div><Activity size={16}/><span>Mode</span><b>{latest?.mode ?? '—'}</b></div><div><Wifi size={16}/><span>Node</span><b>{String(latest?.deviceId ?? 'NODE_001')}</b></div></div><p className="formula-note">Values above are read from Django telemetry posted by Wokwi. Change the potentiometer or press the mode button in the Wokwi circuit to see updates here.</p></section></aside></div>
  </>
}
