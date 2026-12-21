import { useEffect, useState } from 'react'
import { Plus, ShieldCheck } from 'lucide-react'
import { CartesianGrid, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function QualityPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('quality:write')

  const [tab, setTab] = useState('ncr')
  const [dash, setDash] = useState({})
  const [issues, setIssues] = useState([])
  const [ncrs, setNcrs] = useState([])
  const [capas, setCapas] = useState([])
  const [certs, setCerts] = useState([])
  const [audits, setAudits] = useState([])
  const [calibrations, setCalibrations] = useState([])
  const [spc, setSpc] = useState({ stats: null, points: [] })
  const [projects, setProjects] = useState([])
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [ncrModal, setNcrModal] = useState(false)
  const [ncrForm, setNcrForm] = useState({ ncr_number: '', project_id: '', defect_type: '', disposition: 'rework', root_cause_summary: '' })

  const [capaModal, setCapaModal] = useState(false)
  const [capaForm, setCapaForm] = useState({ capa_number: '', project_id: '', title: '', methodology: '8d', corrective_action: '', preventive_action: '' })

  const loadAll = async () => {
    const [d, qi, n, c, ct, au, cal, sp] = await Promise.all([
      api.get('/quality/dashboard'),
      api.get('/quality/issues'),
      api.get('/quality/ncrs'),
      api.get('/quality/capas'),
      api.get('/quality/certifications'),
      api.get('/quality/audits'),
      api.get('/quality/calibrations'),
      api.get('/quality/spc'),
    ])
    setDash(d.data)
    setIssues(qi.data)
    setNcrs(n.data)
    setCapas(c.data)
    setCerts(ct.data)
    setAudits(au.data)
    setCalibrations(cal.data)
    setSpc(sp.data)
    api.get('/projects').then((p) => setProjects(p.data)).catch(() => {})
  }

  useEffect(() => {
    loadAll()
  }, [])

  const createNCR = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/quality/ncrs', { ...ncrForm, project_id: Number(ncrForm.project_id || projects[0]?.id || 1) })
      setNcrModal(false)
      setFeedback('NCR created.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create NCR.')
    }
  }

  const createCAPA = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/quality/capas', { ...capaForm, project_id: Number(capaForm.project_id || projects[0]?.id || 1) })
      setCapaModal(false)
      setFeedback('CAPA created.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create CAPA.')
    }
  }

  const updateNCRStatus = async (id, status) => {
    await api.patch(`/quality/ncrs/${id}`, { status })
    loadAll()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Quality &amp; Compliance</h1>
          <p className="text-xs text-slate-500">NCR, CAPA (5-Why / Fishbone / 8D), SPC (Cp/Cpk), Audits &amp; Certifications</p>
        </div>
        {canWrite && (
          <div className="flex gap-2">
            <button type="button" onClick={() => setNcrModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
              <Plus className="w-4 h-4" /> New NCR
            </button>
            <button type="button" onClick={() => setCapaModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold">
              <Plus className="w-4 h-4" /> New CAPA
            </button>
          </div>
        )}
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KpiCard title="Open Issues" value={dash.open_issues} icon={ShieldCheck} accent="rose" />
        <KpiCard title="Open NCRs" value={dash.open_ncrs} accent="amber" />
        <KpiCard title="Open CAPAs" value={dash.open_capas} />
        <KpiCard title="Closed Issues" value={dash.closed_issues} accent="emerald" />
        <KpiCard title="Pending Audits" value={dash.pending_audits} />
        <KpiCard title="Expiring Certs" value={dash.expiring_certs} accent="amber" />
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-navy-800 pb-2">
        {[
          ['ncr', 'NCR & Issues'],
          ['capa', 'CAPA (5-Why / 8D)'],
          ['spc', 'SPC & Cp/Cpk'],
          ['certs', 'Certifications'],
          ['audits', 'Audits & Calibration'],
        ].map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${
              tab === k ? 'bg-navy-900 text-white dark:bg-blue-600' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'ncr' && (
        <div className="space-y-6">
          <DataTable
            title="Non-Conformance Reports (NCR)"
            data={ncrs}
            filterKey="status"
            columns={[
              { key: 'ncr_number', label: 'NCR #' },
              { key: 'defect_type', label: 'Defect Category' },
              { key: 'disposition', label: 'Disposition' },
              { key: 'root_cause_summary', label: 'Root Cause' },
              {
                key: 'status',
                label: 'Status',
                render: (r) =>
                  canWrite ? (
                    <select
                      value={r.status}
                      onChange={(e) => updateNCRStatus(r.id, e.target.value)}
                      className="text-xs px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
                    >
                      {['open', 'under_investigation', 'containment', 'corrective_action', 'verification', 'closed'].map((s) => (
                        <option key={s} value={s}>{s.replace(/_/g, ' ')}</option>
                      ))}
                    </select>
                  ) : (
                    <StatusBadge status={r.status} />
                  ),
              },
            ]}
          />
          <DataTable
            title="Quality Issues"
            data={issues}
            filterKey="severity"
            columns={[
              { key: 'issue_code', label: 'Code' },
              { key: 'title', label: 'Description' },
              { key: 'severity', label: 'Severity', render: (r) => <StatusBadge status={r.severity} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {tab === 'capa' && (
        <DataTable
          title="CAPA Management"
          data={capas}
          filterKey="status"
          columns={[
            { key: 'capa_number', label: 'CAPA #' },
            { key: 'title', label: 'Title' },
            { key: 'methodology', label: 'Method', render: (r) => r.methodology.toUpperCase() },
            { key: 'due_date', label: 'Due Date' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'spc' && (
        <div className="space-y-4">
          {spc.stats && (
            <div className="grid grid-cols-2 md:grid-cols-6 gap-3">
              <KpiCard title="Mean" value={spc.stats.mean} />
              <KpiCard title="Std Dev" value={spc.stats.std_dev} />
              <KpiCard title="USL / LSL" value={`${spc.stats.usl} / ${spc.stats.lsl}`} />
              <KpiCard title="Cp" value={spc.stats.cp ?? '—'} accent="emerald" />
              <KpiCard title="Cpk" value={spc.stats.cpk ?? '—'} accent="emerald" />
              <KpiCard title="Out of Control" value={spc.stats.out_of_control_count} accent={spc.stats.out_of_control_count > 0 ? 'rose' : 'emerald'} />
            </div>
          )}
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">
              SPC Control Chart: {spc.stats?.parameter_name || 'Process Parameter'}
            </h3>
            <div className="h-72">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={spc.points}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="id" tick={{ fontSize: 11 }} />
                  <YAxis domain={['auto', 'auto']} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  {spc.stats && <ReferenceLine y={spc.stats.usl} stroke="#dc2626" strokeDasharray="4 4" label="USL" />}
                  {spc.stats && <ReferenceLine y={spc.stats.lsl} stroke="#dc2626" strokeDasharray="4 4" label="LSL" />}
                  {spc.stats && <ReferenceLine y={spc.stats.mean} stroke="#059669" label="Mean" />}
                  <Line type="monotone" dataKey="value" stroke="#1e3a8a" strokeWidth={2} dot={{ r: 4 }} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}

      {tab === 'certs' && (
        <DataTable
          title="Certifications & Expiry Tracking"
          data={certs}
          filterKey="status"
          columns={[
            { key: 'cert_number', label: 'Cert #' },
            { key: 'name', label: 'Certification' },
            { key: 'standard', label: 'Standard' },
            { key: 'site_name', label: 'Site' },
            { key: 'expiry_date', label: 'Expiry Date' },
            { key: 'days_until_expiry', label: 'Days Left' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status === 'expiring_soon' ? 'amber' : r.status === 'expired' ? 'red' : 'green'} label={r.status.replace(/_/g, ' ')} /> },
          ]}
        />
      )}

      {tab === 'audits' && (
        <div className="space-y-6">
          <DataTable
            title="Quality Audits"
            data={audits}
            filterKey="status"
            columns={[
              { key: 'audit_code', label: 'Code' },
              { key: 'title', label: 'Audit Title' },
              { key: 'audit_type', label: 'Type' },
              { key: 'site_name', label: 'Site' },
              { key: 'auditor_name', label: 'Auditor' },
              { key: 'scheduled_date', label: 'Scheduled' },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
          <DataTable
            title="Calibration & Gage R&R Records"
            data={calibrations}
            columns={[
              { key: 'equipment_code', label: 'Equip Code' },
              { key: 'equipment_name', label: 'Equipment' },
              { key: 'site_name', label: 'Site' },
              { key: 'last_calibrated', label: 'Last Calibrated' },
              { key: 'next_due', label: 'Next Due' },
              { key: 'gage_rr_pct', label: 'Gage R&R %', render: (r) => (r.gage_rr_pct ? `${r.gage_rr_pct}%` : '—') },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      <Modal open={ncrModal} onClose={() => setNcrModal(false)} title="Create NCR">
        <form onSubmit={createNCR} className="space-y-3">
          <input type="text" required placeholder="NCR-2026-XXX" value={ncrForm.ncr_number} onChange={(e) => setNcrForm({ ...ncrForm, ncr_number: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <input type="text" required placeholder="Defect Type" value={ncrForm.defect_type} onChange={(e) => setNcrForm({ ...ncrForm, defect_type: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <textarea placeholder="Root cause summary" value={ncrForm.root_cause_summary} onChange={(e) => setNcrForm({ ...ncrForm, root_cause_summary: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Create NCR</button>
        </form>
      </Modal>

      <Modal open={capaModal} onClose={() => setCapaModal(false)} title="Create CAPA">
        <form onSubmit={createCAPA} className="space-y-3">
          <input type="text" required placeholder="CAPA-2026-XXX" value={capaForm.capa_number} onChange={(e) => setCapaForm({ ...capaForm, capa_number: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <input type="text" required placeholder="Title" value={capaForm.title} onChange={(e) => setCapaForm({ ...capaForm, title: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <select value={capaForm.methodology} onChange={(e) => setCapaForm({ ...capaForm, methodology: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
            <option value="8d">8D Report</option>
            <option value="5_why">5-Why</option>
            <option value="fishbone">Fishbone Diagram</option>
          </select>
          <textarea placeholder="Corrective Action" value={capaForm.corrective_action} onChange={(e) => setCapaForm({ ...capaForm, corrective_action: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Create CAPA</button>
        </form>
      </Modal>
    </div>
  )
}
