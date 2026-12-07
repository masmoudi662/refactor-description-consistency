"""Train the model on the training set and save it: python model/train.py

Writes model/struct_mlp.joblib (scaler + MLP). Seeds are fixed, so the file is the same every time.
"""
from pathlib import Path

import joblib
import pandas as pd

from pr_model import fit

HERE = Path(__file__).resolve().parent
train = pd.read_csv(HERE.parent / "dataset" / "train.csv")
scaler, clf = fit(train, train["label"].values)
joblib.dump({"scaler": scaler, "clf": clf}, HERE / "struct_mlp.joblib")
print(f"Saved {HERE / 'struct_mlp.joblib'} (trained on {len(train)} PRs)")
