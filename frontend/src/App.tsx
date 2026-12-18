import { Route, Routes } from 'react-router-dom'
import Navbar from './components/Navbar'
import Configure from './pages/Configure'
import History from './pages/History'
import Landing from './pages/Landing'
import Report from './pages/Report'
import Room from './pages/Room'
import Upload from './pages/Upload'

export default function App() {
  return (
    <>
      <Navbar />
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/upload" element={<Upload />} />
        <Route path="/configure" element={<Configure />} />
        <Route path="/interview/:sid" element={<Room />} />
        <Route path="/report/:sid" element={<Report />} />
        <Route path="/history" element={<History />} />
        <Route path="*" element={<Landing />} />
      </Routes>
    </>
  )
}
