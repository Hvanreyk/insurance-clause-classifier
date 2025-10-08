
import argparse, json
from pathlib import Path
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import torch
from src.parse.partition_pdf import process_pdf

def predict_blocks(model_dir, blocks_path):
    tok = AutoTokenizer.from_pretrained(model_dir)
    model = AutoModelForSequenceClassification.from_pretrained(model_dir)
    preds = []
    with open(blocks_path, "r", encoding="utf-8") as f:
        for line in f:
            b = json.loads(line)
            t = tok(b["text"], truncation=True, max_length=1536, return_tensors="pt")
            with torch.no_grad():
                logits = model(**t).logits.detach().cpu().numpy()[0]
            preds.append({**b, "label_id": int(logits.argmax())})
    return preds

def main(old_pdf, new_pdf, model_dir):
    tmp = Path("data/interim_blocks/_tmp"); tmp.mkdir(parents=True, exist_ok=True)
    old_blocks = process_pdf(Path(old_pdf), tmp)
    new_blocks = process_pdf(Path(new_pdf), tmp)
    old_pred = predict_blocks(model_dir, old_blocks)
    new_pred = predict_blocks(model_dir, new_blocks)
    def key(b): 
        return (b.get("type") or "") + "|" + (b.get("text","")[:80].strip())
    old_keys = {key(b): b for b in old_pred}
    new_keys = {key(b): b for b in new_pred}
    added = [v for k,v in new_keys.items() if k not in old_keys]
    removed = [v for k,v in old_keys.items() if k not in new_keys]
    print(f"Added blocks: {len(added)}")
    print(f"Removed blocks: {len(removed)}")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--old", required=True)
    ap.add_argument("--new", required=True)
    ap.add_argument("--model_dir", required=True)
    args = ap.parse_args()
    main(args.old, args.new, args.model_dir)
