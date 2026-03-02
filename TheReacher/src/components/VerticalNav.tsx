import React from 'react'

type Props = {
  selected: string
  onSelect: (key: string) => void
}

const items: { key: string; label: string }[] = [
  { key: 'users', label: 'Users' },
  { key: 'resumes', label: 'My Resumes' },
  { key: 'templates', label: 'My Templates' },
]

const VerticalNav: React.FC<Props> = ({ selected, onSelect }) => {
  return (
    <nav className="sidebar" aria-label="Main navigation">
      <div className="sidebar-header">TheReacher</div>
      <ul className="nav-list">
        {items.map((it) => (
          <li key={it.key}>
            <button
              className={`nav-item ${selected === it.key ? 'active' : ''}`}
              onClick={() => onSelect(it.key)}
              aria-current={selected === it.key ? 'page' : undefined}
            >
              {it.label}
            </button>
          </li>
        ))}
      </ul>
    </nav>
  )
}

export default VerticalNav
