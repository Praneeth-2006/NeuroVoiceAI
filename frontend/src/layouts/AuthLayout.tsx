import { Outlet } from 'react-router-dom';
import { motion } from 'framer-motion';

const AuthLayout = () => (
  <div style={{
    minHeight: '100vh',
    display: 'flex',
    alignItems: 'center',
    justifyContent: 'center',
    padding: '2rem',
    background: 'linear-gradient(135deg, var(--color-bg) 0%, hsl(174,40%,92%) 50%, var(--color-bg) 100%)',
  }}>
    <motion.div
      initial={{ opacity: 0, scale: 0.96 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.4 }}
      style={{ width: '100%', maxWidth: '440px', display: 'flex', flexDirection: 'column', alignItems: 'center' }}
    >
      <div style={{ marginBottom: '2rem', textAlign: 'center' }}>
        <h1 style={{ color: 'var(--color-primary)', fontSize: '2.5rem', marginBottom: '0.25rem' }}>NeuroVoice</h1>
        <p style={{ color: 'var(--color-text-muted)', fontSize: '0.9375rem' }}>Clinical Acoustic Analysis Platform</p>
      </div>
      <Outlet />
      <p style={{ marginTop: '2rem', fontSize: '0.75rem', color: 'var(--color-text-muted)', textAlign: 'center', maxWidth: '340px' }}>
        This app is for early screening only and is not a medical diagnosis.
      </p>
    </motion.div>
  </div>
);

export default AuthLayout;
