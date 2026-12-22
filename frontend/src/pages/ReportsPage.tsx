import { useState } from 'react'
import { Download, FileSpreadsheet, FileText } from 'lucide-react'
import { api } from '../api/client'
import { Badge, PageHeader } from '../components/ui'

const reports = [
  { id: 'summary', name: 'Current platform summary', format: 'PDF', description: 'Server-generated snapshot of current database totals, model provenance, and open alerts.' },
  { id: 'telemetry', name: 'Latest telemetry records', format: 'CSV', description: 'Server-generated export of up to 10,000 latest stored telemetry observations.' },
] as const

export function ReportsPage() {
  const [downloading, setDownloading] = useState<string>(); const [error, setError] = useState<string>()
  const download = async (id: typeof reports[number]['id']) => { setDownloading(id); setError(undefined); try { if (id === 'summary') await api.downloadSummaryReport(); else await api.downloadTelemetryReport() } catch (reason) { setError(reason instanceof Error ? reason.message : 'Download failed.') } finally { setDownloading(undefined) } }
  return <><PageHeader eyebrow="Evidence and exports" title="Reports" description="Download the two reports generated on demand by the server from current stored records. The backend does not keep a report archive." />{error && <div className="form-error">{error}</div>}<section className="panel"><div className="panel-header"><div><span className="panel-kicker">On-demand files</span><h2>Available server reports</h2></div><Badge tone="blue">2 report types</Badge></div><div className="report-grid">{reports.map((report) => <article key={report.id}><div className={`report-icon format-${report.format.toLowerCase()}`}>{report.format === 'CSV' ? <FileSpreadsheet /> : <FileText />}</div><div className="report-copy"><div><strong>{report.name}</strong></div><span>{report.format}</span><small>{report.description}</small></div><Badge tone="teal">Generated on download</Badge><button className="button button-secondary" disabled={downloading === report.id} onClick={() => download(report.id)}><Download size={16} /> {downloading === report.id ? 'Downloading…' : `Download ${report.format}`}</button></article>)}</div></section></>
}
