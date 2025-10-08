
import numpy as np, json, yaml, argparse
from datasets import load_from_disk
from transformers import AutoTokenizer, AutoModelForSequenceClassification
from sklearn.metrics import classification_report, confusion_matrix
from pathlib import Path
import torch

def main(model_dir, dataset_dir, report_dir):
    labels = yaml.safe_load(open("config/labels.schema.yaml"))["labels"]
    ds = load_from_disk(dataset_dir)
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    X = ds["test"]
    preds, y_true = [], X["labels"]
    for rec in X:
        t = tok(rec["text"], truncation=True, max_length=1536, return_tensors="pt")
        with torch.no_grad():
            logits = model(**t).logits.detach().cpu().numpy()[0]
        preds.append(int(logits.argmax()))
    report = classification_report(y_true, preds, target_names=labels, digits=3, zero_division=0)
    cm = confusion_matrix(y_true, preds).tolist()
    Path(report_dir).mkdir(parents=True, exist_ok=True)
    (Path(report_dir)/"classification_report.txt").write_text(report)
    (Path(report_dir)/"confusion_matrix.json").write_text(json.dumps({"labels": labels, "cm": cm}, indent=2))
    print(report)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--model_dir", required=True)
    ap.add_argument("--dataset_dir", required=True)
    ap.add_argument("--report_dir", required=True)
    args = ap.parse_args()
    main(args.model_dir, args.dataset_dir, args.report_dir)
