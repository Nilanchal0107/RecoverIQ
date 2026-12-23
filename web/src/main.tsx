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
import Sentiment from './pages/Sentiment'
import Reports from './pages/Reports'
import SignIn from './pages/SignIn'
import Landing from './pages/Landing'
import AuditLog from './pages/AuditLog'
import UsersRoute from './pages/UsersRoute'
import Allocation from './pages/Allocation'
import Imports from './pages/Imports'
import Rules from './pages/Rules'
import PinCodes from './pages/PinCodes'
import Agencies from './pages/Agencies'
import Settings from './pages/Settings'
import DemoInbox from './pages/DemoInbox'
import Payments from './pages/Payments'
import Visits from './pages/Visits'
import FollowUps from './pages/FollowUps'

ReactDOM.createRoot(document.getElementById('root')!).render(
  <React.StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="welcome" element={<Landing />} />
        <Route path="signin" element={<SignIn />} />
        <Route element={<Layout />}>
          <Route index element={<Overview />} />
          <Route path="queue" element={<Queue />} />
          <Route path="cases/:id" element={<CaseDetail />} />
          <Route path="allocation" element={<Allocation />} />
          <Route path="payments" element={<Payments />} />
          <Route path="visits" element={<Visits />} />
          <Route path="escalations" element={<FollowUps />} />
          <Route path="field" element={<Field />} />
          <Route path="compliance" element={<Compliance />} />
          <Route path="agents" element={<Agents />} />
          <Route path="sentiment" element={<Sentiment />} />
          <Route path="reports" element={<Reports />} />
          <Route path="audit" element={<AuditLog />} />
          <Route path="users" element={<UsersRoute />} />
          <Route path="imports" element={<Imports />} />
          <Route path="rules" element={<Rules />} />
          <Route path="pincodes" element={<PinCodes />} />
          <Route path="agencies" element={<Agencies />} />
          <Route path="settings" element={<Settings />} />
          <Route path="demo-inbox" element={<DemoInbox />} />
        </Route>
      </Routes>
    </BrowserRouter>
  </React.StrictMode>,
)
