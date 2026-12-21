import { useEffect, useState } from 'react'
import { Edit, Plus, Search, Shield, Trash2, UserCheck, UserX } from 'lucide-react'
import api from '../services/api'
import Modal from '../components/ui/Modal'
import StatusBadge from '../components/ui/StatusBadge'
import { useAuth } from '../context/AuthContext'

export default function UserManagementPage() {
  const { user: currentUser } = useAuth()
  const [users, setUsers] = useState([])
  const [options, setOptions] = useState({ roles: [], projects: [], sites: [], customer_accounts: [] })
  const [search, setSearch] = useState('')
  const [roleFilter, setRoleFilter] = useState('')
  const [typeFilter, setTypeFilter] = useState('')
  const [loading, setLoading] = useState(true)

  const [modalOpen, setModalOpen] = useState(false)
  const [editingUser, setEditingUser] = useState(null)
  const [form, setForm] = useState({
    full_name: '',
    email: '',
    password: '',
    role_id: '',
    user_type: 'internal',
    department: '',
    project_ids: [],
    site_ids: [],
    is_active: true,
  })
  const [formError, setFormError] = useState('')

  const [activityModal, setActivityModal] = useState({ open: false, user: null, logs: [] })

  const loadData = async () => {
    setLoading(true)
    try {
      const [uRes, optRes] = await Promise.all([
        api.get('/users', {
          params: {
            search: search || undefined,
            role_id: roleFilter || undefined,
            user_type: typeFilter || undefined,
          },
        }),
        api.get('/users/meta/options'),
      ])
      setUsers(uRes.data)
      setOptions(optRes.data)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => {
    loadData()
  }, [search, roleFilter, typeFilter])

  const openCreate = () => {
    setEditingUser(null)
    setFormError('')
    setForm({
      full_name: '',
      email: '',
      password: '',
      role_id: options.roles[0]?.id || '',
      user_type: 'internal',
      department: '',
      project_ids: [],
      site_ids: [],
      is_active: true,
    })
    setModalOpen(true)
  }

  const openEdit = (u) => {
    setEditingUser(u)
    setFormError('')
    setForm({
      full_name: u.full_name,
      email: u.email,
      password: '',
      role_id: u.role_id,
      user_type: u.user_type,
      department: u.department || '',
      project_ids: (u.assigned_projects || []).map((p) => p.project_id),
      site_ids: (u.assigned_sites || []).map((s) => s.site_id),
      is_active: u.is_active,
    })
    setModalOpen(true)
  }

  const handleSave = async (e) => {
    e.preventDefault()
    setFormError('')
    try {
      if (editingUser) {
        await api.put(`/users/${editingUser.id}`, {
          full_name: form.full_name,
          role_id: Number(form.role_id),
          user_type: form.user_type,
          department: form.department,
          project_ids: form.project_ids,
          site_ids: form.site_ids,
          is_active: form.is_active,
        })
      } else {
        await api.post('/users', {
          ...form,
          role_id: Number(form.role_id),
        })
      }
      setModalOpen(false)
      loadData()
    } catch (err) {
      setFormError(err.response?.data?.detail || 'Failed to save user.')
    }
  }

  const toggleStatus = async (u) => {
    try {
      await api.patch(`/users/${u.id}/status`, { is_active: !u.is_active })
      loadData()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to update status.')
    }
  }

  const handleDelete = async (u) => {
    if (!window.confirm(`Delete user ${u.full_name}?`)) return
    try {
      await api.delete(`/users/${u.id}`)
      loadData()
    } catch (err) {
      alert(err.response?.data?.detail || 'Failed to delete user.')
    }
  }

  const viewActivity = async (u) => {
    const { data } = await api.get(`/users/${u.id}/activity`)
    setActivityModal({ open: true, user: u, logs: data })
  }

  const toggleIdInList = (key, id) => {
    setForm((prev) => {
      const exists = prev[key].includes(id)
      return {
        ...prev,
        [key]: exists ? prev[key].filter((x) => x !== id) : [...prev[key], id],
      }
    })
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">User Management</h1>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Manage portal accounts, roles, project assignments, and site access.
          </p>
        </div>
        <button
          type="button"
          onClick={openCreate}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 hover:bg-navy-800 dark:bg-blue-600 text-white text-sm font-semibold"
        >
          <Plus className="w-4 h-4" /> Create User
        </button>
      </div>

      {/* Filters */}
      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-4 flex flex-wrap gap-3">
        <div className="relative flex-1 min-w-[200px]">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by name, email, or department..."
            className="w-full pl-9 pr-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800"
          />
        </div>
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800"
        >
          <option value="">All Categories</option>
          <option value="internal">Internal</option>
          <option value="customer">Customer</option>
        </select>
        <select
          value={roleFilter}
          onChange={(e) => setRoleFilter(e.target.value)}
          className="px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800"
        >
          <option value="">All Roles</option>
          {options.roles.map((r) => (
            <option key={r.id} value={r.id}>
              {r.name}
            </option>
          ))}
        </select>
      </div>

      {/* Users Table */}
      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-sm overflow-x-auto">
        <table className="w-full text-left border-collapse">
          <thead>
            <tr className="bg-slate-50 dark:bg-navy-800/70 border-b border-slate-200 dark:border-navy-700 text-xs font-semibold uppercase tracking-wider text-slate-500">
              <th className="px-4 py-3">User</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">Role</th>
              <th className="px-4 py-3">Projects / Sites</th>
              <th className="px-4 py-3">Status</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-slate-100 dark:divide-navy-800 text-sm">
            {loading ? (
              <tr>
                <td colSpan={6} className="px-4 py-8 text-center text-xs text-slate-500">
                  Loading users...
                </td>
              </tr>
            ) : (
              users.map((u) => (
                <tr key={u.id} className="hover:bg-slate-50/70 dark:hover:bg-navy-800/40">
                  <td className="px-4 py-3">
                    <div className="font-medium text-navy-900 dark:text-white">{u.full_name}</div>
                    <div className="text-xs text-slate-500">{u.email}</div>
                  </td>
                  <td className="px-4 py-3 capitalize">{u.user_type}</td>
                  <td className="px-4 py-3 text-xs font-medium">{u.role_name}</td>
                  <td className="px-4 py-3 text-xs text-slate-500">
                    {u.assigned_projects?.length || 0} projects, {u.assigned_sites?.length || 0} sites
                  </td>
                  <td className="px-4 py-3">
                    <StatusBadge status={u.is_active ? 'active' : 'inactive'} label={u.is_active ? 'Active' : 'Inactive'} />
                  </td>
                  <td className="px-4 py-3 text-right space-x-1 whitespace-nowrap">
                    <button
                      type="button"
                      onClick={() => viewActivity(u)}
                      className="p-1.5 rounded-lg text-slate-500 hover:bg-slate-100 dark:hover:bg-navy-800"
                      title="View activity"
                    >
                      <Shield className="w-4 h-4" />
                    </button>
                    <button
                      type="button"
                      onClick={() => openEdit(u)}
                      className="p-1.5 rounded-lg text-blue-600 hover:bg-blue-50 dark:hover:bg-navy-800"
                      title="Edit user"
                    >
                      <Edit className="w-4 h-4" />
                    </button>
                    {u.id !== currentUser?.id && (
                      <>
                        <button
                          type="button"
                          onClick={() => toggleStatus(u)}
                          className="p-1.5 rounded-lg text-amber-600 hover:bg-amber-50 dark:hover:bg-navy-800"
                          title={u.is_active ? 'Deactivate' : 'Activate'}
                        >
                          {u.is_active ? <UserX className="w-4 h-4" /> : <UserCheck className="w-4 h-4" />}
                        </button>
                        <button
                          type="button"
                          onClick={() => handleDelete(u)}
                          className="p-1.5 rounded-lg text-rose-600 hover:bg-rose-50 dark:hover:bg-navy-800"
                          title="Delete user"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>

      {/* Create/Edit Modal */}
      <Modal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        title={editingUser ? `Edit User: ${editingUser.full_name}` : 'Create New User'}
        maxWidth="max-w-xl"
      >
        {formError && <div className="mb-4 p-3 rounded-lg bg-rose-50 text-xs text-rose-700">{formError}</div>}
        <form onSubmit={handleSave} className="space-y-4">
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Full Name</label>
              <input
                type="text"
                required
                value={form.full_name}
                onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
              />
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Email</label>
              <input
                type="email"
                required
                disabled={!!editingUser}
                value={form.email}
                onChange={(e) => setForm({ ...form, email: e.target.value })}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800 disabled:opacity-60"
              />
            </div>
          </div>

          {!editingUser && (
            <div>
              <label className="block text-xs font-medium mb-1">Initial Password</label>
              <input
                type="password"
                required
                value={form.password}
                onChange={(e) => setForm({ ...form, password: e.target.value })}
                placeholder="Min 8 chars, upper, lower, digit"
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
              />
            </div>
          )}

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-medium mb-1">Category</label>
              <select
                value={form.user_type}
                onChange={(e) => setForm({ ...form, user_type: e.target.value })}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
              >
                <option value="internal">Internal</option>
                <option value="customer">Customer</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium mb-1">Role</label>
              <select
                value={form.role_id}
                onChange={(e) => setForm({ ...form, role_id: e.target.value })}
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
              >
                {options.roles.map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.name}
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Assigned Projects</label>
            <div className="flex flex-wrap gap-2">
              {options.projects.map((p) => (
                <label key={p.id} className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded border border-slate-200 dark:border-navy-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={form.project_ids.includes(p.id)}
                    onChange={() => toggleIdInList('project_ids', p.id)}
                  />
                  {p.code}
                </label>
              ))}
            </div>
          </div>

          <div>
            <label className="block text-xs font-medium mb-1">Assigned Manufacturing Sites</label>
            <div className="flex flex-wrap gap-2">
              {options.sites.map((s) => (
                <label key={s.id} className="inline-flex items-center gap-1.5 text-xs px-2.5 py-1 rounded border border-slate-200 dark:border-navy-700 cursor-pointer">
                  <input
                    type="checkbox"
                    checked={form.site_ids.includes(s.id)}
                    onChange={() => toggleIdInList('site_ids', s.id)}
                  />
                  {s.name}
                </label>
              ))}
            </div>
          </div>

          <div className="flex justify-end gap-2 pt-3">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="px-4 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-sm"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="px-4 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-sm font-semibold"
            >
              {editingUser ? 'Save Changes' : 'Create User'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Activity Modal */}
      <Modal
        open={activityModal.open}
        onClose={() => setActivityModal({ open: false, user: null, logs: [] })}
        title={`Activity Log: ${activityModal.user?.full_name || ''}`}
      >
        {activityModal.logs.length === 0 ? (
          <p className="text-xs text-slate-500">No recent activity recorded.</p>
        ) : (
          <div className="space-y-2">
            {activityModal.logs.map((l) => (
              <div key={l.id} className="p-3 rounded-lg bg-slate-50 dark:bg-navy-800 text-xs flex justify-between">
                <span className="font-medium">{l.action}</span>
                <span className="text-slate-500">{new Date(l.created_at).toLocaleString()}</span>
              </div>
            ))}
          </div>
        )}
      </Modal>
    </div>
  )
}
