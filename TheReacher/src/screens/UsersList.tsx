import React, { useMemo, useState } from 'react'
import { getMockTemplates } from '../data/mockData'

type User = {
  id: number
  fname: string
  lname: string
  email: string
  lastSent?: string | null
}

const makeMock = (n: number) => {
  const arr: User[] = []
  for (let i = 1; i <= n; i++) {
    arr.push({
      id: i,
      fname: `First${i}`,
      lname: `Last${i}`,
      email: `user${i}@example.com`,
      lastSent: i % 3 === 0 ? new Date(Date.now() - i * 3600 * 1000).toISOString() : null,
    })
  }
  return arr
}

export const UsersList = () => {
  const [users, setUsers] = useState<User[]>(() => makeMock(23))
  const [query, setQuery] = useState('')
  const [page, setPage] = useState(1)
  const pageSize = 6

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return users
    return users.filter(
      (u) =>
        u.fname.toLowerCase().includes(q) ||
        u.lname.toLowerCase().includes(q) ||
        u.email.toLowerCase().includes(q)
    )
  }, [users, query])

  const totalPages = Math.max(1, Math.ceil(filtered.length / pageSize))
  const pageItems = filtered.slice((page - 1) * pageSize, page * pageSize)

  const handleSend = (u: User) => {
    // placeholder: wire to real email action
    console.log('Send to', u.email)
    // open template selector modal flow
    setSelectedToSend(u)
  }

  const goto = (p: number) => setPage(Math.min(Math.max(1, p), totalPages))

  const templates = getMockTemplates()
  const [selectedToSend, setSelectedToSend] = useState<User | null>(null)
  const [selectedTemplateId, setSelectedTemplateId] = useState<number | null>(templates[0]?.id ?? null)

  const confirmSend = () => {
    if (!selectedToSend) return
    const tpl = templates.find((t) => t.id === selectedTemplateId)
    const now = new Date().toISOString()
    setUsers((prev) => prev.map((p) => (p.id === selectedToSend.id ? { ...p, lastSent: now } : p)))
    alert(`Sent using template: ${tpl?.name ?? '—'} to ${selectedToSend.fname} ${selectedToSend.lname}`)
    setSelectedToSend(null)
  }

  const cancelSend = () => setSelectedToSend(null)

  return (
    <div className="users-list">
      <div style={{ display: 'flex', gap: 12, marginBottom: 12 }}>
        <input
          aria-label="Search users"
          placeholder="Search by name or email"
          value={query}
          onChange={(e) => {
            setQuery(e.target.value)
            setPage(1)
          }}
          style={{ flex: 1, padding: '8px 10px', borderRadius: 6, border: '1px solid #d1d5db' }}
        />
      </div>

      <table style={{ width: '100%', borderCollapse: 'collapse' }}>
        <thead>
          <tr style={{ textAlign: 'left', borderBottom: '1px solid #e6eef8' }}>
            <th style={{ padding: '8px' }}>First</th>
            <th style={{ padding: '8px' }}>Last</th>
            <th style={{ padding: '8px' }}>Email</th>
            <th style={{ padding: '8px' }}>Last Sent</th>
            <th style={{ padding: '8px' }}>Action</th>
          </tr>
        </thead>
        <tbody>
          {pageItems.map((u) => (
            <tr key={u.id} style={{ borderBottom: '1px solid #f1f5f9' }}>
              <td style={{ padding: '10px' }}>{u.fname}</td>
              <td style={{ padding: '10px' }}>{u.lname}</td>
              <td style={{ padding: '10px' }}>{u.email}</td>
              <td style={{ padding: '10px' }}>{u.lastSent ? new Date(u.lastSent).toLocaleString() : '—'}</td>
              <td style={{ padding: '10px' }}>
                <button
                  onClick={() => handleSend(u)}
                  style={{ padding: '6px 10px', borderRadius: 6, cursor: 'pointer' }}
                >
                  Send
                </button>
              </td>
            </tr>
          ))}
          {pageItems.length === 0 && (
            <tr>
              <td colSpan={5} style={{ padding: 20, textAlign: 'center' }}>
                No users found
              </td>
            </tr>
          )}
        </tbody>
      </table>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginTop: 16 }}>
        <div style={{ color: '#6b7280' }}>
          Showing {(page - 1) * pageSize + 1} - {Math.min(page * pageSize, filtered.length)} of {filtered.length}
        </div>

        <div style={{ display: 'flex', gap: 8, alignItems: 'center' }}>
          <button onClick={() => goto(page - 1)} disabled={page === 1} style={{ padding: '6px 10px' }}>
            Prev
          </button>

          {Array.from({ length: totalPages }).map((_, i) => (
            <button
              key={i}
              onClick={() => goto(i + 1)}
              style={{
                padding: '6px 10px',
                borderRadius: 6,
                background: page === i + 1 ? '#e2e8f0' : 'transparent',
              }}
            >
              {i + 1}
            </button>
          ))}

          <button onClick={() => goto(page + 1)} disabled={page === totalPages} style={{ padding: '6px 10px' }}>
            Next
          </button>
        </div>
      </div>

      {selectedToSend && (
        <div style={{ position: 'fixed', inset: 0, background: 'rgba(0,0,0,0.3)', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
          <div style={{ width: 480, background: '#fff', padding: 18, borderRadius: 8, boxShadow: '0 8px 24px rgba(0,0,0,0.2)' }}>
            <h3 style={{ marginTop: 0 }}>Send to {selectedToSend.fname} {selectedToSend.lname}</h3>
            <div style={{ marginBottom: 12 }}>
              <label style={{ display: 'block', marginBottom: 6 }}>Choose Template</label>
              <select value={selectedTemplateId ?? ''} onChange={(e) => setSelectedTemplateId(Number(e.target.value))} style={{ width: '100%', padding: 8 }}>
                {templates.map((t) => (
                  <option key={t.id} value={t.id}>
                    {t.name}
                  </option>
                ))}
              </select>
            </div>
            <div style={{ display: 'flex', gap: 8, justifyContent: 'flex-end' }}>
              <button onClick={cancelSend} style={{ padding: '8px 12px' }}>Cancel</button>
              <button onClick={confirmSend} style={{ padding: '8px 12px' }}>Send</button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
