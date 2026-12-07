"""Web app: check whether a refactoring pull request does what its description says.

Run locally:   python app.py        (then open http://localhost:7860)
No API key is needed: the model is a small neural network saved in model/struct_mlp.joblib.
"""
import os
import sys
import time
from pathlib import Path

import gradio as gr
import joblib
import pandas as pd

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE / "model"))
from pr_model import predict_with_confidence  # noqa: E402

MODEL = joblib.load(HERE / "model" / "struct_mlp.joblib")

# Input size limits.
MAX_TITLE, MAX_BODY, MAX_CODE = 500, 20_000, 200_000

LABEL_MEANING = {
    "Consistent": "The title and description accurately describe the code changes.",
    "Inconsistent": "The description misses major changes, claims changes that are not in the code, or misdescribes them.",
    "Out of scope": "This PR is not really an Extract/Move refactoring.",
    "Unavailable": "The PR has no description and no code changes, so it cannot be checked.",
}

CODE_FORMAT = (
    "Changed files (2): src/a.py, src/helpers.py\n"
    "--- src/a.py (modified, +3 -20)\n"
    "@@ ... changed lines ...\n"
    "--- src/helpers.py (added, +25 -0)\n"
    "@@ ... changed lines ..."
)


def describe(f):
    """The PR's structure in plain words, from the model's features."""
    if f["has_code"] == 0:
        return ["- No code changes given."]
    lines = [
        f"- Files changed: about {round(pow(2.718281828, f['log_nfiles']) - 1)}"
        f" ({f['frac_added']:.0%} added, {f['frac_modified']:.0%} modified, {f['frac_renamed']:.0%} renamed"
        f"{', some removed' if f['any_removed'] else ''})",
        f"- Lines: about {round(pow(2.718281828, f['log_add']) - 1)} added,"
        f" {round(pow(2.718281828, f['log_rem']) - 1)} removed",
    ]
    if f["title_ids_in_code"] != 0.5:
        lines.append(f"- Names from the title found in the code: {f['title_ids_in_code']:.0%}")
    if f["test_files"]:
        lines.append("- Test files are changed")
    if f["doc_files"]:
        lines.append("- Documentation (.md) files are changed")
    return lines


def check_pr(title, description, code_changes):
    """Validate the input, classify the PR, and format the result."""
    for name, value in [("Title", title), ("Description", description), ("Code changes", code_changes)]:
        if value is not None and not isinstance(value, str):
            raise gr.Error(f"{name} must be text.")
    title, description, code_changes = title or "", description or "", code_changes or ""

    if not (title.strip() or description.strip() or code_changes.strip()):
        raise gr.Error("Please paste the pull request's title, description and code changes, or click one of the examples.")
    if not title.strip():
        raise gr.Error("Please enter the pull request's title.")
    for name, value, limit in [("Title", title, MAX_TITLE), ("Description", description, MAX_BODY),
                               ("Code changes", code_changes, MAX_CODE)]:
        if len(value) > limit:
            raise gr.Error(f"{name} is too long ({len(value):,} characters). The limit is {limit:,}.")

    start = time.perf_counter()
    label, confidence, probs, feats = predict_with_confidence(
        MODEL["scaler"], MODEL["clf"], title, description, code_changes)
    ms = (time.perf_counter() - start) * 1000

    lines = [f"### {label}", LABEL_MEANING[label], "",
             f"**Confidence: {int(confidence * 100 + 0.5)}%.**"]
    if label == "Unavailable":
        lines += ["Decided by a rule: a PR with no description and no code changes cannot be checked."]
    else:
        lines += ["This is the model's probability for its answer. On our test set it was often confident "
                  "even when wrong, so treat it as a rough guide, not a guarantee (see the user guide).",
                  "", "**What the model looked at:**"] + describe(feats)
        if code_changes.strip() and "Changed files (" not in code_changes:
            lines += ["", "**Note:** the code changes are not in the expected format (see the placeholder), so the "
                          "model could not count the files and lines. The prediction is unreliable."]
    lines += ["", f"*Answered in {ms:.0f} ms.*"]

    details = {"label": label, "confidence": round(confidence, 3),
               "decided_by": "rule" if label == "Unavailable" and not probs else "model",
               "probabilities": {k: round(v, 3) for k, v in probs.items()},
               "features": {k: round(float(v), 3) for k, v in feats.items()}, "milliseconds": round(ms, 1)}
    shown = probs if probs else {label: confidence}
    return shown, "\n".join(lines), details


def load_examples():
    """All 45 PRs of our dataset (14 test, then 31 train), with a short label for each."""
    rows, names = [], []
    for split in ["test", "train"]:
        df = pd.read_csv(HERE / "dataset" / f"{split}.csv").fillna("")
        for _, r in df.iterrows():
            rows.append([r["title"], r["body"], r["code_changes"]])
            names.append(f"[{split}] true label: {r['label']} | {r['title'][:70]}")
    return rows, names


EXAMPLES, EXAMPLE_NAMES = load_examples()


with gr.Blocks(title="Does the PR do what it says?", analytics_enabled=False) as demo:
    gr.Markdown(
        "# Does the PR do what it says?\n"
        "Paste a **refactoring pull request** written by an AI coding agent. The system checks whether its title and "
        "description match the code changes, and answers **Consistent**, **Inconsistent**, **Out of scope** "
        "(not an Extract/Move refactoring) or **Unavailable** (nothing to check).\n\n"
        "Everything runs on this server: nothing is sent to an outside service."
    )
    with gr.Row():
        with gr.Column(scale=3):
            title = gr.Textbox(label="PR title", placeholder="e.g. refactor: extract validation into a helper function")
            description = gr.Textbox(label="PR description", lines=6, placeholder="The text of the pull request")
            code_changes = gr.Textbox(label="Code changes", lines=10,
                                      placeholder="Use this format (as in our dataset):\n" + CODE_FORMAT)
            with gr.Row():
                clear = gr.ClearButton([title, description, code_changes])
                submit = gr.Button("Check PR", variant="primary")
        with gr.Column(scale=2):
            label_out = gr.Label(label="Prediction and confidence")
            explanation = gr.Markdown()
            with gr.Accordion("Raw output (JSON)", open=False):
                details = gr.JSON(label="Details")

    gr.Examples(examples=EXAMPLES, inputs=[title, description, code_changes], example_labels=EXAMPLE_NAMES,
                examples_per_page=15,
                label="All 45 PRs of our dataset (click one, then Check PR). Test PRs were never seen by the model; "
                      "train PRs were used to train it, so its answers on them look better than on new PRs.")
    gr.Markdown("Approach by Abdulhakim Abayu (rule + PR-structure features + neural network). "
                "Dataset and documentation: see the project README.")

    submit.click(check_pr, inputs=[title, description, code_changes],
                 outputs=[label_out, explanation, details], api_name="classify")
    clear.add([label_out, explanation, details])

if __name__ == "__main__":
    demo.launch(server_name="0.0.0.0", server_port=int(os.environ.get("PORT", 7860)))
