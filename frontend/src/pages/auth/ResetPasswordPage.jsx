import { useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { Factory } from 'lucide-react'
import api from '../../services/api'

export default function ResetPasswordPage() {
  const [params] = useSearchParams()
  const navigate = useNavigate()

  const [token, setToken] = useState(params.get('token') || '')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [error, setError] = useState('')
  const [success, setSuccess] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    try {
      const { data } = await api.post('/auth/reset-password', {
        token,
        new_password: newPassword,
        confirm_password: confirmPassword,
      })
      setSuccess(data.message)
      setTimeout(() => navigate('/login'), 1500)
    } catch (err) {
      setError(err.response?.data?.detail || 'Failed to reset password.')
    }
  }

  return (
    <div className="min-h-screen bg-slate-100 dark:bg-navy-950 flex items-center justify-center p-4">
      <div className="max-w-md w-full bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-2xl shadow-lg p-8">
        <div className="flex items-center gap-3 mb-5">
          <div className="p-2.5 rounded-xl bg-navy-900 text-white">
            <Factory className="w-6 h-6" />
          </div>
          <div>
            <h1 className="text-lg font-bold text-navy-900 dark:text-white">Reset Password</h1>
            <p className="text-xs text-slate-500">Set a new FactoryIQ password</p>
          </div>
        </div>

        {error && <div className="mb-4 p-3 rounded-lg bg-rose-50 text-xs text-rose-700">{error}</div>}
        {success && <div className="mb-4 p-3 rounded-lg bg-emerald-50 text-xs text-emerald-700">{success}</div>}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label className="block text-xs font-medium mb-1">Reset Token</label>
            <input
              type="text"
              required
              value={token}
              onChange={(e) => setToken(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">New Password</label>
            <input
              type="password"
              required
              value={newPassword}
              onChange={(e) => setNewPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
          </div>
          <div>
            <label className="block text-xs font-medium mb-1">Confirm New Password</label>
            <input
              type="password"
              required
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
          </div>
          <button
            type="submit"
            className="w-full py-2.5 px-4 rounded-lg bg-navy-900 text-white text-sm font-semibold"
          >
            Reset Password
          </button>
        </form>

        <p className="mt-5 text-center text-xs text-slate-500">
          <Link to="/login" className="text-blue-600 hover:underline">
            Back to Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
