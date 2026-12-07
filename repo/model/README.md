# **Model card: STRUCT-MLP, Refactoring PR Consistency Classifier**

**Reads a refactoring pull request (title, description and code changes) and says whether the description matches what the code does: Consistent, Inconsistent, Out of scope or Unavailable. It runs locally on a CPU, with no API and no large pretrained model.**

> **Credit.** This approach and its feature code come from **Abdulhakim Abayu**'s submission (run1, "STRUCT-MLP") to our Kaggle competition in ARI 410/510 Phase 2b ([his code](https://github.com/kemobaayou1/-Refactoring-PR-Consistency-Challenge)). We moved his notebook code into `pr_model.py` without changing the features, the rule or the model settings. Retrained on our released data, it makes exactly the same test predictions as his Kaggle submission.

---

## **At a glance**

| | |
|---|---|
| **Type** | Rule + 20 hand-made PR-structure features + small neural network (MLP) |
| **Framework** | scikit-learn 1.9.1 (`StandardScaler` + `MLPClassifier`) |
| **Trained on** | The 24 non-Unavailable PRs of our [training set](../dataset/README.md) |
| **Input** | PR title, description, code changes (text) |
| **Output** | One of 4 labels, plus a probability for each label |
| **Test macro-F1** | **0.553** (accuracy 0.643) on the 14 test PRs |
| **Size and speed** | 47 KB model file, about 1 ms per prediction on a CPU |
| **Cost** | Free; no API key, nothing sent to an outside service |

## **Contents**

