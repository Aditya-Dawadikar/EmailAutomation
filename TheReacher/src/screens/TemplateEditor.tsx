import React, { useMemo, useState } from 'react'
import { getMockResumes } from '../data/mockData'
import { getMockTemplates } from '../data/mockData'

type Template = {
  id: number
  name: string
  description?: string
  subject: string
  body: string
  resume_version_id?: number
}


const replacePlaceholders = (text: string) => {
  return text
    .replace(/\{first_name\}/g, 'Jane')
    .replace(/\{last_name\}/g, 'Doe')
    .replace(/\{resume_version_id\}/g, '1')
}

const TemplateEditor: React.FC = () => {
  const [templates, setTemplates] = useState(() => getMockTemplates())
  const [selectedId, setSelectedId] = useState<number | null>(templates[0]?.id ?? null)
  const [showCreate, setShowCreate] = useState(false)

  // create form state
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [subject, setSubject] = useState('Hello {first_name} {last_name}')
  const [body, setBody] = useState('How are you doing {first_name} {last_name}')
  const [resumeVersionId, setResumeVersionId] = useState<string>('')

  const resumeOptions = getMockResumes()

  const selected = useMemo(() => templates.find((t) => t.id === selectedId) ?? null, [templates, selectedId])
  const attachedResume = selected
    ? resumeOptions.find((r) => r.id === selected.resume_version_id) ?? null
    : null

  const handleCreate = (e: React.FormEvent) => {
    e.preventDefault()
    const newT: Template = {
      id: Math.max(0, ...templates.map((t) => t.id)) + 1,
      name: name || 'Untitled',
      description,
      subject,
      body,
      resume_version_id: resumeVersionId === '' ? undefined : Number(resumeVersionId),
    }
    setTemplates((s) => [newT, ...s])
    setSelectedId(newT.id)
    setShowCreate(false)
    // reset form
    setName('')
    setDescription('')
    setSubject('Hello {first_name} {last_name}')
    setBody('How are you doing {first_name} {last_name}')
    setResumeVersionId('')
  }

  return (
    <div style={{ display: 'flex', gap: 24, height: '100%' }}>
      <aside style={{ width: 360 }}>
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2>Templates</h2>
          <button onClick={() => setShowCreate((s) => !s)} style={{ padding: '6px 10px' }}>
            {showCreate ? 'Close' : 'Create Template'}
          </button>
        </div>

        {showCreate ? (
          <form onSubmit={handleCreate}>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 8 }}>
              <label>
                Name
                <input value={name} onChange={(e) => setName(e.target.value)} style={{ width: '100%', padding: 8 }} />
              </label>

              <label>
                Description
                <input value={description} onChange={(e) => setDescription(e.target.value)} style={{ width: '100%', padding: 8 }} />
              </label>

              <label>
                Subject
                <input value={subject} onChange={(e) => setSubject(e.target.value)} style={{ width: '100%', padding: 8 }} />
              </label>

              <label>
                Body
                <textarea value={body} onChange={(e) => setBody(e.target.value)} rows={6} style={{ width: '100%', padding: 8 }} />
              </label>

              <label>
                Attach Resume
                <select
                  value={resumeVersionId}
                  onChange={(e) => setResumeVersionId(e.target.value)}
                  style={{ width: '100%', padding: 8 }}
                >
                  <option value="">None</option>
                  {resumeOptions.map((r) => (
                    <option key={r.id} value={String(r.id)}>
                      {r.name} {r.version ? `(${r.version})` : ''}
                    </option>
                  ))}
                </select>
              </label>

              <div style={{ display: 'flex', gap: 8 }}>
                <button type="submit" style={{ padding: '8px 12px' }}>
                  Create
                </button>
                <button type="button" onClick={() => setShowCreate(false)} style={{ padding: '8px 12px' }}>
                  Cancel
                </button>
              </div>
            </div>
          </form>
        ) : (
          <div style={{ marginTop: 8 }}>
            <ul style={{ listStyle: 'none', padding: 0, margin: 0, display: 'flex', flexDirection: 'column', gap: 8 }}>
              {templates.map((t) => (
                <li key={t.id}>
                  <button
                    onClick={() => setSelectedId(t.id)}
                    style={{
                      width: '100%',
                      textAlign: 'left',
                      padding: 12,
                      borderRadius: 6,
                      background: t.id === selectedId ? '#eef2ff' : 'transparent',
                      border: '1px solid #e6eef8',
                      cursor: 'pointer',
                    }}
                  >
                    <div style={{ fontWeight: 600 }}>{t.name}</div>
                    <div style={{ color: '#6b7280', fontSize: 13 }}>{t.description}</div>
                  </button>
                </li>
              ))}
            </ul>
          </div>
        )}
      </aside>

      <section style={{ flex: 1, borderLeft: '1px solid #e6eef8', paddingLeft: 16 }}>
        {selected ? (
          <div>
            <h3 style={{ marginTop: 0 }}>{selected.name}</h3>
            <div style={{ color: '#6b7280', marginBottom: 12 }}>{selected.description}</div>

            <h4>Subject Preview</h4>
            <div style={{ padding: 12, background: '#fff', borderRadius: 6, border: '1px solid #e6eef8' }}>
              {replacePlaceholders(selected.subject)}
            </div>

            <h4 style={{ marginTop: 16 }}>Body Preview</h4>
            <div style={{ padding: 12, background: '#fff', borderRadius: 6, border: '1px solid #e6eef8', whiteSpace: 'pre-wrap' }}>
              {replacePlaceholders(selected.body)}
            </div>

            <div style={{ marginTop: 18, color: '#9ca3af' }}>
              Resume Version: {selected.resume_version_id ?? '—'}
            </div>

            <h4 style={{ marginTop: 18 }}>Attached Resume</h4>
            {attachedResume ? (
              attachedResume.url ? (
                <div style={{ height: 480, marginTop: 8 }}>
                  <iframe title={`Resume ${attachedResume.name}`} src={attachedResume.url} style={{ width: '100%', height: '100%', border: 0 }} />
                </div>
              ) : (
                <div style={{ marginTop: 8, padding: 12, border: '1px solid #e6eef8', borderRadius: 6 }}>
                  <div style={{ fontWeight: 600 }}>{attachedResume.name}</div>
                  <div style={{ color: '#6b7280' }}>{attachedResume.description}</div>
                  <div style={{ marginTop: 8, color: '#9ca3af' }}>No preview available for this resume.</div>
                </div>
              )
            ) : (
              <div style={{ marginTop: 8, color: '#6b7280' }}>No resume attached to this template.</div>
            )}
          </div>
        ) : (
          <div>Select or create a template to preview.</div>
        )}
      </section>
    </div>
  )
}

export default TemplateEditor