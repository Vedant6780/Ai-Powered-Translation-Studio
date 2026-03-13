import Sidebar from './Sidebar';
import Navbar from './Navbar';

function Layout({ children, user, onLogout }) {
    return (
        <div className="app-layout">
            <Sidebar />
            <div className="main-content">
                <Navbar user={user} onLogout={onLogout} />
                {children}
            </div>
        </div>
    );
}

export default Layout;
