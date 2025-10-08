
import json, yaml, argparse
from pathlib import Path
from datasets import DatasetDict, Dataset
from sklearn.model_selection import train_test_split

def load_schema(path):
    with open(path,"r") as f:
        s = yaml.safe_load(f)
    labels = s["labels"]
    label2id = {l:i for i,l in enumerate(labels)}
    return labels, label2id

def load_labeled_dir(labeled_dir, label2id):
    X, y = [], []
    for fp in Path(labeled_dir).glob("*.jsonl"):
        for line in fp.open("r", encoding="utf-8"):
            o = json.loads(line)
            text = o.get("text") or o.get("data",{}).get("text")
            label = o.get("label")
            if label is None:
                labs = o.get("labels") or o.get("annotations") or []
                if isinstance(labs, list) and labs:
                    label = labs[0] if isinstance(labs[0], str) else labs[0].get("label")
            if not text or label not in label2id: 
                continue
            X.append(text); y.append(label2id[label])
    return X, y

def main(labeled_dir, schema_path, out_dir):
    labels, label2id = load_schema(schema_path)
    X, y = load_labeled_dir(labeled_dir, label2id)
    if not X:
        raise SystemExit("No labeled samples found in data/labeled/*.jsonl")
    from sklearn.model_selection import train_test_split
    X_train, X_tmp, y_train, y_tmp = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)
    X_val, X_test, y_val, y_test = train_test_split(X_tmp, y_tmp, test_size=0.5, random_state=42, stratify=y_tmp)
    def to_ds(X, y): return Dataset.from_dict({"text": X, "labels": y})
    dsd = DatasetDict(train=to_ds(X_train,y_train), validation=to_ds(X_val,y_val), test=to_ds(X_test,y_test))
    Path(out_dir).mkdir(parents=True, exist_ok=True)
    dsd.save_to_disk(out_dir)

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--labeled_dir", required=True)
    ap.add_argument("--schema_path", required=True)
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    main(args.labeled_dir, args.schema_path, args.out)
