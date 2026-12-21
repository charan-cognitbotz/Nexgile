import { Layers } from 'lucide-react'

export default function ModulePlaceholderPage({ title, phase, description }) {
  return (
    <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-8 shadow-sm">
      <div className="flex items-center gap-3 mb-3">
        <div className="p-2.5 rounded-lg bg-navy-50 dark:bg-navy-800 text-navy-900 dark:text-blue-400">
          <Layers className="w-5 h-5" />
        </div>
        <div>
          <h1 className="text-xl font-bold text-navy-900 dark:text-white">{title}</h1>
          <p className="text-xs text-blue-600 font-semibold">Scheduled for {phase}</p>
        </div>
      </div>
      <p className="text-sm text-slate-600 dark:text-slate-300 max-w-2xl">{description}</p>
    </div>
  )
}
