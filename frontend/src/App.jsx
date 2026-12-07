import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Landing from './screens/Landing'
import CompanySearch from './screens/CompanySearch'
import CompanyProfile from './screens/CompanyProfile'
import RatioBreakdown from './screens/RatioBreakdown'
import SectorComparison from './screens/SectorComparison'
import TimeTravelHistory from './screens/TimeTravelHistory'
import CaseStudies from './screens/CaseStudies'
import DataLimitations from './screens/DataLimitations'

export default function App() {
  return (
    <BrowserRouter>
      <Layout>
        <Routes>
          <Route path="/"                                 element={<Landing />} />
          <Route path="/companies"                        element={<CompanySearch />} />
          <Route path="/company/:id"                      element={<CompanyProfile />} />
          <Route path="/company/:id/ratios/:fy"           element={<RatioBreakdown />} />
          <Route path="/company/:id/history"              element={<TimeTravelHistory />} />
          <Route path="/sector"                           element={<SectorComparison />} />
          <Route path="/sector/:sector/:fy"               element={<SectorComparison />} />
          <Route path="/case-studies"                     element={<CaseStudies />} />
          <Route path="/data-limitations"                 element={<DataLimitations />} />
        </Routes>
      </Layout>
    </BrowserRouter>
  )
}
