
import re, json, argparse
from pathlib import Path
import yaml

def main(in_dir, out_dir, schema):
    _ = yaml.safe_load(open(schema))["labels"]
    out_dir = Path(out_dir); out_dir.mkdir(parents=True, exist_ok=True)
    patterns = {
        "GeneralExclusions": re.compile(r"\b(we will not pay|you are not covered)\b", re.I),
        "Definitions": re.compile(r"\bmeans:\b", re.I),
        "Deductible_Excess": re.compile(r"\b(excess|deductible)\b", re.I),
        "Claims": re.compile(r"\bclaim(s)?\b", re.I),
    }
    for fp in Path(in_dir).glob("*.jsonl"):
        out_fp = out_dir / fp.name
        with fp.open("r", encoding="utf-8") as f, out_fp.open("w", encoding="utf-8") as w:
            for line in f:
                b = json.loads(line)
                text = b.get("text","")
                label = None
                for k, rx in patterns.items():
                    if rx.search(text):
                        label = k; break
                if label:
                    w.write(json.dumps({"text": text, "label": label, "meta": b}, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    ap.add_argument("--schema", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.out_dir, args.schema)
