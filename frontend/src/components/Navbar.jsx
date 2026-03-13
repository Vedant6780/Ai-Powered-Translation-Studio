import { LogOut, Bell } from 'lucide-react';

function Navbar({ user, onLogout }) {
    const initials = user?.full_name
        ? user.full_name.split(' ').map(n => n[0]).join('').toUpperCase()
        : '?';

    return (
        <nav className="navbar">
            <div className="navbar-title">AI Translation Studio</div>

            <div className="navbar-actions">
                <button className="btn-icon" title="Notifications">
                    <Bell size={18} />
                </button>

                <div className="navbar-user" onClick={onLogout} title="Logout">
                    <div className="navbar-avatar">{initials}</div>
                    <span style={{ fontSize: '14px', color: 'var(--text-secondary)' }}>
                        {user?.full_name || 'User'}
                    </span>
                    <LogOut size={16} style={{ color: 'var(--text-muted)' }} />
                </div>
            </div>
        </nav>
    );
}

export default Navbar;
