import React from 'react'
import ReactDOM from 'react-dom/client'
import { BrowserRouter, Route, Routes } from 'react-router-dom'
import './styles.css'
import Layout from './components/Layout'
import Overview from './pages/Overview'
import Queue from './pages/Queue'
import CaseDetail from './pages/CaseDetail'
import Field from './pages/Field'
import Compliance from './pages/Compliance'
import Agents from './pages/Agents'
import SignIn from './pages/SignIn'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="signin" element={<SignIn />} />
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="queue" element={<Queue />} />
          <Route path="cases/:id" element={<CaseDetail />} />
          <Route path="field" element={<Field />} />
          <Route path="compliance" element={<Compliance />} />
          <Route path="agents" element={<Agents />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)
