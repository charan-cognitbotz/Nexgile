import { useState } from 'react'
import { Link } from 'react-router-dom'
import { Factory, KeyRound } from 'lucide-react'
import api from '../../services/api'

export default function ForgotPasswordPage() {
  const [email, setEmail] = useState('')
  const [result, setResult] = useState(null)
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(false)

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)
    try {
      const { data } = await api.post('/auth/forgot-password', { email })
      setResult(data)
    } catch (err) {
      setError(err.response?.data?.detail || 'Request failed.')
    } finally {
      setLoading(false)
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
            <h1 className="text-lg font-bold text-navy-900 dark:text-white">Forgot Password</h1>
            <p className="text-xs text-slate-500">Request a secure password reset token</p>
          </div>
        </div>

        {error && (
          <div className="mb-4 p-3 rounded-lg bg-rose-50 text-xs text-rose-700 border border-rose-200">
            {error}
          </div>
        )}

        {result ? (
          <div className="space-y-4">
            <div className="p-4 rounded-lg bg-blue-50 dark:bg-navy-800 border border-blue-200 dark:border-navy-700 text-xs text-slate-700 dark:text-slate-200 space-y-2">
              <p>{result.message}</p>
              <p className="text-slate-500 dark:text-slate-400">
                SMTP email delivery is not configured in this environment.
              </p>
              {result.dev_reset_token && (
                <div className="pt-2">
                  <span className="font-semibold block mb-1">Development Reset Token:</span>
                  <code className="block p-2 rounded bg-white dark:bg-navy-950 border border-slate-200 dark:border-navy-700 break-all select-all">
                    {result.dev_reset_token}
                  </code>
                </div>
              )}
            </div>
            <Link
              to={`/reset-password${result.dev_reset_token ? `?token=${encodeURIComponent(result.dev_reset_token)}` : ''}`}
              className="w-full py-2.5 px-4 rounded-lg bg-navy-900 text-white text-sm font-semibold flex items-center justify-center gap-2"
            >
              <KeyRound className="w-4 h-4" /> Proceed to Reset Password
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-4">
            <div>
              <label className="block text-xs font-medium text-slate-700 dark:text-slate-300 mb-1">
                Account Email
              </label>
              <input
                type="email"
                required
                value={email}
                onChange={(e) => setEmail(e.target.value)}
                placeholder="name@company.com"
                className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
              />
            </div>
            <button
              type="submit"
              disabled={loading}
              className="w-full py-2.5 px-4 rounded-lg bg-navy-900 text-white text-sm font-semibold disabled:opacity-60"
            >
              {loading ? 'Generating Token...' : 'Generate Reset Token'}
            </button>
          </form>
        )}

        <p className="mt-5 text-center text-xs text-slate-500">
          <Link to="/login" className="text-blue-600 hover:underline">
            Back to Sign in
          </Link>
        </p>
      </div>
    </div>
  )
}
