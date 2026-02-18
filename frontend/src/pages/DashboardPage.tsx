import { useState } from "react";
import { getAbsent, getCheckedIn, getStats } from "../api";
import type { AbsentResponse, CheckedInResponse, StatsResponse } from "../types";

export default function DashboardPage() {
  const [eventId, setEventId] = useState("orientation-2026");
  const [stats, setStats] = useState<StatsResponse | null>(null);
  const [absent, setAbsent] = useState<AbsentResponse | null>(null);
  const [checkedIn, setCheckedIn] = useState<CheckedInResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function loadDashboard(): Promise<void> {
    if (!eventId.trim()) return;
    setLoading(true);
    setError(null);
    try {
      const [statsData, absentData, checkedInData] = await Promise.all([
        getStats(eventId.trim()),
        getAbsent(eventId.trim()),
        getCheckedIn(eventId.trim())
      ]);
      setStats(statsData);
      setAbsent(absentData);
      setCheckedIn(checkedInData);
    } catch (err: any) {
      setError(err?.response?.data?.detail || "Failed to load dashboard data");
    } finally {
      setLoading(false);
    }
  }

  return (
    <section className="card">
      <h2>Dashboard</h2>
      <label htmlFor="dashboardEventId">Event ID</label>
      <input
        id="dashboardEventId"
        value={eventId}
        onChange={(e) => setEventId(e.target.value)}
        placeholder="e.g. orientation-2026"
      />
      <div className="buttons">
        <button onClick={() => void loadDashboard()} disabled={loading}>
          {loading ? "Loading..." : "Refresh"}
        </button>
      </div>

      {error && <p className="feedback error">❌ {error}</p>}

      {stats && (
        <div className="stats-grid">
          <div className="stat-box">
            <span>Total checked in</span>
            <strong>{stats.total_checked_in}</strong>
          </div>
          <div className="stat-box">
            <span>Total roster</span>
            <strong>{stats.total_roster}</strong>
          </div>
          <div className="stat-box">
            <span>Absent</span>
            <strong>{stats.absent_count}</strong>
          </div>
        </div>
      )}

      <h3>Checked-in students</h3>
      {!checkedIn ? (
        <p className="muted">Click Refresh to load checked-in students</p>
      ) : checkedIn.checked_in_students.length === 0 ? (
        <p className="muted">Nobody checked in yet</p>
      ) : (
        <ul className="scan-list">
          {checkedIn.checked_in_students.map((student) => (
            <li key={`${student.student_id}-${student.timestamp}`}>
              <strong>{student.student_id}</strong> {student.name ? `- ${student.name}` : ""} -{" "}
              {student.timestamp}
            </li>
          ))}
        </ul>
      )}

      <h3>Absent students</h3>
      {!absent ? (
        <p className="muted">Click Refresh to load absent list</p>
      ) : absent.message ? (
        <p className="muted">{absent.message}</p>
      ) : absent.absent_students.length === 0 ? (
        <p className="muted">Nobody absent</p>
      ) : (
        <ul className="scan-list">
          {absent.absent_students.map((student) => (
            <li key={student.student_id}>
              <strong>{student.student_id}</strong> {student.name ? `- ${student.name}` : ""}
            </li>
          ))}
        </ul>
      )}
    </section>
  );
}
