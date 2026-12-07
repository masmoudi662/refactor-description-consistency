"""Refactoring PR consistency classifier: Unavailable rule + 20 PR-structure features + MLP.

Approach and feature code by Abdulhakim Abayu (ARI 410/510 Phase 2b, run1 "STRUCT-MLP"), from
https://github.com/kemobaayou1/-Refactoring-PR-Consistency-Challenge
The features, rule and model settings are unchanged; we split his notebook into functions, named
the features, and added predict_with_confidence() for the app.

1. Rule: a PR with no description AND no code changes is "Unavailable".
2. Otherwise 20 numbers describing the PR's structure (files added / modified / renamed, lines
   added and removed, whether names in the title appear in the code, ...) are standardized and
   given to a small neural network (one hidden layer of 32 units, strong L2 regularization).
"""
import re

import numpy as np
import pandas as pd
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import StandardScaler

SEED = 42
LABELS = ["Consistent", "Inconsistent", "Out of scope", "Unavailable"]

FEATURE_NAMES = [
    "has_body", "has_code", "log_nfiles", "log_add", "log_rem", "add_ratio", "frac_added", "any_added",
    "frac_renamed", "frac_modified", "any_removed", "agent", "test_files", "doc_files", "title_move",
    "title_extract", "title_feat", "title_ids_in_code", "log_body_len", "truncated",
]


def _num(pattern, s):
    return sum(int(x) for x in re.findall(pattern, s))


def pr_features(df):
    """One row of 20 structure features per PR (columns: title, body, code_changes)."""
    rows = []
    for _, r in df.iterrows():
        title = str(r["title"])
        body = "" if pd.isna(r["body"]) else str(r["body"])
        code = "" if pd.isna(r["code_changes"]) else str(r["code_changes"])
        m = re.search(r"Changed files \((\d+)\)", code)
        nfiles = int(m.group(1)) if m else 0
        status = re.findall(r"\((added|modified|removed|deleted|renamed)", code)
        n_stat = max(len(status), 1)
        add, rem = _num(r"\+(\d+) -\d+\)", code), _num(r"\+\d+ -(\d+)\)", code)
        files = re.findall(r"^--- (\S+)", code, flags=re.M)
        # does a name mentioned in the title (CamelCase / snake / file-ish token) occur in the code?
        title_ids = [w for w in re.findall(r"[A-Za-z_][A-Za-z0-9_./-]{3,}", title)
                     if re.search(r"[A-Z].*[A-Z]|_|\.|/", w)]
        tl = title.lower()
        rows.append({
            "has_body": float(bool(body)),
            "has_code": float(bool(code)),
            "log_nfiles": np.log1p(nfiles),
            "log_add": np.log1p(add),
            "log_rem": np.log1p(rem),
            "add_ratio": add / (add + rem + 1),
            "frac_added": status.count("added") / n_stat,
            "any_added": float("added" in status),
            "frac_renamed": status.count("renamed") / n_stat,
            "frac_modified": status.count("modified") / n_stat,
            "any_removed": float("removed" in status or "deleted" in status),
            "agent": float(bool(re.search(r"chatgpt\.com/codex|cursor\.com|copilot|\[agent\]|\[bot\]",
                                          body + " " + tl))),
            "test_files": float(any(re.search(r"test|spec", f, re.I) for f in files)),
            "doc_files": float(any(f.endswith(".md") for f in files)),
            "title_move": float("move" in tl),
            "title_extract": float("extract" in tl),
            "title_feat": float(bool(re.search(r"\bfeat|improve|data|storage|director", tl))),
            "title_ids_in_code": (np.mean([w.split("/")[-1].lower() in code.lower() for w in title_ids])
                                  if title_ids and code else 0.5),
            "log_body_len": np.log1p(len(body)),
            "truncated": float(len(code) >= 5990),
        })
    return pd.DataFrame(rows, columns=FEATURE_NAMES).values


def missing(df):
    """True for PRs with neither a description nor code changes (the Unavailable rule)."""
    body = df["body"].fillna("").astype(str).str.strip()
    code = df["code_changes"].fillna("").astype(str).str.strip()
    return ((body == "") & (code == "")).values


def fit(df, y):
    """Train the scaler and the MLP on the PRs that are not Unavailable."""
    keep = ~missing(df)
    S = pr_features(df[keep])
    scaler = StandardScaler().fit(S)
    clf = MLPClassifier(hidden_layer_sizes=(32,), alpha=3.0, max_iter=3000, random_state=SEED)
    clf.fit(scaler.transform(S), np.asarray(y)[keep])
    return scaler, clf


def predict(scaler, clf, df):
    """Predicted label for each PR."""
    pred = clf.predict(scaler.transform(pr_features(df))).astype(object)
    pred[missing(df)] = "Unavailable"
    return pred


def predict_with_confidence(scaler, clf, title, body, code_changes):
    """Label, confidence (probability of that label) and the PR's feature values, for one PR."""
    df = pd.DataFrame([{"title": title, "body": body, "code_changes": code_changes}])
    feats = dict(zip(FEATURE_NAMES, pr_features(df)[0]))
    if missing(df)[0]:
        return "Unavailable", 1.0, {}, {k: float(v) for k, v in feats.items()}
    proba = clf.predict_proba(scaler.transform(pr_features(df)))[0]
    probs = {str(k): float(v) for k, v in zip(clf.classes_, proba)}
    label = max(probs, key=probs.get)
    return label, probs[label], probs, {k: float(v) for k, v in feats.items()}
