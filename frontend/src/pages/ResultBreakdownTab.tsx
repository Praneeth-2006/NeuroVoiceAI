import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { motion } from 'framer-motion';
import { ArrowLeft, Download } from 'lucide-react';
import api from '../api';
import { Bar } from 'react-chartjs-2';
import { Chart as ChartJS, CategoryScale, LinearScale, BarElement, Title, Tooltip } from 'chart.js';

ChartJS.register(CategoryScale, LinearScale, BarElement, Title, Tooltip);

const ResultBreakdownTab = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (id) api.get(`/history/${id}`).then(r => setData(r.data)).catch(console.error);
  }, [id]);

  if (!data) return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--color-text-muted)' }}>Loading features…</div>;

  const features = data.features_json || {};
  const labels = Object.keys(features);
  const values = Object.values(features) as number[];

  const chartData = {
    labels,
    datasets: [{
      label: 'Measured Value',
      data: values,
      backgroundColor: 'hsla(174,60%,50%,0.6)',
      borderColor: 'hsl(174,72%,34%)',
      borderWidth: 1,
      borderRadius: 4,
    }],
  };

  const downloadPdf = async () => {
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
    <div style={{ maxWidth: 880, margin: '0 auto' }}>
      <button className="btn" onClick={() => navigate(-1)} style={{ padding: 0, gap: '0.4rem', color: 'var(--color-text-muted)', marginBottom: '1.5rem' }}>
        <ArrowLeft size={17} /> Back
      </button>

      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.75rem', flexWrap: 'wrap', gap: '0.75rem' }}>
        <h2 style={{ color: 'var(--color-primary)', margin: 0 }}>Biomarker Breakdown</h2>
        <button onClick={downloadPdf} className="btn btn-accent"><Download size={17} /> Download PDF Report</button>
      </div>

      <div className="card" style={{ marginBottom: '1.5rem' }}>
        <h3 style={{ marginBottom: '1.25rem' }}>Acoustic Profile</h3>
        <div style={{ height: 300 }}>
          <Bar data={chartData} options={{ responsive: true, maintainAspectRatio: false, scales: { y: { beginAtZero: true } } }} />
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: '0.75rem' }}>
        {labels.map((key, i) => (
          <motion.div key={key} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }} className="card" style={{ padding: '1rem' }}>
            <div style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', marginBottom: '0.25rem' }}>{key}</div>
            <div style={{ fontSize: '1.125rem', fontWeight: 600 }}>{typeof values[i] === 'number' ? values[i].toFixed(5) : values[i]}</div>
          </motion.div>
        ))}
      </div>

      {/* Display features */}
      {data.display_features_json && (
        <div style={{ marginTop: '1.5rem' }}>
          <h3 style={{ marginBottom: '1rem' }}>Additional Audio Features</h3>
          <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(190px, 1fr))', gap: '0.75rem' }}>
            {Object.entries(data.display_features_json).filter(([k]) => k !== 'mfcc_means').map(([k, v], i) => (
              <motion.div key={k} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: i * 0.04 }}
                className="card" style={{ padding: '1rem' }}>
                <div style={{ fontSize: '0.8125rem', color: 'var(--color-text-muted)', marginBottom: '0.25rem' }}>{k.replace(/_/g, ' ')}</div>
                <div style={{ fontSize: '1.125rem', fontWeight: 600 }}>{typeof v === 'number' ? (v as number).toFixed(5) : String(v)}</div>
              </motion.div>
            ))}
          </div>
        </div>
      )}
    </div>
  );
};

export default ResultBreakdownTab;
