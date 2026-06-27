import { BrowserRouter as Router, Routes, Route } from 'react-router-dom';
import { Toaster } from 'sonner';
import Login from './screens/Login';
import LandingPage from './screens/LandingPage';
import Dashboard from './screens/Dashboard';
import AdminDashboard from './screens/AdminDashboard';
import ReportMissing from './screens/ReportMissing';
import ReportFound from './screens/ReportFound';
import ReportSighting from './screens/ReportSighting';
import MobileSighting from './screens/MobileSighting';
import Matches from './screens/Matches';
import MatchReview from './screens/MatchReview';
import Notifications from './screens/Notifications';
import CasesList from './screens/CasesList';
import CaseDetails from './screens/CaseDetails';
import DevTestPanel from './screens/DevTestPanel';
import ApiReference from './screens/ApiReference';
import Chatbot from './components/Chatbot';

export default function App() {
  return (
    <Router>
      <Routes>
        <Route path="/" element={<Login />} />
        <Route path="/landing" element={<LandingPage />} />
        <Route path="/dashboard" element={<Dashboard />} />
        <Route path="/admin" element={<AdminDashboard />} />
        <Route path="/report-missing" element={<ReportMissing />} />
        <Route path="/report-found" element={<ReportFound />} />
        <Route path="/report-sighting" element={<ReportSighting />} />
        <Route path="/mobile-sighting" element={<MobileSighting />} />
        <Route path="/matches" element={<Matches />} />
        <Route path="/matches/:id" element={<MatchReview />} />
        <Route path="/notifications" element={<Notifications />} />
        <Route path="/cases" element={<CasesList />} />
        <Route path="/cases/:id" element={<CaseDetails />} />
        <Route path="/dev-test" element={<DevTestPanel />} />
        <Route path="/api-reference" element={<ApiReference />} />
      </Routes>
      <Chatbot />
      <Toaster position="top-right" />
    </Router>
  );
}
