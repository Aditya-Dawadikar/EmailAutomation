import React, { useEffect, useMemo, useState } from 'react'
import { getMockResumes, Resume } from '../data/mockData'

const ResumeList = () => {
  const [resumes, setResumes] = useState<Resume[]>(() => getMockResumes())
  const [selectedId, setSelectedId] = useState<number | null>(resumes[0]?.id ?? null)
  const [showUpload, setShowUpload] = useState(false)

  // upload form state
  const [file, setFile] = useState<File | null>(null)
  const [name, setName] = useState('')
  const [version, setVersion] = useState('')
  const [description, setDescription] = useState('')
  const [uploading, setUploading] = useState(false)
  const [message, setMessage] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    if (resumes.length && selectedId === null) setSelectedId(resumes[0].id)
  }, [resumes, selectedId])

  const selected = useMemo(() => resumes.find((r) => r.id === selectedId) ?? null, [resumes, selectedId])

  const handleFile = (e: React.ChangeEvent<HTMLInputElement>) => {
    setError(null)
    const f = e.target.files && e.target.files[0]
    if (!f) {
      setFile(null)
      return
    }
    if (f.type !== 'application/pdf' && !f.name.toLowerCase().endsWith('.pdf')) {
      setError('Only PDF files are allowed')
      setFile(null)
      return
    }
    setFile(f)
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()
    setMessage(null)
    setError(null)
    if (!file) {
      setError('Please select a PDF to upload')
      return
    }
    if (!name.trim()) {
      setError('Please provide a name for the resume')
      return
    }

    const fd = new FormData()
    fd.append('file', file)
    fd.append('name', name)
    fd.append('version', version)
    fd.append('description', description)

    try {
      setUploading(true)
      // Optionally send to server
      // const res = await fetch('/api/resumes', { method: 'POST', body: fd })
      // handle response accordingly

      // For local preview, create a blob URL and add to list
      const url = URL.createObjectURL(file)
      const next: Resume = {
        id: Math.max(0, ...resumes.map((r) => r.id)) + 1,
        name,
        version,
        description,
        url,
      }
      setResumes((s) => [next, ...s])
      setSelectedId(next.id)
      setShowUpload(false)
      setMessage('Resume uploaded (preview available locally)')
      setFile(null)
      setName('')
      setVersion('')
      setDescription('')
    } catch (err: any) {
      setError(err?.message || 'Upload error')
    } finally {
      setUploading(false)
    }
  }

  return (
    <div style={{ display: 'flex', gap: 24, height: '100%' }}>
      <aside style={{ width: 340 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2>My Resumes</h2>
          <button onClick={() => setShowUpload((s) => !s)} style={{ padding: '6px 10px' }}>
            {showUpload ? 'Close' : 'Upload New Resume'}
          </button>
        </div>

        {showUpload ? (
          <form onSubmit={handleSubmit} encType="multipart/form-data">
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <label>
                PDF File
                <input type="file" accept="application/pdf,.pdf" onChange={handleFile} />
              </label>

              <label>
                Name
                <input
                  value={name}
                  onChange={(e) => setName(e.target.value)}
                  placeholder="Resume name"
                  style={{ width: '100%', padding: 8, marginTop: 4 }}
                />
              </label>

              <label>
                Version Name
                <input
                  value={version}
                  onChange={(e) => setVersion(e.target.value)}
                  placeholder="e.g. v1, updated-2026"
                  style={{ width: '100%', padding: 8, marginTop: 4 }}
                />
              </label>

              <label>
                Description
                <textarea
                  value={description}
                  onChange={(e) => setDescription(e.target.value)}
                  rows={3}
                  placeholder="Short description"
                  style={{ width: '100%', padding: 8, marginTop: 4 }}
                />
              </label>

              <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
                <button type="submit" disabled={uploading} style={{ padding: '8px 12px' }}>
                  {uploading ? 'Uploading...' : 'Upload'}
                </button>
                {message && <div style={{ color: 'green' }}>{message}</div>}
                {error && <div style={{ color: 'crimson' }}>{error}</div>}
              </div>
            </div>
          </form>
        ) : (
          <div style={{ marginTop: 8 }}>
            <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 8 }}>
              {resumes.map((r) => (
                <li key={r.id}>
                  <button
                    onClick={() => {
                      setSelectedId(r.id)
                      setShowUpload(false)
                    }}
                    style={{
                      width: '100%',
                      textAlign: 'left',
                      padding: 10,
                      borderRadius: 6,
                      background: r.id === selectedId ? '#eef2ff' : 'transparent',
                      border: '1px solid #e6eef8',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ fontWeight: 600 }}>{r.name}</div>
                    <div style={{ color: '#6b7280', fontSize: 13 }}>{r.description}</div>
                    <div style={{ color: '#9ca3af', fontSize: 12 }}>{r.version}</div>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>

      <section style={{ flex: 1, borderLeft: '1px solid #e6eef8', paddingLeft: 16 }}>
        {selected && selected.url ? (
          <iframe
            title={`Preview ${selected.name}`}
            src={selected.url}
            style={{ width: '100%', height: '100%', border: 0 }}
          />
        ) : selected ? (
          <div>
            <h3 style={{ marginTop: 0 }}>{selected.name}</h3>
            <p style={{ color: '#374151' }}>{selected.description}</p>
            <div style={{ marginTop: 24, color: '#6b7280' }}>
              No preview available. Upload a PDF or select an uploaded resume to preview.
            </div>
          </div>
        ) : (
          <div>Select a resume to preview or upload a new one.</div>
        )}
      </section>
    </div>
  )
}

export default ResumeList