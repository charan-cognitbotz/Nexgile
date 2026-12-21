import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import {
  Activity,
  AlertTriangle,
  Boxes,
  ClipboardList,
  FolderKanban,
  Layers,
  Plus,
  ShoppingCart,
  Truck,
  Wrench,
} from 'lucide-react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  LineChart,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'

const PIE_COLORS = ['#1e3a8a', '#2563eb', '#d97706', '#059669']

export default function DashboardPage() {
  const { user } = useAuth()
  const navigate = useNavigate()
  const [data, setData] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')

  useEffect(() => {
    api
      .get('/dashboard/overview')
      .then((res) => setData(res.data))
      .catch((err) => setError(err.response?.data?.detail || 'Failed to load dashboard.'))
      .finally(() => setLoading(false))
  }, [])

  if (loading) {
    return <div className="p-8 text-sm text-slate-500">Loading FactoryIQ dashboard...</div>
  }
  if (error) {
    return <div className="p-6 rounded-xl bg-rose-50 text-rose-700 text-sm">{error}</div>
  }

  const { kpis, charts, tables, quick_actions, persona, role_summary } = data

  return (
    <div className="space-y-6">
      {/* Header & Role Persona Banner */}
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white capitalize">
            {persona.replace('_', ' ')} Dashboard
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-0.5">
            Welcome back, {user?.full_name} ({user?.role_name})
          </p>
        </div>
        {kpis.includes_sample_data && (
          <StatusBadge status="sample" label="Includes Sample Operational Data" />
        )}
      </div>

      {/* Role-Specific Highlights */}
      {persona === 'quality' && role_summary && (
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Open NCRs</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.ncr_open}</div>
          </div>
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Open CAPAs</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.capa_open}</div>
          </div>
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Scheduled Audits</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.audits_scheduled}</div>
          </div>
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Expiring Certs</div>
            <div className="text-xl font-bold text-amber-600">{role_summary.certs_expiring}</div>
          </div>
        </div>
      )}

      {persona === 'service' && role_summary && (
        <div className="grid grid-cols-3 gap-3">
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Open Repairs</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.open_repairs}</div>
          </div>
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Pending Warranty Claims</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.pending_warranty}</div>
          </div>
          <div className="p-4 rounded-xl bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700">
            <div className="text-xs text-slate-500">Spare Parts Tracked</div>
            <div className="text-xl font-bold text-navy-900 dark:text-white">{role_summary.spare_parts_count}</div>
          </div>
        </div>
      )}

      {/* Quick Actions */}
      {quick_actions.length > 0 && (
        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 mr-1">
            Quick Actions:
          </span>
          {quick_actions.map((act) => (
            <button
              key={act.key}
              type="button"
              onClick={() => navigate(act.route)}
              className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-navy-900 hover:bg-navy-800 dark:bg-blue-600 dark:hover:bg-blue-500 text-white text-xs font-medium shadow-sm"
            >
              <Plus className="w-3.5 h-3.5" />
              {act.label}
            </button>
          ))}
        </div>
      )}

      {/* 8 KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <KpiCard title="Total Programs" value={kpis.total_programs} icon={Layers} subtitle="Active customer portfolios" />
        <KpiCard title="Active Projects" value={kpis.active_projects} icon={FolderKanban} subtitle="NPI & production launches" />
        <KpiCard title="Production Orders" value={kpis.production_orders} icon={ClipboardList} subtitle="Scheduled & in progress" />
        <KpiCard
          title="Production Yield"
          value={kpis.production_yield !== null ? `${kpis.production_yield}%` : null}
          icon={Activity}
          accent="emerald"
          subtitle={kpis.includes_sample_data ? 'Sample run baseline' : 'First-pass yield'}
        />
        <KpiCard title="Open Quality Issues" value={kpis.open_quality_issues} icon={AlertTriangle} accent="rose" subtitle="Requires engineering review" />
        <KpiCard title="Pending Purchase Orders" value={kpis.pending_purchase_orders} icon={ShoppingCart} accent="amber" subtitle="Awaiting supplier delivery" />
        <KpiCard title="Active Shipments" value={kpis.active_shipments} icon={Truck} subtitle="In transit & customs" />
        <KpiCard title="Open Service Requests" value={kpis.open_service_requests} icon={Wrench} subtitle="Active RMAs & diagnostics" />
      </div>

      {/* 6 Charts */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {charts.production_trends.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-navy-900 dark:text-white">
                Production Output Trends (Sample)
              </h3>
              <StatusBadge status="sample" label="Sample" />
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={charts.production_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Area type="monotone" dataKey="actual" stroke="#1e3a8a" fill="#bfdbfe" name="Actual Qty" />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {charts.production_trends.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <div className="flex items-center justify-between mb-4">
              <h3 className="text-sm font-semibold text-navy-900 dark:text-white">
                Production vs Planned Output (Sample)
              </h3>
              <StatusBadge status="sample" label="Sample" />
            </div>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.production_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="planned" fill="#94a3b8" name="Planned" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="actual" fill="#1e3a8a" name="Actual" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {charts.quality_defect_trends.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">
              Quality Defect Trends
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={charts.quality_defect_trends}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="period" tick={{ fontSize: 11 }} />
                  <YAxis tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Line type="monotone" dataKey="defects" stroke="#dc2626" strokeWidth={2} name="Defects" />
                  <Line type="monotone" dataKey="resolved" stroke="#059669" strokeWidth={2} name="Resolved" />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {charts.project_status_distribution.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">
              Project Status Distribution
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={charts.project_status_distribution}
                    dataKey="value"
                    nameKey="name"
                    cx="50%"
                    cy="50%"
                    outerRadius={85}
                    label
                  >
                    {charts.project_status_distribution.map((_, idx) => (
                      <Cell key={idx} fill={PIE_COLORS[idx % PIE_COLORS.length]} />
                    ))}
                  </Pie>
                  <Tooltip />
                  <Legend />
                </PieChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {charts.delivery_performance.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">
              Supplier Delivery Performance (%)
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.delivery_performance}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="supplier" tick={{ fontSize: 11 }} />
                  <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Legend />
                  <Bar dataKey="on_time_pct" fill="#2563eb" name="On-Time %" radius={[4, 4, 0, 0]} />
                  <Bar dataKey="quality_pct" fill="#10b981" name="Quality %" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}

        {charts.supply_chain_status.length > 0 && (
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
            <h3 className="text-sm font-semibold text-navy-900 dark:text-white mb-4">
              Supply Chain PO Status
            </h3>
            <div className="h-64">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={charts.supply_chain_status}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis dataKey="status" tick={{ fontSize: 11 }} />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                  <Tooltip />
                  <Bar dataKey="count" fill="#1e3a8a" name="Purchase Orders" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>
        )}
      </div>

      {/* 6 Dashboard Tables */}
      <div className="grid grid-cols-1 xl:grid-cols-2 gap-6">
        <DataTable
          title="Recent Projects"
          data={tables.recent_projects}
          filterKey="status"
          columns={[
            { key: 'code', label: 'Code' },
            { key: 'name', label: 'Project Name' },
            { key: 'npi_stage', label: 'Stage' },
            { key: 'progress_pct', label: 'Progress', render: (r) => `${r.progress_pct}%` },
            { key: 'health_status', label: 'Health', render: (r) => <StatusBadge status={r.health_status} /> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />

        <DataTable
          title="Recent Production Activities"
          data={tables.recent_production}
          filterKey="status"
          columns={[
            { key: 'date', label: 'Date' },
            { key: 'shift', label: 'Shift' },
            { key: 'planned_qty', label: 'Planned' },
            { key: 'actual_qty', label: 'Actual' },
            { key: 'yield_pct', label: 'Yield', render: (r) => `${r.yield_pct}%` },
            { key: 'status', label: 'Source', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />

        <DataTable
          title="Open Quality Issues"
          data={tables.open_quality_issues}
          filterKey="severity"
          columns={[
            { key: 'code', label: 'Issue Code' },
            { key: 'title', label: 'Description' },
            { key: 'severity', label: 'Severity', render: (r) => <StatusBadge status={r.severity} /> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />

        <DataTable
          title="Pending Approvals"
          data={tables.pending_approvals}
          filterKey="category"
          columns={[
            { key: 'doc_number', label: 'Doc #' },
            { key: 'title', label: 'Title' },
            { key: 'category', label: 'Category' },
            { key: 'version', label: 'Rev', render: (r) => `v${r.version}` },
            { key: 'approval_status', label: 'Status', render: (r) => <StatusBadge status={r.approval_status} /> },
          ]}
        />

        <DataTable
          title="Recent Shipments"
          data={tables.recent_shipments}
          filterKey="status"
          columns={[
            { key: 'tracking_number', label: 'Tracking #' },
            { key: 'carrier', label: 'Carrier' },
            { key: 'origin', label: 'Origin' },
            { key: 'destination', label: 'Destination' },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />

        <DataTable
          title="Latest Notifications"
          data={tables.latest_notifications}
          filterKey="severity"
          columns={[
            { key: 'title', label: 'Title' },
            { key: 'category', label: 'Category', render: (r) => r.category.replace(/_/g, ' ') },
            { key: 'severity', label: 'Severity', render: (r) => <StatusBadge status={r.severity} /> },
          ]}
        />
      </div>
    </div>
  )
}
