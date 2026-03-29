import { BrowserRouter, Routes, Route } from 'react-router-dom';
import { useTheme } from './hooks/useTheme';
import Navbar from './components/Navbar';
import LandingPage from './pages/LandingPage';
import ScanProgressPage from './pages/ScanProgressPage';
import ReportPage from './pages/ReportPage';
import VerificationPage from './pages/VerificationPage';

function App() {
  const { theme, toggle } = useTheme();

  return (
    <BrowserRouter>
      <div className="min-h-screen bg-gray-50 dark:bg-gray-950 text-gray-900 dark:text-gray-100 transition-colors duration-200">
        <Navbar theme={theme} onToggleTheme={toggle} />
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/scan/:scanId" element={<ScanProgressPage />} />
          <Route path="/report/:scanId" element={<ReportPage />} />
          <Route path="/verify/:badgeId" element={<VerificationPage />} />
        </Routes>
      </div>
    </BrowserRouter>
  );
}

export default App;
