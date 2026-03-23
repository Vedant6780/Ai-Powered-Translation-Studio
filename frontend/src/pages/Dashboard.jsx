import { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import { Plus, FolderOpen, Languages, CheckCircle, Clock, Trash2 } from 'lucide-react';
import api from '../api/client';

function Dashboard() {
    const navigate = useNavigate();
    const [projects, setProjects] = useState([]);
    const [showModal, setShowModal] = useState(false);
    const [form, setForm] = useState({
        name: '', description: '', source_lang: 'en', target_lang: 'fr', tone_profile: 'formal',
    });

    useEffect(() => {
        loadProjects();
    }, []);

    const loadProjects = async () => {
        try {
            const { data } = await api.get('/projects/');
            setProjects(data);
        } catch (err) {
            console.error('Failed to load projects:', err);
        }
    };

    const handleCreate = async (e) => {
        e.preventDefault();
        try {
            await api.post('/projects/', form);
            setShowModal(false);
            setForm({ name: '', description: '', source_lang: 'en', target_lang: 'fr', tone_profile: 'formal' });
            loadProjects();
        } catch (err) {
            console.error('Failed to create project:', err);
        }
    };

    const handleDelete = async (id, e) => {
        e.stopPropagation();
        if (window.confirm('Are you sure you want to delete this project? All associated data will be removed.')) {
            try {
                await api.delete(`/projects/${id}`);
                loadProjects();
            } catch (err) {
                console.error('Failed to delete project:', err);
            }
        }
    };

    return (
        <div className="page-container">
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
                <div>
                    <h1 style={{ fontSize: '28px', fontWeight: 700 }}>Projects</h1>
                    <p style={{ color: 'var(--text-secondary)', marginTop: '4px' }}>
                        Manage your translation projects
                    </p>
                </div>
                <button className="btn btn-primary" onClick={() => setShowModal(true)}>
                    <Plus size={18} /> New Project
                </button>
            </div>

            {/* Stats */}
            <div className="stats-grid">
                <div className="stat-card">
                    <div className="stat-icon purple"><FolderOpen size={22} /></div>
                    <div className="stat-content">
                        <h3>{projects.length}</h3>
                        <p>Total Projects</p>
                    </div>
                </div>
                <div className="stat-card">
                    <div className="stat-icon green"><CheckCircle size={22} /></div>
                    <div className="stat-content">
                        <h3>0</h3>
                        <p>Completed</p>
                    </div>
                </div>
                <div className="stat-card">
                    <div className="stat-icon amber"><Clock size={22} /></div>
                    <div className="stat-content">
                        <h3>{projects.length}</h3>
                        <p>In Progress</p>
                    </div>
                </div>
                <div className="stat-card">
                    <div className="stat-icon blue"><Languages size={22} /></div>
                    <div className="stat-content">
                        <h3>{new Set(projects.map(p => `${p.source_lang}-${p.target_lang}`)).size}</h3>
                        <p>Language Pairs</p>
                    </div>
                </div>
            </div>

            {/* Project Cards */}
            {projects.length === 0 ? (
                <div className="empty-state">
                    <div className="empty-icon">📁</div>
                    <h3>No projects yet</h3>
                    <p>Create your first translation project to get started</p>
                </div>
            ) : (
                <div className="card-grid">
                    {projects.map((project) => (
                        <div
                            key={project.id}
                            className="card"
                            style={{ cursor: 'pointer' }}
                            onClick={() => navigate(`/project/${project.id}`)}
                        >
                            <div className="card-header">
                                <span className="card-title">{project.name}</span>
                                <div style={{ display: 'flex', gap: '8px', alignItems: 'center' }}>
                                    <span className="badge badge-info">{project.tone_profile}</span>
                                    <button 
                                        onClick={(e) => handleDelete(project.id, e)}
                                        className="btn-icon"
                                        style={{ color: 'var(--error)', padding: '4px' }}
                                        title="Delete Project"
                                    >
                                        <Trash2 size={16} />
                                    </button>
                                </div>
                            </div>
                            <div style={{ display: 'flex', gap: '8px', marginBottom: '12px' }}>
                                <span className="badge badge-success">{project.source_lang.toUpperCase()}</span>
                                <span style={{ color: 'var(--text-muted)' }}>→</span>
                                <span className="badge badge-warning">{project.target_lang.toUpperCase()}</span>
                            </div>
                            <p style={{ fontSize: '13px', color: 'var(--text-secondary)' }}>
                                Created {new Date(project.created_at).toLocaleDateString()}
                            </p>
                        </div>
                    ))}
                </div>
            )}

            {/* Create Project Modal */}
            {showModal && (
                <div className="modal-overlay" onClick={() => setShowModal(false)}>
                    <div className="modal" onClick={(e) => e.stopPropagation()}>
                        <div className="modal-header">
                            <h2>Create New Project</h2>
                            <button className="btn-icon" onClick={() => setShowModal(false)}>✕</button>
                        </div>

                        <form onSubmit={handleCreate}>
                            <div className="input-group">
                                <label>Project Name</label>
                                <input className="input" type="text" placeholder="e.g. Marketing Website Localization"
                                    value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} required />
                            </div>

                            <div className="input-group">
                                <label>Description</label>
                                <textarea className="input" placeholder="Brief description of this project..."
                                    value={form.description} onChange={(e) => setForm({ ...form, description: e.target.value })} />
                            </div>

                            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '16px' }}>
                                <div className="input-group">
                                    <label>Source Language</label>
                                    <select className="input" value={form.source_lang} onChange={(e) => setForm({ ...form, source_lang: e.target.value })}>
                                        <option value="en">English</option>
                                        <option value="fr">French</option>
                                        <option value="de">German</option>
                                        <option value="es">Spanish</option>
                                        <option value="ja">Japanese</option>
                                        <option value="zh">Chinese</option>
                                        <option value="hi">Hindi</option>
                                        <option value="ar">Arabic</option>
                                    </select>
                                </div>
                                <div className="input-group">
                                    <label>Target Language</label>
                                    <select className="input" value={form.target_lang} onChange={(e) => setForm({ ...form, target_lang: e.target.value })}>
                                        <option value="fr">French</option>
                                        <option value="en">English</option>
                                        <option value="de">German</option>
                                        <option value="es">Spanish</option>
                                        <option value="ja">Japanese</option>
                                        <option value="zh">Chinese</option>
                                        <option value="hi">Hindi</option>
                                        <option value="ar">Arabic</option>
                                    </select>
                                </div>
                            </div>

                            <div className="input-group">
                                <label>Tone Profile</label>
                                <select className="input" value={form.tone_profile} onChange={(e) => setForm({ ...form, tone_profile: e.target.value })}>
                                    <option value="formal">Formal</option>
                                    <option value="technical">Technical</option>
                                    <option value="casual">Casual</option>
                                    <option value="social">Social</option>
                                    <option value="legal">Legal</option>
                                    <option value="medical">Medical</option>
                                </select>
                            </div>

                            <div className="modal-actions">
                                <button type="button" className="btn btn-secondary" onClick={() => setShowModal(false)}>Cancel</button>
                                <button type="submit" className="btn btn-primary">Create Project</button>
                            </div>
                        </form>
                    </div>
                </div>
            )}
        </div>
    );
}

export default Dashboard;
