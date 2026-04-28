import { useState, useRef } from 'react';
import { motion } from 'framer-motion';
import { Mic, Square, Upload, AlertTriangle } from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import api from '../api';

/* ── WAV encoder ──────────────────────────────────────────────────── */
function audioBufferToWavBlob(buffer: AudioBuffer): Blob {
  const numCh = buffer.numberOfChannels;
  const sr = buffer.sampleRate;
  const bps = 16;
  const bytesPer = bps / 8;
  const blockAlign = numCh * bytesPer;
  const length = buffer.length * numCh;
  const interleaved = new Float32Array(length);
  for (let ch = 0; ch < numCh; ch++) {
    const cd = buffer.getChannelData(ch);
    for (let i = 0; i < buffer.length; i++) interleaved[i * numCh + ch] = cd[i];
  }
  const dataBytes = interleaved.length * bytesPer;
  const ab = new ArrayBuffer(44 + dataBytes);
  const v = new DataView(ab);
  const ws = (o: number, s: string) => { for (let i = 0; i < s.length; i++) v.setUint8(o + i, s.charCodeAt(i)); };
  ws(0, 'RIFF'); v.setUint32(4, 36 + dataBytes, true); ws(8, 'WAVE');
  ws(12, 'fmt '); v.setUint32(16, 16, true); v.setUint16(20, 1, true);
  v.setUint16(22, numCh, true); v.setUint32(24, sr, true);
  v.setUint32(28, sr * blockAlign, true); v.setUint16(32, blockAlign, true);
  v.setUint16(34, bps, true); ws(36, 'data'); v.setUint32(40, dataBytes, true);
  let off = 44;
  for (let i = 0; i < interleaved.length; i++, off += 2) {
    const s = Math.max(-1, Math.min(1, interleaved[i]));
    v.setInt16(off, s < 0 ? s * 0x8000 : s * 0x7FFF, true);
  }
  return new Blob([ab], { type: 'audio/wav' });
}

