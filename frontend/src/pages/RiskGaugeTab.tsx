import { useState, useEffect } from 'react';
import { motion } from 'framer-motion';
import { useNavigate, useParams } from 'react-router-dom';
import { ArrowRight, AlertTriangle, CheckCircle } from 'lucide-react';
import api from '../api';
import { Doughnut } from 'react-chartjs-2';
import { Chart as ChartJS, ArcElement, Tooltip } from 'chart.js';

ChartJS.register(ArcElement, Tooltip);

const RiskGaugeTab = () => {
  const { id } = useParams();
  const navigate = useNavigate();
  const [data, setData] = useState<any>(null);

  useEffect(() => {
    if (id) api.get(`/history/${id}`).then(r => setData(r.data)).catch(console.error);
  }, [id]);

  if (!data) return <div style={{ textAlign: 'center', padding: '4rem', color: 'var(--color-text-muted)' }}>Loading analysis…</div>;

  const confidence = Math.round(data.confidence_score * 10000) / 100;
  const isHigh = data.prediction_result === "Parkinson's Detected";

  const chartData = {
    labels: ['Risk', 'Safe'],
    datasets: [{
      data: [confidence, 100 - confidence],
      backgroundColor: [isHigh ? 'hsl(0,72%,51%)' : 'hsl(145,60%,40%)', 'hsl(220,15%,90%)'],
      borderWidth: 0,
      circumference: 180,
      rotation: 270,
    }],
  };

  return (
    <div style={{ maxWidth: 560, margin: '0 auto', textAlign: 'center' }}>
      <h2 style={{ marginBottom: '2rem' }}>Analysis Complete</h2>

      <div className="card" style={{ padding: '3rem 2rem', marginBottom: '1.5rem' }}>
        <div style={{ position: 'relative', width: 280, margin: '0 auto' }}>
          <Doughnut data={chartData} options={{ cutout: '80%', plugins: { tooltip: { enabled: false } } }} />
          <div style={{ position: 'absolute', top: '55%', left: '50%', transform: 'translate(-50%,-50%)', textAlign: 'center' }}>
            <motion.div initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 0.6 }}>
              <div style={{ fontSize: '3rem', fontWeight: 300, lineHeight: 1, fontFamily: 'var(--font-heading)' }}>{confidence}%</div>
              <div style={{ fontSize: '0.75rem', color: 'var(--color-text-muted)', textTransform: 'uppercase', letterSpacing: 1 }}>Confidence</div>
            </motion.div>
          </div>
        </div>

        <motion.div initial={{ opacity: 0, y: 16 }} animate={{ opacity: 1, y: 0 }} transition={{ delay: 1 }} style={{ marginTop: '2rem' }}>
          {isHigh ? (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem', color: 'var(--color-error)' }}>
              <AlertTriangle size={22} /><h3 style={{ margin: 0 }}>High Risk Detected</h3>
            </div>
          ) : (
            <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.6rem', color: 'var(--color-success)' }}>
              <CheckCircle size={22} /><h3 style={{ margin: 0 }}>Low Risk Profile</h3>
            </div>
          )}
        </motion.div>
      </div>

      <div className="disclaimer-banner" style={{ marginBottom: '1.5rem' }}>
        <AlertTriangle size={15} />
        This is an AI-based screening result, not a medical diagnosis. Consult a physician.
      </div>

      <button className="btn btn-primary" onClick={() => navigate(`/history/${id}`)} style={{ width: '100%', maxWidth: 320 }}>
        View Biomarker Breakdown <ArrowRight size={17} />
      </button>
    </div>
  );
};

export default RiskGaugeTab;
