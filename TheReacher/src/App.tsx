import React, { useState } from 'react'
import './App.css'
import VerticalNav from './components/VerticalNav'
import { UsersList } from './screens/UsersList'
import ResumeList from './screens/ResumeList'
import TemplateEditor from './screens/TemplateEditor'

type RouteKey = 'users' | 'resumes' | 'templates'

function App() {
  const [route, setRoute] = useState<RouteKey>('users')

  const renderMain = () => {
    switch (route) {
      case 'users':
        return <UsersList />
      case 'resumes':
        return <ResumeList />
      case 'templates':
        return <TemplateEditor />
      default:
        return <UsersList />
    }
  }

  return (
    <div className="app-container">
      <VerticalNav selected={route} onSelect={(r) => setRoute(r as RouteKey)} />
      <main className="main">{renderMain()}</main>
    </div>
  )
}

export default App
