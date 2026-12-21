import { useEffect, useState } from 'react'
import { Archive, Calendar, CheckCircle2, ClipboardList, FolderKanban, Layers, Plus } from 'lucide-react'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import KpiCard from '../../components/ui/KpiCard'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function ProjectsPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('projects:write')

  const [tab, setTab] = useState('projects')
  const [portfolio, setPortfolio] = useState({})
  const [projects, setProjects] = useState([])
  const [programs, setPrograms] = useState([])
  const [workOrders, setWorkOrders] = useState([])
  const [boms, setBoms] = useState([])
  const [ecos, setEcos] = useState([])
  const [options, setOptions] = useState({ programs: [], sites: [], customers: [], users: [], lines: [] })

  const [selectedProject, setSelectedProject] = useState(null)
  const [milestones, setMilestones] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [projModal, setProjModal] = useState(false)
  const [projForm, setProjForm] = useState({
    code: '',
    name: '',
    program_id: '',
    site_id: '',
    npi_stage: 'concept',
    priority: 'normal',
    description: '',
    start_date: '',
    target_date: '',
  })

  const [msModal, setMsModal] = useState(false)
  const [msForm, setMsForm] = useState({ title: '', stage_gate: 'DVT', due_date: '' })

  const [woModal, setWoModal] = useState(false)
  const [woForm, setWoForm] = useState({
    wo_number: '',
    project_id: '',
    site_id: '',
    production_line_id: '',
    part_number: '',
    quantity_planned: 100,
  })

  const loadAll = async () => {
    setLoading(true)
    setError('')
    try {
      const [pf, prj, prg, wo, bm, ec, opt] = await Promise.all([
        api.get('/projects/portfolio'),
        api.get('/projects'),
        api.get('/projects/programs'),
        api.get('/projects/work-orders/list'),
        api.get('/projects/engineering/boms'),
        api.get('/projects/engineering/ecos'),
        api.get('/projects/meta/options'),
      ])
      setPortfolio(pf.data)
      setProjects(prj.data)
      setPrograms(prg.data)
      setWorkOrders(wo.data)
      setBoms(bm.data)
      setEcos(ec.data)
      setOptions(opt.data)
      if (prj.data.length > 0 && !selectedProject) {
        selectProject(prj.data[0])
      }
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to load project tracking data.')
    } finally {
      setLoading(false)
    }
  }

  const selectProject = async (proj) => {
    setSelectedProject(proj)
    const { data } = await api.get(`/projects/${proj.id}/milestones`)
    setMilestones(data)
  }

  useEffect(() => {
    loadAll()
  }, [])

  const handleCreateProject = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/projects', {
        ...projForm,
        program_id: Number(projForm.program_id || options.programs[0]?.id),
        site_id: Number(projForm.site_id || options.sites[0]?.id),
        start_date: projForm.start_date || null,
        target_date: projForm.target_date || null,
      })
      setProjModal(false)
      setFeedback('Project created successfully.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create project.')
    }
  }

  const handleCreateMilestone = async (e) => {
    e.preventDefault()
    if (!selectedProject) return
    setError('')
    try {
      await api.post(`/projects/${selectedProject.id}/milestones`, msForm)
      setMsModal(false)
      setFeedback('Milestone added.')
      selectProject(selectedProject)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to add milestone.')
    }
  }

  const handleCreateWO = async (e) => {
    e.preventDefault()
    setError('')
    try {
      await api.post('/projects/work-orders', {
        ...woForm,
        project_id: Number(woForm.project_id || projects[0]?.id),
        site_id: Number(woForm.site_id || options.sites[0]?.id),
        production_line_id: woForm.production_line_id ? Number(woForm.production_line_id) : null,
        quantity_planned: Number(woForm.quantity_planned),
      })
      setWoModal(false)
      setFeedback('Work order created.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to create work order.')
    }
  }

  const toggleArchive = async (id) => {
    await api.patch(`/projects/${id}/archive`)
    loadAll()
  }

  const approveMilestone = async (mid) => {
    await api.patch(`/projects/milestones/${mid}`, { status: 'completed', approval_status: 'approved', progress_pct: 100 })
    if (selectedProject) selectProject(selectedProject)
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Program &amp; Project Tracking</h1>
          <p className="text-xs text-slate-500">NPI stage gates, Gantt milestones, work orders, BOMs &amp; ECOs</p>
        </div>
        {canWrite && (
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setProjModal(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold"
            >
              <Plus className="w-4 h-4" /> New Project
            </button>
            <button
              type="button"
              onClick={() => setWoModal(true)}
              className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold"
            >
              <Plus className="w-4 h-4" /> New Work Order
            </button>
          </div>
        )}
      </div>

      {/* Portfolio KPIs */}
      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      {loading ? (
        <div className="p-4 text-xs text-slate-500">Loading portfolio...</div>
      ) : (
      <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-6 gap-3">
        <KpiCard title="Programs" value={portfolio.total_programs} icon={Layers} />
        <KpiCard title="Total Projects" value={portfolio.total_projects} icon={FolderKanban} />
        <KpiCard title="Active" value={portfolio.active_projects} accent="emerald" />
        <KpiCard title="Completed" value={portfolio.completed_projects} />
        <KpiCard title="Delayed" value={portfolio.delayed_projects} accent="rose" />
        <KpiCard title="At Risk" value={portfolio.at_risk_projects} accent="amber" />
      </div>
      )}

      {/* Sub-tabs */}
      <div className="flex flex-wrap gap-2 border-b border-slate-200 dark:border-navy-800 pb-2">
        {[
          ['projects', 'Projects & Gantt'],
          ['programs', 'Programs'],
          ['work-orders', 'Work Orders'],
          ['engineering', 'BOM & ECO'],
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

      {tab === 'projects' && (
        <div className="space-y-6">
          <DataTable
            title="Project Portfolio"
            data={projects}
            filterKey="status"
            columns={[
              { key: 'code', label: 'Code', render: (r) => <button type="button" onClick={() => selectProject(r)} className="font-semibold text-blue-600 hover:underline">{r.code}</button> },
              { key: 'name', label: 'Project Name' },
              { key: 'program_name', label: 'Program' },
              { key: 'site_name', label: 'Site' },
              { key: 'npi_stage', label: 'NPI Stage', render: (r) => r.npi_stage.toUpperCase() },
              { key: 'progress_pct', label: 'Progress', render: (r) => `${r.progress_pct}%` },
              { key: 'health_status', label: 'Health', render: (r) => <StatusBadge status={r.health_status} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
              {
                key: 'actions',
                label: 'Actions',
                sortable: false,
                render: (r) =>
                  canWrite ? (
                    <button type="button" onClick={() => toggleArchive(r.id)} className="text-xs text-slate-500 hover:text-navy-900 inline-flex items-center gap-1">
                      <Archive className="w-3.5 h-3.5" /> Archive
                    </button>
                  ) : '—',
              },
            ]}
          />

          {/* Interactive Gantt-Style Milestone Timeline */}
          {selectedProject && (
            <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 shadow-sm space-y-4">
              <div className="flex flex-wrap items-center justify-between gap-3">
                <div>
                  <h3 className="text-base font-bold text-navy-900 dark:text-white flex items-center gap-2">
                    <Calendar className="w-4 h-4 text-blue-600" />
                    Milestone &amp; Gantt Timeline: {selectedProject.code} – {selectedProject.name}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Stage: {selectedProject.npi_stage.toUpperCase()} | Site: {selectedProject.site_name}
                  </p>
                </div>
                {canWrite && (
                  <button
                    type="button"
                    onClick={() => setMsModal(true)}
                    className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold"
                  >
                    <Plus className="w-3.5 h-3.5" /> Add Milestone
                  </button>
                )}
              </div>

              {milestones.length === 0 ? (
                <p className="text-xs text-slate-500">No milestones defined for this project.</p>
              ) : (
                <div className="space-y-3">
                  {milestones.map((m, idx) => (
                    <div key={m.id} className="p-3 rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800/50">
                      <div className="flex flex-wrap items-center justify-between gap-2 mb-2">
                        <div className="flex items-center gap-2">
                          <span className="text-xs font-bold text-navy-900 dark:text-white">
                            {m.stage_gate || `M${idx + 1}`}: {m.title}
                          </span>
                          <StatusBadge status={m.is_overdue ? 'red' : m.status} label={m.is_overdue ? 'Overdue' : m.status} />
                        </div>
                        <div className="flex items-center gap-3 text-xs text-slate-500">
                          <span>Due: {m.due_date}</span>
                          {canWrite && m.status !== 'completed' && (
                            <button
                              type="button"
                              onClick={() => approveMilestone(m.id)}
                              className="inline-flex items-center gap-1 text-emerald-600 font-semibold hover:underline"
                            >
                              <CheckCircle2 className="w-3.5 h-3.5" /> Complete &amp; Approve
                            </button>
                          )}
                        </div>
                      </div>
                      {/* Gantt bar */}
                      <div className="w-full h-3 rounded-full bg-slate-200 dark:bg-navy-700 overflow-hidden">
                        <div
                          className={`h-full rounded-full ${m.is_overdue ? 'bg-rose-500' : m.status === 'completed' ? 'bg-emerald-500' : 'bg-blue-600'}`}
                          style={{ width: `${Math.max(12, m.status === 'completed' ? 100 : m.progress_pct || 45)}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      )}

      {tab === 'programs' && (
        <DataTable
          title="Programs"
          data={programs}
          filterKey="status"
          columns={[
            { key: 'code', label: 'Code' },
            { key: 'name', label: 'Program Name' },
            { key: 'customer_name', label: 'Customer' },
            { key: 'health_status', label: 'Health', render: (r) => <StatusBadge status={r.health_status} /> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'work-orders' && (
        <DataTable
          title="Work Orders"
          data={workOrders}
          filterKey="status"
          columns={[
            { key: 'wo_number', label: 'WO #' },
            { key: 'part_number', label: 'Part #' },
            { key: 'line_name', label: 'Production Line' },
            { key: 'quantity_planned', label: 'Planned' },
            { key: 'quantity_completed', label: 'Completed' },
            { key: 'priority', label: 'Priority', render: (r) => <StatusBadge status={r.priority} /> },
            { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
          ]}
        />
      )}

      {tab === 'engineering' && (
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <DataTable
            title="Bill of Materials (BOM)"
            data={boms}
            columns={[
              { key: 'bom_code', label: 'BOM Code' },
              { key: 'part_number', label: 'Assembly' },
              { key: 'revision', label: 'Rev' },
              { key: 'component_part_number', label: 'Component' },
              { key: 'quantity_per', label: 'Qty/Assy' },
            ]}
          />
          <DataTable
            title="Engineering Change Orders (ECO)"
            data={ecos}
            filterKey="status"
            columns={[
              { key: 'eco_number', label: 'ECO #' },
              { key: 'title', label: 'Title' },
              { key: 'impact_level', label: 'Impact', render: (r) => <StatusBadge status={r.impact_level} /> },
              { key: 'status', label: 'Status', render: (r) => <StatusBadge status={r.status} /> },
            ]}
          />
        </div>
      )}

      {/* Create Project Modal */}
      <Modal open={projModal} onClose={() => setProjModal(false)} title="Create Project">
        <form onSubmit={handleCreateProject} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input type="text" required placeholder="Code (e.g. PRJ-NEW-01)" value={projForm.code} onChange={(e) => setProjForm({ ...projForm, code: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="text" required placeholder="Project Name" value={projForm.name} onChange={(e) => setProjForm({ ...projForm, name: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={projForm.program_id} onChange={(e) => setProjForm({ ...projForm, program_id: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {options.programs.map((p) => <option key={p.id} value={p.id}>{p.name}</option>)}
            </select>
            <select value={projForm.site_id} onChange={(e) => setProjForm({ ...projForm, site_id: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {options.sites.map((s) => <option key={s.id} value={s.id}>{s.name}</option>)}
            </select>
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={projForm.npi_stage} onChange={(e) => setProjForm({ ...projForm, npi_stage: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {['concept', 'evt', 'dvt', 'pvt', 'mp'].map((s) => <option key={s} value={s}>{s.toUpperCase()}</option>)}
            </select>
            <select value={projForm.priority} onChange={(e) => setProjForm({ ...projForm, priority: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {['low', 'normal', 'high', 'critical'].map((p) => <option key={p} value={p}>{p}</option>)}
            </select>
          </div>
          <textarea placeholder="Description" value={projForm.description} onChange={(e) => setProjForm({ ...projForm, description: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <div className="flex justify-end gap-2 pt-2">
            <button type="button" onClick={() => setProjModal(false)} className="px-4 py-2 text-sm rounded-lg border">Cancel</button>
            <button type="submit" className="px-4 py-2 text-sm rounded-lg bg-navy-900 text-white font-semibold">Create</button>
          </div>
        </form>
      </Modal>

      {/* Add Milestone Modal */}
      <Modal open={msModal} onClose={() => setMsModal(false)} title="Add Milestone">
        <form onSubmit={handleCreateMilestone} className="space-y-3">
          <input type="text" required placeholder="Milestone Title" value={msForm.title} onChange={(e) => setMsForm({ ...msForm, title: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <div className="grid grid-cols-2 gap-3">
            <input type="text" placeholder="Stage Gate (e.g. DVT)" value={msForm.stage_gate} onChange={(e) => setMsForm({ ...msForm, stage_gate: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="date" required value={msForm.due_date} onChange={(e) => setMsForm({ ...msForm, due_date: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="submit" className="px-4 py-2 text-sm rounded-lg bg-navy-900 text-white font-semibold">Save Milestone</button>
          </div>
        </form>
      </Modal>

      {/* Create Work Order Modal */}
      <Modal open={woModal} onClose={() => setWoModal(false)} title="Create Work Order">
        <form onSubmit={handleCreateWO} className="space-y-3">
          <div className="grid grid-cols-2 gap-3">
            <input type="text" required placeholder="WO-2026-XXXX" value={woForm.wo_number} onChange={(e) => setWoForm({ ...woForm, wo_number: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
            <input type="text" required placeholder="Part Number" value={woForm.part_number} onChange={(e) => setWoForm({ ...woForm, part_number: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="grid grid-cols-2 gap-3">
            <select value={woForm.project_id} onChange={(e) => setWoForm({ ...woForm, project_id: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
              {projects.map((p) => <option key={p.id} value={p.id}>{p.code}</option>)}
            </select>
            <input type="number" min="1" required placeholder="Planned Qty" value={woForm.quantity_planned} onChange={(e) => setWoForm({ ...woForm, quantity_planned: e.target.value })} className="px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          </div>
          <div className="flex justify-end gap-2 pt-2">
            <button type="submit" className="px-4 py-2 text-sm rounded-lg bg-navy-900 text-white font-semibold">Create Work Order</button>
          </div>
        </form>
      </Modal>
    </div>
  )
}
