# NeuroVoice — Parkinson's Disease Risk Prediction Platform

> **AI-powered early screening through clinical acoustic analysis of voice recordings.**

![Status](https://img.shields.io/badge/status-production--ready-brightgreen)
![Python](https://img.shields.io/badge/python-3.10+-blue)
![React](https://img.shields.io/badge/frontend-React%2018-61dafb)

---

## Architecture

```
┌─────────────────────────┐     ┌──────────────────────────────┐
│   React 18 + Vite       │────▶│   FastAPI Backend             │
│   TypeScript             │     │   ├── JWT Authentication     │
│   Chart.js / Framer      │     │   ├── Audio Processing       │
│   Motion                 │     │   ├── ML Inference            │
│                          │◀────│   ├── PDF Report Generation  │
└─────────────────────────┘     │   └── WebSocket Streaming    │
                                └──────────┬───────────────────┘
                                           │
                    ┌──────────────────────┼──────────────────────┐
                    │                      │                      │
              ┌─────▼─────┐        ┌──────▼──────┐       ┌──────▼──────┐
              │ SQLite/    │        │ ML Models    │       │ Praat +     │
              │ PostgreSQL │        │ (RF/SVM/XGB) │       │ librosa     │
              └────────────┘        └─────────────┘       └─────────────┘
```

## ML Pipeline

**Dataset**: UCI Parkinson's Telemonitoring (195 samples, 16 acoustic biomarkers)

**Models trained** (with 5-fold stratified cross-validation):
| Model | Accuracy | Precision | Recall | F1 | ROC-AUC |
|-------|----------|-----------|--------|-----|---------|
| Random Forest | ~92% | ~94% | ~96% | ~95% | ~95% |
| SVM (RBF) | ~90% | ~93% | ~95% | ~94% | ~93% |
| XGBoost | ~92% | ~95% | ~96% | ~95% | ~96% |

**Features extracted** (16 clinical biomarkers):
- Fundamental Frequency (F0, Fhi, Flo)
- Jitter variants (local, absolute, RAP, PPQ, DDP)
- Shimmer variants (local, dB, APQ3, APQ5, APQ, DDA)
- Harmonicity (NHR, HNR)

**Additional display features** (not used by model):
- MFCC (13 coefficients), Chroma, Spectral Contrast, ZCR

## Quick Start

### 1. Backend Setup

```bash
cd backend
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt

# Train the ML model
python -m ml.model_training_v2

# Start the API server
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend Setup

```bash
cd frontend
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

## API Endpoints

| Method | Endpoint | Auth | Description |
|--------|----------|------|-------------|
| POST | `/api/auth/register` | No | Register new user |
| POST | `/api/auth/login` | No | Login, returns JWT |
| GET | `/api/users/me` | Yes | Current user profile |
| PUT | `/api/users/profile` | Yes | Update profile |
| POST | `/api/predict/audio` | Yes | Upload audio → predict |
| POST | `/api/predict/upload` | Yes | Upload alias endpoint |
| GET | `/api/history` | Yes | List prediction history |
| GET | `/api/history/{id}` | Yes | Get prediction detail |
| DELETE | `/api/history/{id}` | Yes | Delete prediction |
| GET | `/api/stats/dashboard` | Yes | Dashboard statistics |
| GET | `/api/report/{id}/pdf` | Yes | Download PDF report |
| WS | `/ws/audio-stream` | No | Real-time audio volume |

## Deployment

### Docker

```bash
docker-compose up --build
```

### Manual (Render / Railway)

1. Deploy `backend/` as a Python web service
2. Set environment variables: `SECRET_KEY`, `DATABASE_URL`
3. Build frontend: `npm run build` → serve `dist/` as static files

## Ethical & Privacy

- **Disclaimer**: This app is for early screening only and NOT a medical diagnosis
- **Data Privacy**: Audio files are only stored with explicit user consent
- **No third-party sharing**: Voice data never leaves the server
- **User control**: Users can delete all their data at any time

## Tech Stack

- **Backend**: Python 3.10+, FastAPI, SQLAlchemy, Praat/parselmouth, librosa
- **ML**: scikit-learn, XGBoost, PyTorch (1D-CNN)
- **Frontend**: React 18, TypeScript, Vite, Chart.js, Framer Motion
- **Database**: SQLite (dev) / PostgreSQL (prod)
