import { useState } from "react";
import { api } from "./api";

export const PRIORITIES = ["Low", "Medium", "High"];
export const STATUSES = ["Pending", "In Progress", "Completed"];
export const badgeClass = (v) => v.toLowerCase().replace(/\s+/g, "-");

export default function BugModal({ bug, mode, onClose, onSaved }) {
  const [editing, setEditing] = useState(mode === "edit");
  const [form, setForm] = useState({
    bug_title: bug.bug_title,
    description: bug.description,
    priority: bug.priority,
    status: bug.status,
    project_name: bug.project_name,
  });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value });

  async function save(e) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api(`/bugs/${bug.id}`, { method: "PUT", body: form });
      onSaved();
    } catch (err) {
      setError(err.message);
      setBusy(false);
    }
  }

  return (
    <div className="overlay" onClick={onClose}>
      <div className="modal card" onClick={(e) => e.stopPropagation()}>
        <h2>{editing ? "Edit bug" : "Bug details"}</h2>

        {editing ? (
          <form onSubmit={save}>
            <label>Bug Title
              <input value={form.bug_title} onChange={set("bug_title")} required />
            </label>
            <label>Project Name
              <input value={form.project_name} onChange={set("project_name")} required />
            </label>
            <label>Description
              <textarea rows="4" value={form.description} onChange={set("description")} />
            </label>
            <div className="row">
              <label>Priority
                <select value={form.priority} onChange={set("priority")}>
                  {PRIORITIES.map((p) => <option key={p}>{p}</option>)}
                </select>
              </label>
              <label>Status
                <select value={form.status} onChange={set("status")}>
                  {STATUSES.map((s) => <option key={s}>{s}</option>)}
                </select>
              </label>
            </div>
            {error && <div className="error">{error}</div>}
            <div className="actions">
              <button type="button" className="btn" onClick={onClose}>Cancel</button>
              <button className="btn primary" disabled={busy}>{busy ? "Saving…" : "Save changes"}</button>
            </div>
          </form>
        ) : (
          <>
            <dl>
              <dt>Bug Title</dt><dd>{bug.bug_title}</dd>
              <dt>Project Name</dt><dd>{bug.project_name}</dd>
              <dt>Description</dt><dd>{bug.description || "—"}</dd>
              <dt>Priority</dt><dd><span className={`badge ${badgeClass(bug.priority)}`}>{bug.priority}</span></dd>
              <dt>Status</dt><dd><span className={`badge ${badgeClass(bug.status)}`}>{bug.status}</span></dd>
            </dl>
            <div className="actions">
              <button className="btn" onClick={onClose}>Close</button>
              <button className="btn primary" onClick={() => setEditing(true)}>Edit</button>
            </div>
          </>
        )}
      </div>
    </div>
  );
}