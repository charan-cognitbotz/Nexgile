import { useEffect, useState } from 'react'
import { BookOpen, Check, Download, MessageSquare, Package, Upload, X } from 'lucide-react'
import api from '../../services/api'
import { useAuth } from '../../context/AuthContext'
import StatusBadge from '../../components/ui/StatusBadge'
import Modal from '../../components/ui/Modal'

export default function CollaborationPage() {
  const { hasPermission } = useAuth()
  const canWrite = hasPermission('documents:write')

  const [tab, setTab] = useState('documents')
  const [docs, setDocs] = useState([])
  const [selectedIds, setSelectedIds] = useState([])
  const [comments, setComments] = useState([])
  const [commentBody, setCommentBody] = useState('')
  const [kbArticles, setKbArticles] = useState([])
  const [kbSearch, setKbSearch] = useState('')
  const [error, setError] = useState('')
  const [feedback, setFeedback] = useState('')

  const [uploadModal, setUploadModal] = useState(false)
  const [uploadForm, setUploadForm] = useState({ doc_number: '', title: '', category: 'engineering', change_notes: 'Initial upload' })
  const [fileObj, setFileObj] = useState(null)

  const loadAll = async () => {
    const [d, c, kb] = await Promise.all([
      api.get('/documents'),
      api.get('/documents/comments/list', { params: { entity_type: 'project', entity_id: 1 } }),
      api.get('/documents/knowledge-base/list', { params: { search: kbSearch || undefined } }),
    ])
    setDocs(d.data)
    setComments(c.data)
    setKbArticles(kb.data)
  }

  useEffect(() => {
    loadAll()
  }, [kbSearch])

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!fileObj) return
    setError('')
    try {
      const fd = new FormData()
      fd.append('doc_number', uploadForm.doc_number)
      fd.append('title', uploadForm.title)
      fd.append('category', uploadForm.category)
      fd.append('change_notes', uploadForm.change_notes)
      fd.append('file', fileObj)
      await api.post('/documents/upload', fd, { headers: { 'Content-Type': 'multipart/form-data' } })
      setUploadModal(false)
      setFileObj(null)
      setFeedback('Document uploaded and submitted for review.')
      loadAll()
    } catch (err) {
      setError(err.response?.data?.detail || 'Upload failed.')
    }
  }

  const updateApproval = async (id, approval_status) => {
    await api.patch(`/documents/${id}/approval`, { approval_status })
    loadAll()
  }

  const downloadDoc = async (doc) => {
    try {
      const res = await api.get(`/documents/${doc.id}/download`, { responseType: 'blob' })
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `${doc.doc_number}_v${doc.current_version}`)
      document.body.appendChild(link)
      link.click()
      link.remove()
    } catch (err) {
      alert(err.response?.data?.detail || 'No uploaded file attached to this record.')
    }
  }

  const downloadBulkZip = async () => {
    const ids = selectedIds.length > 0 ? selectedIds : docs.map((d) => d.id)
    const res = await api.post('/documents/bulk-package', { document_ids: ids }, { responseType: 'blob' })
    const url = window.URL.createObjectURL(new Blob([res.data]))
    const link = document.createElement('a')
    link.href = url
    link.setAttribute('download', 'factoryiq_document_package.zip')
    document.body.appendChild(link)
    link.click()
    link.remove()
  }

  const postComment = async (e) => {
    e.preventDefault()
    if (!commentBody.trim()) return
    await api.post('/documents/comments', { entity_type: 'project', entity_id: 1, body: commentBody })
    setCommentBody('')
    loadAll()
  }

  const toggleSelect = (id) => {
    setSelectedIds((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]))
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold text-navy-900 dark:text-white">Collaboration &amp; Documents</h1>
          <p className="text-xs text-slate-500">Version-controlled documents, approvals, bulk ZIP packages, discussions &amp; Knowledge Base</p>
        </div>
        <div className="flex gap-2">
          <button type="button" onClick={downloadBulkZip} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg border border-slate-300 dark:border-navy-700 text-xs font-semibold">
            <Package className="w-4 h-4" /> Bulk ZIP ({selectedIds.length || 'All'})
          </button>
          {canWrite && (
            <button type="button" onClick={() => setUploadModal(true)} className="inline-flex items-center gap-1.5 px-3.5 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-xs font-semibold">
              <Upload className="w-4 h-4" /> Upload Document
            </button>
          )}
        </div>
      </div>

      {error && <div className="p-3 rounded-lg bg-rose-50 dark:bg-rose-950/40 text-rose-700 dark:text-rose-300 text-xs">{error}</div>}
      {feedback && <div className="p-3 rounded-lg bg-emerald-50 dark:bg-emerald-950/40 text-emerald-700 dark:text-emerald-300 text-xs">{feedback}</div>}
      <div className="flex gap-2 border-b border-slate-200 dark:border-navy-800 pb-2">
        {[
          ['documents', 'Documents & Approvals'],
          ['discussions', 'Project Discussions'],
          ['kb', 'Knowledge Base'],
        ].map(([k, label]) => (
          <button
            key={k}
            type="button"
            onClick={() => setTab(k)}
            className={`px-3.5 py-1.5 rounded-lg text-xs font-semibold ${
              tab === k ? 'bg-navy-900 text-white dark:bg-blue-600' : 'text-slate-600 dark:text-slate-300 hover:bg-slate-100 dark:hover:bg-navy-800'
            }`}
          >
            {label}
          </button>
        ))}
      </div>

      {tab === 'documents' && (
        <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl shadow-sm overflow-x-auto">
          <table className="w-full text-left border-collapse text-sm">
            <thead>
              <tr className="bg-slate-50 dark:bg-navy-800/70 border-b border-slate-200 dark:border-navy-700 text-xs uppercase text-slate-500">
                <th className="px-4 py-3 w-10">Sel</th>
                <th className="px-4 py-3">Doc #</th>
                <th className="px-4 py-3">Title</th>
                <th className="px-4 py-3">Category</th>
                <th className="px-4 py-3">Rev</th>
                <th className="px-4 py-3">Approval</th>
                <th className="px-4 py-3 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100 dark:divide-navy-800">
              {docs.map((d) => (
                <tr key={d.id}>
                  <td className="px-4 py-3">
                    <input type="checkbox" checked={selectedIds.includes(d.id)} onChange={() => toggleSelect(d.id)} />
                  </td>
                  <td className="px-4 py-3 font-medium">{d.doc_number}</td>
                  <td className="px-4 py-3">{d.title}</td>
                  <td className="px-4 py-3 capitalize">{d.category}</td>
                  <td className="px-4 py-3">v{d.current_version}</td>
                  <td className="px-4 py-3"><StatusBadge status={d.approval_status} /></td>
                  <td className="px-4 py-3 text-right space-x-2">
                    <button type="button" onClick={() => downloadDoc(d)} className="text-blue-600 hover:underline text-xs inline-flex items-center gap-1">
                      <Download className="w-3.5 h-3.5" /> Download
                    </button>
                    {canWrite && d.approval_status === 'in_review' && (
                      <>
                        <button type="button" onClick={() => updateApproval(d.id, 'approved')} className="text-emerald-600 text-xs inline-flex items-center gap-0.5 font-semibold">
                          <Check className="w-3.5 h-3.5" /> Approve
                        </button>
                        <button type="button" onClick={() => updateApproval(d.id, 'rejected')} className="text-rose-600 text-xs inline-flex items-center gap-0.5 font-semibold">
                          <X className="w-3.5 h-3.5" /> Reject
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === 'discussions' && (
        <div className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-6 space-y-4">
          <h3 className="text-sm font-semibold flex items-center gap-2">
            <MessageSquare className="w-4 h-4 text-blue-600" /> Project Discussion Thread
          </h3>
          <form onSubmit={postComment} className="flex gap-2">
            <input
              type="text"
              value={commentBody}
              onChange={(e) => setCommentBody(e.target.value)}
              placeholder="Write a comment or @mention a teammate..."
              className="flex-1 px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
            />
            <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 dark:bg-blue-600 text-white text-sm font-semibold">
              Post
            </button>
          </form>
          <div className="space-y-3">
            {comments.map((c) => (
              <div key={c.id} className="p-3 rounded-lg bg-slate-50 dark:bg-navy-800 text-sm">
                <div className="flex justify-between text-xs text-slate-500 mb-1">
                  <span className="font-semibold text-navy-900 dark:text-white">{c.author_name}</span>
                  <span>{new Date(c.created_at).toLocaleString()}</span>
                </div>
                <p>{c.body}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {tab === 'kb' && (
        <div className="space-y-4">
          <input
            type="text"
            value={kbSearch}
            onChange={(e) => setKbSearch(e.target.value)}
            placeholder="Search Knowledge Base articles..."
            className="w-full max-w-md px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800"
          />
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            {kbArticles.map((art) => (
              <div key={art.id} className="bg-white dark:bg-navy-900 border border-slate-200 dark:border-navy-700 rounded-xl p-5 space-y-2">
                <div className="flex items-center justify-between">
                  <span className="text-[11px] uppercase font-semibold text-blue-600">{art.category.replace(/_/g, ' ')}</span>
                  <BookOpen className="w-4 h-4 text-slate-400" />
                </div>
                <h4 className="font-bold text-sm text-navy-900 dark:text-white">{art.title}</h4>
                <p className="text-xs text-slate-600 dark:text-slate-300">{art.content}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      <Modal open={uploadModal} onClose={() => setUploadModal(false)} title="Upload Document">
        <form onSubmit={handleUpload} className="space-y-3">
          <input type="text" required placeholder="DOC-ENG-XXX" value={uploadForm.doc_number} onChange={(e) => setUploadForm({ ...uploadForm, doc_number: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <input type="text" required placeholder="Document Title" value={uploadForm.title} onChange={(e) => setUploadForm({ ...uploadForm, title: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800" />
          <select value={uploadForm.category} onChange={(e) => setUploadForm({ ...uploadForm, category: e.target.value })} className="w-full px-3 py-2 text-sm rounded-lg border border-slate-300 dark:border-navy-700 bg-white dark:bg-navy-800">
            {['engineering', 'quality', 'evidence', 'compliance', 'knowledge_base'].map((c) => <option key={c} value={c}>{c}</option>)}
          </select>
          <input type="file" required onChange={(e) => setFileObj(e.target.files?.[0] || null)} className="w-full text-xs" />
          <button type="submit" className="px-4 py-2 rounded-lg bg-navy-900 text-white text-sm font-semibold">Upload &amp; Submit for Review</button>
        </form>
      </Modal>
    </div>
  )
}
