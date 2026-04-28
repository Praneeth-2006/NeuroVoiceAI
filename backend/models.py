from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, JSON, ForeignKey
from sqlalchemy.orm import relationship
import datetime
from database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    name = Column(String, nullable=False)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    predictions = relationship("PredictionHistory", back_populates="owner")


class PredictionHistory(Base):
    __tablename__ = "prediction_history"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    timestamp = Column(DateTime, default=datetime.datetime.utcnow)
    audio_path = Column(String, nullable=True)
    features_json = Column(JSON)
    display_features_json = Column(JSON, nullable=True)
    prediction_result = Column(String)
    confidence_score = Column(Float)
    model_used = Column(String, default="ensemble")
    consent_given = Column(Boolean, default=False)

    owner = relationship("User", back_populates="predictions")
