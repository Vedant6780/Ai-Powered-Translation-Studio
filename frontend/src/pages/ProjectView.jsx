import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Upload, Play, FileText, CheckCircle, Clock, AlertTriangle, BookOpen } from 'lucide-react';
import api from '../api/client';

function ProjectView() {
    const { projectId } = useParams();
    const navigate = useNavigate();
    const fileInputRef = useRef(null);
    const [project, setProject] = useState(null);
    const [segments, setSegments] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [translating, setTranslating] = useState(false);
    const [dragOver, setDragOver] = useState(false);
    const [stats, setStats] = useState(null);

    useEffect(() => {
        loadProject();
        loadSegments();
        loadStats();
    }, [projectId]);

    const loadProject = async () => {
        try {
            const { data } = await api.get(`/projects/${projectId}`);
            setProject(data);
        } catch (err) {
            console.error(err);
        }
    };

    const loadSegments = async () => {
        try {
            const { data } = await api.get(`/documents/${projectId}/segments`);
            setSegments(data);
        } catch (err) {
            console.error(err);
        }
    };

    const loadStats = async () => {
        try {
            const { data } = await api.get(`/translation/${projectId}/status`);
            setStats(data);
        } catch (err) {
            console.error(err);
        }
    };

    const handleUpload = async (file) => {
        if (!file) return;
        setUploading(true);
        try {
            const formData = new FormData();
            formData.append('file', file);
            await api.post(`/documents/${projectId}/upload`, formData, {
                headers: { 'Content-Type': 'multipart/form-data' },
            });
            loadSegments();
            loadStats();
        } catch (err) {
            console.error('Upload failed:', err);
        } finally {
            setUploading(false);
        }
    };

    const handleTranslate = async () => {
        setTranslating(true);
        try {
            await api.post(`/translation/${projectId}/translate`);
            loadSegments();
            loadStats();
        } catch (err) {
            console.error('Translation failed:', err);
        } finally {
            setTranslating(false);
        }
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setDragOver(false);
        const file = e.dataTransfer.files[0];
        if (file) handleUpload(file);
    };

    if (!project) return <div className="page-container">Loading...</div>;

    return (
        <div className="page-container">
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '32px' }}>
                <div>
                    <h1 style={{ fontSize: '28px', fontWeight: 700 }}>{project.name}</h1>
                    <div style={{ display: 'flex', gap: '8px', marginTop: '8px', alignItems: 'center' }}>
                        <span className="badge badge-success">{project.source_lang.toUpperCase()}</span>
                        <span style={{ color: 'var(--text-muted)' }}>→</span>
                        <span className="badge badge-warning">{project.target_lang.toUpperCase()}</span>
                        <span className="badge badge-info">{project.tone_profile}</span>
                    </div>
                </div>
                <div style={{ display: 'flex', gap: '12px' }}>
                    <button className="btn btn-secondary" onClick={() => navigate(`/project/${projectId}/translate`)}>
                        <BookOpen size={16} /> Open Editor
                    </button>
                    <button className="btn btn-primary" onClick={handleTranslate} disabled={translating || segments.length === 0}>
                        <Play size={16} /> {translating ? 'Translating...' : 'Translate All'}
                    </button>
                </div>
            </div>

            {/* Stats */}
            {stats && (
                <div className="stats-grid">
                    <div className="stat-card">
                        <div className="stat-icon purple"><FileText size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.total_segments}</h3>
                            <p>Total Segments</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon green"><CheckCircle size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.approved}</h3>
                            <p>Approved</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon amber"><Clock size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.pending}</h3>
                            <p>Pending</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><AlertTriangle size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.progress_percent}%</h3>
                            <p>Progress</p>
                        </div>
                    </div>
                </div>
            )}

            {/* Progress bar */}
            {stats && stats.total_segments > 0 && (
                <div style={{ marginBottom: '32px' }}>
                    <div className="progress-bar">
                        <div className="progress-bar-fill" style={{ width: `${stats.progress_percent}%` }} />
                    </div>
                </div>
            )}

            {/* Upload Zone */}
            <div
                className={`upload-zone ${dragOver ? 'drag-over' : ''}`}
                onDragOver={(e) => { e.preventDefault(); setDragOver(true); }}
                onDragLeave={() => setDragOver(false)}
                onDrop={handleDrop}
                onClick={() => fileInputRef.current?.click()}
                style={{ marginBottom: '32px' }}
            >
                <div className="upload-icon"><Upload size={48} /></div>
                <h3>{uploading ? 'Uploading...' : 'Drop your document here'}</h3>
                <p>Supports PDF and DOCX files. Click or drag to upload.</p>
                <input ref={fileInputRef} type="file" accept=".pdf,.docx" hidden
                    onChange={(e) => handleUpload(e.target.files[0])} />
            </div>

            {/* Segments Table */}
            {segments.length > 0 && (
                <div className="table-wrapper">
                    <table>
                        <thead>
                            <tr>
                                <th>#</th>
                                <th>Source Text</th>
                                <th>Target Text</th>
                                <th>Type</th>
                                <th>Status</th>
                                <th>Score</th>
                            </tr>
                        </thead>
                        <tbody>
                            {segments.map((seg) => (
                                <tr key={seg.id}>
                                    <td style={{ color: 'var(--text-muted)', fontWeight: 600 }}>{seg.order_index + 1}</td>
                                    <td style={{ maxWidth: '300px' }}>{seg.source_text}</td>
                                    <td style={{ maxWidth: '300px', color: seg.target_text ? 'var(--text-primary)' : 'var(--text-muted)' }}>
                                        {seg.target_text || '—'}
                                    </td>
                                    <td>
                                        {seg.match_type && (
                                            <span className={`badge badge-${seg.match_type}`}>
                                                {seg.match_type}
                                            </span>
                                        )}
                                    </td>
                                    <td>
                                        <span className={`badge ${seg.status === 'approved' ? 'badge-success' : seg.status === 'translated' ? 'badge-info' : 'badge-warning'}`}>
                                            {seg.status}
                                        </span>
                                    </td>
                                    <td style={{ color: 'var(--text-secondary)' }}>
                                        {seg.match_score !== null ? `${Math.round(seg.match_score * 100)}%` : '—'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}
        </div>
    );
}

export default ProjectView;
