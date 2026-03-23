import { useState, useEffect, useRef } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { Upload, Play, FileText, CheckCircle, Clock, AlertTriangle, BookOpen, Download, Bot, X, Shield, Eye } from 'lucide-react';
import api from '../api/client';

function ProjectView() {
    const { projectId } = useParams();
    const navigate = useNavigate();
    const fileInputRef = useRef(null);
    const [project, setProject] = useState(null);
    const [segments, setSegments] = useState([]);
    const [uploading, setUploading] = useState(false);
    const [translating, setTranslating] = useState(false);
    const [reviewing, setReviewing] = useState(false);
    const [dragOver, setDragOver] = useState(false);
    const [stats, setStats] = useState(null);

    // Agent Report Modal
    const [reviewReport, setReviewReport] = useState(null);
    const [showReportModal, setShowReportModal] = useState(false);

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

    const handleAutoReview = async () => {
        setReviewing(true);
        try {
            const { data } = await api.post(`/translation/${projectId}/auto-review`);
            setReviewReport(data);
            setShowReportModal(true);
            loadSegments();
            loadStats();
        } catch (err) {
            console.error('Auto Review failed:', err);
        } finally {
            setReviewing(false);
        }
    };

    const handleExport = async () => {
        try {
            const response = await api.get(`/documents/${projectId}/export`, {
                responseType: 'blob'
            });

            const url = window.URL.createObjectURL(new Blob([response.data]));
            const link = document.createElement('a');
            link.href = url;
            const safeName = project.name.replace(/[^a-zA-Z0-9_-]/g, '_');
            link.setAttribute('download', `translated_${safeName}.docx`);
            document.body.appendChild(link);
            link.click();
            link.parentNode.removeChild(link);
            window.URL.revokeObjectURL(url);
        } catch (err) {
            console.error('Export failed:', err);
            alert('Failed to export document. Make sure translations are completed and the original uploaded document is available.');
        }
    };

    const handleDrop = (e) => {
        e.preventDefault();
        setDragOver(false);
        const file = e.dataTransfer.files[0];
        if (file) handleUpload(file);
    };

    const getStatusBadge = (status) => {
        const map = {
            approved: { cls: 'badge-success', label: 'Approved' },
            translated: { cls: 'badge-info', label: 'Translated' },
            under_review: { cls: 'badge-warning', label: 'Under Review' },
            rejected: { cls: 'badge-error', label: 'Rejected' },
            pending: { cls: 'badge-warning', label: 'Pending' },
        };
        const s = map[status] || { cls: 'badge-warning', label: status };
        return <span className={`badge ${s.cls}`}>{s.label}</span>;
    };

    const getConfidenceBar = (confidence) => {
        const pct = Math.round(confidence * 100);
        const color = pct >= 80 ? 'var(--success)' : pct >= 50 ? 'var(--warning)' : 'var(--error)';
        return (
            <div style={{ display: 'flex', alignItems: 'center', gap: '8px' }}>
                <div style={{
                    width: '60px', height: '6px', background: 'rgba(255,255,255,0.08)',
                    borderRadius: '99px', overflow: 'hidden'
                }}>
                    <div style={{ width: `${pct}%`, height: '100%', background: color, borderRadius: '99px', transition: 'width 0.3s ease' }} />
                </div>
                <span style={{ fontSize: '12px', color: 'var(--text-secondary)', fontWeight: 600 }}>{pct}%</span>
            </div>
        );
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
                <div style={{ display: 'flex', gap: '12px', flexWrap: 'wrap' }}>
                    <button className="btn btn-secondary" onClick={() => navigate(`/project/${projectId}/translate`)}>
                        <BookOpen size={16} /> Open Editor
                    </button>
                    <button className="btn btn-primary" onClick={handleTranslate} disabled={translating || segments.length === 0}>
                        <Play size={16} /> {translating ? 'Translating...' : 'Translate'}
                    </button>
                    <button
                        className="btn"
                        onClick={handleAutoReview}
                        disabled={reviewing || segments.length === 0}
                        style={{
                            background: 'linear-gradient(135deg, #f59e0b, #d97706)',
                            color: 'white', border: 'none',
                            boxShadow: '0 0 16px rgba(245, 158, 11, 0.25)',
                            opacity: (reviewing || segments.length === 0) ? 0.5 : 1,
                        }}
                    >
                        <Bot size={16} /> {reviewing ? 'Agent Reviewing...' : 'AI Review (HITL)'}
                    </button>
                    <button className="btn btn-success" onClick={handleExport} disabled={segments.length === 0} style={{ backgroundColor: 'var(--success)', color: 'white' }}>
                        <Download size={16} /> Export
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
                    <div className="stat-card" style={{ borderColor: (stats.under_review || 0) > 0 ? 'rgba(245, 158, 11, 0.3)' : undefined }}>
                        <div className="stat-icon" style={{ background: 'rgba(245, 158, 11, 0.15)', color: '#f59e0b' }}><Eye size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.under_review || 0}</h3>
                            <p>Needs Human Review</p>
                        </div>
                    </div>
                    <div className="stat-card" style={{ borderColor: (stats.rejected || 0) > 0 ? 'rgba(239, 68, 68, 0.3)' : undefined }}>
                        <div className="stat-icon" style={{ background: 'rgba(239, 68, 68, 0.12)', color: '#ef4444' }}><AlertTriangle size={22} /></div>
                        <div className="stat-content">
                            <h3>{stats.rejected || 0}</h3>
                            <p>Rejected</p>
                        </div>
                    </div>
                    <div className="stat-card">
                        <div className="stat-icon blue"><Shield size={22} /></div>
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
                                <tr key={seg.id} style={{
                                    background:
                                        seg.status === 'under_review' ? 'rgba(245, 158, 11, 0.03)' :
                                        seg.status === 'rejected' ? 'rgba(239, 68, 68, 0.03)' :
                                        seg.status === 'approved' ? 'rgba(52, 211, 153, 0.03)' :
                                        'transparent'
                                }}>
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
                                    <td>{getStatusBadge(seg.status)}</td>
                                    <td style={{ color: 'var(--text-secondary)' }}>
                                        {seg.match_score !== null ? `${Math.round(seg.match_score * 100)}%` : '—'}
                                    </td>
                                </tr>
                            ))}
                        </tbody>
                    </table>
                </div>
            )}

            {/* ---- AI Agent Review Report Modal ---- */}
            {showReportModal && reviewReport && (
                <div className="modal-overlay" onClick={() => setShowReportModal(false)}>
                    <div
                        className="modal"
                        style={{ maxWidth: '800px', maxHeight: '85vh', display: 'flex', flexDirection: 'column' }}
                        onClick={(e) => e.stopPropagation()}
                    >
                        {/* Modal Header */}
                        <div className="modal-header">
                            <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
                                <div style={{
                                    width: '40px', height: '40px', borderRadius: '10px',
                                    background: 'linear-gradient(135deg, #f59e0b, #d97706)',
                                    display: 'flex', alignItems: 'center', justifyContent: 'center',
                                }}>
                                    <Bot size={20} color="white" />
                                </div>
                                <div>
                                    <h2 style={{ margin: 0 }}>AI Agent Review Report</h2>
                                    <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)' }}>
                                        {reviewReport.processed} segments evaluated
                                    </p>
                                </div>
                            </div>
                            <button className="btn-icon" onClick={() => setShowReportModal(false)}>
                                <X size={18} />
                            </button>
                        </div>

                        {/* Summary Stats */}
                        <div style={{
                            display: 'flex', gap: '16px', marginBottom: '20px',
                            padding: '16px', background: 'var(--bg-glass)', borderRadius: 'var(--radius-md)',
                            border: '1px solid var(--border)'
                        }}>
                            <div style={{ flex: 1, textAlign: 'center' }}>
                                <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--success)' }}>{reviewReport.approved}</div>
                                <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Approved</div>
                            </div>
                            <div style={{ width: '1px', background: 'var(--border)' }} />
                            <div style={{ flex: 1, textAlign: 'center' }}>
                                <div style={{ fontSize: '24px', fontWeight: 700, color: '#f59e0b' }}>{reviewReport.under_review}</div>
                                <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Human Review</div>
                            </div>
                            <div style={{ width: '1px', background: 'var(--border)' }} />
                            <div style={{ flex: 1, textAlign: 'center' }}>
                                <div style={{ fontSize: '24px', fontWeight: 700, color: 'var(--error)' }}>{reviewReport.rejected}</div>
                                <div style={{ fontSize: '11px', color: 'var(--text-muted)', textTransform: 'uppercase', fontWeight: 600 }}>Rejected</div>
                            </div>
                        </div>

                        {/* Detailed Results */}
                        <div style={{ flex: 1, overflowY: 'auto', marginBottom: '16px' }}>
                            {reviewReport.details && reviewReport.details.map((item, i) => (
                                <div key={i} style={{
                                    padding: '12px 16px', marginBottom: '8px',
                                    background: 'var(--bg-glass)', borderRadius: 'var(--radius-md)',
                                    border: `1px solid ${
                                        item.status === 'approved' ? 'rgba(52, 211, 153, 0.2)' :
                                        item.status === 'under_review' ? 'rgba(245, 158, 11, 0.2)' :
                                        'rgba(239, 68, 68, 0.2)'
                                    }`,
                                }}>
                                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                                        <div style={{ display: 'flex', alignItems: 'center', gap: '10px' }}>
                                            <span style={{ fontSize: '12px', color: 'var(--text-muted)', fontWeight: 600 }}>
                                                #{item.order_index + 1}
                                            </span>
                                            {getStatusBadge(item.status)}
                                            {item.glossary_flagged && (
                                                <span className="badge" style={{ background: 'rgba(139, 92, 246, 0.12)', color: '#a78bfa', fontSize: '10px' }}>
                                                    📖 Glossary
                                                </span>
                                            )}
                                        </div>
                                        {getConfidenceBar(item.confidence)}
                                    </div>
                                    <p style={{ margin: 0, fontSize: '13px', color: 'var(--text-secondary)', lineHeight: 1.5 }}>
                                        {item.reason}
                                    </p>
                                    {item.glossary_terms && item.glossary_terms.length > 0 && (
                                        <div style={{ marginTop: '6px', display: 'flex', gap: '6px', flexWrap: 'wrap' }}>
                                            {item.glossary_terms.map((term, ti) => (
                                                <span key={ti} style={{
                                                    fontSize: '11px', padding: '2px 8px', borderRadius: '6px',
                                                    background: 'rgba(139, 92, 246, 0.08)', color: '#c4b5fd',
                                                    border: '1px solid rgba(139, 92, 246, 0.15)'
                                                }}>
                                                    {term}
                                                </span>
                                            ))}
                                        </div>
                                    )}
                                </div>
                            ))}
                        </div>

                        {/* Modal Footer */}
                        <div className="modal-actions">
                            <button className="btn btn-secondary" onClick={() => setShowReportModal(false)}>
                                Close
                            </button>
                            <button
                                className="btn"
                                style={{ background: 'linear-gradient(135deg, #f59e0b, #d97706)', color: 'white', border: 'none' }}
                                onClick={() => { setShowReportModal(false); navigate(`/project/${projectId}/translate`); }}
                            >
                                <Eye size={16} /> Review Flagged Segments
                            </button>
                        </div>
                    </div>
                </div>
            )}
        </div>
    );
}

export default ProjectView;
