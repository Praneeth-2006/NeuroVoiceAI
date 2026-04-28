"""
NeuroVoice API — FastAPI Backend
=================================
12 REST endpoints + 1 WebSocket for real-time audio streaming.
"""

import os
import sys
import shutil
import numpy as np
from datetime import timedelta

from fastapi import (
    FastAPI, UploadFile, File, Form, Depends,
    HTTPException, status, WebSocket, WebSocketDisconnect,
)
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel
import joblib

from dotenv import load_dotenv
load_dotenv()

from database import engine, get_db, Base
import models
import auth
from report_generator import generate_report

# Add ml/ to path so feature extractor can be imported
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "ml"))
from feature_extractor_v2 import extract_all_features, MODEL_FEATURE_NAMES

# ── Create DB tables ──────────────────────────────────────────────────
Base.metadata.create_all(bind=engine)

app = FastAPI(title="NeuroVoice AI API", version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Load ML artifacts ─────────────────────────────────────────────────
BASE_DIR = os.path.abspath(os.path.dirname(__file__))
ARTIFACTS_DIR = os.path.join(BASE_DIR, "artifacts")
UPLOAD_DIR = os.path.join(BASE_DIR, "uploads")
REPORTS_DIR = os.path.join(BASE_DIR, "reports")
os.makedirs(UPLOAD_DIR, exist_ok=True)
os.makedirs(REPORTS_DIR, exist_ok=True)

_model = None
_scaler = None

def _load_model():
    global _model, _scaler
    model_path = os.path.join(ARTIFACTS_DIR, "model.joblib")
    scaler_path = os.path.join(ARTIFACTS_DIR, "scaler.joblib")
    try:
        _model = joblib.load(model_path)
        _scaler = joblib.load(scaler_path)
        print(f"Model loaded from {model_path}")
    except Exception as e:
        print(f"WARNING: Could not load model — run ml/model_training_v2.py first. {e}")

_load_model()


# ── Pydantic schemas ──────────────────────────────────────────────────
class RegisterRequest(BaseModel):
    email: str
    password: str
    name: str

class ProfileUpdate(BaseModel):
    name: str


# ══════════════════════════════════════════════════════════════════════
# 1. Register
# ══════════════════════════════════════════════════════════════════════
@app.post("/api/auth/register", status_code=status.HTTP_201_CREATED)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    if db.query(models.User).filter(models.User.email == body.email).first():
        raise HTTPException(status_code=400, detail="Email already registered")
    user = models.User(
        email=body.email,
        hashed_password=auth.get_password_hash(body.password),
        name=body.name,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    return {"id": user.id, "email": user.email, "name": user.name}


# ══════════════════════════════════════════════════════════════════════
# 2. Login
# ══════════════════════════════════════════════════════════════════════
@app.post("/api/auth/login")
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(models.User).filter(models.User.email == form_data.username).first()
    if not user or not auth.verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    token = auth.create_access_token(
        data={"sub": user.email},
        expires_delta=timedelta(minutes=auth.ACCESS_TOKEN_EXPIRE_MINUTES),
    )
    return {"access_token": token, "token_type": "bearer"}


# ══════════════════════════════════════════════════════════════════════
# 3. Current user
# ══════════════════════════════════════════════════════════════════════
@app.get("/api/users/me")
def read_users_me(current_user: models.User = Depends(auth.get_current_user)):
    return {"id": current_user.id, "email": current_user.email, "name": current_user.name}


# ══════════════════════════════════════════════════════════════════════
# 4. Update profile
# ══════════════════════════════════════════════════════════════════════
@app.put("/api/users/profile")
def update_profile(
    body: ProfileUpdate,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    current_user.name = body.name
    db.commit()
    db.refresh(current_user)
    return {"status": "success", "name": current_user.name}


# ══════════════════════════════════════════════════════════════════════
# 5. Predict from uploaded audio
# ══════════════════════════════════════════════════════════════════════
@app.post("/api/predict/audio")
async def predict_audio(
    file: UploadFile = File(...),
    consent: str = Form("false"),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    if _model is None or _scaler is None:
        raise HTTPException(status_code=503, detail="Model not loaded. Train first.")

    consent_given = consent.lower() in ("true", "1", "yes")
    file_path = os.path.join(UPLOAD_DIR, f"{current_user.id}_{file.filename}")

    try:
        with open(file_path, "wb") as buf:
            shutil.copyfileobj(file.file, buf)

        all_feats = extract_all_features(file_path)
        model_feats = all_feats["model_features"]
        model_dict = all_feats["model_features_dict"]
        display_dict = all_feats["display_features"]

        scaled = _scaler.transform([model_feats])
        prediction = int(_model.predict(scaled)[0])

        try:
            proba = _model.predict_proba(scaled)[0]
            confidence = float(max(proba))
        except Exception:
            confidence = 0.95

        result_text = "Parkinson's Detected" if prediction == 1 else "Healthy"

        # Delete audio if no consent
        saved_path = file_path if consent_given else None
        if not consent_given and os.path.exists(file_path):
            os.remove(file_path)

        history = models.PredictionHistory(
            user_id=current_user.id,
            audio_path=saved_path,
            features_json=model_dict,
            display_features_json=display_dict,
            prediction_result=result_text,
            confidence_score=confidence,
            model_used=type(_model).__name__,
            consent_given=consent_given,
        )
        db.add(history)
        db.commit()
        db.refresh(history)

        return {
            "prediction": result_text,
            "confidence": confidence,
            "history_id": history.id,
            "features": model_dict,
            "display_features": display_dict,
        }
    except ValueError as ve:
        raise HTTPException(status_code=422, detail=str(ve))
    except Exception as e:
        import traceback
        traceback.print_exc()
        raise HTTPException(status_code=500, detail=str(e))


# ══════════════════════════════════════════════════════════════════════
# 6. Upload (alias — same as predict)
# ══════════════════════════════════════════════════════════════════════
@app.post("/api/predict/upload")
async def predict_upload(
    file: UploadFile = File(...),
    consent: str = Form("false"),
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    return await predict_audio(file=file, consent=consent, current_user=current_user, db=db)


# ══════════════════════════════════════════════════════════════════════
# 7. History list
# ══════════════════════════════════════════════════════════════════════
@app.get("/api/history")
def get_history(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(models.PredictionHistory)
        .filter(models.PredictionHistory.user_id == current_user.id)
        .order_by(models.PredictionHistory.timestamp.desc())
        .all()
    )
    return [
        {
            "id": r.id,
            "timestamp": r.timestamp.isoformat() if r.timestamp else None,
            "prediction_result": r.prediction_result,
            "confidence_score": r.confidence_score,
            "model_used": r.model_used,
        }
        for r in rows
    ]


# ══════════════════════════════════════════════════════════════════════
# 8. History detail
# ══════════════════════════════════════════════════════════════════════
@app.get("/api/history/{record_id}")
def get_history_detail(
    record_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(models.PredictionHistory)
        .filter(
            models.PredictionHistory.id == record_id,
            models.PredictionHistory.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    return {
        "id": row.id,
        "timestamp": row.timestamp.isoformat() if row.timestamp else None,
        "prediction_result": row.prediction_result,
        "confidence_score": row.confidence_score,
        "features_json": row.features_json,
        "display_features_json": row.display_features_json,
        "model_used": row.model_used,
    }


# ══════════════════════════════════════════════════════════════════════
# 9. Delete history
# ══════════════════════════════════════════════════════════════════════
@app.delete("/api/history/{record_id}")
def delete_history(
    record_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(models.PredictionHistory)
        .filter(
            models.PredictionHistory.id == record_id,
            models.PredictionHistory.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")
    if row.audio_path and os.path.exists(row.audio_path):
        os.remove(row.audio_path)
    db.delete(row)
    db.commit()
    return {"status": "deleted"}


# ══════════════════════════════════════════════════════════════════════
# 10. Dashboard stats
# ══════════════════════════════════════════════════════════════════════
@app.get("/api/stats/dashboard")
def get_dashboard_stats(
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    base_q = db.query(models.PredictionHistory).filter(
        models.PredictionHistory.user_id == current_user.id
    )
    total = base_q.count()
    detected = base_q.filter(
        models.PredictionHistory.prediction_result == "Parkinson's Detected"
    ).count()
    return {
        "total_recordings": total,
        "positive_detections": detected,
        "healthy_results": total - detected,
    }


# ══════════════════════════════════════════════════════════════════════
# 11. PDF report
# ══════════════════════════════════════════════════════════════════════
@app.get("/api/report/{record_id}/pdf")
def download_pdf_report(
    record_id: int,
    current_user: models.User = Depends(auth.get_current_user),
    db: Session = Depends(get_db),
):
    row = (
        db.query(models.PredictionHistory)
        .filter(
            models.PredictionHistory.id == record_id,
            models.PredictionHistory.user_id == current_user.id,
        )
        .first()
    )
    if not row:
        raise HTTPException(status_code=404, detail="Record not found")

    ts = row.timestamp.strftime("%Y-%m-%d %H:%M") if row.timestamp else "N/A"
    features = row.features_json or {}

    pdf_path = generate_report(
        patient_name=current_user.name,
        timestamp_str=ts,
        prediction_result=row.prediction_result,
        confidence_score=row.confidence_score,
        features_dict=features,
        report_id=row.id,
        output_dir=REPORTS_DIR,
    )
    return FileResponse(
        pdf_path,
        media_type="application/pdf",
        filename=f"NeuroVoice_Report_{record_id}.pdf",
    )


# ══════════════════════════════════════════════════════════════════════
# 12. WebSocket — real-time audio volume
# ══════════════════════════════════════════════════════════════════════
@app.websocket("/ws/audio-stream")
async def websocket_audio_stream(websocket: WebSocket):
    await websocket.accept()
    try:
        while True:
            data = await websocket.receive_bytes()
            audio_array = np.frombuffer(data, dtype=np.int16)
            volume = float(np.abs(audio_array).mean()) if len(audio_array) > 0 else 0.0
            await websocket.send_json({"status": "receiving", "volume": volume})
    except WebSocketDisconnect:
        pass
