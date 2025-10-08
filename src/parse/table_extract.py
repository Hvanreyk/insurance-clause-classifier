
import argparse, json
from pathlib import Path
import pdfplumber, uuid

def main(in_dir, out_dir):
    in_dir, out_dir = Path(in_dir), Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    for pdf in in_dir.glob("*.pdf"):
        with pdfplumber.open(pdf) as doc:
            blocks = []
            for i, page in enumerate(doc.pages, start=1):
                for table in page.extract_tables() or []:
                    txt = "\n".join([", ".join([c or "" for c in row]) for row in table])
                    blocks.append({"doc_id": pdf.stem, "block_id": str(uuid.uuid4()), "page": i, "type": "Table", "header_level": None, "text": txt})
            if blocks:
                out = out_dir / f"{pdf.stem}.tables.jsonl"
                with out.open("w", encoding="utf-8") as f:
                    for b in blocks:
                        f.write(json.dumps(b) + "\n")

if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--in_dir", required=True)
    ap.add_argument("--out_dir", required=True)
    args = ap.parse_args()
    main(args.in_dir, args.out_dir)
