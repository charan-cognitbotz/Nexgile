export default function KpiCard({ title, value, subtitle, icon: Icon, badge, accent = 'navy' }) {
  const iconBg =
    accent === 'amber'
      ? 'bg-amber-50 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300'
      : accent === 'rose'
      ? 'bg-rose-50 text-rose-700 dark:bg-rose-900/30 dark:text-rose-300'
      : accent === 'emerald'
      ? 'bg-emerald-50 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300'
      : 'bg-navy-50 text-navy-800 dark:bg-navy-800 dark:text-blue-300'

  return (
    <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 shadow-sm">
      <div className="flex items-start justify-between gap-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-wider text-slate-500 dark:text-slate-400">
            {title}
          </p>
          <p className="mt-2 text-2xl font-bold text-navy-900 dark:text-white">
            {value !== null && value !== undefined ? value : '—'}
          </p>
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg ${iconBg}`}>
            <Icon className="w-5 h-5" />
          </div>
        )}
      </div>
      {(subtitle || badge) && (
        <div className="mt-3 flex items-center justify-between text-xs text-slate-500 dark:text-slate-400">
          <span>{subtitle}</span>
          {badge}
        </div>
      )}
    </div>
  )
}
