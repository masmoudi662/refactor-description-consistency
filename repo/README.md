# **Does the PR Do What It Says?**

**A web app that checks whether a refactoring pull request written by an AI coding agent actually does what its title and description say.**

Paste a PR's title, description and code changes. The app answers **Consistent**, **Inconsistent**, **Out of scope** or **Unavailable**, with a confidence score and the PR details the model looked at. It runs entirely on its own server: no API key, and nothing is sent to an outside service.

ARI 410/510 Machine Learning, University of Michigan-Flint, Fall 2026: **Aymen Masmoudi, Belhassen Khefacha, Bivek Dhruv, Raafat Saeed**.

---

## **Links**

| | |
|---|---|
| **Live app** | DEPLOYED_APP_URL |
| **Dataset card** | [dataset/README.md](dataset/README.md) |
| **Model card** | [model/README.md](model/README.md) |

## **Run it yourself**

You need Python 3.11 or newer.

```bash
pip install -r requirements.txt
python app.py
```

Then open **http://localhost:7860** in your browser. (On Windows, use `py` instead of `python` if `python` is not found.)

## **Call it from code (API)**

Every Gradio app also provides an API (see **"Use via API"** at the bottom of the app). Example in Python:

```python
from gradio_client import Client   # pip install gradio_client

client = Client("DEPLOYED_APP_URL")   # or "http://localhost:7860" when running locally
label, explanation, details = client.predict(
    "refactor: extract parse helper",                                   # PR title
    "Extract the row-parsing logic of load() into a parse_row() helper.",  # PR description
    "Changed files (2): src/loader.py, src/parsing.py\n"
    "--- src/loader.py (modified, +3 -20)\n"
    "--- src/parsing.py (added, +25 -0)",                               # code changes
    api_name="/classify",
)
print(details["label"], details["confidence"])
print(details["probabilities"])
```

`details` contains: `label`, `confidence`, `decided_by` (`rule` or `model`), `probabilities` (one per label), `features` (the 20 numbers the model used) and `milliseconds`.

## **Input and errors**

| Input | Limit |
|---|---|
| PR title | required, up to 500 characters |
| PR description | up to 20,000 characters |
| Code changes | up to 200,000 characters, in our dataset's format (see below) |

**Code changes format** (as in our dataset):

```text
Changed files (2): src/a.py, src/helpers.py
--- src/a.py (modified, +3 -20)
@@ ... changed lines ...
--- src/helpers.py (added, +25 -0)
@@ ... changed lines ...
```

Empty input, a missing title or text that is too long gives a clear error message instead of a crash. Code changes in another format (for example a raw `git diff`) are accepted, but the app warns that the prediction is unreliable.

## **Deploy to Google Cloud Run**

With the [gcloud CLI](https://cloud.google.com/sdk/docs/install) installed and logged in to a project with billing enabled (course credits), run from this folder:

```bash
gcloud run deploy pr-consistency --source . --region us-central1 --allow-unauthenticated \
  --min-instances 0 --max-instances 2 --memory 1Gi
```

- `--source .` builds the container from the `Dockerfile`.
- `--min-instances 0` means it costs nothing while nobody uses it; `--max-instances 2` caps the cost.

The command prints the public link (`https://pr-consistency-....run.app`).

## **Repository structure**

| Path | What it is |
|---|---|
| `app.py` | The web app (Gradio): input checks, prediction, confidence and display |
| `model/` | The model code (`pr_model.py`), trained model (`struct_mlp.joblib`), training and evaluation scripts, and **model card** |
| `dataset/` | The labeled dataset (`train.csv`, `test.csv`) and its **dataset card** |
| `requirements.txt` | Pinned package versions |
| `Dockerfile` | Container used for Cloud Run |

## **Credits**

The model's approach and feature code come from **Abdulhakim Abayu**'s submission to our Kaggle competition ([his code](https://github.com/kemobaayou1/-Refactoring-PR-Consistency-Challenge)). The PR data comes from [AIDev](https://huggingface.co/datasets/hao-li/AIDev) (CC-BY-4.0).
