import { useState, useEffect } from 'react';
import { BookOpen, Plus, Trash2 } from 'lucide-react';
import api from '../api/client';

function Glossary() {
    const [projects, setProjects] = useState([]);
    const [selectedProject, setSelectedProject] = useState('');
    const [entries, setEntries] = useState([]);
    const [form, setForm] = useState({ source_term: '', target_term: '', context: '' });

    useEffect(() => {
        loadProjects();
    }, []);

    useEffect(() => {
        if (selectedProject) {
            loadEntries();
        } else {
            setEntries([]);
        }
    }, [selectedProject]);

    const loadProjects = async () => {
        try {
            const { data } = await api.get('/projects/');
            if (data.length > 0) {
                setProjects(data);
                setSelectedProject(data[0].id.toString());
            }
        } catch (err) {
            console.error(err);
        }
    };

    const loadEntries = async () => {
        try {
            const { data } = await api.get(`/glossary/${selectedProject}`);
            setEntries(data);
        } catch (err) {
            console.error(err);
        }
    };

    const handleAdd = async (e) => {
        e.preventDefault();
        try {
            await api.post(`/glossary/${selectedProject}`, form);
            setForm({ source_term: '', target_term: '', context: '' });
            loadEntries();
        } catch (err) {
            console.error(err);
        }
    };

    const handleDelete = async (id) => {
        if (window.confirm('Delete this terminology entry?')) {
            try {
                await api.delete(`/glossary/${selectedProject}/${id}`);
                loadEntries();
            } catch (err) {
                console.error(err);
            }
        }
    };

    return (
        <div className="page-container">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
                <div>
                    <h1 style={{ fontSize: '28px', fontWeight: 700 }}>Glossary</h1>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
                        Manage approved terminologies for AI enforcement.
                    </p>
                </div>
                
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                    <label style={{ fontWeight: 600 }}>Project:</label>
                    <select 
                        className="input" 
                        value={selectedProject} 
                        onChange={(e) => setSelectedProject(e.target.value)}
                        style={{ minWidth: '200px' }}
                    >
                        {projects.map(p => (
                            <option key={p.id} value={p.id}>{p.name} ({p.source_lang}-{p.target_lang})</option>
                        ))}
                    </select>
                </div>
            </div>

            {projects.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-icon">📁</div>
                    <h3>No projects</h3>
                    <p>Create a project first to manage its glossary.</p>
                </div>
            ) : (
                <div className="card-grid" style={{ gridTemplateColumns: 'minmax(300px, 1fr) 2fr' }}>
                    {/* Add Entry Form */}
                    <div className="card">
                        <div className="card-header">
                            <span className="card-title">Add Term</span>
                        </div>
                        <form onSubmit={handleAdd} style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
                            <div>
                                <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px', fontWeight: 600 }}>Source Term</label>
                                <input className="input" type="text" required
                                    value={form.source_term} onChange={e => setForm({...form, source_term: e.target.value})} />
                            </div>
                            <div>
                                <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px', fontWeight: 600 }}>Target Term</label>
                                <input className="input" type="text" required
                                    value={form.target_term} onChange={e => setForm({...form, target_term: e.target.value})} />
                            </div>
                            <div>
                                <label style={{ display: 'block', marginBottom: '8px', fontSize: '14px', fontWeight: 600 }}>Context / Notes</label>
                                <textarea className="input" rows="3"
                                    value={form.context} onChange={e => setForm({...form, context: e.target.value})} />
                            </div>
                            <button type="submit" className="btn btn-primary" style={{ width: '100%', justifyContent: 'center' }}>
                                <Plus size={16} /> Add Term
                            </button>
                        </form>
                    </div>

                    {/* Entries List */}
                    <div className="card">
                        <div className="card-header" style={{ marginBottom: '16px' }}>
                            <span className="card-title">Terminology Database</span>
                            <span className="badge badge-info">{entries.length} terms</span>
                        </div>
                        
                        {entries.length === 0 ? (
                            <div style={{ textAlign: 'center', padding: '40px', color: 'var(--text-muted)' }}>
                                <BookOpen size={48} style={{ opacity: 0.2, marginBottom: '16px' }} />
                                <p>No terminology entries found for this project.</p>
                            </div>
                        ) : (
                            <div className="table-wrapper">
                                <table>
                                    <thead>
                                        <tr>
                                            <th>Source Term</th>
                                            <th>Target Translation</th>
                                            <th>Context</th>
                                            <th style={{ width: '80px' }}>Actions</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {entries.map(entry => (
                                            <tr key={entry.id}>
                                                <td style={{ fontWeight: 600, color: 'var(--text-primary)' }}>{entry.source_term}</td>
                                                <td style={{ color: 'var(--success)' }}>{entry.target_term}</td>
                                                <td style={{ color: 'var(--text-secondary)', fontSize: '13px' }}>{entry.context || '—'}</td>
                                                <td>
                                                    <button 
                                                        className="btn-icon" 
                                                        onClick={() => handleDelete(entry.id)}
                                                        style={{ color: 'var(--error)' }}
                                                        title="Delete entry"
                                                    >
                                                        <Trash2 size={16} />
                                                    </button>
                                                </td>
                                            </tr>
                                        ))}
                                    </tbody>
                                </table>
                            </div>
                        )}
                    </div>
                </div>
            )}
        </div>
    );
}

export default Glossary;
