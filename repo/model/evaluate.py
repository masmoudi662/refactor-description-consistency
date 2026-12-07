"""Score the saved model on the test set: python model/evaluate.py

Also prints the cross-validation score on the training set (5 folds x 10 repeats), the dev score
used to choose the model's settings.
"""
import warnings
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import accuracy_score, classification_report, f1_score
from sklearn.model_selection import RepeatedStratifiedKFold

from pr_model import LABELS, SEED, fit, predict

warnings.filterwarnings("ignore")
HERE = Path(__file__).resolve().parent
train = pd.read_csv(HERE.parent / "dataset" / "train.csv")
test = pd.read_csv(HERE.parent / "dataset" / "test.csv")

# dev score: repeated cross-validation on the training set
y = train["label"].values
scores, oof = [], np.empty(len(y), dtype=object)
for i, (tr, te) in enumerate(RepeatedStratifiedKFold(n_splits=5, n_repeats=10, random_state=SEED).split(train, y)):
    scaler, clf = fit(train.iloc[tr], y[tr])
    oof[te] = predict(scaler, clf, train.iloc[te])
    if (i + 1) % 5 == 0:
        scores.append(f1_score(y, oof, labels=LABELS, average="macro", zero_division=0))
print(f"Dev (train, 10x5-fold CV) macro-F1: {np.mean(scores):.3f} +/- {np.std(scores):.3f}")

# test score with the saved model
m = joblib.load(HERE / "struct_mlp.joblib")
pred = predict(m["scaler"], m["clf"], test)
print(f"Test macro-F1: {f1_score(test['label'], pred, average='macro'):.3f}")
print(f"Test accuracy: {accuracy_score(test['label'], pred):.3f}\n")
print(classification_report(test["label"], pred, labels=LABELS, digits=3, zero_division=0))
