import { useEffect, useState } from 'react'
import { Activity, Download, Plus } from 'lucide-react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function ProductionPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('production:write')

  const [dashboard, setDashboard] = useState({ kpis: {}, shift_performance: [] })
  const [lines, setLines] = useState([])
  const [records, setRecords] = useState([])
  const [inspections, setInspections] = useState({ items: [], pareto: [] })
  const [capacity, setCapacity] = useState([])
  const [workOrders, setWorkOrders] = useState([])
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [recModal, setRecModal] = useState(false)
  const [recForm, setRecForm] = useState({
    work_order_id: '',
    production_line_id: '',
    record_date: new Date().toISOString().slice(0, 10),
    shift: 'A',
    planned_qty: 100,
    actual_qty: 95,
    wip_qty: 10,
    good_qty: 93,
    rework_qty: 2,
    scrap_qty: 0,
  })

  const loadAll = async () => {
    setError('')
    try {
      const [d, l, r, ins, cap] = await Promise.all([
        api.get('/production/dashboard'),
        api.get('/production/lines'),
        api.get('/production/records'),
        api.get('/production/inspections'),
        api.get('/production/capacity'),
      ])
      setDashboard(d.data)
      setLines(l.data)
      setRecords(r.data)
      setInspections(ins.data)
      setCapacity(cap.data)
      api.get('/projects/work-orders/list').then((wo) => setWorkOrders(wo.data)).catch(() => {})
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load production data.')
    }
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleRecordSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/production/records', {
        ...recForm,
        work_order_id: Number(recForm.work_order_id || workOrders[0]?.id || 1),
        production_line_id: Number(recForm.production_line_id || lines[0]?.id || 1),
        planned_qty: Number(recForm.planned_qty),
        actual_qty: Number(recForm.actual_qty),
        wip_qty: Number(recForm.wip_qty),
        good_qty: Number(recForm.good_qty),
        rework_qty: Number(recForm.rework_qty),
        scrap_qty: Number(recForm.scrap_qty),
      })
      setRecModal(false)
      setFeedback('Production record saved.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to save production record.')
    }
  }

  const updateLineStatus = async (lineId, status) => {
    await api.patch(`/production/lines/${lineId}`, { status })
    loadAll()
  }

  const exportCsv = async () => {
    const res = await api.get('/production/export?format=csv', { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', 'production_report.csv')
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  const { kpis } = dashboard

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Production Visibility</h1>
          <p className="text-xs text-slate-500">Shop-floor lines, WIP, yield, shift output, inline inspections &amp; capacity</p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={exportCsv} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold">
            <Download className="w-4 h-4" /> Export CSV
          </button>
          {canWrite && (
            <button type="button" onClick={() => setRecModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
              <Plus className="w-4 h-4" /> Log Production Run
            </button>
          )}
        </div>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
        <KpiCard title="Total Orders" value={kpis.total_orders} icon={Activity} />
        <KpiCard title="Actual / Planned" value={`${kpis.actual_output ?? 0} / ${kpis.planned_output ?? 0}`} />
        <KpiCard title="Avg Yield" value={`${kpis.avg_yield ?? 0}%`} accent="emerald" />
        <KpiCard title="Current WIP / Rework" value={`${kpis.current_wip ?? 0} / ${kpis.total_rework ?? 0}`} accent="amber" />
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">Shift-Wise Output</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={dashboard.shift_performance}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="shift" tick={{ fontSize: 11 }} />
                <YAxis tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="planned" fill="#94a3b8" name="Planned" />
                <Bar dataKey="actual" fill="#1e3a8a" name="Actual" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
          <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">Inline Inspection Defect Pareto</h3>
          <div className="h-60">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={inspections.pareto}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 11 }} />
                <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Bar dataKey="defects" fill="#dc2626" name="Defect Count" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>

      <DataTable
        title="Production Lines & Capacity"
        data={capacity}
        columns={[
          { key: 'code', label: 'Line Code' },
          { key: 'name', label: 'Line Name' },
          { key: 'site_name', label: 'Site' },
          { key: 'daily_capacity', label: 'Daily Cap' },
          { key: 'utilization_pct', label: 'Utilization', render: (r) => `${r.utilization_pct}%` },
          { key: 'available_capacity', label: 'Available' },
          {
            key: 'status',
            label: 'Status',
            render: (r) =>
              canWrite ? (
                <select
                  value={r.status}
                  onChange={(e) => updateLineStatus(r.line_id, e.target.value)}
                  className="text-xs px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
                >
                  {['operational', 'running', 'idle', 'maintenance', 'stopped'].map((s) => (
                    <option key={s} value={s}>{s}</option>
                  ))}
                </select>
              ) : (
                <StatusBadge status={r.status} />
              ),
          },
        ]}
      />

      <DataTable
        title="Production Records"
        data={records}
        columns={[
          { key: 'wo_number', label: 'Work Order' },
          { key: 'line_name', label: 'Line' },
          { key: 'record_date', label: 'Date' },
          { key: 'shift', label: 'Shift' },
          { key: 'planned_qty', label: 'Planned' },
          { key: 'actual_qty', label: 'Actual' },
          { key: 'good_qty', label: 'Good' },
          { key: 'yield_pct', label: 'Yield %', render: (r) => `${r.yield_pct}%` },
          { key: 'is_sample_data', label: 'Source', render: (r) => <StatusBadge status={r.is_sample_data ? 'sample' : 'active'} label={r.is_sample_data ? 'Sample' : 'Recorded'} /> },
        ]}
      />

      <Modal open={recModal} onClose={() => setRecModal(false)} title="Log Production Run">
        <form onSubmit={handleRecordSubmit} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <select value={recForm.work_order_id} onChange={(e) => setRecForm({ ...recForm, work_order_id: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {workOrders.map((w) => <option key={w.id} value={w.id}>{w.wo_number}</option>)}
            </select>
            <select value={recForm.production_line_id} onChange={(e) => setRecForm({ ...recForm, production_line_id: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {lines.map((l) => <option key={l.id} value={l.id}>{l.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-3 gap-3">
            <input type="number" placeholder="Planned" value={recForm.planned_qty} onChange={(e) => setRecForm({ ...recForm, planned_qty: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="number" placeholder="Actual" value={recForm.actual_qty} onChange={(e) => setRecForm({ ...recForm, actual_qty: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="number" placeholder="Good" value={recForm.good_qty} onChange={(e) => setRecForm({ ...recForm, good_qty: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="flex justify-end pt-2">
            <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Save Record</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
