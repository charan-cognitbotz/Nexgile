import { useEffect, useRef, useState } from 'react'
import { Link, Outlet, useLocation, useNavigate } from 'react-router-dom'
import {
  Activity,
  BarChart3,
  Bell,
  ChevronRight,
  Factory,
  FileText,
  FolderKanban,
  LayoutDashboard,
  LogOut,
  Menu,
  Moon,
  PanelLeftClose,
  PanelLeftOpen,
  Plug,
  Search,
  Settings,
  ShieldCheck,
  Sun,
  Truck,
  User as UserIcon,
  Users,
  Wrench,
  X,
} from 'lucide-react'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import api from '../services/api'
import StatusBadge from '../components/ui/StatusBadge'

const NAV_ITEMS = [
  { label: 'Dashboard', path: '/dashboard', icon: LayoutDashboard, perm: 'dashboard:view' },
  { label: 'Program & Project Tracking', path: '/projects', icon: FolderKanban, perm: 'projects:read' },
  { label: 'Production Visibility', path: '/production', icon: Activity, perm: 'production:read' },
  { label: 'Quality & Compliance', path: '/quality', icon: ShieldCheck, perm: 'quality:read' },
  { label: 'Supply Chain & Materials', path: '/supply-chain', icon: Truck, perm: 'supply_chain:read' },
  { label: 'After-Sales Service', path: '/after-sales', icon: Wrench, perm: 'after_sales:read' },
  { label: 'Collaboration & Documents', path: '/collaboration', icon: FileText, perm: 'documents:read' },
  { label: 'Analytics & Reports', path: '/analytics', icon: BarChart3, perm: 'analytics:read' },
  { label: 'Integrations', path: '/integrations', icon: Plug },
  { label: 'User Management', path: '/users', icon: Users, adminOnly: true },
  { label: 'Settings', path: '/settings', icon: Settings },
]

