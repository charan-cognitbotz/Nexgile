import { Link } from 'react-router-dom'
import { ShieldAlert } from 'lucide-react'

export default function AccessDeniedPage() {
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-navy-950 flex items-center justify-center p-6">
      <div className="max-w-md w-full bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-2xl p-8 text-center shadow-sm">
        <div className="mx-auto w-12 h-12 rounded-full bg-rose-100 text-rose-600 flex items-center justify-center mb-4">
          <ShieldAlert className="w-6 h-6" />
        </div>
        <h1 className="text-xl font-bold text-navy-900 dark:text-white">Access Denied</h1>
        <p className="mt-2 text-sm text-slate-500 dark:text-slate-400">
          You do not have permission to view this page or perform this action. Contact your FactoryIQ
          administrator if you need elevated access.
        </p>
        <Link
          to="/dashboard"
          className="mt-6 inline-block px-5 py-2.5 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-sm font-semibold"
        >
          Return to Dashboard
        </Link>
      </div>
    </div>
  )
}
