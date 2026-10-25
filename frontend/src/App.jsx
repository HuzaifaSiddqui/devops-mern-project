import React, { useState, useEffect } from 'react';

function App() {
  const [items, setItems] = useState([]);
  const [title, setTitle] = useState('');
  const [description, setDescription] = useState('');
  const [health, setHealth] = useState(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState(null);

  const fetchHealth = async () => {
    try {
      const res = await fetch('/api/health');
      if (res.ok) {
        const data = await res.json();
        setHealth(data);
      }
    } catch (err) {
      console.error('Health check failed:', err);
    }
  };

  const fetchItems = async () => {
    setLoading(true);
    try {
      const res = await fetch('/api/items');
      if (res.ok) {
        const data = await res.json();
        setItems(data);
        setError(null);
      } else {
        throw new Error('Failed to fetch data from API');
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHealth();
    fetchItems();
    const interval = setInterval(fetchHealth, 10000);
    return () => clearInterval(interval);
  }, []);

  const handleAddItem = async (e) => {
    e.preventDefault();
    if (!title.trim()) return;

    setSubmitting(true);
    try {
      const res = await fetch('/api/items', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ title, description })
      });
      if (res.ok) {
        setTitle('');
        setDescription('');
        await fetchItems();
      } else {
        const errData = await res.json();
        alert(`Error: ${errData.error || 'Failed to add item'}`);
      }
    } catch (err) {
      alert(`Network error: ${err.message}`);
    } finally {
      setSubmitting(false);
    }
  };

  const handleDeleteItem = async (id) => {
    try {
      const res = await fetch(`/api/items/${id}`, { method: 'DELETE' });
      if (res.ok) {
        setItems(items.filter((item) => item._id !== id));
      }
    } catch (err) {
      alert(`Delete failed: ${err.message}`);
    }
  };

  return (
    <div className="container">
      <header className="header">
        <h1 id="page-header">COMSATS DevOps Lab: Cloud Deployment</h1>
        <p className="subtitle">MERN Stack on AWS EC2 & Docker Compose</p>
      </header>

      {/* Architecture & Live Diagnostics Bar */}
      <section className="diagnostics-card" id="system-diagnostics">
        <div className="diag-item">
          <span className="label">Backend Status:</span>
          <span className={`badge ${health ? 'badge-success' : 'badge-danger'}`} id="backend-status">
            {health ? health.status : 'OFFLINE'}
          </span>
        </div>
        <div className="diag-item">
          <span className="label">Database:</span>
          <span className={`badge ${health?.database === 'CONNECTED' ? 'badge-success' : 'badge-warning'}`} id="db-status">
            {health ? health.database : 'UNKNOWN'}
          </span>
        </div>
        <div className="diag-item">
          <span className="label">Responding Host:</span>
          <code className="code-badge" id="host-badge">
            {health?.serverHostname || 'Loading...'}
          </code>
        </div>
        <button className="btn-refresh" onClick={() => { fetchHealth(); fetchItems(); }}>
          🔄 Refresh Status
        </button>
      </section>

      {/* Main Content: Form + List */}
      <main className="content-grid">
        {/* Task Creation Form */}
        <section className="card form-section">
          <h2>Create New Task</h2>
          <p className="hint">Data persists in named Docker volume <code>mongo_data</code></p>
          <form onSubmit={handleAddItem}>
            <div className="form-group">
              <label htmlFor="task-title-input">Task Title *</label>
              <input
                id="task-title-input"
                type="text"
                placeholder="e.g. Test Docker Persistence"
                value={title}
                onChange={(e) => setTitle(e.target.value)}
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="task-desc-input">Description / Details</label>
              <textarea
                id="task-desc-input"
                placeholder="e.g. Verified by Selenium WebDriver on AWS EC2"
                rows="3"
                value={description}
                onChange={(e) => setDescription(e.target.value)}
              />
            </div>
            <button
              id="submit-btn"
              type="submit"
              className="btn btn-primary"
              disabled={submitting}
            >
              {submitting ? 'Saving to Database...' : 'Add Task to Database'}
            </button>
          </form>
        </section>

        {/* Task List Display */}
        <section className="card list-section">
          <div className="list-header">
            <h2>Persistent Database Records</h2>
            <span className="count-pill" id="task-count">
              Total: {items.length}
            </span>
          </div>

          {loading ? (
            <p className="loading-text">Loading persistent records...</p>
          ) : error ? (
            <div className="error-box">Error loading data: {error}</div>
          ) : items.length === 0 ? (
            <div className="empty-state" id="empty-state-msg">
              <p>No records in database yet. Add your first item above!</p>
            </div>
          ) : (
            <div className="task-list" id="task-list">
              {items.map((item) => (
                <div key={item._id} className="task-card" id={`task-card-${item._id}`}>
                  <div className="task-info">
                    <h3 className="task-title">{item.title}</h3>
                    {item.description && <p className="task-desc">{item.description}</p>}
                    <span className="task-date">
                      🕒 {new Date(item.createdAt).toLocaleString()}
                    </span>
                  </div>
                  <button
                    className="btn btn-delete"
                    onClick={() => handleDeleteItem(item._id)}
                    title="Delete item"
                  >
                    Delete
                  </button>
                </div>
              ))}
            </div>
          )}
        </section>
      </main>

      <footer className="footer">
        <p>DevOps for Cloud Computing (CSC418) • COMSATS University Islamabad</p>
      </footer>
    </div>
  );
}

export default App;

