import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { Calendar, ChevronRight, Activity, Trash2 } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

interface HistoryItem {
  id: number;
  timestamp: string;
  prediction_result: string;
  confidence_score: number;
  model_used: string;
}

const SessionHistoryTab = () => {
  const navigate = useNavigate();
  const [history, setHistory] = useState<HistoryItem[]>([]);

  const load = () => api.get('/history').then(r => setHistory(r.data)).catch(console.error);
  useEffect(() => { load(); }, []);

  const handleDelete = async (e: React.MouseEvent, id: number) => {
    e.stopPropagation();
    if (!confirm('Delete this record?')) return;
    await api.delete(`/history/${id}`);
    load();
  };

  return (
    <div style={{ maxWidth: 780, margin: '0 auto' }}>
      <h2 style={{ marginBottom: '1.75rem', color: 'var(--color-primary)' }}>Session History</h2>

      {history.length === 0 && <p style={{ color: 'var(--color-text-muted)' }}>No past sessions found. Record or upload audio to start.</p>}

      <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem' }}>
        {history.map((s, i) => {
          const d = new Date(s.timestamp);
          const isHigh = s.prediction_result === "Parkinson's Detected";
          const conf = Math.round(s.confidence_score * 10000) / 100;
          return (
            <motion.div key={s.id} initial={{ opacity: 0, x: -16 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: i * 0.06 }}
              className="card" onClick={() => navigate(`/history/${s.id}`)}
              style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between', cursor: 'pointer' }}
              onMouseEnter={e => { (e.currentTarget as HTMLDivElement).style.transform = 'translateY(-2px)'; (e.currentTarget as HTMLDivElement).style.boxShadow = 'var(--shadow-lg)'; }}
              onMouseLeave={e => { (e.currentTarget as HTMLDivElement).style.transform = ''; (e.currentTarget as HTMLDivElement).style.boxShadow = ''; }}
            >
              <div style={{ display: 'flex', alignItems: 'center', gap: '1.25rem' }}>
                <Activity size={22} color={isHigh ? 'var(--color-error)' : 'var(--color-success)'} />
                <div>
                  <h4 style={{ margin: 0, fontSize: '1rem', fontWeight: 600 }}>{s.prediction_result}</h4>
                  <div style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', color: 'var(--color-text-muted)', fontSize: '0.8125rem', marginTop: '0.125rem' }}>
                    <Calendar size={13} /><span>{d.toLocaleDateString()} • {d.toLocaleTimeString()}</span>
                  </div>
                </div>
              </div>
              <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{ textAlign: 'right' }}>
                  <div style={{ fontSize: '1.05rem', fontWeight: 600 }}>{conf}%</div>
                  <div style={{ fontSize: '0.6875rem', color: 'var(--color-text-muted)', textTransform: 'uppercase' }}>Confidence</div>
                </div>
                <button onClick={e => handleDelete(e, s.id)} style={{ color: 'var(--color-text-muted)', padding: 4 }}><Trash2 size={16} /></button>
                <ChevronRight color="var(--color-text-muted)" size={18} />
              </div>
            </motion.div>
          );
        })}
      </div>
    </div>
  );
};

export default SessionHistoryTab;
