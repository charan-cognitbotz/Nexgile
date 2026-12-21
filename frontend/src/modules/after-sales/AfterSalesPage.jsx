import { useEffect, useState } from 'react'
import { Plus, Wrench } from 'lucide-react'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function AfterSalesPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('after_sales:write')

  const [tab, setTab] = useState('rma')
  const [dash, setDash] = useState({})
  const [rmas, setRmas] = useState([])
  const [repairs, setRepairs] = useState([])
  const [claims, setClaims] = useState([])
  const [spares, setSpares] = useState([])
  const [eols, setEols] = useState([])
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [rmaModal, setRmaModal] = useState(false)
  const [rmaForm, setRmaForm] = useState({
    rma_number: '',
    customer_account_id: 1,
    part_number: '',
    serial_number: '',
    failure_reason: '',
    quantity: 1,
  })

  const loadAll = async () => {
    const [d, r, rep, wc, sp, eol] = await Promise.all([
      api.get('/after-sales/dashboard'),
      api.get('/after-sales/rmas'),
      api.get('/after-sales/repairs'),
      api.get('/after-sales/warranty-claims'),
      api.get('/after-sales/spare-parts'),
      api.get('/after-sales/eol-notices'),
    ])
    setDash(d.data)
    setRmas(r.data)
    setRepairs(rep.data)
    setClaims(wc.data)
    setSpares(sp.data)
    setEols(eol.data)
  }

  useEffect(() => {
    loadAll()
  }, [])

  const createRMA = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/after-sales/rmas', {
        ...rmaForm,
        customer_account_id: Number(rmaForm.customer_account_id),
        quantity: Number(rmaForm.quantity),
      })
      setRmaModal(false)
      setFeedback('RMA created successfully.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create RMA.')
    }
  }

  const updateRmaStatus = async (id, status) => {
    await api.patch(`/after-sales/rmas/${id}`, { status })
    loadAll()
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">After-Sales Service</h1>
          <p className="text-xs text-slate-500">RMA intake, repair tracking, warranty claims, spare parts &amp; EOL support</p>
        </div>
        {canWrite && (
          <button type="button" onClick={() => setRmaModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
            <Plus className="w-4 h-4" /> Create RMA
          </button>
        )}
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KpiCard title="Open RMAs" value={dash.open_rmas} icon={Wrench} accent="amber" />
        <KpiCard title="Pending Repairs" value={dash.pending_repairs} />
        <KpiCard title="Completed Repairs" value={dash.completed_repairs} accent="emerald" />
        <KpiCard title="Warranty Claims" value={dash.warranty_claims} />
        <KpiCard title="Spare Parts Avail." value={dash.spare_parts_available} />
        <KpiCard title="Avg TAT (Days)" value={dash.avg_turnaround_days} />
      </div>

      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-navy-800 pb-2">
        {[
          ['rma', 'RMA Management'],
          ['repairs', 'Repair Cases'],
          ['warranty', 'Warranty Claims'],
          ['spares', 'Spare Parts'],
          ['eol', 'EOL Support'],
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

      {tab === 'rma' && (
        <DataTable
          title="Return Merchandise Authorizations (RMA)"
          data={rmas}
          filterKey="status"
          columns={[
            { key: 'rma_number', label: 'RMA #' },
            { key: 'customer_name', label: 'Customer' },
            { key: 'part_number', label: 'Part #' },
            { key: 'serial_number', label: 'Serial #' },
            { key: 'quantity', label: 'Qty' },
            { key: 'failure_reason', label: 'Failure Reason' },
            {
              key: 'status',
              label: 'Status',
              render: (r) =>
                canWrite ? (
                  <select
                    value={r.status}
                    onChange={(e) => updateRmaStatus(r.id, e.target.value)}
                    className="text-xs px-2 py-1 rounded border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
                  >
                    {['requested', 'approved', 'received', 'diagnosing', 'repaired', 'closed'].map((s) => (
                      <option key={s} value={s}>{s}</option>
                    ))}
                  </select>
                ) : (
                  <StatusBadge status={r.status} />
                ),
            },
          ]}
        />
      )}

      {tab === 'repairs' && (
        <DataTable
          title="Repair Cases"
          data={repairs}
          filterKey="status"
          columns={[
            { key: 'case_number', label: 'Case #' },
            { key: 'diagnosis', label: 'Diagnosis' },
            { key: 'quotation_amount', label: 'Quote', render: (r) => `$${r.quotation_amount || 0}` },
            { key: 'customer_approved', label: 'Approval', render: (r) => <StatusBadge status={r.customer_approved} /> },
            { key: 'turnaround_days', label: 'TAT (Days)' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'warranty' && (
        <DataTable
          title="Warranty Claims"
          data={claims}
          filterKey="warranty_status"
          columns={[
            { key: 'claim_number', label: 'Claim #' },
            { key: 'part_number', label: 'Part #' },
            { key: 'claim_amount', label: 'Amount', render: (r) => `$${r.claim_amount}` },
            { key: 'submitted_date', label: 'Submitted' },
            { key: 'warranty_status', label: 'Status', render: (r) => <StatusBadge status={r.warranty_status} /> },
          ]}
        />
      )}

      {tab === 'spares' && (
        <DataTable
          title="Spare Parts Catalogue"
          data={spares}
          columns={[
            { key: 'part_number', label: 'Part #' },
            { key: 'name', label: 'Description' },
            { key: 'compatible_projects', label: 'Compatible Projects' },
            { key: 'stock_qty', label: 'Stock' },
            { key: 'lead_time_days', label: 'Lead Time (d)' },
            { key: 'unit_price', label: 'Price', render: (r) => `$${r.unit_price}` },
          ]}
        />
      )}

      {tab === 'eol' && (
        <DataTable
          title="End-of-Life (EOL) Notices"
          data={eols}
          columns={[
            { key: 'notice_number', label: 'Notice #' },
            { key: 'part_number', label: 'Part #' },
            { key: 'title', label: 'Title' },
            { key: 'last_time_buy_date', label: 'Last Time Buy' },
            { key: 'end_of_support_date', label: 'End of Support' },
            { key: 'replacement_part', label: 'Replacement' },
          ]}
        />
      )}

      <Modal open={rmaModal} onClose={() => setRmaModal(false)} title="Create RMA">
        <form onSubmit={createRMA} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input type="text" required placeholder="RMA-2026-XXX" value={rmaForm.rma_number} onChange={(e) => setRmaForm({ ...rmaForm, rma_number: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="text" required placeholder="Part Number" value={rmaForm.part_number} onChange={(e) => setRmaForm({ ...rmaForm, part_number: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <input type="text" placeholder="Serial Number" value={rmaForm.serial_number} onChange={(e) => setRmaForm({ ...rmaForm, serial_number: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="number" min="1" value={rmaForm.quantity} onChange={(e) => setRmaForm({ ...rmaForm, quantity: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <textarea required placeholder="Failure reason" value={rmaForm.failure_reason} onChange={(e) => setRmaForm({ ...rmaForm, failure_reason: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Submit RMA</button>
        </form>
      </Modal>
    </div>
  )
}
