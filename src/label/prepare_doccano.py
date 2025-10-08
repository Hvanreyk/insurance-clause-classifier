
import json, argparse
from pathlib import Path
import yaml

def load_schema(p):
    with open(p, "r") as f: return yaml.safe_load(f)["labels"]

def main(in_dir, schema_path, out_path):
    _ = load_schema(schema_path)
    out = Path(out_path)
    with out.open("w", encoding="utf-8") as w:
        for fp in Path(in_dir).glob("*.jsonl"):
            for line in fp.open("r", encoding="utf-8"):
                b = json.loads(line)
                text = b["text"]
                meta = {k: b[k] for k in ("doc_id","block_id","page","type","header_level") if k in b}
                item = {"text": text, "meta": meta}
                w.write(json.dumps(item, ensure_ascii=False) + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True)
    ap.add_argument("--schema", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.schema, args.out)
