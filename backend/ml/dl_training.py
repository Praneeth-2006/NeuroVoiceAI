"""
NeuroVoice Deep Learning Training Pipeline
============================================
1D-CNN on the 16 tabular features from the UCI Parkinson's dataset.
The 16 features are treated as a 1-D signal (1 channel, length 16).

NOTE: For true spectrogram-based CNN, raw .wav audio files are needed.
This pipeline demonstrates the DL workflow on the available tabular data.
"""

import os
import json
import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from torch.utils.data import DataLoader, TensorDataset
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import accuracy_score, f1_score, roc_auc_score

# Reuse the same feature config
from model_training_v2 import FEATURE_COLUMNS, TARGET_COLUMN, DROP_COLUMNS, load_and_preprocess


class ParkinsonsNet(nn.Module):
    """1-D CNN for tabular Parkinson's classification."""

    def __init__(self, input_size: int = 16):
        super().__init__()
        self.conv_block = nn.Sequential(
            nn.Conv1d(in_channels=1, out_channels=32, kernel_size=3, padding=1),
            nn.BatchNorm1d(32),
            nn.ReLU(),
            nn.Conv1d(in_channels=32, out_channels=64, kernel_size=3, padding=1),
            nn.BatchNorm1d(64),
            nn.ReLU(),
            nn.AdaptiveAvgPool1d(4),
        )
        self.classifier = nn.Sequential(
            nn.Flatten(),
            nn.Linear(64 * 4, 64),
            nn.ReLU(),
            nn.Dropout(0.3),
            nn.Linear(64, 1),
        )

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        # x shape: (batch, 1, 16)
        x = self.conv_block(x)
        x = self.classifier(x)
        return x.squeeze(-1)


def train_dl():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    data_path = os.path.join(base_dir, "..", "data", "parkinsons.data")
    output_dir = os.path.join(base_dir, "..", "artifacts")
    os.makedirs(output_dir, exist_ok=True)

    device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    print(f"Device: {device}")

    # 1. Load data
    X, y = load_and_preprocess(data_path)
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y,
    )

    scaler = StandardScaler()
    X_train = scaler.fit_transform(X_train)
    X_test = scaler.transform(X_test)

    # Reshape for Conv1d: (batch, channels=1, length=16)
    X_train_t = torch.FloatTensor(X_train).unsqueeze(1).to(device)
    y_train_t = torch.FloatTensor(y_train).to(device)
    X_test_t = torch.FloatTensor(X_test).unsqueeze(1).to(device)
    y_test_t = torch.FloatTensor(y_test).to(device)

    train_ds = TensorDataset(X_train_t, y_train_t)
    train_loader = DataLoader(train_ds, batch_size=16, shuffle=True)

    # 2. Model
    model = ParkinsonsNet(input_size=X_train.shape[1]).to(device)
    criterion = nn.BCEWithLogitsLoss(
        pos_weight=torch.tensor([float(np.sum(y == 0)) / float(np.sum(y == 1))]).to(device),
    )
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3, weight_decay=1e-4)
    scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(optimizer, patience=10, factor=0.5)

    # 3. Training loop with early stopping
    best_val_loss = float("inf")
    patience_counter = 0
    max_patience = 25
    epochs = 200

    print(f"\nTraining 1D-CNN for {epochs} epochs (early stopping patience={max_patience})")
    for epoch in range(1, epochs + 1):
        model.train()
        epoch_loss = 0.0
        for xb, yb in train_loader:
            optimizer.zero_grad()
            out = model(xb)
            loss = criterion(out, yb)
            loss.backward()
            optimizer.step()
            epoch_loss += loss.item()

        # Validation
        model.eval()
        with torch.no_grad():
            val_out = model(X_test_t)
            val_loss = criterion(val_out, y_test_t).item()

        scheduler.step(val_loss)

        if val_loss < best_val_loss:
            best_val_loss = val_loss
            patience_counter = 0
            torch.save(model.state_dict(), os.path.join(output_dir, "cnn_model.pt"))
        else:
            patience_counter += 1

        if epoch % 20 == 0 or epoch == 1:
            print(f"  Epoch {epoch:3d}  train_loss={epoch_loss / len(train_loader):.4f}  val_loss={val_loss:.4f}")

        if patience_counter >= max_patience:
            print(f"  Early stopping at epoch {epoch}")
            break

    # 4. Evaluate best checkpoint
    model.load_state_dict(torch.load(os.path.join(output_dir, "cnn_model.pt"), weights_only=True))
    model.eval()
    with torch.no_grad():
        logits = model(X_test_t)
        probs = torch.sigmoid(logits).cpu().numpy()
        preds = (probs >= 0.5).astype(int)

    y_test_np = y_test_t.cpu().numpy().astype(int)
    acc = accuracy_score(y_test_np, preds)
    f1 = f1_score(y_test_np, preds, zero_division=0)
    auc = roc_auc_score(y_test_np, probs)

    print(f"\n{'=' * 40}")
    print(f"  1D-CNN Results")
    print(f"  Accuracy : {acc:.4f}")
    print(f"  F1-Score : {f1:.4f}")
    print(f"  ROC-AUC  : {auc:.4f}")
    print(f"{'=' * 40}")

    dl_report = {"accuracy": round(acc, 4), "f1_score": round(f1, 4), "roc_auc": round(auc, 4)}
    with open(os.path.join(output_dir, "dl_report.json"), "w") as f:
        json.dump(dl_report, f, indent=2)

    print("DL artifacts saved.")


if __name__ == "__main__":
    train_dl()
