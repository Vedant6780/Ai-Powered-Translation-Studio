import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { ArrowLeft, Check, X, Edit3, RotateCcw, Eye, AlertTriangle } from 'lucide-react';
import api from '../api/client';

function TranslationView() {
    const { projectId } = useParams();
    const navigate = useNavigate();
    const [project, setProject] = useState(null);
    const [segments, setSegments] = useState([]);
    const [editingId, setEditingId] = useState(null);
    const [editText, setEditText] = useState('');

    useEffect(() => {
        loadData();
    }, [projectId]);

    const loadData = async () => {
        try {
            const [projRes, segRes] = await Promise.all([
                api.get(`/projects/${projectId}`),
                api.get(`/documents/${projectId}/segments`),
            ]);
            setProject(projRes.data);
            setSegments(segRes.data);
        } catch (err) {
            console.error(err);
        }
    };

    const handleReview = async (segmentId, action, editedText = null) => {
        try {
            const body = { action };
            if (editedText) body.edited_text = editedText;
            await api.put(`/review/segments/${segmentId}`, body);
            setEditingId(null);
            loadData();
        } catch (err) {
            console.error(err);
        }
    };

    const startEdit = (segment) => {
        setEditingId(segment.id);
        setEditText(segment.target_text);
    };

    const submitEdit = (segmentId) => {
        handleReview(segmentId, 'edit', editText);
    };

    if (!project) return <div className="page-container">Loading...</div>;

    return (
        <div className="page-container">
            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '24px' }}>
                <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
                    <button className="btn-icon" onClick={() => navigate(`/project/${projectId}`)}>
                        <ArrowLeft size={18} />
                    </button>
                    <div>
                        <h1 style={{ fontSize: '24px', fontWeight: 700 }}>Proofreading Editor</h1>
                        <p style={{ color: 'var(--text-secondary)', fontSize: '14px' }}>
                            {project.name} — {project.source_lang.toUpperCase()} → {project.target_lang.toUpperCase()}
                        </p>
                    </div>
                </div>
                <div style={{ display: 'flex', gap: '8px', flexWrap: 'wrap' }}>
                    <span className="badge badge-success">
                        {segments.filter(s => s.status === 'approved').length} approved
                    </span>
                    <span className="badge badge-info">
                        {segments.filter(s => s.status === 'translated').length} translated
                    </span>
                    <span className="badge badge-warning">
                        {segments.filter(s => s.status === 'under_review').length} needs review
                    </span>
                    <span className="badge badge-error">
                        {segments.filter(s => s.status === 'rejected').length} rejected
                    </span>
                </div>
            </div>

            {/* Column Headers */}
            <div className="segment-row" style={{ borderBottom: '2px solid var(--border)', fontWeight: 600, fontSize: '12px', color: 'var(--text-muted)', textTransform: 'uppercase', letterSpacing: '0.5px' }}>
                <div>#</div>
                <div>Source Text</div>
                <div>Target Translation</div>
                <div>Actions</div>
            </div>

            {/* Segment Rows */}
            {segments.map((seg) => (
                <div key={seg.id} className="segment-row" style={{
                    background:
                        seg.status === 'approved' ? 'rgba(52, 211, 153, 0.03)' :
                        seg.status === 'under_review' ? 'rgba(245, 158, 11, 0.04)' :
                        seg.status === 'rejected' ? 'rgba(239, 68, 68, 0.04)' :
                        'transparent',
                    borderLeft:
                        seg.status === 'under_review' ? '3px solid #f59e0b' :
                        seg.status === 'rejected' ? '3px solid #ef4444' :
                        '3px solid transparent',
                }}>
                    {/* Index */}
                    <div className="segment-index">
                        {seg.order_index + 1}
                        {seg.match_type && (
                            <div style={{ marginTop: '4px' }}>
                                <span className={`badge badge-${seg.match_type}`} style={{ fontSize: '9px', padding: '1px 6px' }}>
                                    {seg.match_type}
                                </span>
                            </div>
                        )}
                    </div>

                    {/* Source */}
                    <div className="segment-source">{seg.source_text}</div>

                    {/* Target */}
                    <div className="segment-target">
                        {editingId === seg.id ? (
                            <textarea
                                className="input"
                                value={editText}
                                onChange={(e) => setEditText(e.target.value)}
                                style={{ minHeight: '60px', fontSize: '14px' }}
                                autoFocus
                            />
                        ) : (
                            seg.target_text || <span style={{ color: 'var(--text-muted)', fontStyle: 'italic' }}>Not translated</span>
                        )}
                    </div>

                    {/* Actions */}
                    <div className="segment-actions">
                        {editingId === seg.id ? (
                            <>
                                <button className="btn-icon" title="Save" onClick={() => submitEdit(seg.id)}
                                    style={{ color: 'var(--success)' }}>
                                    <Check size={16} />
                                </button>
                                <button className="btn-icon" title="Cancel" onClick={() => setEditingId(null)}>
                                    <RotateCcw size={16} />
                                </button>
                            </>
                        ) : (
                            <>
                                {seg.status !== 'approved' && seg.target_text && (
                                    <>
                                        <button className="btn-icon" title="Accept" onClick={() => handleReview(seg.id, 'accept')}
                                            style={{ color: 'var(--success)' }}>
                                            <Check size={16} />
                                        </button>
                                        <button className="btn-icon" title="Edit" onClick={() => startEdit(seg)}>
                                            <Edit3 size={16} />
                                        </button>
                                        <button className="btn-icon" title="Reject" onClick={() => handleReview(seg.id, 'reject')}
                                            style={{ color: 'var(--error)' }}>
                                            <X size={16} />
                                        </button>
                                    </>
                                )}
                                {seg.status === 'approved' && (
                                    <span style={{ color: 'var(--success)', fontSize: '12px', fontWeight: 600 }}>✓ Approved</span>
                                )}
                                {seg.status === 'under_review' && (
                                    <span style={{ color: '#f59e0b', fontSize: '11px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '4px' }}>
                                        <Eye size={14} /> Human Review
                                    </span>
                                )}
                                {seg.status === 'rejected' && (
                                    <span style={{ color: 'var(--error)', fontSize: '11px', fontWeight: 600, display: 'flex', alignItems: 'center', gap: '4px' }}>
                                        <AlertTriangle size={14} /> Rejected
                                    </span>
                                )}
                            </>
                        )}
                    </div>
                </div>
            ))}

            {segments.length === 0 && (
                <div className="empty-state">
                    <div className="empty-icon">📝</div>
                    <h3>No segments to review</h3>
                    <p>Upload a document and run translation first.</p>
                </div>
            )}
        </div>
    );
}

export default TranslationView;
