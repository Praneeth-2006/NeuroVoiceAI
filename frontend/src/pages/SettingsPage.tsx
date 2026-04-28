import { useState, useEffect } from 'react';
import { Shield, Trash2, User } from 'lucide-react';
import api from '../api';

const SettingsPage = () => {
  const [name, setName] = useState('');
  const [email, setEmail] = useState('');
  const [saving, setSaving] = useState(false);
  const [msg, setMsg] = useState('');

  useEffect(() => {
    api.get('/users/me').then(r => { setName(r.data.name); setEmail(r.data.email); }).catch(console.error);
  }, []);

  const handleSave = async () => {
    setSaving(true);
    setMsg('');
    try {
      await api.put('/users/profile', { name });
      setMsg('Profile updated successfully.');
    } catch {
      setMsg('Failed to update profile.');
    } finally {
      setSaving(false);
    }
  };

  return (
    <div style={{ maxWidth: 640, margin: '0 auto' }}>
      <h2 style={{ marginBottom: '2rem', color: 'var(--color-primary)' }}>Settings</h2>

      {/* Profile */}
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1.5rem' }}>
          <User size={20} color="var(--color-primary)" />
          <h3 style={{ margin: 0 }}>Profile</h3>
        </div>
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div>
            <label style={{ display: 'block', marginBottom: '0.375rem', fontSize: '0.8125rem', fontWeight: 500 }}>Name</label>
            <input type="text" value={name} onChange={e => setName(e.target.value)} className="input-field" style={{ paddingLeft: '1rem' }} />
          </div>
          <div>
            <label style={{ display: 'block', marginBottom: '0.375rem', fontSize: '0.8125rem', fontWeight: 500 }}>Email</label>
            <input type="email" value={email} disabled className="input-field" style={{ paddingLeft: '1rem', opacity: 0.6 }} />
          </div>
          {msg && <p style={{ fontSize: '0.8125rem', color: msg.includes('success') ? 'var(--color-success)' : 'var(--color-error)' }}>{msg}</p>}
          <button className="btn btn-primary" onClick={handleSave} disabled={saving} style={{ alignSelf: 'flex-start' }}>
            {saving ? 'Saving…' : 'Save Changes'}
          </button>
        </div>
      </div>

      {/* Privacy */}
      <div className="card" style={{ marginBottom: '1.25rem' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem' }}>
          <Shield size={20} color="var(--color-primary)" />
          <h3 style={{ margin: 0 }}>Data Privacy</h3>
        </div>
        <p style={{ fontSize: '0.875rem', color: 'var(--color-text-muted)', marginBottom: '1rem', lineHeight: 1.6 }}>
          Your voice data is processed securely and is only stored when you explicitly provide consent during recording.
          Audio files are never shared with third parties. You can delete your prediction history at any time from the Session History page.
        </p>
        <div className="disclaimer-banner">
          <Shield size={15} />
          NeuroVoice is for early screening only. Always consult a qualified healthcare professional.
        </div>
      </div>

      {/* Danger zone */}
      <div className="card" style={{ borderColor: 'hsla(0,72%,51%,0.25)' }}>
        <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem', marginBottom: '1rem' }}>
          <Trash2 size={20} color="var(--color-error)" />
          <h3 style={{ margin: 0, color: 'var(--color-error)' }}>Danger Zone</h3>
        </div>
        <p style={{ fontSize: '0.875rem', color: 'var(--color-text-muted)', marginBottom: '1rem' }}>
          Deleting your account will permanently remove all your data including prediction history and reports.
        </p>
        <button className="btn" style={{ border: '1.5px solid var(--color-error)', color: 'var(--color-error)' }}
          onClick={() => alert('Account deletion would be handled here in production.')}>
          Delete Account
        </button>
      </div>
    </div>
  );
};

export default SettingsPage;