/* ── Component ────────────────────────────────────────────────────── */
const LiveRecorderTab = () => {
  const [isRecording, setIsRecording] = useState(false);
  const [isProcessing, setIsProcessing] = useState(false);
  const [volume, setVolume] = useState(0);
  const [consent, setConsent] = useState(false);
  const navigate = useNavigate();

  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);
  const rafRef = useRef(0);
  const analyserRef = useRef<AnalyserNode | null>(null);
  const ctxRef = useRef<AudioContext | null>(null);
  const fileInputRef = useRef<HTMLInputElement | null>(null);

  const sendAudio = async (blob: Blob, filename: string) => {
    setIsProcessing(true);
    try {
      const fd = new FormData();
      fd.append('file', blob, filename);
      fd.append('consent', consent ? 'true' : 'false');
      const res = await api.post('/predict/audio', fd);
      navigate(`/risk/${res.data.history_id}`);
    } catch (err: any) {
      const detail = err?.response?.data?.detail || err?.message || 'Unknown error';
      alert(`Analysis failed: ${detail}`);
    } finally {
      setIsProcessing(false);
    }
  };

  const toggleRecord = async () => {
    if (isRecording) {
      setIsRecording(false);
      mediaRecorderRef.current?.stop();
      if (rafRef.current) cancelAnimationFrame(rafRef.current);
      return;
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      ctxRef.current = new AudioContext();
      analyserRef.current = ctxRef.current.createAnalyser();
      ctxRef.current.createMediaStreamSource(stream).connect(analyserRef.current);
      analyserRef.current.fftSize = 256;
      const arr = new Uint8Array(analyserRef.current.frequencyBinCount);
      const tick = () => {
        if (!analyserRef.current) return;
        analyserRef.current.getByteFrequencyData(arr);
        setVolume(arr.reduce((a, b) => a + b, 0) / arr.length * 0.5);
        rafRef.current = requestAnimationFrame(tick);
      };
      tick();

      const rec = new MediaRecorder(stream);
      mediaRecorderRef.current = rec;
      chunksRef.current = [];
      rec.ondataavailable = e => { if (e.data.size > 0) chunksRef.current.push(e.data); };
      rec.onstop = async () => {
        stream.getTracks().forEach(t => t.stop());
        const raw = new Blob(chunksRef.current);
        const ctx2 = new AudioContext();
        const abuf = await ctx2.decodeAudioData(await raw.arrayBuffer());
        const wav = audioBufferToWavBlob(abuf);
        await sendAudio(wav, 'recording.wav');
      };
      rec.start();
      setIsRecording(true);
    } catch {
      alert('Microphone access denied. Please allow permissions.');
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (!file) return;
    await sendAudio(file, file.name);
  };

  return (
    <div style={{ maxWidth: '780px', margin: '0 auto', textAlign: 'center' }}>
      <h2 style={{ marginBottom: '0.5rem', color: 'var(--color-primary)' }}>Sustained Phonation Assessment</h2>
      <p style={{ color: 'var(--color-text-muted)', marginBottom: '2.5rem', fontSize: '0.9375rem' }}>
        Take a deep breath and say <strong>"Ahhh"</strong> for as long as you can at a comfortable pitch.
      </p>

      <div className="card glass-panel" style={{ padding: '3.5rem 2rem', marginBottom: '1.5rem', position: 'relative', overflow: 'hidden' }}>
        {isRecording && (
          <motion.div
            animate={{ scale: [1, 2, 2.5], opacity: [0.4, 0.15, 0] }}
            transition={{ repeat: Infinity, duration: 1.5, ease: 'easeOut' }}
            style={{ position: 'absolute', top: '50%', left: '50%', transform: 'translate(-50%,-50%)', width: 140, height: 140, borderRadius: '50%', background: 'var(--color-accent)', zIndex: 0 }}
          />
        )}

        <button onClick={toggleRecord} disabled={isProcessing} style={{
          width: 110, height: 110, borderRadius: '50%',
          background: isRecording ? 'var(--color-error)' : 'linear-gradient(135deg, var(--color-primary), var(--color-primary-dark))',
          color: '#fff', display: 'inline-flex', alignItems: 'center', justifyContent: 'center',
          boxShadow: 'var(--shadow-lg)', position: 'relative', zIndex: 1,
        }}>
          {isRecording ? <Square size={36} fill="currentColor" /> : <Mic size={44} />}
        </button>

        <div style={{ marginTop: '1.5rem', minHeight: 28 }}>
          {isRecording ? <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} style={{ color: 'var(--color-error)', fontWeight: 600 }}>Recording…</motion.p>
            : isProcessing ? <motion.p initial={{ opacity: 0 }} animate={{ opacity: 1 }} style={{ color: 'var(--color-primary)', fontWeight: 600 }}>Analyzing Biomarkers…</motion.p>
            : <p style={{ color: 'var(--color-text-muted)' }}>Tap to start recording</p>}
        </div>

        {/* Waveform */}
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'flex-end', height: 50, gap: 3, marginTop: '1.5rem' }}>
          {Array.from({ length: 32 }).map((_, i) => (
            <motion.div key={i} animate={{ height: isRecording ? `${Math.max(10, volume * Math.random())}%` : '10%' }}
              transition={{ duration: 0.1 }}
              style={{ width: 5, backgroundColor: 'var(--color-primary-light)', borderRadius: 3, opacity: 0.7 }}
            />
          ))}
        </div>
      </div>

      {/* Consent */}
      <label style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '0.5rem', fontSize: '0.8125rem', color: 'var(--color-text-muted)', marginBottom: '1.25rem', cursor: 'pointer' }}>
        <input type="checkbox" checked={consent} onChange={e => setConsent(e.target.checked)} style={{ accentColor: 'var(--color-primary)' }} />
        I consent to my voice data being processed for screening purposes
      </label>

      <div style={{ display: 'flex', alignItems: 'center', justifyContent: 'center', gap: '1rem', marginBottom: '1rem' }}>
        <span style={{ color: 'var(--color-text-muted)', fontSize: '0.8125rem' }}>OR</span>
      </div>

      <input ref={fileInputRef} type="file" accept="audio/*,.wav,.mp3,.ogg,.flac,.webm" onChange={handleFileUpload} style={{ display: 'none' }} />
      <button className="btn btn-outline" onClick={() => fileInputRef.current?.click()} disabled={isProcessing} style={{ width: '100%', maxWidth: 300 }}>
        <Upload size={17} /> Upload Audio File
      </button>

      <div className="disclaimer-banner" style={{ marginTop: '2rem', maxWidth: 500, margin: '2rem auto 0' }}>
        <AlertTriangle size={16} />
        This app is for early screening only and is not a medical diagnosis.
      </div>
    </div>
  );
};

export default LiveRecorderTab;
