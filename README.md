# **refactor-description-consistency**

**A human-annotated dataset of refactoring pull requests written by AI coding agents, labeled with whether the code changes match the PR title and description.**

Built for the ARI 410/510 Machine Learning course at the University of Michigan-Flint (Fall 2026) by **Aymen Masmoudi, Belhassen Khefacha, Bivek Dhruv and Raafat Saeed**.

---

## **At a glance**

| | |
|---|---|
| **Task** | Classify a refactoring PR as Consistent, Inconsistent, Out of scope or Unavailable |
| **Size** | 45 PRs: 31 train, 14 test |
| **Source** | AIDev (MSR 2026 Mining Challenge), PRs written by AI coding agents |
| **Labels** | 5 human annotators, majority vote |
| **Agreement** | Krippendorff's α = 0.37 |
| **Metric** | Macro-F1 |
| **License** | CC-BY-4.0 |

## **Contents**

1. [Source](#source)
2. [Collection procedure](#collection-procedure)
3. [Sampling for annotation](#sampling-for-annotation)
4. [Labels](#labels)
5. [Annotation guidelines](#annotation-guidelines)
6. [Annotation process](#annotation-process)
7. [Agreement](#agreement)
8. [Ground-truth labels](#ground-truth-labels)
9. [Splits and label distribution](#splits-and-label-distribution)
10. [Columns](#columns)
11. [Benchmark results](#benchmark-results)
12. [Missing data and known limitations](#missing-data-and-known-limitations)
13. [License](#license)

---

## **Source**

All pull requests (PRs) come from **AIDev**, a public dataset of PRs authored by autonomous coding agents on GitHub (OpenAI Codex, GitHub Copilot, Cursor, Google Jules, Devin, Claude Code), released for the MSR 2026 Mining Challenge.

| | |
|---|---|
| **Hugging Face repository** | [hao-li/AIDev](https://huggingface.co/datasets/hao-li/AIDev) (license: CC-BY-4.0) |
| **Table used** | `all_pull_request.parquet`, which contains every agentic PR in the dataset (2,743,854 PRs in the version we used) |
| **Revision** | branch `main`, commit `c63c8a57a2de34fc03fa83722412824af4d8753b` |
| **Downloaded on** | October 1, 2026 |

## **Collection procedure**

The selection was done in Python (pandas, pyarrow) in Google Colab, in three steps.

**Step 1: Identify refactoring PRs.** We loaded the `id`, `agent` and `title` columns of `all_pull_request` and kept every PR whose title contains a word starting with "refactor" (refactor, refactoring, refactored…), case-insensitive:

```python
all_pr["title"].fillna("").str.contains(r"\brefactor", case=False, regex=True)
```

**Step 2: Load the description of these PRs.** For the PRs kept in Step 1, we loaded `id`, `agent`, `title`, `body` and `html_url`.

**Step 3: Tag the refactoring type.** We concatenated the title and the description (`body`), lower-cased the text, and searched it for the following patterns. A verb and its object may be separated by up to 40 characters, which catches phrases like "extract validation logic into a helper function".

| Category | Verb | Object words |
|---|---|---|
| `extract_method` | extract / extracted / extracts / extracting | method, function, helper |
| `move_method` | move / moved / moves / moving | method, function |
| `extract_class` | extract (any form) | class, classes, module, component, service, interface |
| `extract_field` | extract (any form) | field, attribute, property, constant, variable |
| `move_field` | move (any form) | field, attribute, property, constant, variable |

The exact regular expressions are:

```python
patterns = {
    "extract_method": r"\bextract(?:ed|s|ing)?\b[\w\s`'\"-]{0,40}\b(?:method|function|helper)s?\b",
    "move_method":    r"\bmov(?:e|ed|es|ing)\b[\w\s`'\"-]{0,40}\b(?:method|function)s?\b",
    "extract_class":  r"\bextract(?:ed|s|ing)?\b[\w\s`'\"-]{0,40}\b(?:class|classes|module|component|service|interface)\b",
    "extract_field":  r"\bextract(?:ed|s|ing)?\b[\w\s`'\"-]{0,40}\b(?:field|attribute|property|properties|constant|variable)s?\b",
    "move_field":     r"\bmov(?:e|ed|es|ing)\b[\w\s`'\"-]{0,40}\b(?:field|attribute|property|properties|constant|variable)s?\b",
}
```

PRs matching none of these patterns were excluded. Our study focuses on refactorings whose description makes a concrete, checkable claim about the operation performed.

**Result of the selection:**

| Category | # PRs |
|---|---|
| `extract_method` | 2,197 |
| `extract_class` | 909 |
| `move_method` | 423 |
| `extract_field` | 368 |
| `move_field` | 242 |

## **Sampling for annotation**

To avoid ambiguity, we kept only PRs whose title and description match exactly one category; PRs matching several categories were excluded. We then drew a stratified random sample of 40 PRs per type (**200 PRs** total) and split it across the 4 team members (50 each, 10 per type) for our internal annotation.

For the class-wide annotation, **50 PRs** were selected: we selected randomly 50 prs from the 200 prs to be annotated. These 50 PRs were labeled by annotators from other teams, and the **45** with a clear majority label form the released dataset.

## **Labels**

| Label | Meaning |
|---|---|
| **Consistent** | The title and description accurately describe the code changes. |
| **Inconsistent** | The description misses major changes, claims changes that are not in the code, or misdescribes them. |
| **Out of scope** | The PR is not really an Extract/Move refactoring (for example a feature, a UI or API change, or a plain folder move). |
| **Unavailable** | The PR no longer exists or cannot be accessed (deleted, made private, or the repository no longer exists). |

## **Annotation guidelines**

Annotators read the PR's title and description, open the PR on GitHub, and check **each claim of the description** (for example each bullet point) against the code changes:

1. If the PR page cannot be opened → **Unavailable**.
2. Otherwise, if the PR is not an Extract/Move Method, Extract Class or Extract/Move Field refactoring → **Out of scope**.
3. Otherwise, if every claim is found in the code and the code makes no other major change that the description leaves out → **Consistent**.
4. Otherwise (a claim is missing from the code, or the code makes important unmentioned changes such as logic changes) → **Inconsistent**.

## **Annotation process**

The 50 PRs were labeled by **5 annotators**, classmates from other teams in the course, using an annotation interface built in **Potato** or a CSV file. Each PR received **3 to 5 labels**: 3 annotators labeled all 50 PRs, and the other two labeled 22 and 26.

| Labels per PR | PRs |
|---|---|
| 5 | 22 |
| 4 | 4 |
| 3 | 24 |

**Annotation effort.** The internal annotation took about 1 to 2 hours for each 50 pull requests. This covers reading the title and description, opening the PR on GitHub, checking each claim of the description against the code changes, and assigning a label. That is about 1.2–2.4 minutes per PR (≈25–50 PRs per hour). PRs with large diffs or long descriptions take longer.

## **Agreement**

Because there are more than two annotators and some labels are missing, we measured agreement with **Krippendorff's alpha** (nominal).

| What annotators agreed on | Krippendorff's α | 95% bootstrap CI |
|---|---|---|
| **All 4 labels** | **0.366** | 0.24 – 0.48 |
| Whether a PR can be judged (judgeable vs Out of scope vs Unavailable) | 0.596 | 0.43 – 0.73 |
| Consistent vs Inconsistent only | 0.098 | −0.05 – 0.23 |

- Pairwise α between annotators ranged from **0.04 to 0.59**.
- **16 of the 50** PRs were labeled the same by every annotator.
- Agreement is low, and close to chance for the core Consistent vs Inconsistent decision. Telling whether a description matches a diff is hard even for people, so the labels are the **majority judgment** of our annotators, not an objective truth.

## **Ground-truth labels**

Each PR's label is the **majority vote** of its annotators. **45 PRs** had a clear majority. The other **5** were ties (for example 2 Consistent, 2 Inconsistent, 1 Unavailable) and were removed.

## **Splits and label distribution**

| Split | PRs | Consistent | Inconsistent | Out of scope | Unavailable |
|---|---|---|---|---|---|
| `train.csv` | 31 | 14 | 5 | 5 | 7 |
| `test.csv` | 14 | 6 | 3 | 2 | 3 |
| **Total** | **45** | **20** | **8** | **7** | **10** |

The split is **stratified** by label. The test set was the hidden test set of our Kaggle community competition (*Refactoring PR Consistency Challenge*); now that the competition is over, its labels are included.

## **Columns**

One row = one pull request.

| Column | Type | Description |
|---|---|---|
| `id` | int | Unique PR identifier (from AIDev / GitHub API) |
| `title` | string | PR title |
| `body` | string | PR description written by the agent, cut at 3,000 characters. Empty for Unavailable PRs. |
| `code_changes` | string | List of changed files, then for each file its status (added, modified, renamed, removed), lines added/removed and the changed lines. Cut at 6,000 characters. Empty for Unavailable PRs. |
| `label` | string | Consistent, Inconsistent, Out of scope or Unavailable |

## **Benchmark results**

All runs submitted to our Kaggle competition, plus our own baselines, scored with **macro-F1 on the full test set** (all 14 test PRs).

| Rank | Participant | Run | Approach | Macro-F1 | Accuracy |
|---|---|---|---|---|---|
| 1 | Roshkrishna Ranjith | run3 | Unavailable rule + Claude Opus 5.5 zero-shot with the label definitions | **0.875** | **0.857** |
| 2 | Roshkrishna Ranjith | run4 | Unavailable rule + Claude Opus 5.5 few-shot | 0.798 | 0.786 |
| 3 | Our team | LLM baseline | Frontier LLM zero-shot, free chat | 0.638 | 0.643 |
| 4 | Valentina Bustamante | submissionTest2 | Unavailable rule + MiniLM embeddings + MLP ensemble + coverage rule | 0.571 | 0.643 |
| 5 | Abdulhakim Abayu | run1 | Unavailable rule + 20 PR-structure features + MLP | 0.553 | 0.643 |
| 6 | Roshkrishna Ranjith | run1 | Unavailable rule + TF-IDF + logistic regression | 0.406 | 0.571 |
| 6 | Bindu Shahi | run1 | Word + character TF-IDF + logistic regression | 0.406 | 0.571 |
| 6 | Chaima Zaghouani | MiniLM MLP | MiniLM embeddings + class-weighted MLP | 0.406 | 0.571 |
| 9 | Octavio Clamont | run1 | BERT embeddings + classifier | 0.393 | 0.500 |
| 9 | Chaima Zaghouani | Hybrid MLP | TF-IDF/SVD + MiniLM embeddings + class-weighted MLP | 0.393 | 0.500 |
| 9 | Venkat Repaka | baseline | Not described | 0.393 | 0.500 |
| 12 | Roshkrishna Ranjith | run2 | Unavailable rule + MiniLM embeddings + MLP | 0.383 | 0.500 |
| 12 | Valentina Bustamante | submissionTest3NoCoverage | MiniLM embeddings + MLP ensemble | 0.383 | 0.500 |
| 12 | William Elder | run1 | MiniLM embeddings + MLP | 0.383 | 0.500 |
| 12 | Our team | TF-IDF baseline | TF-IDF + logistic regression | 0.383 | 0.500 |
| 16 | Our team | Random baseline | Random guess in proportion to the training labels | 0.300 | 0.357 |
| 17 | Our team | Majority baseline | Always Consistent | 0.150 | 0.429 |

## **Missing data and known limitations**

- **Small dataset.** 45 PRs (31 train, 14 test). Test scores move by several points when a single prediction changes.
- **Noisy labels.** Agreement was low (α = 0.37), and the 5 tied PRs were removed, which leaves out some of the hardest cases.
- **Unavailable PRs.** Some PRs were deleted, made private, or belong to repositories that no longer exist. They have no description and no code changes, and no other PR has both empty, so this class can be predicted with a simple rule.
- **Truncated text.** Descriptions are cut at 3,000 characters and code changes at 6,000, so a change mentioned in the description can lie past the cut-off of the code changes.
- **Keyword-based selection.** Categories describe what the PR says it did, not what the code actually changed. This is intended, since comparing the two is the goal of the study. It also means some PRs may be mis-tagged (e.g. a description mentioning "move" for an unrelated reason). Such PRs are labeled Out of scope during annotation.
- **Personal information.** The texts come from public GitHub PRs. We replaced the personal email addresses found in the descriptions and code changes with `[email removed]` (3 cells). Descriptions can still contain GitHub usernames and links to agent sessions.

## **License**

This dataset is released under **CC-BY-4.0**, following the license of AIDev ([hao-li/AIDev](https://huggingface.co/datasets/hao-li/AIDev)). The labels were created by our annotators for this project. If you use this dataset, please also cite AIDev:

> Hao Li, Haoxiang Zhang, Ahmed E. Hassan. *AIDev: Studying AI Coding Agents on GitHub.* MSR 2026.
