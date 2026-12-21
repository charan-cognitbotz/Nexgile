import { useEffect, useState } from 'react'
import { Plug, RefreshCw } from 'lucide-react'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import DataTable from '../../components/ui/DataTable'
import StatusBadge from '../../components/ui/StatusBadge'

export default function IntegrationsPage() {
  const { isAdmin } = useAuth()
  const [data, setData] = useState({ systems: [], sync_logs: [] })
  const [syncing, setSyncing] = useState('')
  const [feedback, setFeedback] = useState('')

  const loadAll = async () => {
    const res = await api.get('/integrations/status')
    setData(res.data)
  }

  useEffect(() => {
    loadAll()
  }, [])

  const triggerSync = async (sys) => {
    setSyncing(sys)
    setFeedback('')
    try {
      const res = await api.post(`/integrations/sync/${sys}`)
      setFeedback(`Simulated sync for ${sys}: ${res.data.records_synced} records processed.`)
      await loadAll()
    } finally {
      setSyncing('')
    }
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Integrations &amp; Data Sources</h1>
        <p className="text-xs text-slate-500">
          Integration-ready adapter architecture (ERP, MES, PLM, QMS, WMS). Currently running in clearly labeled simulated/mock adapter mode.
        </p>
      </div>

      {feedback && <div className="p-3 rounded-lg bg-blue-50 dark:bg-navy-800 text-blue-700 dark:text-blue-300 text-xs">{feedback}</div>}
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
        {data.systems.map((sys) => (
          <div key={sys.system} className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-3 shadow-sm">
            <div className="flex items-center justify-between">
              <div className="flex items-center gap-2 font-bold text-navy-900 dark:text-white">
                <Plug className="w-4 h-4 text-blue-600" />
                {sys.system} Adapter
              </div>
              <StatusBadge status="sample" label="Mock Adapter (Not Connected)" />
            </div>
            <p className="text-xs text-slate-500">{sys.description}</p>
            <div className="text-[11px] text-slate-500">
              Entities: {sys.entities.join(', ')}
            </div>
            <div className="flex items-center justify-between pt-2 border-t border-slate-100 dark:border-navy-800 text-xs">
              <span className="text-slate-400">
                Last sync: {sys.last_sync_at ? new Date(sys.last_sync_at).toLocaleString() : 'Never'}
              </span>
              {isAdmin && (
                <button
                  type="button"
                  disabled={syncing === sys.system}
                  onClick={() => triggerSync(sys.system)}
                  className="inline-flex items-center gap-1 px-2.5 py-1 rounded bg-navy-900 dark:bg-blue-600 text-white font-semibold disabled:opacity-50"
                >
                  <RefreshCw className={`w-3 h-3 ${syncing === sys.system ? 'animate-spin' : ''}`} />
                  Test Sync
                </button>
              )}
            </div>
          </div>
        ))}
      </div>

      <DataTable
        title="Synchronization History"
        data={data.sync_logs}
        columns={[
          { key: 'system_name', label: 'System' },
          { key: 'status', label: 'Status', render: (r) => <StatusBadge status="sample" label={r.status} /> },
          { key: 'records_synced', label: 'Records' },
          { key: 'synced_at', label: 'Timestamp' },
        ]}
      />
    </div>
  )
}
