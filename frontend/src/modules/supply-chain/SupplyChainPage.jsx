import { useEffect, useState } from 'react'
import { Plus, Truck } from 'lucide-react'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function SupplyChainPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('supply_chain:write')

  const [tab, setTab] = useState('pos')
  const [pos, setPos] = useState([])
  const [suppliers, setSuppliers] = useState([])
  const [inventory, setInventory] = useState([])
  const [shipments, setShipments] = useState([])
  const [forecasts, setForecasts] = useState([])
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [poModal, setPoModal] = useState(false)
  const [poForm, setPoForm] = useState({ po_number: '', supplier_id: '', order_date: new Date().toISOString().slice(0, 10), total_amount: 10000, ordered_qty: 100 })

  const [adjModal, setAdjModal] = useState({ open: false, item: null })
  const [adjForm, setAdjForm] = useState({ movement_type: 'receipt', quantity: 50, reference: '' })

  const loadAll = async () => {
    const [p, s, i, sh, f] = await Promise.all([
      api.get('/supply-chain/purchase-orders'),
      api.get('/supply-chain/suppliers'),
      api.get('/supply-chain/inventory'),
      api.get('/supply-chain/shipments'),
      api.get('/supply-chain/forecasts'),
    ])
    setPos(p.data)
    setSuppliers(s.data)
    setInventory(i.data)
    setShipments(sh.data)
    setForecasts(f.data)
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleCreatePO = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/supply-chain/purchase-orders', {
        ...poForm,
        supplier_id: Number(poForm.supplier_id || suppliers[0]?.id || 1),
        total_amount: Number(poForm.total_amount),
        ordered_qty: Number(poForm.ordered_qty),
      })
      setPoModal(false)
      setFeedback('Purchase order created.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create PO.')
    }
  }

  const handleAdjustStock = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post(`/supply-chain/inventory/${adjModal.item.id}/adjust`, {
        ...adjForm,
        quantity: Number(adjForm.quantity),
      })
      setAdjModal({ open: false, item: null })
      setFeedback('Stock movement recorded.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to adjust stock.')
    }
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Supply Chain &amp; Materials</h1>
          <p className="text-xs text-slate-500">Purchase orders, supplier scorecards, inventory, shipments &amp; forecasts</p>
        </div>
        {canWrite && (
          <button type="button" onClick={() => setPoModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
            <Plus className="w-4 h-4" /> Create PO
          </button>
        )}
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-navy-800 pb-2">
        {[
          ['pos', 'Purchase Orders'],
          ['suppliers', 'Suppliers & Scorecards'],
          ['inventory', 'Inventory & Stock'],
          ['shipments', 'Logistics & Shipments'],
          ['forecasts', 'Forecasts'],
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

      {tab === 'pos' && (
        <DataTable
          title="Purchase Orders"
          data={pos}
          filterKey="status"
          columns={[
            { key: 'po_number', label: 'PO #' },
            { key: 'supplier_name', label: 'Supplier' },
            { key: 'order_date', label: 'Order Date' },
            { key: 'ordered_qty', label: 'Ordered' },
            { key: 'received_qty', label: 'Received' },
            { key: 'total_amount', label: 'Value', render: (r) => `$${Number(r.total_amount).toLocaleString()}` },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'suppliers' && (
        <DataTable
          title="Supplier Scorecards"
          data={suppliers}
          filterKey="risk_level"
          columns={[
            { key: 'code', label: 'Code' },
            { key: 'name', label: 'Supplier' },
            { key: 'category', label: 'Category' },
            { key: 'country', label: 'Location' },
            { key: 'on_time_delivery_pct', label: 'OTD %', render: (r) => `${r.on_time_delivery_pct}%` },
            { key: 'quality_rating_pct', label: 'Quality %', render: (r) => `${r.quality_rating_pct}%` },
            { key: 'risk_level', label: 'Risk', render: (r) => <StatusBadge status={r.risk_level} /> },
          ]}
        />
      )}

      {tab === 'inventory' && (
        <DataTable
          title="Inventory & Warehouse Stock"
          data={inventory}
          columns={[
            { key: 'part_number', label: 'Part #' },
            { key: 'part_name', label: 'Description' },
            { key: 'site_name', label: 'Site' },
            { key: 'warehouse', label: 'WH / Bin', render: (r) => `${r.warehouse} / ${r.bin_location}` },
            { key: 'available_qty', label: 'Available' },
            { key: 'allocated_qty', label: 'Allocated' },
            { key: 'low_stock', label: 'Alert', render: (r) => <StatusBadge status={r.low_stock ? 'red' : 'green'} label={r.low_stock ? 'Low Stock' : 'Healthy'} /> },
            {
              key: 'actions',
              label: 'Adjust',
              sortable: false,
              render: (r) =>
                canWrite ? (
                  <button type="button" onClick={() => setAdjModal({ open: true, item: r })} className="text-xs font-semibold text-blue-600 hover:underline">
                    Adjust Stock
                  </button>
                ) : '—',
            },
          ]}
        />
      )}

      {tab === 'shipments' && (
        <DataTable
          title="Logistics & Shipments"
          data={shipments}
          filterKey="status"
          columns={[
            { key: 'tracking_number', label: 'Tracking #' },
            { key: 'carrier', label: 'Carrier' },
            { key: 'origin', label: 'Origin' },
            { key: 'destination', label: 'Destination' },
            { key: 'eta_date', label: 'ETA' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'forecasts' && (
        <DataTable
          title="Forecast Collaboration"
          data={forecasts}
          columns={[
            { key: 'part_number', label: 'Part #' },
            { key: 'period_month', label: 'Period' },
            { key: 'customer_forecast_qty', label: 'Customer Forecast' },
            { key: 'committed_qty', label: 'Committed' },
            { key: 'actual_qty', label: 'Actual' },
            { key: 'deviation_pct', label: 'Deviation %', render: (r) => `${r.deviation_pct}%` },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      <Modal open={poModal} onClose={() => setPoModal(false)} title="Create Purchase Order">
        <form onSubmit={handleCreatePO} className="space-y-3">
          <input type="text" required placeholder="PO-2026-XXX" value={poForm.po_number} onChange={(e) => setPoForm({ ...poForm, po_number: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <select value={poForm.supplier_id} onChange={(e) => setPoForm({ ...poForm, supplier_id: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
            {suppliers.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
          </select>
          <div className="grid grid-cols-2 gap-3">
            <input type="number" placeholder="Total Amount ($)" value={poForm.total_amount} onChange={(e) => setPoForm({ ...poForm, total_amount: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="number" placeholder="Ordered Qty" value={poForm.ordered_qty} onChange={(e) => setPoForm({ ...poForm, ordered_qty: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Issue PO</button>
        </form>
      </Modal>

      <Modal open={adjModal.open} onClose={() => setAdjModal({ open: false, item: null })} title={`Adjust Stock: ${adjModal.item?.part_number || ''}`}>
        <form onSubmit={handleAdjustStock} className="space-y-3">
          <select value={adjForm.movement_type} onChange={(e) => setAdjForm({ ...adjForm, movement_type: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
            <option value="receipt">Receipt (+)</option>
            <option value="allocation">Allocate</option>
            <option value="issue">Issue (-)</option>
            <option value="adjustment">Set Exact Qty</option>
          </select>
          <input type="number" required value={adjForm.quantity} onChange={(e) => setAdjForm({ ...adjForm, quantity: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <input type="text" placeholder="Reference (e.g. PO-2026-501)" value={adjForm.reference} onChange={(e) => setAdjForm({ ...adjForm, reference: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Apply Movement</button>
        </form>
      </Modal>
    </div>
  )
}
