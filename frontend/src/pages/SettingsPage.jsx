import { useState } from 'react'
import { Bell, Moon, Sun } from 'lucide-react'
import api from '../services/api'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'

export default function SettingsPage() {
  const { user, setUser } = useAuth()
  const { theme, setTheme } = useTheme()
  const [prefs, setPrefs] = useState(
    user?.notification_preferences || {
      project_delays: true,
      quality_issues: true,
      approvals: true,
      shipments: true,
    }
  )
  const [saved, setSaved] = useState('')

  const saveSettings = async (nextTheme = theme, nextPrefs = prefs) => {
    setSaved('')
    const { data } = await api.put('/auth/me', {
      theme_preference: nextTheme,
      notification_preferences: nextPrefs,
    })
    setUser(data)
    setSaved('Preferences saved.')
  }

  const togglePref = (key) => {
    const updated = { ...prefs, [key]: !prefs[key] }
    setPrefs(updated)
    saveSettings(theme, updated)
  }

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Portal Settings</h1>
        <p className="text-xs text-slate-500">Configure appearance and notification preferences</p>
      </div>

      {saved && <div className="p-3 rounded-lg bg-emerald-50 text-emerald-700 text-xs">{saved}</div>}

      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 space-y-4">
        <h2 className="text-sm font-semibold text-navy-900 dark:text-white">Theme Preference</h2>
        <div className="flex gap-3">
          <button
            type="button"
            onClick={() => {
              setTheme('light')
              saveSettings('light', prefs)
            }}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium ${
              theme === 'light'
                ? 'border-navy-900 bg-navy-50 text-navy-900'
                : 'border-slate-200 dark:border-navy-700'
            }`}
          >
            <Sun className="w-4 h-4" /> Light Theme
          </button>
          <button
            type="button"
            onClick={() => {
              setTheme('dark')
              saveSettings('dark', prefs)
            }}
            className={`flex items-center gap-2 px-4 py-2.5 rounded-lg border text-sm font-medium ${
              theme === 'dark'
                ? 'border-blue-500 bg-navy-800 text-white'
                : 'border-slate-200 dark:border-navy-700'
            }`}
          >
            <Moon className="w-4 h-4" /> Dark Theme
          </button>
        </div>
      </div>

      <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 space-y-4">
        <h2 className="text-sm font-semibold text-navy-900 dark:text-white flex items-center gap-2">
          <Bell className="w-4 h-4" /> Notification Preferences
        </h2>
        <div className="space-y-3">
          {[
            ['project_delays', 'Project Delay Alerts'],
            ['quality_issues', 'Quality Issues & NCR Alerts'],
            ['approvals', 'Pending Document Approvals'],
            ['shipments', 'Shipment & Logistics Exceptions'],
          ].map(([key, label]) => (
            <label key={key} className="flex items-center justify-between text-sm cursor-pointer">
              <span>{label}</span>
              <input
                type="checkbox"
                checked={!!prefs[key]}
                onChange={() => togglePref(key)}
                className="w-4 h-4 rounded"
              />
            </label>
          ))}
        </div>
      </div>
    </div>
  )
}
