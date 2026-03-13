function Settings({ user }) {
    return (
        <div className="page-container">
            <h1 style={{ fontSize: '28px', fontWeight: 700, marginBottom: '32px' }}>Settings</h1>

            <div className="card" style={{ maxWidth: '600px' }}>
                <div className="card-header">
                    <span className="card-title">Profile</span>
                </div>

                <div className="input-group">
                    <label>Full Name</label>
                    <input className="input" type="text" value={user?.full_name || ''} readOnly />
                </div>

                <div className="input-group">
                    <label>Email</label>
                    <input className="input" type="email" value={user?.email || ''} readOnly />
                </div>

                <div className="input-group">
                    <label>Role</label>
                    <input className="input" type="text" value={user?.role || ''} readOnly
                        style={{ textTransform: 'capitalize' }} />
                </div>
            </div>

            <div className="card" style={{ maxWidth: '600px', marginTop: '20px' }}>
                <div className="card-header">
                    <span className="card-title">About</span>
                </div>
                <p style={{ color: 'var(--text-secondary)', fontSize: '14px', lineHeight: 1.7 }}>
                    <strong>AI Translation Studio v1.0.0</strong><br />
                    A full-stack, AI-powered translation platform with Translation Memory,
                    RAG-based context retrieval, glossary enforcement, and human-in-the-loop review.
                </p>
            </div>
        </div>
    );
}

export default Settings;
