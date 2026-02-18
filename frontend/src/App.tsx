import { NavLink, Navigate, Route, Routes } from "react-router-dom";
import ScannerPage from "./pages/ScannerPage";
import DashboardPage from "./pages/DashboardPage";

export default function App() {
  return (
    <div className="app">
      <header className="header">
        <h1>EntryBee</h1>
        <nav>
          <NavLink to="/scanner">Scanner</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
        </nav>
      </header>
      <main className="content">
        <Routes>
          <Route path="/" element={<Navigate to="/scanner" replace />} />
          <Route path="/scanner" element={<ScannerPage />} />
          <Route path="/dashboard" element={<DashboardPage />} />
        </Routes>
      </main>
    </div>
  );
}
