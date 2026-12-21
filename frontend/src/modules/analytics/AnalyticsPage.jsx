import { useEffect, useState } from 'react'
import { AlertTriangle, BarChart3, Download, Plus } from 'lucide-react'
import api from '../../services/api'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'

export default function AnalyticsPage() {
  const [data, setData] = useState({ summary: {}, risk_indicators: [], programs: [] })
  const [reports, setReports] = useState([])
  const [programId, setProgramId] = useState('')
  const [reportName, setReportName] = useState('')
  const [feedback, setFeedback] = useState('')

  const loadAll = async () => {
    const [ex, rep] = await Promise.all([
      api.get('/analytics/executive', { params: { program_id: programId || undefined } }),
      api.get('/analytics/reports'),
    ])
    setData(ex.data)
    setReports(rep.data)
  }

  useEffect(() => {
    loadAll()
  }, [programId])

  const saveReport = async (e) => {
    e.preventDefault()
    if (!reportName.trim()) return
    await api.post('/analytics/reports', {
      name: reportName,
      report_type: 'executive',
      filters: programId ? { program_id: Number(programId) } : {},
      is_shared: true,
    })
    setReportName('')
    setFeedback('Report view saved.')
    loadAll()
  }

  const downloadExport = async (format) => {
    const res = await api.get(`/analytics/export?report_type=executive&format=${format}`, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', `factoryiq_executive.${format}`)
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  const { summary } = data

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Analytics &amp; Reporting</h1>
          <p className="text-xs text-slate-500">Executive KPIs, rule-based risk indicators, saved views &amp; PDF/CSV exports</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <select
            value={programId}
            onChange={(e) => setProgramId(e.target.value)}
            className="px-3 py-2 text-xs rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          >
            <option value="">All Programs</option>
            {data.programs.map((p) => (
              <option key={p.id} value={p.id}>{p.code} – {p.name}</option>
            ))}
          </select>
          <button type="button" onClick={() => downloadExport('csv')} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold">
            <Download className="w-3.5 h-3.5" /> Export CSV
          </button>
          <button type="button" onClick={() => downloadExport('pdf')} className="inline-flex items-center gap-1.5 px-3 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
            <Download className="w-3.5 h-3.5" /> Export PDF
          </button>
        </div>
      </div>

      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <KpiCard title="On-Time Delivery" value={`${summary.on_time_delivery_pct ?? 0}%`} icon={BarChart3} accent="emerald" />
        <KpiCard title="Production Yield" value={`${summary.production_yield_pct ?? 0}%`} />
        <KpiCard title="Avg OEE" value={`${summary.oee_pct ?? 0}%`} />
        <KpiCard title="Open NCR / CAPA / RMA" value={`${summary.open_ncrs ?? 0} / ${summary.open_capas ?? 0} / ${summary.open_rmas ?? 0}`} accent="amber" />
      </div>

      {/* Rule-Based Risk Indicators */}
      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="text-sm font-semibold text-navy-900 dark:text-white flex items-center gap-2">
            <AlertTriangle className="w-4 h-4 text-amber-500" />
            Rule-Based Operational Risk Indicators
          </h3>
          <span className="text-[11px] px-2 py-0.5 rounded bg-slate-100 dark:bg-navy-800 text-slate-600 dark:text-slate-300">
            Deterministic Rules (Non-ML)
          </span>
        </div>
        {data.risk_indicators.length === 0 ? (
          <p className="text-xs text-slate-500">No active risk thresholds triggered.</p>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
            {data.risk_indicators.map((r, idx) => (
              <div key={idx} className="p-3 rounded-lg border border-slate-200 dark:border-navy-700 flex items-center justify-between">
                <div>
                  <div className="text-xs font-bold text-navy-900 dark:text-white">{r.type}: {r.entity}</div>
                  <div className="text-[11px] text-slate-500">Rule: {r.rule}</div>
                </div>
                <StatusBadge status={r.severity} />
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Saved Reports */}
      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-4">
        <form onSubmit={saveReport} className="flex gap-2">
          <input
            type="text"
            value={reportName}
            onChange={(e) => setReportName(e.target.value)}
            placeholder="Save current view as report name..."
            className="flex-1 max-w-sm px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          />
          <button type="submit" className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
            <Plus className="w-4 h-4" /> Save View
          </button>
        </form>
        <DataTable
          title="Saved Reports & History"
          data={reports}
          columns={[
            { key: 'name', label: 'Report Name' },
            { key: 'report_type', label: 'Type' },
            { key: 'last_run_at', label: 'Last Run' },
            { key: 'is_shared', label: 'Shared', render: (r) => (r.is_shared ? 'Yes' : 'Private') },
          ]}
        />
      </div>
    </div>
  )
}