1. [How it works](#how-it-works)
2. [Training](#training)
3. [Intended use](#intended-use)
4. [Performance](#performance)
5. [Confidence score](#confidence-score)
6. [Limitations](#limitations)
7. [How to reproduce](#how-to-reproduce)
8. [Files](#files)
9. [License](#license)

---

## **How it works**

1. **Unavailable rule.** If the PR has **no description and no code changes**, it is labeled **Unavailable** (confidence 100%). In our training data, all 7 Unavailable PRs have both fields empty and no other PR does.
2. **Features.** Otherwise the PR is turned into 20 numbers that describe its **structure**, based on the idea that a real Extract/Move refactoring creates new files and moves code into them, an Inconsistent PR mostly edits existing files, and Out of scope PRs are often mass renames or data moves:

| Feature | What it measures |
|---|---|
| `has_body`, `has_code` | Whether the description and the code changes are present |
| `log_nfiles` | Number of changed files (log) |
| `log_add`, `log_rem`, `add_ratio` | Lines added and removed (log), and the share of added lines |
| `frac_added`, `any_added` | Share of files that are new, and whether any file is new |
| `frac_modified`, `frac_renamed`, `any_removed` | Share of files modified or renamed, and whether any file is removed |
| `agent` | Whether the PR shows a coding-agent link or tag (Codex, Cursor, Copilot, [Agent], [BOT]) |
| `test_files`, `doc_files` | Whether test files or `.md` documentation files are changed |
| `title_move`, `title_extract`, `title_feat` | Whether the title says "move", "extract", or names a feature/data change |
| `title_ids_in_code` | Share of code names mentioned in the title (CamelCase, snake_case, file paths) that appear in the code |
| `log_body_len` | Length of the description (log) |
| `truncated` | Whether the code changes were cut at 6,000 characters |

3. **Neural network.** The features are standardized and given to an MLP with **one hidden layer of 32 units** and strong L2 regularization (`alpha = 3`), which outputs a probability for Consistent, Inconsistent and Out of scope. The label with the highest probability is the answer.

## **Training**

- **Data:** the 31 PRs of `train.csv`. The 7 Unavailable PRs are handled by the rule, so the network is trained on the other **24** (14 Consistent, 5 Inconsistent, 5 Out of scope).
- **Settings:** `MLPClassifier(hidden_layer_sizes=(32,), alpha=3.0, max_iter=3000, random_state=42)`, after a `StandardScaler`.
- **How the settings were chosen** (by Abdulhakim Abayu): repeated stratified cross-validation on the training set (5 folds × 10 repeats, seed 42). The 32-unit network with strong regularization scored highest; smaller or less regularized networks scored 0.690–0.734. With so few examples, strong regularization keeps the network from memorizing the training PRs.
- **Reproducible:** seeds are fixed, so `train.py` produces exactly the same model file every time.

## **Intended use**

- **For:** reviewers and researchers who want a quick, free first-pass flag on whether an AI-written refactoring PR's description matches its code, before a human review.
- **Not for:** deciding automatically whether to merge or reject a PR, judging code quality or correctness, or PRs that are not refactorings.
- **Input format:** the code changes must follow our dataset's format (`Changed files (N): ...`, then `--- path (status, +added -removed)` for each file). A raw `git diff` gives unreliable predictions, and the app warns about it.

## **Performance**

**Test set** (the 14 test PRs of our [dataset](../dataset/README.md), never used in training):

| | Precision | Recall | F1 | PRs |
|---|---|---|---|---|
| Consistent | 1.000 | 0.500 | 0.667 | 6 |
| Inconsistent | 0.375 | 1.000 | 0.545 | 3 |
| Out of scope | 0.000 | 0.000 | 0.000 | 2 |
| Unavailable | 1.000 | 1.000 | 1.000 | 3 |
| **Macro average** | 0.594 | 0.625 | **0.553** | 14 |

**Accuracy: 0.643** (9 of 14).

**Dev score** (cross-validation on the training set, 5 folds × 10 repeats): macro-F1 **0.757 ± 0.039**. The test score is much lower: with 24 training PRs and 14 test PRs, both numbers are very noisy.

**Compared with other approaches** on the same test set:

| Approach | Macro-F1 | Needs |
|---|---|---|
| Rule + Claude Opus 5.5 zero-shot (Roshkrishna Ranjith) | 0.875 | Paid API key, sends code to Anthropic |
| Our zero-shot LLM baseline | 0.638 | LLM chat |
| Rule + MiniLM + MLP ensemble (Valentina Bustamante) | 0.571 | 90 MB pretrained encoder |
| **This model** | **0.553** | **Nothing: 47 KB, CPU** |
| Our TF-IDF + logistic regression baseline | 0.383 | Nothing |
| Always Consistent | 0.150 | Nothing |

The full leaderboard is in the [dataset card](../dataset/README.md#benchmark-results).

## **Confidence score**

The app shows the network's **probability** for its answer (100% for the Unavailable rule). Treat it as a rough guide: on the 11 test PRs not handled by the rule, the right answers had confidences from 45% to 95% (mean 75%), but the wrong answers still had 57% to 80% (mean 66%). A high confidence is more often right, but it is not a guarantee.

## **Limitations**

- **It never got Out of scope right on the test set** (0 of 2): both were predicted Inconsistent. For example, "Move setting explanation to tooltip" is a UI change, not a refactoring, but its structure (a few modified files) looks like an Inconsistent PR.
- **It over-predicts Inconsistent:** 8 test PRs were predicted Inconsistent, and only 3 of them were. When it says Consistent, it was right every time (3 of 3).
- **It does not read the meaning of the text.** It only looks at the PR's structure and a few title words, so it cannot tell whether a specific claim in the description is true. A PR can have the "shape" of a clean refactoring and still be Inconsistent.
- **Very little training data.** 24 PRs for 3 classes, with only 5 Inconsistent and 5 Out of scope examples.
- **Noisy labels.** Our annotators agreed only weakly (Krippendorff's α = 0.37); most PRs the model gets wrong are ones the annotators also disagreed on.
- **Input format.** Code changes must be in our dataset's format; other diff formats give unreliable predictions.
- **Narrow scope.** Built and tested only on English, agent-written, Extract/Move refactoring PRs.

## **How to reproduce**

From the repository root:

```bash
pip install -r requirements.txt
python model/train.py      # retrains and saves model/struct_mlp.joblib (identical every time)
python model/evaluate.py   # prints the dev score and the test results above
```

## **Files**

| File | What it is |
|---|---|
| `pr_model.py` | Features, Unavailable rule, training and prediction functions |
| `struct_mlp.joblib` | The trained model (scaler + MLP), loaded by the app |
| `train.py` | Trains the model on `dataset/train.csv` and saves it |
| `evaluate.py` | Prints the dev (cross-validation) score and the test results |
| `requirements.txt` | Pinned package versions for the model |

## **License**

The model code is adapted from Abdulhakim Abayu's Phase 2b submission, with credit. The model was trained on our [dataset](../dataset/README.md), released under CC-BY-4.0.
