import { useNavigate, useLocation } from 'react-router-dom';
import { LayoutDashboard, FolderOpen, BookOpen, Settings, Languages } from 'lucide-react';

function Sidebar() {
    const navigate = useNavigate();
    const location = useLocation();

    const navItems = [
        { icon: <LayoutDashboard size={18} />, label: 'Dashboard', path: '/' },
        { icon: <FolderOpen size={18} />, label: 'Projects', path: '/' },
        { icon: <BookOpen size={18} />, label: 'Glossary', path: '/glossary' },
        { icon: <Settings size={18} />, label: 'Settings', path: '/settings' },
    ];

    return (
        <aside className="sidebar">
            <div className="sidebar-header">
                <div className="sidebar-logo">
                    <div className="logo-icon">
                        <Languages size={20} color="white" />
                    </div>
                    <h1>Translation Studio</h1>
                </div>
            </div>

            <nav className="sidebar-nav">
                <div className="sidebar-section-label">Navigation</div>
                {navItems.map((item) => (
                    <div
                        key={item.label}
                        className={`sidebar-nav-item ${location.pathname === item.path ? 'active' : ''}`}
                        onClick={() => navigate(item.path)}
                    >
                        {item.icon}
                        {item.label}
                    </div>
                ))}
            </nav>
        </aside>
    );
}

export default Sidebar;
