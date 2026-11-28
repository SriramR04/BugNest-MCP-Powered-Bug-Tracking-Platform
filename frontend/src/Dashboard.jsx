import { useCallback, useEffect, useState } from "react";
import { api } from "./api";
import BugModal, { PRIORITIES, STATUSES, badgeClass } from "./BugModal";

export default function Dashboard({ onLogout }) {
  const [bugs, setBugs] = useState([]);
  const [stats, setStats] = useState({ total: 0, pending: 0, in_progress: 0, completed: 0 });
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("");
  const [priority, setPriority] = useState("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [modal, setModal] = useState(null); // { type: "view" | "edit" | "delete", bug }

  const load = useCallback(async () => {
    try {
      const [list, s] = await Promise.all([
        api("/bugs", { params: { q: search.trim(), status, priority } }),
        api("/bugs/stats"),
      ]);
      setBugs(list);
      setStats(s);
      setError("");
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [search, status, priority]);

  useEffect(() => {
    const t = setTimeout(load, 300);
    return () => clearTimeout(t);
  }, [load]);

  async function changeStatus(bug, newStatus) {
    try {
      await api(`/bugs/${bug.id}`, { method: "PUT", body: { status: newStatus } });
      load();
    } catch (e) {
      setError(e.message);
    }
  }

  async function confirmDelete() {
    try {
      await api(`/bugs/${modal.bug.id}`, { method: "DELETE" });
      setModal(null);
      load();
    } catch (e) {
      setError(e.message);
      setModal(null);
    }
  }

  const cards = [
    ["Total Bugs", stats.total],
    ["Pending", stats.pending],
    ["In Progress", stats.in_progress],
    ["Completed", stats.completed],
  ];

  return (
    <div className="page">
      <header>
        <h1>🪺 BugNest</h1>
        <button className="btn" onClick={onLogout}>Log out</button>
      </header>

      <section className="cards">
        {cards.map(([label, n]) => (
          <div className="card stat" key={label}>
            <span className="muted">{label}</span>
            <strong>{n}</strong>
          </div>
        ))}
      </section>

      <section className="card">
        <div className="toolbar">
          <input
            placeholder="Search by title or project…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
          <select value={status} onChange={(e) => setStatus(e.target.value)}>
            <option value="">All statuses</option>
            {STATUSES.map((s) => <option key={s}>{s}</option>)}
          </select>
          <select value={priority} onChange={(e) => setPriority(e.target.value)}>
            <option value="">All priorities</option>
            {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
          </select>
        </div>

        {error && <div className="error">{error}</div>}

        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                <th>Bug Title</th><th>Project Name</th><th>Priority</th><th>Status</th><th>Actions</th>
              </tr>
            </thead>
            <tbody>
              {loading ? (
                <tr><td colSpan="5" className="empty">Loading…</td></tr>
              ) : bugs.length === 0 ? (
                <tr><td colSpan="5" className="empty">No bugs found.</td></tr>
              ) : (
                bugs.map((b) => (
                  <tr key={b.id}>
                    <td className="title">{b.bug_title}</td>
                    <td>{b.project_name}</td>
                    <td><span className={`badge ${badgeClass(b.priority)}`}>{b.priority}</span></td>
                    <td>
                      <select
                        className={`status-select ${badgeClass(b.status)}`}
                        value={b.status}
                        onChange={(e) => changeStatus(b, e.target.value)}
                      >
                        {STATUSES.map((s) => <option key={s}>{s}</option>)}
                      </select>
                    </td>
                    <td className="row-actions">
                      <button className="link" onClick={() => setModal({ type: "view", bug: b })}>View</button>
                      <button className="link" onClick={() => setModal({ type: "edit", bug: b })}>Edit</button>
                      <button className="link danger" onClick={() => setModal({ type: "delete", bug: b })}>Delete</button>
                    </td>
                  </tr>
                ))
              )}
            </tbody>
          </table>
        </div>
      </section>

      {modal && modal.type !== "delete" && (
        <BugModal
          bug={modal.bug}
          mode={modal.type}
          onClose={() => setModal(null)}
          onSaved={() => {
            setModal(null);
            load();
          }}
        />
      )}

      {modal?.type === "delete" && (
        <div className="overlay" onClick={() => setModal(null)}>
          <div className="modal card small" onClick={(e) => e.stopPropagation()}>
            <h2>Delete bug?</h2>
            <p>
              “{modal.bug.bug_title}” will be permanently removed. This cannot be undone.
            </p>
            <div className="actions">
              <button className="btn" onClick={() => setModal(null)}>Cancel</button>
              <button className="btn danger-fill" onClick={confirmDelete}>Delete</button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}