export default function AppShell() {
  const { user, logout, isAdmin, hasPermission } = useAuth()
  const { theme, toggleTheme } = useTheme()
  const location = useLocation()
  const navigate = useNavigate()

  const [collapsed, setCollapsed] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)

  // Global search state
  const [searchQuery, setSearchQuery] = useState('')
  const [searchCat, setSearchCat] = useState('all')
  const [searchResults, setSearchResults] = useState([])
  const [searchOpen, setSearchOpen] = useState(false)
  const searchRef = useRef(null)

  // Notifications state
  const [notifOpen, setNotifOpen] = useState(false)
  const [notifications, setNotifications] = useState([])
  const [unreadCount, setUnreadCount] = useState(0)
  const [notifCategory, setNotifCategory] = useState('all')
  const notifRef = useRef(null)

  // User menu state
  const [userMenuOpen, setUserMenuOpen] = useState(false)
  const userMenuRef = useRef(null)

  const visibleNav = NAV_ITEMS.filter((item) => {
    if (item.adminOnly) return isAdmin
    if (item.perm) return hasPermission(item.perm)
    return true
  })

  const fetchNotifications = async (cat = notifCategory) => {
    try {
      const { data } = await api.get('/notifications', {
        params: { category: cat !== 'all' ? cat : undefined },
      })
      setNotifications(data.items || [])
      setUnreadCount(data.unread_count || 0)
    } catch {
      // Ignore transient errors
    }
  }

  useEffect(() => {
    fetchNotifications()
  }, [notifCategory])

  useEffect(() => {
    const handleClickOutside = (e) => {
      if (searchRef.current && !searchRef.current.contains(e.target)) setSearchOpen(false)
      if (notifRef.current && !notifRef.current.contains(e.target)) setNotifOpen(false)
      if (userMenuRef.current && !userMenuRef.current.contains(e.target)) setUserMenuOpen(false)
    }
    document.addEventListener('mousedown', handleClickOutside)
    return () => document.removeEventListener('mousedown', handleClickOutside)
  }, [])

  useEffect(() => {
    if (!searchQuery.trim()) {
      setSearchResults([])
      return
    }
    const timer = setTimeout(async () => {
      try {
        const { data } = await api.get('/search', {
          params: { q: searchQuery.trim(), category: searchCat },
        })
        setSearchResults(data.results || [])
        setSearchOpen(true)
      } catch {
        setSearchResults([])
      }
    }, 250)
    return () => clearTimeout(timer)
  }, [searchQuery, searchCat])

  const markRead = async (id) => {
    try {
      await api.patch(`/notifications/${id}/read`)
      fetchNotifications()
    } catch {
      // Ignore
    }
  }

  const markAllRead = async () => {
    try {
      await api.post('/notifications/read-all')
      fetchNotifications()
    } catch {
      // Ignore
    }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login')
  }

  const currentNav = NAV_ITEMS.find((i) => location.pathname.startsWith(i.path))
  const breadcrumbLabel =
    currentNav?.label ||
    (location.pathname === '/profile'
      ? 'User Profile'
      : location.pathname === '/change-password'
      ? 'Change Password'
      : 'Portal')

  const renderSidebarLinks = (onItemClick) => (
    <nav className="flex-1 px-3 py-4 space-y-1 overflow-y-auto">
      {visibleNav.map((item) => {
        const Icon = item.icon
        const active = location.pathname.startsWith(item.path)
        return (
          <Link
            key={item.path}
            to={item.path}
            onClick={onItemClick}
            title={collapsed ? item.label : undefined}
            className={`flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors ${
              active
                ? 'bg-blue-600 text-white shadow-sm'
                : 'text-slate-300 hover:bg-navy-800 hover:text-white'
            }`}
          >
            <Icon className="w-5 h-5 shrink-0" />
            {!collapsed && <span className="truncate">{item.label}</span>}
          </Link>
        )
      })}
    </nav>
  )

  return (
    <div className="min-h-screen flex bg-slate-50 dark:bg-navy-950 text-slate-900 dark:text-slate-100">
      {/* Desktop Sidebar */}
      <aside
        className={`hidden lg:flex flex-col bg-navy-900 text-white border-r border-navy-800 transition-all duration-200 ${
          collapsed ? 'w-20' : 'w-64'
        }`}
      >
        <div className="h-16 px-4 flex items-center justify-between border-b border-navy-800">
          <Link to="/dashboard" className="flex items-center gap-2.5 overflow-hidden">
            <div className="p-1.5 rounded-lg bg-blue-600 text-white shrink-0">
              <Factory className="w-5 h-5" />
            </div>
            {!collapsed && (
              <div className="leading-tight">
                <div className="font-bold text-sm tracking-wide">NEXGILE</div>
                <div className="text-[11px] text-blue-300">FactoryIQ Portal</div>
              </div>
            )}
          </Link>
          <button
            type="button"
            onClick={() => setCollapsed(!collapsed)}
            className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
            aria-label="Toggle sidebar"
          >
            {collapsed ? <PanelLeftOpen className="w-4 h-4" /> : <PanelLeftClose className="w-4 h-4" />}
          </button>
        </div>
        {renderSidebarLinks()}
        {!collapsed && (
          <div className="p-4 border-t border-navy-800 text-xs text-slate-400">
            <div className="font-medium text-slate-200 truncate">{user?.full_name}</div>
            <div className="truncate">{user?.role_name}</div>
          </div>
        )}
      </aside>

      {/* Mobile Sidebar Drawer */}
      {mobileOpen && (
        <div className="fixed inset-0 z-50 lg:hidden flex">
          <div className="fixed inset-0 bg-slate-900/60" onClick={() => setMobileOpen(false)} />
          <aside className="relative w-64 bg-navy-900 text-white flex flex-col z-10">
            <div className="h-16 px-4 flex items-center justify-between border-b border-navy-800">
              <span className="font-bold text-sm">NEXGILE FactoryIQ</span>
              <button type="button" onClick={() => setMobileOpen(false)} className="p-1 text-slate-300">
                <X className="w-5 h-5" />
              </button>
            </div>
            {renderSidebarLinks(() => setMobileOpen(false))}
          </aside>
        </div>
      )}

      {/* Main Column */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Top Navigation */}
        <header className="h-16 bg-white dark:bg-navy-900 border-b border-slate-200 dark:border-navy-800 px-4 lg:px-6 flex items-center justify-between gap-4 sticky top-0 z-30">
          <div className="flex items-center gap-3">
            <button
              type="button"
              onClick={() => setMobileOpen(true)}
              className="lg:hidden p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              aria-label="Open menu"
            >
              <Menu className="w-5 h-5" />
            </button>

            {/* Global Search */}
            <div ref={searchRef} className="relative hidden sm:flex items-center">
              <div className="flex items-center rounded-lg border border-slate-200 dark:border-navy-700 bg-slate-50 dark:bg-navy-800 overflow-hidden">
                <Search className="w-4 h-4 text-slate-400 ml-3" />
                <input
                  type="text"
                  value={searchQuery}
                  onFocus={() => searchQuery.trim() && setSearchOpen(true)}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Search projects, NCRs, POs, RMAs..."
                  className="w-52 md:w-72 px-2.5 py-1.5 text-sm bg-transparent focus:outline-none text-slate-800 dark:text-slate-100"
                />
                <select
                  value={searchCat}
                  onChange={(e) => setSearchCat(e.target.value)}
                  className="text-xs px-2 py-1.5 bg-slate-100 dark:bg-navy-700 border-l border-slate-200 dark:border-navy-600 text-slate-600 dark:text-slate-200 focus:outline-none"
                >
                  <option value="all">All</option>
                  <option value="projects">Projects</option>
                  <option value="programs">Programs</option>
                  <option value="quality">Quality</option>
                  <option value="purchase_orders">POs</option>
                  <option value="shipments">Shipments</option>
                  <option value="inventory">Inventory</option>
                  <option value="documents">Documents</option>
                  <option value="rma">RMAs</option>
                  {isAdmin && <option value="users">Users</option>}
                </select>
              </div>

              {searchOpen && (
                <div className="absolute top-full left-0 mt-2 w-full min-w-[340px] bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-lg z-40 max-h-80 overflow-y-auto">
                  {searchResults.length === 0 ? (
                    <div className="p-4 text-xs text-slate-500">No matching records found.</div>
                  ) : (
                    searchResults.map((item, idx) => (
                      <button
                        key={`${item.category}-${item.id}-${idx}`}
                        type="button"
                        onClick={() => {
                          setSearchOpen(false)
                          setSearchQuery('')
                          navigate(item.route)
                        }}
                        className="w-full text-left px-4 py-2.5 hover:bg-slate-50 dark:hover:bg-navy-800 border-b last:border-0 border-slate-100 dark:border-navy-800"
                      >
                        <div className="flex items-center justify-between gap-2">
                          <span className="text-sm font-medium text-navy-900 dark:text-white truncate">
                            {item.title}
                          </span>
                          <span className="text-[10px] uppercase font-semibold px-1.5 py-0.5 rounded bg-slate-100 dark:bg-navy-700 text-slate-600 dark:text-slate-300">
                            {item.category}
                          </span>
                        </div>
                        <div className="text-xs text-slate-500 dark:text-slate-400 truncate">
                          {item.subtitle}
                        </div>
                      </button>
                    ))
                  )}
                </div>
              )}
            </div>
          </div>

          {/* Right Controls */}
          <div className="flex items-center gap-2">
            {/* Theme Toggle */}
            <button
              type="button"
              onClick={toggleTheme}
              className="p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
              aria-label="Toggle theme"
              title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            >
              {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
            </button>

            {/* Notifications Bell */}
            <div ref={notifRef} className="relative">
              <button
                type="button"
                onClick={() => setNotifOpen(!notifOpen)}
                className="relative p-2 rounded-lg text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800"
                aria-label="Notifications"
              >
                <Bell className="w-5 h-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 min-w-[16px] h-4 px-1 rounded-full bg-rose-600 text-white text-[10px] font-bold flex items-center justify-center">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 mt-2 w-80 sm:w-96 bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-xl z-40 overflow-hidden">
                  <div className="px-4 py-3 border-b border-slate-200 dark:border-navy-700 flex items-center justify-between">
                    <span className="text-sm font-semibold text-navy-900 dark:text-white">
                      Notifications ({unreadCount} unread)
                    </span>
                    <button
                      type="button"
                      onClick={markAllRead}
                      className="text-xs font-medium text-blue-600 hover:underline"
                    >
                      Mark all read
                    </button>
                  </div>
                  <div className="px-3 py-2 border-b border-slate-100 dark:border-navy-800 flex gap-1 overflow-x-auto">
                    {['all', 'project_delay', 'quality_issue', 'certification_expiry'].map((cat) => (
                      <button
                        key={cat}
                        type="button"
                        onClick={() => setNotifCategory(cat)}
                        className={`px-2 py-0.5 rounded text-[11px] font-medium whitespace-nowrap ${
                          notifCategory === cat
                            ? 'bg-navy-900 text-white dark:bg-blue-600'
                            : 'bg-slate-100 dark:bg-navy-800 text-slate-600 dark:text-slate-300'
                        }`}
                      >
                        {cat.replace(/_/g, ' ')}
                      </button>
                    ))}
                  </div>
                  <div className="max-h-80 overflow-y-auto divide-y divide-slate-100 dark:divide-navy-800">
                    {notifications.length === 0 ? (
                      <div className="p-6 text-center text-xs text-slate-500">No notifications.</div>
                    ) : (
                      notifications.map((n) => (
                        <div
                          key={n.id}
                          onClick={() => !n.is_read && markRead(n.id)}
                          className={`px-4 py-3 cursor-pointer hover:bg-slate-50 dark:hover:bg-navy-800 ${
                            !n.is_read ? 'bg-blue-50/50 dark:bg-navy-800/50' : ''
                          }`}
                        >
                          <div className="flex items-center justify-between gap-2">
                            <span className="text-xs font-semibold text-navy-900 dark:text-white">
                              {n.title}
                            </span>
                            <StatusBadge status={n.severity} />
                          </div>
                          <p className="mt-1 text-xs text-slate-600 dark:text-slate-300">{n.message}</p>
                        </div>
                      ))
                    )}
                  </div>
                </div>
              )}
            </div>

            {/* User Profile Dropdown */}
            <div ref={userMenuRef} className="relative">
              <button
                type="button"
                onClick={() => setUserMenuOpen(!userMenuOpen)}
                className="flex items-center gap-2.5 pl-2 pr-3 py-1.5 rounded-lg hover:bg-slate-100 dark:hover:bg-navy-800"
              >
                <div className="w-8 h-8 rounded-full bg-navy-900 dark:bg-blue-600 text-white text-xs font-bold flex items-center justify-center">
                  {user?.full_name
                    ?.split(' ')
                    .map((w) => w[0])
                    .slice(0, 2)
                    .join('')}
                </div>
                <div className="hidden md:block text-left leading-tight">
                  <div className="text-xs font-semibold text-navy-900 dark:text-white">
                    {user?.full_name}
                  </div>
                  <div className="text-[11px] text-slate-500 dark:text-slate-400">
                    {user?.role_name}
                  </div>
                </div>
              </button>

              {userMenuOpen && (
                <div className="absolute right-0 mt-2 w-56 bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-xl z-40 py-1.5">
                  <Link
                    to="/profile"
                    onClick={() => setUserMenuOpen(false)}
                    className="flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-navy-800"
                  >
                    <UserIcon className="w-4 h-4" /> Profile
                  </Link>
                  <Link
                    to="/settings"
                    onClick={() => setUserMenuOpen(false)}
                    className="flex items-center gap-2.5 px-4 py-2 text-sm text-slate-700 dark:text-slate-200 hover:bg-slate-50 dark:hover:bg-navy-800"
                  >
                    <Settings className="w-4 h-4" /> Settings
                  </Link>
                  <div className="my-1 border-t border-slate-100 dark:border-navy-800" />
                  <button
                    type="button"
                    onClick={handleLogout}
                    className="w-full flex items-center gap-2.5 px-4 py-2 text-sm text-rose-600 hover:bg-rose-50 dark:hover:bg-rose-950/30"
                  >
                    <LogOut className="w-4 h-4" /> Logout
                  </button>
                </div>
              )}
            </div>
          </div>
        </header>

        {/* Breadcrumb */}
        <div className="px-4 lg:px-6 py-2.5 bg-white/60 dark:bg-navy-900/40 border-b border-slate-200 dark:border-navy-800 flex items-center gap-2 text-xs text-slate-500 dark:text-slate-400">
          <Link to="/dashboard" className="hover:text-navy-900 dark:hover:text-white">
            FactoryIQ
          </Link>
          <ChevronRight className="w-3.5 h-3.5" />
          <span className="font-medium text-navy-900 dark:text-white">{breadcrumbLabel}</span>
        </div>

        {/* Main Content */}
        <main className="flex-1 p-4 lg:p-6 max-w-[1600px] w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  )
}
