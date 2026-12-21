import { useState } from 'react'
import { Link } from 'react-router-dom'
import { KeyRound, MapPin, FolderKanban, Save } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import StatusBadge from '../components/ui/StatusBadge'

export default function ProfilePage() {
  const { user, setUser } = useAuth()
  const [fullName, setFullName] = useState(user?.full_name || '')
  const [department, setDepartment] = useState(user?.department || '')
  const [msg, setMsg] = useState('')
  const [saving, setSaving] = useState(false)

  const handleSave = async (e) => {
    e.preventDefault()
    setSaving(true)
    setMsg('')
    try {
      const { data } = await api.put('/auth/me', { full_name: fullName, department })
      setUser(data)
      setMsg('Profile updated successfully.')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="max-w-4xl space-y-6">
      <div className="flex items-center justify-between">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">User Profile</h1>
          <p className="text-xs text-slate-500">Manage your account information and view assignments</p>
        </div>
        <Link
          to="/change-password"
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold hover:bg-slate-100 dark:hover:bg-navy-800"
        >
          <KeyRound className="w-4 h-4" /> Change Password
        </Link>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <form
          onSubmit={handleSave}
          className="md:col-span-2 bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 space-y-4"
        >
          <h2 className="text-sm font-semibold text-navy-900 dark:text-white">Account Details</h2>
          {msg && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-xs">{msg}</div>}
          <div>
            <label className="block text-xs font-medium mb-1">Full Name</label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Email</label>
            <input
              type="email"
              disabled
              value={user?.email || ''}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-100 dark:bg-navy-800/60 opacity-75"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Department</label>
            <input
              type="text"
              value={department}
              onChange={(e) => setDepartment(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
          </div>
          <button
            type="submit"
            disabled={saving}
            className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-sm font-semibold"
          >
            <Save className="w-4 h-4" /> Save Profile
          </button>
        </form>

        <div className="space-y-4">
          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-2">
            <div className="text-xs font-semibold uppercase text-slate-500">Role &amp; Category</div>
            <div className="text-sm font-bold text-navy-900 dark:text-white">{user?.role_name}</div>
            <StatusBadge status="active" label={user?.user_type} />
          </div>

          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-2">
            <div className="text-xs font-semibold uppercase text-slate-500 flex items-center gap-1.5">
              <FolderKanban className="w-3.5 h-3.5" /> Assigned Projects
            </div>
            {user?.assigned_projects?.length ? (
              <ul className="text-xs space-y-1">
                {user.assigned_projects.map((p) => (
                  <li key={p.project_id}>{p.project_code} – {p.project_name}</li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-500">All authorized projects</p>
            )}
          </div>

          <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-2">
            <div className="text-xs font-semibold uppercase text-slate-500 flex items-center gap-1.5">
              <MapPin className="w-3.5 h-3.5" /> Assigned Sites
            </div>
            {user?.assigned_sites?.length ? (
              <ul className="text-xs space-y-1">
                {user.assigned_sites.map((s) => (
                  <li key={s.site_id}>{s.site_code} – {s.site_name}</li>
                ))}
              </ul>
            ) : (
              <p className="text-xs text-slate-500">All authorized sites</p>
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
