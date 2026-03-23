import { BrowserRouter, Routes, Route, Navigate } from 'react-router-dom';
import { useState, useEffect } from 'react';
import Layout from './components/Layout';
import Login from './pages/Login';
import Dashboard from './pages/Dashboard';
import ProjectView from './pages/ProjectView';
import TranslationView from './pages/TranslationView';
import Settings from './pages/Settings';
import Glossary from './pages/Glossary';

function App() {
    const [isAuthenticated, setIsAuthenticated] = useState(!!localStorage.getItem('token'));
    const [user, setUser] = useState(null);

    useEffect(() => {
        if (isAuthenticated) {
            import('./api/client').then(({ default: api }) => {
                api.get('/auth/me')
                    .then(res => setUser(res.data))
                    .catch(() => {
                        localStorage.removeItem('token');
                        setIsAuthenticated(false);
                    });
            });
        }
    }, [isAuthenticated]);

    const handleLogin = (token, userData) => {
        localStorage.setItem('token', token);
        setUser(userData);
        setIsAuthenticated(true);
    };

    const handleLogout = () => {
        localStorage.removeItem('token');
        setUser(null);
        setIsAuthenticated(false);
    };

    if (!isAuthenticated) {
        return <Login onLogin={handleLogin} />;
    }

    return (
        <BrowserRouter>
            <Layout user={user} onLogout={handleLogout}>
                <Routes>
                    <Route path="/" element={<Dashboard />} />
                    <Route path="/project/:projectId" element={<ProjectView />} />
                    <Route path="/project/:projectId/translate" element={<TranslationView />} />
                    <Route path="/glossary" element={<Glossary />} />
                    <Route path="/settings" element={<Settings user={user} />} />
                    <Route path="*" element={<Navigate to="/" replace />} />
                </Routes>
            </Layout>
        </BrowserRouter>
    );
}

export default App;
