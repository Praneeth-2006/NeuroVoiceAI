import { useState, useEffect } from 'react';
import { FileText, Download } from 'lucide-react';
import api from '../api';

interface HistoryItem {
  id: number;
  timestamp: string;
  prediction_result: string;
  confidence_score: number;
}

const ReportsTab = () => {
  const [history, setHistory] = useState<HistoryItem[]>([]);
  useEffect(() => { api.get('/history').then(r => setHistory(r.data)).catch(console.error); }, []);

  const downloadPdf = async (id: number) => {
    try {
      const res = await api.get(`/report/${id}/pdf`, { responseType: 'blob' });
      const url = window.URL.createObjectURL(new Blob([res.data]));
      const a = document.createElement('a');
      a.href = url;
      a.setAttribute('download', `NeuroVoice_Report_${id}.pdf`);
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      alert('Failed to download PDF.');
    }
  };

  return (
    <div style={{ maxWidth: 780, margin: '0 auto' }}>
      <h2 style={{ marginBottom: '0.5rem', color: 'var(--color-primary)' }}>Clinical Reports</h2>
      <p style={{ color: 'var(--color-text-muted)', marginBottom: '2rem', fontSize: '0.9375rem' }}>
        Download diagnostic reports to share with your physician.
      </p>

      {history.length === 0 && <p style={{ color: 'var(--color-text-muted)' }}>No reports available yet.</p>}

      <div style={{ display: 'grid', gap: '0.75rem' }}>
        {history.map(r => {
          const d = new Date(r.timestamp);
          return (
            <div key={r.id} className="card" style={{ display: 'flex', alignItems: 'center', justifyContent: 'space-between' }}>
              <div style={{ display: 'flex', alignItems: 'center', gap: '1rem' }}>
                <div style={{
                  width: 40, height: 40, borderRadius: 'var(--radius-md)',
                  background: 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
                  display: 'flex', alignItems: 'center', justifyContent: 'center', color: '#fff',
                }}>
                  <FileText size={19} />
                </div>
                <div>
                  <h4 style={{ margin: 0, fontWeight: 500, fontSize: '0.9375rem' }}>
                    Clinical Report — {d.toLocaleDateString()}
                  </h4>
                  <div style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)' }}>
                    {r.prediction_result} • {Math.round(r.confidence_score * 10000) / 100}% confidence
                  </div>
                </div>
              </div>
              <button className="btn btn-outline" onClick={() => downloadPdf(r.id)} style={{ padding: '0.5rem 1rem' }}>
                <Download size={16} /> PDF
              </button>
            </div>
          );
        })}
      </div>
    </div>
  );
};

export default ReportsTab;
