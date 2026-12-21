import { useState } from 'react'
import { KeyRound } from 'lucide-react'
import api from '../services/api'

export default function ChangePasswordPage() {
  const [form, setForm] = useState({
    current_password: '',
    new_password: '',
    confirm_password: '',
  })
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setSuccess('')
    try {
      const { data } = await api.post('/auth/change-password', form)
      setSuccess(data.message)
      setForm({ current_password: '', new_password: '', confirm_password: '' })
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to update password.')
    }
  }

  return (
    <div className="max-w-md bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 space-y-4">
      <div className="flex items-center gap-2.5">
        <KeyRound className="w-5 h-5 text-navy-900 dark:text-blue-400" />
        <h1 className="text-lg font-bold text-navy-900 dark:text-white">Change Password</h1>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 text-rose-700 text-xs">{error}</div>}
      {success && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-xs">{success}</div>}

      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="block text-xs font-medium mb-1">Current Password</label>
          <input
            type="password"
            required
            value={form.current_password}
            onChange={(e) => setForm({ ...form, current_password: e.target.value })}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">New Password</label>
          <input
            type="password"
            required
            value={form.new_password}
            onChange={(e) => setForm({ ...form, new_password: e.target.value })}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          />
        </div>
        <div>
          <label className="block text-xs font-medium mb-1">Confirm New Password</label>
          <input
            type="password"
            required
            value={form.confirm_password}
            onChange={(e) => setForm({ ...form, confirm_password: e.target.value })}
            className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          />
        </div>
        <button
          type="submit"
          className="px-4 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-sm font-semibold"
        >
          Update Password
        </button>
      </form>
    </div>
  )
}
